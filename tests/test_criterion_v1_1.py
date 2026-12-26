"""Engine 1.1.0 and research criterion: exact boundary, both counting rules, suitability, 1.0.0 values unchanged."""
import json
from pathlib import Path

import numpy as np
import pytest

from lung_ct.qct import criterion as K
from lung_ct.qct import engine as E0
from lung_ct.qct import engine_v1_1 as E1

ROOT = Path(__file__).resolve().parent.parent
CRIT = K.load_criterion(ROOT / "configs/research_criterion_v1.json")
CFG = E0.load_config(ROOT / "configs/qct_engine_v1.json")
SOFT = {"kernel_group": "soft", "slice_spacing_mm": 1.0}


def scan(n_low, n_at):
    """20 x 20 x 25 lung = 10,000 voxels in a larger array, with n_low voxels at -960 and n_at exactly at -950."""
    hu = np.full((24, 24, 29), 40, np.int16)
    m = np.zeros(hu.shape, bool)
    m[2:22, 2:22, 2:27] = True
    v = np.full(10000, -850, np.int16)
    v[:n_low], v[n_low:n_low + n_at] = -960, -950
    hu[m] = v
    lobes = {k: np.zeros(hu.shape, bool) for k in E0.LOBES}
    for i, k in enumerate(E0.LOBES):
        lobes[k][:, :, 2 + 5 * i:7 + 5 * i] = m[:, :, 2 + 5 * i:7 + 5 * i]
    st = {k: np.zeros(hu.shape, bool) for k in E0.STRUCTURES}
    return hu, np.diag([0.7, 0.7, 1.0, 1]), lobes, st


@pytest.mark.parametrize("n,N,want", [(500, 10000, K.AT_OR_ABOVE), (499, 10000, K.BELOW), (499960, 10_000_000, K.BELOW), (1, 20, K.AT_OR_ABOVE)])
def test_exact_line(n, N, want):
    assert K.compare(n, N, CRIT) == want


def test_rounded_percentage_would_be_wrong():
    assert round(100 * 499996 / 10_000_000, 3) == 5.0 and K.compare(499996, 10_000_000, CRIT) == K.BELOW


def test_voxels_at_minus_950_decide_only_with_the_inclusive_rule():
    r = E1.measure(*scan(499, 1), CFG, CRIT, SOFT)["methods"]["A"]["regions"]["lung"]
    assert r["low_attenuation_950"]["<"]["n"] == 499 and r["low_attenuation_950"]["<="]["n"] == 500
    assert r["research_criterion"]["result"] == {"<=": K.AT_OR_ABOVE, "<": K.BELOW}


@pytest.mark.parametrize("acq", [{"kernel_group": "sharp", "slice_spacing_mm": 1.0}, {"kernel_group": None, "slice_spacing_mm": 1.0}, {"kernel_group": "unknown", "slice_spacing_mm": 1.0},
                                 {"kernel_group": "soft", "slice_spacing_mm": 5.0}, {"kernel_group": "soft", "slice_spacing_mm": None},
                                 {"kernel_group": "soft", "slice_spacing_mm": 1.0, "contrast": True}, {"kernel_group": "soft", "slice_spacing_mm": 1.0, "slice_thickness_mm": 5.0}])
def test_unsuitable_scan_has_no_criterion_but_keeps_values(acq):
    r = E1.measure(*scan(900, 0), CFG, CRIT, acq)["methods"]["D"]["regions"]["lung"]
    assert set(r["research_criterion"]["result"].values()) == {K.NOT_APPLIED} and r["research_criterion"]["reasons"]
    assert r["low_attenuation_950"]["<"]["pct"] is not None


def test_not_recorded_items_are_named():
    assert K.suitability(CRIT, "soft", 1.0)["not_recorded"] == ["slice thickness", "contrast", "depth of inspiration"]


def test_1_0_0_values_unchanged_and_no_regional_criterion():
    a, b = E0.measure(*scan(700, 30), CFG), E1.measure(*scan(700, 30), CFG, CRIT, SOFT)
    for m in "ABCD":
        for r, s in a["methods"][m]["regions"].items():
            t = b["methods"][m]["regions"][r]
            assert {k: v for k, v in s.items() if k != "research_classification"} == {k: t[k] for k in s if k != "research_classification"}
            assert "research_classification" not in t and ("research_criterion" in t) == (r == "lung")
    assert b["engine"]["version"] == "1.1.0" and a["engine"]["version"] == "1.0.0" and b["result_sha256"] == E0.result_sha256(b)


def test_failed_scan_stays_failed():
    hu, *rest = scan(1, 0)
    r = E1.measure(np.full_like(hu, -3000), *rest, CFG, CRIT, SOFT)
    assert r["status"] == "failed" and "methods" not in r


def test_viewer_replacements_apply_and_frozen_code_is_untouched(monkeypatch):
    import hashlib
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import parenchyma_viewer_assets_v1_16 as A16
    assert "v1.16" in A16.JS and "D.criterion.operator" not in A16.JS
    frozen = {"scripts/parenchyma_viewer_assets_v1_15.py": "46c5914292ceae2c", "scripts/build_parenchyma_viewer.py": "b562caf48b8c59d1", "src/lung_ct/qct/engine.py": "8f882fdf3fb65abb",
              "configs/qct_engine_v1.json": "f1b72676400d18a8"}
    for p, h in frozen.items():
        assert hashlib.sha256((ROOT / p).read_bytes()).hexdigest().startswith(h), p
    assert json.loads((ROOT / "configs/research_criterion_v1.json").read_text(encoding="utf-8"))["reference_method"] is None
