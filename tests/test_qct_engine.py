"""Synthetic tests for the versioned QCT engine (src/lung_ct/qct/engine.py, configs/qct_engine_v1.json)."""
import copy
import json
from pathlib import Path

import numpy as np
import pytest

from lung_ct.qct import engine as E

ROOT = Path(__file__).resolve().parent.parent
CFG = E.load_config(ROOT / "configs/qct_engine_v1.json")
AFF = np.diag([0.7, 0.7, 2.0, 1.0])


def phantom(dtype=np.int16):
    """20x20x10 grid; RUL x<10 rows, LUL x>=10, other lobes small blocks; known HU values."""
    shape = (20, 20, 10)
    hu = np.full(shape, -1000, dtype)
    lobes = {k: np.zeros(shape, bool) for k in E.LOBES}
    lobes["RUL"][2:10, 2:18, 1:5] = True
    lobes["RML"][2:10, 2:18, 5:7] = True
    lobes["RLL"][2:10, 2:18, 7:9] = True
    lobes["LUL"][10:18, 2:18, 1:5] = True
    lobes["LLL"][10:18, 2:18, 5:9] = True
    hu[2:18, 2:18, 1:9] = -850
    hu[2:6, 2:18, 1:5] = -960          # low attenuation inside RUL
    st = {k: np.zeros(shape, bool) for k in E.STRUCTURES}
    st["airway_lumen"][5, 5:10, 2:8] = True
    st["airway_wall"][6, 5:10, 2:8] = True
    st["pulmonary_arteries"][12, 4:12, 2:8] = True
    st["pulmonary_veins"][12:14, 8:14, 2:8] = True       # overlaps arteries at x=12, y 8..11
    st["heart"][17, 2:18, 1:9] = True
    return hu, lobes, st


def run(hu=None, lobes=None, st=None, cfg=CFG, aff=AFF):
    h, l, s = phantom()
    return E.measure(h if hu is None else hu, aff, l if lobes is None else lobes, s if st is None else st, cfg)


def test_measured_and_consistent():
    r = run()
    assert r["status"] == "measured" and r["consistency"]["failed"] == []
    assert r["consistency"]["checks"] > 50
    a = r["methods"]["A"]["regions"]
    assert a["lung"]["voxels"] == 16 * 16 * 8
    assert sum(a[k]["voxels"] for k in E.LOBES) == a["lung"]["voxels"]


def test_strict_threshold_and_fractional_hu():
    h, l, s = phantom(np.float64)
    h[2, 2, 1] = -950.0       # exactly -950: not counted with '<', counted with '<='
    h[3, 2, 1] = -950.5       # fractional, below
    r = E.measure(h, AFF, l, s, CFG)
    a = r["methods"]["A"]["regions"]["lung"]
    base = 4 * 16 * 4
    assert a["n_below"]["-950"] == base - 1        # -950 itself excluded, -950.5 included (was -960 too)
    assert a["n_at_or_below_primary"] == base
    assert r["hu"]["integral"] is False


def test_histogram_half_open_and_totals():
    h, l, s = phantom()
    h[2, 2, 1] = 200          # exactly hi: counted as >= hi, not in the last bin
    h[2, 3, 1] = -1100        # exactly lo: first bin
    h[2, 4, 1] = -1101
    r = E.measure(h, AFF, l, s, CFG)
    hh = r["methods"]["A"]["regions"]["lung"]["histogram"]
    assert hh["at_or_above_hi"] == 1 and hh["below_lo"] == 1 and hh["counts"][0] == 1
    assert len(hh["counts"]) == 130
    assert sum(hh["counts"]) + 2 == r["methods"]["A"]["regions"]["lung"]["voxels"]


def test_union_removes_overlap_once_and_attribution_adds_up():
    r = run()
    c = r["methods"]["C"]["regions"]["lung"]
    h, l, s = phantom()
    lung = np.any(list(l.values()), axis=0)
    x = np.any(list(s.values()), axis=0) & lung
    assert c["removed_voxels"] == int(x.sum())
    assert c["voxels"] == int((lung & ~x).sum())
    assert r["structures"]["pairwise_overlap_inside_lung_voxels"]["pulmonary_arteries&pulmonary_veins"] == 1 * 4 * 6
    for m in "ABCD":
        for reg in E.REGIONS:
            q = r["methods"][m]["regions"][reg]
            assert q["removed_voxels"] == sum(q[f"{k}_voxels"] for k in E.ATTRIBUTION)


def test_attribution_order_is_configurable():
    cfg = copy.deepcopy(CFG)
    cfg["attribution_order"] = ["vessel", "airway", "erosion", "mediastinal"]
    a, b = run(), run(cfg=cfg)
    for m in "CD":
        ra, rb = a["methods"][m]["regions"]["lung"], b["methods"][m]["regions"]["lung"]
        assert ra["removed_voxels"] == rb["removed_voxels"] and ra["voxels"] == rb["voxels"]
    assert b["methods"]["D"]["regions"]["lung"]["vessel_voxels"] >= a["methods"]["D"]["regions"]["lung"]["vessel_voxels"]


@pytest.mark.parametrize("it", [0, 1, 2])
def test_erosion_iterations_and_physical_depth(it):
    cfg = copy.deepcopy(CFG)
    cfg["lung_erosion"]["iterations"] = it
    r = run(cfg=cfg)
    g = r["geometry"]["erosion_depth_mm"]
    assert g["x"] == pytest.approx(0.7 * it) and g["z"] == pytest.approx(2.0 * it)
    e = r["methods"]["B"]["regions"]["lung"]["erosion_voxels"]
    assert (e == 0) if it == 0 else (e > 0)
    if it:
        less = copy.deepcopy(CFG)
        less["lung_erosion"]["iterations"] = it - 1
        assert run(cfg=less)["methods"]["B"]["regions"]["lung"]["voxels"] > r["methods"]["B"]["regions"]["lung"]["voxels"]


def test_lobe_overlap_first_lobe_wins():
    h, l, s = phantom()
    l["RML"][2:10, 2:18, 4] = True          # also RUL
    r = E.measure(h, AFF, l, s, CFG)
    assert r["geometry"]["lobe_overlap_voxels"] == 8 * 16
    a = r["methods"]["A"]["regions"]
    assert a["RUL"]["voxels"] == 8 * 16 * 4 and sum(a[k]["voxels"] for k in E.LOBES) == a["lung"]["voxels"]


def test_missing_structure_makes_method_not_measurable():
    h, l, s = phantom()
    s["pulmonary_veins"] = None
    r = E.measure(h, AFF, l, s, CFG)
    assert r["status"] == "measured"
    assert r["methods"]["C"]["status"] == "not_measurable" and "pulmonary_veins" in r["methods"]["C"]["reason"]
    assert r["methods"]["A"]["status"] == "measured" and r["methods"]["B"]["status"] == "measured"


def test_missing_lobe_region_not_measurable():
    h, l, s = phantom()
    l["RML"] = None
    r = E.measure(h, AFF, l, s, CFG)
    a = r["methods"]["A"]["regions"]
    assert a["RML"]["status"] == "not_measurable" and a["lung"]["status"] == "not_measurable"
    assert a["RUL"]["status"] == "measured"


def test_empty_region_not_measurable():
    h, l, s = phantom()
    l["RML"][:] = False
    r = E.measure(h, AFF, l, s, CFG)
    assert r["methods"]["A"]["regions"]["RML"]["status"] == "not_measurable"
    assert r["methods"]["A"]["regions"]["RML"]["mean_hu"] is None


@pytest.mark.parametrize("bad,reason", [
    ("hu_high", "hu: range"), ("hu_nan", "non-finite"), ("shape", "shape"), ("oblique", "oblique"), ("nolung", "no lobe")])
def test_failure_states(bad, reason):
    h, l, s = phantom()
    aff = AFF
    if bad == "hu_high":
        h[0, 0, 0] = 5000
    elif bad == "hu_nan":
        h = h.astype(float)
        h[0, 0, 0] = np.nan
    elif bad == "shape":
        s["heart"] = np.zeros((20, 20, 9), bool)
    elif bad == "oblique":
        c, n = np.cos(0.2), np.sin(0.2)
        aff = np.array([[0.7 * c, -0.7 * n, 0, 0], [0.7 * n, 0.7 * c, 0, 0], [0, 0, 2.0, 0], [0, 0, 0, 1]])
    elif bad == "nolung":
        l = {k: np.zeros_like(v) for k, v in l.items()}
    r = E.measure(h, aff, l, s, CFG)
    assert r["status"] == "failed" and reason in r["reason"]
    assert "methods" not in r


def test_hu_values_never_changed():
    h, l, s = phantom()
    before = h.copy()
    run(hu=h)
    assert np.array_equal(h, before) and h.dtype == np.int16


def test_orientation_and_spacing_from_affine():
    aff = np.array([[-0.7, 0, 0, 0], [0, -0.7, 0, 0], [0, 0, 2.0, 0], [0, 0, 0, 1.0]])
    r = run(aff=aff)
    assert r["geometry"]["orientation"] == "LPS" and r["geometry"]["spacing_mm"] == [0.7, 0.7, 2.0]
    assert r["geometry"]["voxel_ml"] == pytest.approx(0.7 * 0.7 * 2.0 / 1000)


def test_deterministic_and_outputs(tmp_path):
    a, b = run(), run()
    assert a["result_sha256"] == b["result_sha256"] == E.result_sha256(a)
    p = E.write_outputs("PQ-TEST", a, tmp_path)
    j = json.loads(Path(p["json"]).read_text(encoding="utf-8"))
    assert j["result_sha256"] == a["result_sha256"]
    rows = Path(p["csv"]).read_text(encoding="utf-8").splitlines()
    assert rows[0].startswith("code,scan_status,method") and len(rows) == 1 + 4 * 6


def test_failed_scan_csv_row(tmp_path):
    h, l, s = phantom()
    h[0, 0, 0] = 9000
    r = E.measure(h, AFF, l, s, CFG)
    rows = E.csv_rows("PQ-X", r)
    assert len(rows) == 1 and rows[0]["scan_status"] == "failed"


def test_config_validation():
    bad = copy.deepcopy(CFG)
    bad["engine_version"] = "0.9"
    with pytest.raises(ValueError):
        E.validate_config(bad)
    bad = copy.deepcopy(CFG)
    bad["methods"]["C"]["exclude"].append("spleen")
    with pytest.raises(ValueError):
        E.validate_config(bad)
    bad = copy.deepcopy(CFG)
    bad["histogram"]["width_hu"] = 7
    with pytest.raises(ValueError):
        E.validate_config(bad)


def test_research_criterion_whole_lung_only():
    r = run()
    assert "research_classification" in r["methods"]["A"]["regions"]["lung"]
    assert all("research_classification" not in r["methods"]["A"]["regions"][k] for k in E.LOBES)


def test_matches_phase2_methods_on_phantom():
    """Same definitions as src/lung_ct/parenchyma/methods.py (Phase 2) on a synthetic scan."""
    from lung_ct.parenchyma import methods as M
    h, l, s = phantom()
    r = E.measure(h, AFF, l, s, CFG)
    idx, _ = M.lobe_index(l, h.shape)
    old = M.measure_methods(h, idx, s, [0.7, 0.7, 2.0], (-950, -910))
    keys = ("voxels", "volume_ml", "mean_hu", "median_hu", "sd_hu", "perc15_hu", "removed_voxels", "erosion_voxels",
            "airway_voxels", "vessel_voxels", "mediastinal_voxels", "airway_any_voxels", "vessel_any_voxels", "segmented_voxels")
    for m in "ABCD":
        for reg in E.REGIONS:
            n, o = r["methods"][m]["regions"][reg], old["methods"][m][reg]
            assert all(n[k] == o[k] for k in keys), (m, reg)
            assert n["laa_pct"] == o["laa_pct"] and n["laa_le_primary_pct"] == o["laa950_le_pct"]
