"""Synthetic tests for the parenchyma Phase 2 code: native HU precision (src/lung_ct/parenchyma/hu.py) and the
separation of mask operations (src/lung_ct/parenchyma/components.py). No CT data."""
import re
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

from lung_ct.emphysema import densitometry as D
from lung_ct.parenchyma import components as C
from lung_ct.parenchyma import hu as H
from lung_ct.parenchyma import methods as M
from tests.test_parenchyma import _phantom

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ native HU precision
def test_fractional_hu_around_minus_950_strict():
    v = np.array([-950.5, -950.0, -949.5, -950.0001, -949.9999, -1000.25, -900.75])
    assert H.count_below(v) == 3                      # -950.5, -950.0001, -1000.25
    assert int((v <= -950).sum()) == 4               # '<=' variant adds exactly -950.0


def test_exactly_minus_950_is_not_counted_int_and_float():
    for dt in (np.int16, np.int32, np.float32, np.float64):
        v = np.array([-950, -950, -951, -949], dtype=dt)
        assert H.count_below(v) == 1


def test_fractional_rescale_slope_and_intercept_exact():
    stored = np.array([0, 1, 2, 147, 148, 4095], dtype=np.uint16)
    hu = H.stored_to_hu(stored, slope=0.5, intercept=-1024.25)
    assert hu.dtype == np.float64
    assert np.array_equal(hu, stored.astype(np.float64) * 0.5 - 1024.25)
    assert hu[3] == pytest.approx(-950.75) and hu[4] == pytest.approx(-950.25)
    assert H.count_below(hu) == 5                    # -1024.25, -1023.75, -1023.25, -950.75, -950.25


def test_negative_values_fractional_slope_signed():
    stored = np.array([-200, -1, 0, 1], dtype=np.int16)
    hu = H.stored_to_hu(stored, slope=1.25, intercept=-700.5)
    assert np.allclose(hu, [-950.5, -701.75, -700.5, -699.25])
    assert H.count_below(hu) == 1


def test_integer_rescale_stays_integer_no_overflow():
    stored = np.array([0, 1024, 32767], dtype=np.int16)
    hu = H.stored_to_hu(stored, slope=1, intercept=-1024)
    assert hu.dtype == np.int32 and hu.tolist() == [-1024, 0, 31743]


def test_signed_pixel_representation_bits_stored():
    # 16 bits stored, two's complement: 0xFFFF = -1, 0x8000 = -32768
    raw = np.array([0xFFFF, 0x8000, 0x7FFF, 0], dtype=np.uint16)
    assert H.stored_to_hu(raw, bits_stored=16, pixel_representation=1).tolist() == [-1, -32768, 32767, 0]
    # 12 bits stored: 0x0FFF = -1, 0x0800 = -2048; high bits ignored
    raw12 = np.array([0x0FFF, 0x0800, 0x07FF, 0xF001], dtype=np.uint16)
    assert H.stored_to_hu(raw12, bits_stored=12, pixel_representation=1).tolist() == [-1, -2048, 2047, 1]
    # unsigned: same bits are positive
    assert H.stored_to_hu(raw12, bits_stored=12, pixel_representation=0).tolist() == [4095, 2048, 2047, 1]
    with pytest.raises(H.InvalidHU):
        H.stored_to_hu(raw, pixel_representation=1)      # signed with unsigned storage and no bits_stored
    with pytest.raises(H.InvalidHU):
        H.stored_to_hu(raw, slope=0)
    with pytest.raises(H.InvalidHU):
        H.stored_to_hu(raw.astype(np.float32))


def test_clipped_distribution_detected_and_laa_unchanged():
    rng = np.random.default_rng(3)
    true = rng.normal(-870, 60, 200_000)
    clipped = np.maximum(np.round(true), -1024)
    d = H.describe_hu(clipped)
    assert d["min"] == -1024 and d["floor_clipping_suspected"] == (d["pct_at_min"] > 0.1)
    # a clipped voxel was below -1024, so it is below -950 either way: LAA-950 identical
    assert H.count_below(clipped) == H.count_below(np.round(true))
    many = np.concatenate([clipped, np.full(5000, -1024.0)])
    assert H.describe_hu(many)["floor_clipping_suspected"]


def test_nifti_native_hu_float_and_scaled(tmp_path):
    aff = np.diag([0.7, 0.7, 1.25, 1.0])
    f = np.array([[[-950.5, -950.0], [-949.5, -1024.0]]], dtype=np.float32)
    img = nib.Nifti1Image(f, aff)
    nib.save(img, tmp_path / "f.nii.gz")
    hu = H.nifti_native_hu(nib.load(tmp_path / "f.nii.gz"))
    assert hu.dtype == np.float64 and np.array_equal(hu, f.astype(np.float64))
    assert H.count_below(hu) == 2
    s = np.array([[[147, 148], [149, 0]]], dtype=np.int16)
    img2 = nib.Nifti1Image(s, aff)
    img2.header.set_slope_inter(0.5, -1024.25)
    nib.save(img2, tmp_path / "s.nii.gz")
    hu2 = H.nifti_native_hu(nib.load(tmp_path / "s.nii.gz"))
    assert np.allclose(hu2, s.astype(np.float64) * 0.5 - 1024.25) and hu2.dtype == np.float64
    i16 = nib.Nifti1Image(np.array([[[-1024, -950]]], dtype=np.int16), aff)
    nib.save(i16, tmp_path / "i.nii.gz")
    hu3 = H.nifti_native_hu(nib.load(tmp_path / "i.nii.gz"))
    assert hu3.dtype == np.int16 and hu3.tolist() == [[[-1024, -950]]]


def test_measure_methods_counts_fractional_hu_strictly():
    hu, lobes, s = _phantom(5)
    huf = hu.astype(np.float64)
    lung = np.any(list(lobes.values()), axis=0)
    pos = np.argwhere(lung)[:4000]
    huf[tuple(pos[:2000].T)] = -950.4                  # counted
    huf[tuple(pos[2000:].T)] = -949.6                  # not counted
    idx, _ = M.lobe_index(lobes, hu.shape)
    r = M.measure_methods(huf, idx, s, (0.7, 0.7, 1.0), thresholds=(-950, -910))
    f = D.measure(huf, lobes, s["airway_lumen"], (0.7, 0.7, 1.0), thresholds=(-950, -910))
    valid = r["_masks"]["A"]
    assert r["methods"]["A"]["lung"]["n_below_950"] == int((huf[valid] < -950).sum())
    for reg in list(D.LOBES) + ["lung"]:
        assert r["methods"]["B"][reg]["laa_pct"] == f["regions"][reg]["laa_pct"]
    # the int16 truncation of the same volume gives a different (wrong) count: -950.4 -> -950
    trunc = huf.astype(np.int16)
    assert int((trunc[valid] < -950).sum()) < r["methods"]["A"]["lung"]["n_below_950"]


def test_frozen_cast_line_documented_unchanged():
    """The latent float->int16 cast of the frozen script is documented (docs/parenchyma/13), not modified."""
    src = (ROOT / "scripts" / "emphysema_quant.py").read_text(encoding="utf-8")
    assert re.search(r"np\.all\(np\.mod\(hu\[::7, ::7, ::7\], 1\) == 0\) else hu\.astype\(np\.float32\)", src)
    # what that rule does to a volume that is integral only on the subsample
    hu = np.full((14, 14, 14), -960.0)
    hu[1, 1, 1] = -950.6
    integral_on_subsample = np.all(np.mod(hu[::7, ::7, ::7], 1) == 0)
    assert integral_on_subsample
    frozen = hu.astype(np.int16)
    assert frozen[1, 1, 1] == -950 and H.count_below(frozen) == hu.size - 1 and H.count_below(hu) == hu.size


# ------------------------------------------------------------------ geometry
def test_native_voxel_geometry_axis_aligned_flips_and_permutation():
    g = H.voxel_geometry(np.diag([-0.68, -0.68, 1.5, 1]))
    assert g["spacing_mm"] == pytest.approx([0.68, 0.68, 1.5]) and g["voxel_ml"] == pytest.approx(0.68 * 0.68 * 1.5 / 1000)
    P = np.zeros((4, 4))
    P[0, 1], P[1, 2], P[2, 0], P[3, 3] = 0.5, -0.6, 2.0, 1
    assert H.voxel_geometry(P)["spacing_mm"] == pytest.approx([2.0, 0.5, 0.6])
    vm = D.voxel_ml(H.voxel_geometry(P)["spacing_mm"])
    assert vm == pytest.approx(0.5 * 0.6 * 2.0 / 1000)


def test_unsupported_geometry_refused():
    th = np.deg2rad(10)
    R = np.eye(4)
    R[:2, :2] = [[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]]
    with pytest.raises(H.UnsupportedGeometry, match="oblique"):
        H.voxel_geometry(R @ np.diag([0.7, 0.7, 1.0, 1]))
    S = np.diag([0.7, 0.7, 1.0, 1.0])
    S[0, 2] = 0.3                                     # sheared (gantry tilt stored in the affine)
    with pytest.raises(H.UnsupportedGeometry, match="sheared"):
        H.voxel_geometry(S)
    with pytest.raises(H.UnsupportedGeometry):
        H.voxel_geometry(np.diag([0.7, 0.0, 1.0, 1]))


def test_slice_spacing_regular_irregular_tilt():
    z = np.arange(10) * 1.25
    pos = np.c_[np.zeros(10), np.zeros(10), z]
    r = H.slice_spacing(pos[::-1], normal=(0, 0, 1))
    assert r["spacing_mm"] == pytest.approx(1.25) and r["n_slices"] == 10
    bad = pos.copy()
    bad[5, 2] += 0.4                                  # one irregular gap
    with pytest.raises(H.UnsupportedGeometry, match="irregular"):
        H.slice_spacing(bad, normal=(0, 0, 1))
    gap = np.delete(pos, 4, axis=0)                   # a missing slice
    with pytest.raises(H.UnsupportedGeometry, match="irregular"):
        H.slice_spacing(gap, normal=(0, 0, 1))
    dup = np.vstack([pos, pos[3]])
    with pytest.raises(H.UnsupportedGeometry, match="duplicate"):
        H.slice_spacing(dup, normal=(0, 0, 1))
    tilt = pos.copy()
    tilt[:, 1] = np.arange(10) * 0.4                  # positions drift along y (gantry tilt) while normal is z
    with pytest.raises(H.UnsupportedGeometry, match="normal"):
        H.slice_spacing(tilt, normal=(0, 0, 1))
    with pytest.raises(H.UnsupportedGeometry):
        H.slice_spacing(pos[:1])


# ------------------------------------------------------------------ component operations
def _table(seed=0):
    hu, lobes, s = _phantom(seed)
    idx, _ = M.lobe_index(lobes, hu.shape)
    code, _ = C.voxel_codes(idx, s)
    return hu, idx, s, C.code_table(hu, idx, code)


def test_method_sets_equal_methods_a_to_d():
    hu, idx, s, t = _table(1)
    r = M.measure_methods(hu, idx, s, (0.7, 0.7, 1.0), thresholds=(-950, -910))
    for m, ops in C.METHOD_SETS.items():
        for li, reg in enumerate(list(D.LOBES) + ["lung"]):
            tt = C.totals(t, ops, None if reg == "lung" else li)
            rr = r["methods"][m][reg]
            assert tt["n"] == rr["voxels"], (m, reg)
            assert tt["below950"] == rr["n_below_950"], (m, reg)
            assert round(C.laa(tt), 3) == rr["laa_pct"]["-950"], (m, reg)
            assert round(C.laa(tt, "below910"), 3) == rr["laa_pct"]["-910"], (m, reg)


def test_removed_plus_kept_is_lung_and_single_ops():
    hu, idx, s, t = _table(2)
    lung = idx > 0
    for ops in [(), ("E",), ("L",), ("W",), ("Ar", "V"), C.METHOD_SETS["D"]]:
        k, r = C.totals(t, ops), C.removed(t, ops)
        assert k["n"] + r["n"] == int(lung.sum())
    # vessels only: removed voxels are exactly the vessel voxels inside the lung
    ves = (s["pulmonary_arteries"] | s["pulmonary_veins"]) & lung
    assert C.removed(t, ("Ar", "V"))["n"] == int(ves.sum())
    assert C.removed(t, ("Ar", "V"))["below950"] == int((hu[ves] < -950).sum())


def test_shapley_adds_up_and_matches_permutations():
    _, _, _, t = _table(4)
    players = {"E": ("E",), "airway_lumen_frozen": ("L", "R"), "W": ("W",), "Ar": ("Ar",), "V": ("V",), "M": ("M",)}
    sh = C.shapley(t, players)
    assert sum(sh["values"].values()) == pytest.approx(sh["total"], abs=1e-12)
    assert sh["total"] == pytest.approx(C.laa_of(t, C.METHOD_SETS["D"]) - C.laa_of(t, ()))
    perm = C.shapley_by_permutation(t, players)
    for k in players:
        assert sh["values"][k] == pytest.approx(perm[k], abs=1e-12)
    shb = C.shapley(t, {"W": ("W",), "Ar": ("Ar",), "V": ("V",), "M": ("M",)}, base=C.METHOD_SETS["B"], lobe=2)
    assert shb["total"] == pytest.approx(C.laa_of(t, C.METHOD_SETS["D"], 2) - C.laa_of(t, C.METHOD_SETS["B"], 2))


def test_sequential_path_ends_at_method_d():
    _, _, _, t = _table(6)
    steps = [("erosion", ("E",)), ("airway lumen dilated", ("L", "R")), ("airway wall", ("W",)), ("vessels", ("Ar", "V")), ("mediastinal", ("M",))]
    seq = C.sequential(t, steps)
    assert seq[1]["laa950"] == pytest.approx(C.laa_of(t, C.METHOD_SETS["B"]))
    assert seq[-1]["laa950"] == pytest.approx(C.laa_of(t, C.METHOD_SETS["D"]))
    assert sum(x["change"] for x in seq) == pytest.approx(C.laa_of(t, C.METHOD_SETS["D"]) - C.laa_of(t, ()))


def test_hu_never_selects_voxels_in_components():
    """Changing HU values (but not masks) changes no kept-voxel count."""
    hu, idx, s, t = _table(7)
    code, _ = C.voxel_codes(idx, s)
    t2 = C.code_table(np.full_like(hu, 40), idx, code)
    for ops in C.METHOD_SETS.values():
        assert C.totals(t, ops)["n"] == C.totals(t2, ops)["n"]
