"""Synthetic tests for src/lung_ct/parenchyma (no CT data)."""
import json

import numpy as np
import pytest

from lung_ct.emphysema import densitometry as D
from lung_ct.parenchyma import eligibility as E
from lung_ct.parenchyma import methods as M

CRIT = {"operator": ">", "value_pct": 15.0}


def _phantom(seed=0):
    rng = np.random.default_rng(seed)
    shape = (40, 36, 30)
    hu = rng.integers(-1000, -700, size=shape).astype(np.int16)
    lobes = {n: np.zeros(shape, bool) for n in D.LOBES}
    lobes["RUL"][4:18, 4:16, 15:27] = True
    lobes["RML"][4:18, 4:16, 8:15] = True
    lobes["RLL"][4:18, 4:16, 2:8] = True
    lobes["LUL"][22:36, 4:16, 12:27] = True
    lobes["LLL"][22:36, 4:16, 2:12] = True
    lobes["LLL"][22:24, 4:16, 12:14] = True          # overlap with LUL: first lobe in LOBES order keeps it
    s = {k: np.zeros(shape, bool) for k in M.STRUCTURES}
    s["airway_lumen"][10:12, 8:10, 5:25] = True
    s["airway_wall"][9:13, 7:11, 5:25] = True
    s["airway_wall"] &= ~s["airway_lumen"]
    s["pulmonary_arteries"][28:31, 8:11, 4:24] = True
    s["pulmonary_veins"][14:16, 12:14, 4:24] = True
    s["pulmonary_veins"][10:12, 9:11, 6:10] = True    # overlaps the airway wall/lumen region
    s["aorta"][18:22, 20:26, 5:25] = True             # outside the lung
    hu[s["pulmonary_arteries"] | s["pulmonary_veins"]] = 40
    return hu, lobes, s


def test_method_b_equals_frozen_densitometry():
    hu, lobes, s = _phantom()
    idx, _ = M.lobe_index(lobes, hu.shape)
    r = M.measure_methods(hu, idx, s, (0.7, 0.7, 1.0), thresholds=(-950, -910))
    f = D.measure(hu, lobes, s["airway_lumen"], (0.7, 0.7, 1.0), thresholds=(-950, -910))
    for reg in list(D.LOBES) + ["lung"]:
        a, b = r["methods"]["B"][reg], f["regions"][reg]
        for k in ("voxels", "volume_ml", "mean_hu", "median_hu", "perc15_hu", "laa950_le_pct"):
            assert a[k] == b[k], (reg, k)
        assert a["laa_pct"] == b["laa_pct"] and a["lav_ml"] == b["lav_ml"]
    assert np.array_equal(r["_masks"]["B"], f["masks"]["valid"])


def test_nesting_and_no_hu_based_removal():
    hu, lobes, s = _phantom()
    idx, _ = M.lobe_index(lobes, hu.shape)
    r = M.measure_methods(hu, idx, s, (1, 1, 1))
    m = r["_masks"]
    assert not (m["C"] & ~m["A"]).any() and not (m["D"] & ~m["B"]).any() and not (m["D"] & ~m["C"]).any()
    # a dense voxel that is NOT in any structure mask stays in every method's mask
    hu2 = hu.copy()
    hu2[6, 6, 20] = 300
    r2 = M.measure_methods(hu2, idx, s, (1, 1, 1))
    assert all(r2["_masks"][k][6, 6, 20] for k in "AC")
    assert r2["methods"]["C"]["lung"]["voxels"] == r["methods"]["C"]["lung"]["voxels"]


def test_attribution_adds_up_and_overlap_not_double_counted():
    hu, lobes, s = _phantom()
    idx, _ = M.lobe_index(lobes, hu.shape)
    r = M.measure_methods(hu, idx, s, (1, 1, 1))
    lung = idx > 0
    for m in M.METHODS:
        for reg, v in r["methods"][m].items():
            assert v["attribution_adds_up"] and v["measured_plus_removed_equals_segmented"], (m, reg)
    c = r["methods"]["C"]["lung"]
    x = (s["airway_lumen"] | s["airway_wall"] | s["pulmonary_arteries"] | s["pulmonary_veins"] | s["aorta"]) & lung
    assert c["removed_voxels"] == int(x.sum())
    ov = int(((s["airway_lumen"] | s["airway_wall"]) & (s["pulmonary_arteries"] | s["pulmonary_veins"]) & lung).sum())
    assert ov > 0 and c["airway_vessel_overlap_voxels"] == ov
    assert c["airway_voxels"] + c["vessel_voxels"] == c["airway_any_voxels"] + c["vessel_any_voxels"] - ov
    assert r["methods"]["A"]["lung"]["removed_voxels"] == 0


def test_lobes_add_up_to_whole_lung():
    hu, lobes, s = _phantom()
    idx, n_ov = M.lobe_index(lobes, hu.shape)
    assert n_ov > 0
    r = M.measure_methods(hu, idx, s, (1, 1, 1))
    for m in M.METHODS:
        R = r["methods"][m]
        assert sum(R[n]["voxels"] for n in D.LOBES) == R["lung"]["voxels"]
        assert sum(R[n]["n_below_950"] for n in D.LOBES) == R["lung"]["n_below_950"]


def test_classification_boundary():
    assert M.classify(15.0, CRIT) == "not_above_research_criterion"
    assert M.classify(15.001, CRIT) == "above_research_criterion"
    assert M.classify(None, CRIT) == "not_measured"


def test_shape_mismatch_raises():
    hu, lobes, s = _phantom()
    idx, _ = M.lobe_index(lobes, hu.shape)
    s["pulmonary_veins"] = np.zeros((2, 2, 2), bool)
    with pytest.raises(ValueError):
        M.measure_methods(hu, idx, s, (1, 1, 1))


def test_eligibility_collects_and_requires_sources(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps({"patients": ["valid_90004", "valid_90018_a_1"]}))
    (tmp_path / "ex.csv").write_text("case,patient,reason\nvalid_90019_a_1,valid_90019,readers already saw x\nvalid_90020_a_1,valid_90020,used in model\n")
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "QD2_segcheck_cand_valid_90021_a_2").mkdir()
    src = [{"category": "c", "kind": "text", "paths": ["a.json"]},
           {"category": "r", "kind": "csv_filter", "path": "ex.csv", "column": "reason", "startswith": "readers already saw"},
           {"category": "q", "kind": "names_and_text", "paths": ["d/QD2_*"]}]
    got = E.collect(tmp_path, src)
    assert got == {"c": {"valid_90004", "valid_90018"}, "r": {"valid_90019"}, "q": {"valid_90021"}}
    assert E.ids_in_text("valid_90022_a_1 valid_90004") == {"valid_90022", "valid_90004"}
    with pytest.raises(FileNotFoundError):
        E.collect(tmp_path, [{"category": "x", "kind": "text", "paths": ["missing.json"]}])
