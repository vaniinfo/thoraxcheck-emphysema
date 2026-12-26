"""Engine 1.2.0 and criterion version 2: three acquisition states, sources, invalid numbers, exact line, empty measurements. Synthetic only."""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from lung_ct.qct import criterion_v2 as K
from lung_ct.qct import engine as E0
from lung_ct.qct import engine_v1_2 as E2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
CRIT = K.load_criterion(ROOT / "configs/research_criterion_v2.json")
CFG = E0.load_config(ROOT / "configs/qct_engine_v1.json")
GOOD = {"kernel_group": "soft", "slice_spacing_mm": 1.0, "slice_thickness_mm": 1.0, "contrast": False, "inspiration": "adequate", "geometry_valid": True}


def acq(**change):
    d = {**GOOD, **change}
    return {k: [K.entry(v, "synthetic record")] for k, v in d.items()}


def scan(n_low, n_at, dz=1.0):
    hu = np.full((24, 24, 29), 40, np.int16)
    m = np.zeros(hu.shape, bool)
    m[2:22, 2:22, 2:27] = True
    v = np.full(10000, -850, np.int16)
    v[:n_low], v[n_low:n_low + n_at] = -960, -950
    hu[m] = v
    lobes = {k: np.zeros(hu.shape, bool) for k in E0.LOBES}
    for i, k in enumerate(E0.LOBES):
        lobes[k][:, :, 2 + 5 * i:7 + 5 * i] = m[:, :, 2 + 5 * i:7 + 5 * i]
    return hu, np.diag([0.7, 0.7, dz, 1]), lobes, {k: np.zeros(hu.shape, bool) for k in E0.STRUCTURES}


def measured(*s, dz=1.0, **k):
    a = {x: y for x, y in acq(**k.pop("change", {})).items() if x not in ("slice_spacing_mm", "geometry_valid")}
    return E2.measure(*scan(*s, dz=dz), CFG, CRIT, a, **k)


def test_all_recorded_is_confirmed():
    c = K.assess(CRIT, acq())
    assert (c["state"], c["reasons"], c["missing"]) == ("confirmed", [], []) and c["anatomical_review"] == "not reviewed by a person"


@pytest.mark.parametrize("item,value,state", [
    ("contrast", True, "unsuitable"), ("contrast", None, "incomplete"), ("contrast", "unclear", "incomplete"), ("contrast", 0, "incomplete"),
    ("inspiration", "inadequate", "unsuitable"), ("inspiration", None, "incomplete"), ("inspiration", "deep", "incomplete"),
    ("kernel_group", None, "incomplete"), ("kernel_group", "unknown", "incomplete"), ("kernel_group", "soft (inferred)", "incomplete"),
    ("kernel_group", "sharp", "unsuitable"), ("kernel_group", "sharp (inferred)", "unsuitable"), ("geometry_valid", False, "unsuitable"), ("geometry_valid", None, "incomplete"),
    *[(f, v, s) for f in ("slice_spacing_mm", "slice_thickness_mm") for v, s in (
        (math.nan, "unsuitable"), (math.inf, "unsuitable"), (-math.inf, "unsuitable"), (0, "unsuitable"), (0.0, "unsuitable"), (-1.0, "unsuitable"), ("3", "unsuitable"), (True, "unsuitable"),
        (None, "incomplete"), (3.0, "confirmed"), (3, "confirmed"), (3.0004, "unsuitable"), (np.nextafter(3.0, 4.0), "unsuitable"), (np.nextafter(3.0, 2.0), "confirmed"), (5.0, "unsuitable"))]])
def test_each_item(item, value, state):
    c = K.assess(CRIT, acq(**{item: value}))
    assert c["state"] == state and c["suitable"] == (state == "confirmed")
    assert bool(c["reasons"]) == (state == "unsuitable") and bool(c["missing"]) == (state == "incomplete")
    r = K.evaluate({"n": 100, "lt": 50, "le": 50}, CRIT, c)["result"]
    assert set(r.values()) == ({K.V1.AT_OR_ABOVE} if state == "confirmed" else {K.NOT_APPLIED})


def test_nothing_recorded_is_incomplete_not_negative():
    c = K.assess(CRIT, {})
    assert c["state"] == "incomplete" and len(c["missing"]) == 6 and not c["reasons"]


def test_sources_and_precedence():
    a = acq()
    a["contrast"] = [K.entry(False, "image", K.INDIRECT)]
    assert K.assess(CRIT, a)["missing"] == ["contrast not recorded"]                     # an indirect check never confirms
    a["contrast"] = [K.entry(False, "header"), K.entry(True, "image", K.INDIRECT)]
    assert K.assess(CRIT, a)["reasons"] == ["contrast given (automatic check)"]          # but it blocks
    a = acq()
    a["slice_thickness_mm"] = [K.entry(1.0, "header"), K.entry(2.0, "table")]
    assert K.assess(CRIT, a)["state"] == "incomplete"                                    # recorded values disagree
    a["slice_thickness_mm"] = [K.entry(1.0, "header"), K.entry(5.0, "table")]
    assert K.assess(CRIT, a)["state"] == "unsuitable"
    a["slice_thickness_mm"] = [K.entry(None, "header"), K.entry(1.0, "table")]
    assert K.assess(CRIT, a)["state"] == "confirmed"                                     # an empty record does not hide a real one
    with pytest.raises(ValueError):
        K.assess(CRIT, {**acq(), "contrst": []})


def test_known_failed_check_and_separate_mask_review():
    c = K.assess(CRIT, acq(), ["lung cut off at the first or last image"], "reviewed, passed")
    assert c["state"] == "unsuitable" and "cut off" in c["reasons"][0] and c["anatomical_review"] == "reviewed, passed"
    assert K.assess(CRIT, acq(contrast=None), (), "reviewed, passed")["state"] == "incomplete"


@pytest.mark.parametrize("n,lt,le", [(0, 0, 0), (-1, 0, 0), (10, 11, 11), (10, 5, 4), (10, -1, 0), (None, 0, 0), (10.0, 1, 1), (math.nan, 0, 0)])
def test_no_or_impossible_counts_are_not_measurable(n, lt, le):
    assert set(K.evaluate({"n": n, "lt": lt, "le": le}, CRIT, K.assess(CRIT, acq()))["result"].values()) == {K.NOT_MEASURABLE}


@pytest.mark.parametrize("n_low,n_at,le,lt", [(500, 0, "a", "a"), (499, 1, "a", "b"), (499, 0, "b", "b"), (0, 500, "a", "b")])
def test_exact_line_all_methods_both_rules(n_low, n_at, le, lt):
    r = measured(n_low, n_at)
    w = {"a": K.V1.AT_OR_ABOVE, "b": K.V1.BELOW}
    for m in "ABCD":
        g = r["methods"][m]["regions"]["lung"]
        s = {"<=": g["n_at_or_below_primary"], "<": g["n_below"]["-950"]}
        assert g["research_criterion"]["result"] == {q: (w["a"] if 100 * s[q] >= 5 * g["voxels"] else w["b"]) for q in s}
    assert r["methods"]["A"]["regions"]["lung"]["research_criterion"]["result"] == {"<=": w[le], "<": w[lt]}


def test_rounded_display_near_five():
    assert f"{100 * 499996 / 10_000_000:.2f}" == "5.00" and K.evaluate({"n": 10_000_000, "lt": 499996, "le": 500000}, CRIT, K.assess(CRIT, acq()))["result"] == {"<=": K.V1.AT_OR_ABOVE, "<": K.V1.BELOW}


def test_engine_adds_grid_spacing_and_keeps_1_0_0_values():
    for dz, change, state in ((1.0, {}, "confirmed"), (3.5, {}, "unsuitable"), (1.0, {"contrast": None}, "incomplete")):
        a, b = E0.measure(*scan(700, 30, dz), CFG), measured(700, 30, dz=dz, change=change)
        assert b["acquisition_check"]["state"] == state and b["engine"]["version"] == "1.2.0" and b["result_sha256"] == E0.result_sha256(b)
        for m in "ABCD":
            for r, s in a["methods"][m]["regions"].items():
                t = b["methods"][m]["regions"][r]
                assert all(t[k] == v for k, v in s.items() if k != "research_classification") and ("research_criterion" in t) == (r == "lung")
                assert t["low_attenuation_950"]["<="]["pct"] is not None
    hu, *rest = scan(1, 0)
    assert E2.measure(np.full_like(hu, -3000), *rest, CFG, CRIT, {})["status"] == "failed"


def test_info_rows_name_value_source_and_missing():
    rows = K.info_rows(K.assess(CRIT, acq(contrast=None, slice_thickness_mm=5.0)))
    d = {r[0]: r for r in rows}
    assert d["Criterion check: contrast"][1] is None and d["Criterion check: slice thickness"][1] == "5.0 mm" and "synthetic record" in d["Criterion check: slice thickness"][2]
    assert d["Criterion check: result"][1] == "unsuitable" and d["Review of the masks"][1] == "not reviewed by a person"


def test_earlier_versions_are_unchanged_and_page_code_applies():
    import parenchyma_viewer_assets_v1_17 as A17
    assert "v1.17" in A17.JS and "SUIT.suitable" not in A17.JS
    for p, h in json.loads((ROOT / "tests/data_viewer_v1_17_predecessors.json").read_text(encoding="utf-8")).items():
        assert hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h, p
