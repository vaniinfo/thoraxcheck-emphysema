"""SC2 calculations with answers known by construction. Synthetic arrays only."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lung_ct.qct import engine as E0  # noqa: E402
from lung_ct.qct import segcompare as G  # noqa: E402
import sc2_compare as S  # noqa: E402

SP = (0.7, 0.8, 2.5)


def cube(shape=(40, 30, 20), lo=(5, 5, 4), hi=(25, 25, 16)):
    m = np.zeros(shape, bool)
    m[tuple(slice(a, b) for a, b in zip(lo, hi))] = True
    return m


def test_identical_masks():
    a = cube()
    o = G.overlap(a, a, 0.001)
    assert (o["dice"], o["jaccard"], o["volume_difference_ml"], o["symmetric_difference_ml"]) == (1, 1, 0, 0)
    assert G.surface_distance(a, a, SP) == {"mean_symmetric_mm": 0.0, "hd95_mm": 0.0}


@pytest.mark.parametrize("axis", [0, 1, 2])
def test_shift_by_two_voxels(axis):
    a, b = cube(), np.roll(cube(), 2, axis)
    n = a.shape and a.sum()
    i = n * ((20, 20, 12)[axis] - 2) / (20, 20, 12)[axis]
    assert G.overlap(a, b, 1)["dice"] == pytest.approx(i / n)
    d = G.surface_distance(a, b, SP)
    assert 0 < d["mean_symmetric_mm"] < 2 * SP[axis] and d["hd95_mm"] == pytest.approx(2 * SP[axis])


def test_distance_against_direct_calculation():
    rng = np.random.default_rng(3)
    a, b = rng.random((9, 8, 7)) > .6, rng.random((9, 8, 7)) > .6
    pa, pb = (np.argwhere(G.surface(m)) * np.array(SP) for m in (a, b))
    d = np.sqrt(((pa[:, None] - pb[None]) ** 2).sum(-1))
    x, y = d.min(1), d.min(0)
    r = G.surface_distance(a, b, SP)
    assert r["mean_symmetric_mm"] == pytest.approx((x.sum() + y.sum()) / (x.size + y.size))
    assert r["hd95_mm"] == pytest.approx(max(np.percentile(x, 95), np.percentile(y, 95)))


def test_empty_masks_are_not_zero():
    a, e = cube(), np.zeros((40, 30, 20), bool)
    assert G.overlap(a, e, 1)["dice"] is None and G.surface_distance(a, e, SP)["hd95_mm"] is None
    assert G.density(np.zeros(e.shape, np.int16), e, 1)["laa"] is None
    with pytest.raises(ValueError):
        G.side_of_5({"n": 0, "lt": 0, "le": 0})
    assert G.critical(e, a, np.eye(4), 1, (0, 1e9)) == ["right or left lung empty"]


def test_counts_at_the_limit():
    hu = np.array([-951, -950, -950, -949, -2048, 4095], np.int16)
    d = G.density(hu, np.ones(6, bool), 0.5)
    assert (d["n"], d["lt"], d["le"], d["at_950"], d["volume_ml"], d["lav_ml"]) == (6, 2, 4, 2, 3.0, 1.0)
    assert G.recount(hu, np.ones(6, bool)) == {"n": 6, "lt": 2, "le": 4}


@pytest.mark.parametrize("n,le,side", [(1000, 50, "at or above"), (1000, 49, "below"), (999, 50, "at or above"), (1001, 50, "below"), (10**9 + 1, 5 * 10**7, "below")])
def test_five_percent_uses_whole_counts(n, le, side):
    assert G.side_of_5({"n": n, "le": le}) == side


def test_crossing_direction():
    lo, hi = {"n": 1000, "le": 49}, {"n": 1000, "le": 50}
    assert [G.crossing(*p) for p in ((lo, hi), (hi, lo), (lo, lo))] == ["up", "down", "none"]


def test_regions_add_up_and_shell():
    a, b = cube(), cube(lo=(5, 5, 4), hi=(32, 25, 16))
    hu = np.random.default_rng(1).integers(-1000, -800, a.shape).astype(np.int16)
    r = G.regions(hu, a, b, (1, 1, 1), 3.0)
    assert r["common"]["n"] == a.sum() and r["baseline_only"]["n"] == 0
    assert (r["candidate_only_near"]["n"], r["candidate_only_far"]["n"]) == (3 * 20 * 12, 4 * 20 * 12)
    for q in ("n", "lt", "le"):
        assert r["common"][q] + r["candidate_only"][q] == G.density(hu, b, 1)[q]


@pytest.mark.parametrize("sign", [1, -1])
def test_side_comes_from_the_affine(sign):
    hi, lo = cube(lo=(25, 5, 4), hi=(35, 25, 16)), cube(lo=(5, 5, 4), hi=(15, 25, 16))
    aff = np.diag([sign * 1.0, 1, 1, 1])
    right, left = (hi, lo) if sign > 0 else (lo, hi)
    assert G.critical(right, left, aff, 1, (0, 1e9)) == []
    assert G.critical(left, right, aff, 1, (0, 1e9)) == ["right lung label is not on the patient's right"]
    assert "total volume outside the limits" in G.critical(right, left, aff, 1, (1e8, 1e9))


def test_engine_gives_the_same_whole_lung():
    rng = np.random.default_rng(8)
    m = cube()
    hu = rng.integers(-1000, -850, m.shape).astype(np.int16)
    lob = {k: np.zeros(m.shape, bool) for k in ("RUL", "RML", "RLL", "LUL", "LLL")}
    for i, k in enumerate(lob):
        lob[k][5 + 4 * i:9 + 4 * i] = m[5 + 4 * i:9 + 4 * i]
    w = E0.measure(hu, np.diag([*SP, 1]), lob, {}, E0.load_config(ROOT / "configs/qct_engine_v1.json"))["methods"]["A"]["regions"]["lung"]
    d = G.density(hu, m, E0.voxel_ml(SP))
    assert (w["voxels"], w["n_below"]["-950"], w["n_at_or_below_primary"]) == (d["n"], d["lt"], d["le"])
    assert w["perc15_hu"] == round(d["perc15"], 2) and w["volume_ml"] == round(d["volume_ml"], 2) and w["mean_hu"] == round(d["mean"], 2)


def test_storage_orders_describe_the_same_phantom():
    hu, lab, aff = S.phantom()
    p = np.argwhere(lab == 1)[::5000]
    want = {tuple(np.round((aff @ np.append(q, 1))[:3], 3)): hu[tuple(q)] for q in p}
    for perm, flip in S.ORDERS.values():
        b, f = S.stored(hu, aff, perm, flip)
        for w, v in list(want.items())[:20]:
            i = np.rint(np.linalg.inv(f) @ np.append(w, 1))[:3].astype(int)
            assert b[tuple(i)] == v
    x = [(aff @ np.append(np.argwhere(lab == s).mean(0), 1))[0] for s in (1, 2)]
    assert x[0] > x[1]                                                  # NIfTI x grows to the patient's right


def test_structures_and_whole_comparison():
    base = np.where(cube(), 1, 0).astype(np.uint8)
    base[15:25][base[15:25] > 0] = 2
    hu = np.random.default_rng(2).integers(-1000, -800, base.shape).astype(np.int16)
    X = cube(lo=(10, 10, 6), hi=(12, 12, 8))
    r = S.compare_masks(hu, SP, 0.001, base, base, X)
    assert r["recount_equal"] and r["overlap"]["dice"] == 1 and r["structures_removed"]["n"] == r["whole"]["n"] - X.sum()
    assert S.flags(hu, base, base, r) == []


def test_design_is_fixed():
    c = json.loads((ROOT / "configs/independent_segmentation_v1.json").read_text(encoding="utf-8"))
    nv = json.loads((ROOT / "configs/nvsegment_ct_v1.json").read_text(encoding="utf-8"))
    assert [m["id"] for m in c["candidates"]] == ["NV", "LM"] and c["scans"]["maximum"] == 10
    n = c["candidates"][0]
    assert n["weights_sha256"] == nv["model"]["weights_sha256"]
    assert all(nv["class_names"][str(k)].startswith("right lung") for k in n["right_labels"]) and all(nv["class_names"][str(k)].startswith("left lung") for k in n["left_labels"])
