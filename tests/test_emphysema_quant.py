"""Phase 1 emphysema quantitative engine: densitometry and suitability, on synthetic volumes with known answers."""
from __future__ import annotations

import numpy as np
import pytest

from lung_ct.emphysema import densitometry as D
from lung_ct.emphysema import quality as Q

INFL = {"volume_ml_below": 3000, "median_hu_above": -780}
CFG = {"noise_sd_limit_hu": 45, "slice_thickness_max_mm": 1.5, "max_removed_pct_of_lung": 25.0, "padding_spike_min_voxels": 1000,
       "padding_spike_ratio": 5.0, "max_outside_air_pct": 0.5}


def box(shape, sl):
    m = np.zeros(shape, bool)
    m[sl] = True
    return m


def two_lobe_phantom():
    """RUL and LLL as solid boxes; known HU values inside the region that survives a 1-voxel erosion."""
    shape = (40, 30, 30)
    hu = np.full(shape, 40, np.int16)
    rul = box(shape, np.s_[2:18, 2:28, 2:28])
    lll = box(shape, np.s_[22:38, 2:28, 2:28])
    hu[rul] = -900
    hu[lll] = -800
    return hu, {"RUL": rul, "RML": None, "RLL": None, "LUL": None, "LLL": lll}


def test_strict_threshold_and_exact_percentages():
    hu, lobes = two_lobe_phantom()
    valid_rul = box(hu.shape, np.s_[3:17, 3:27, 3:27])
    idx = np.argwhere(valid_rul)
    hu[tuple(idx[:100].T)] = -950          # exactly at the threshold: NOT counted (strict <)
    hu[tuple(idx[100:400].T)] = -960       # counted at -950 and at -955.. but not at -960 (strict)
    r = D.measure(hu, lobes, None, (1, 1, 1))
    n = valid_rul.sum()
    assert r["regions"]["RUL"]["voxels"] == n
    assert r["regions"]["RUL"]["laa_pct"]["-950"] == round(100 * 300 / n, 3)
    assert r["regions"]["RUL"]["laa_pct"]["-960"] == 0.0
    assert r["regions"]["RUL"]["laa_pct"]["-940"] == round(100 * 400 / n, 3)
    assert r["regions"]["RUL"]["lav_ml"]["-950"] == round(300 / 1000, 2)
    assert r["regions"]["RUL"]["laa950_le_pct"] == round(100 * 400 / n, 3)      # '<=' counts the 100 voxels at exactly -950


def test_whole_lung_is_voxel_weighted_not_mean_of_lobes():
    hu, lobes = two_lobe_phantom()
    lobes["LLL"] = box(hu.shape, np.s_[22:38, 2:10, 2:28])      # smaller lobe
    hu[lobes["LLL"]] = -1000                                     # 100 % below -950
    r = D.measure(hu, lobes, None, (1, 1, 1))
    a, b = r["regions"]["RUL"], r["regions"]["LLL"]
    want = 100 * (b["voxels"]) / (a["voxels"] + b["voxels"])
    assert r["regions"]["lung"]["laa_pct"]["-950"] == pytest.approx(want, abs=1e-3)
    assert abs(r["regions"]["lung"]["laa_pct"]["-950"] - (a["laa_pct"]["-950"] + b["laa_pct"]["-950"]) / 2) > 10


def test_anisotropic_volume_in_ml():
    hu, lobes = two_lobe_phantom()
    r = D.measure(hu, lobes, None, (0.7, 0.7, 2.5))
    n = r["regions"]["RUL"]["voxels"]
    assert r["regions"]["RUL"]["volume_ml"] == round(n * 0.7 * 0.7 * 2.5 / 1000, 2)
    assert r["voxel_ml"] == pytest.approx(0.7 * 0.7 * 2.5 / 1000)
    with pytest.raises(ValueError):
        D.voxel_ml((1, 0, 1))


def test_perc15_linear_and_groups():
    hu, lobes = two_lobe_phantom()
    r = D.measure(hu, lobes, None, (1, 1, 1))
    v = np.concatenate([np.full(r["regions"]["RUL"]["voxels"], -900), np.full(r["regions"]["LLL"]["voxels"], -800)]).astype(float)
    assert r["regions"]["lung"]["perc15_hu"] == round(float(np.percentile(v, 15)), 2)
    assert r["regions"]["right"]["voxels"] == r["regions"]["RUL"]["voxels"]
    assert r["regions"]["upper"]["voxels"] == r["regions"]["RUL"]["voxels"]
    assert r["regions"]["lower"]["voxels"] == r["regions"]["LLL"]["voxels"]
    assert r["regions"]["middle"]["voxels"] == 0 and r["regions"]["middle"]["laa_pct"]["-950"] is None


def test_missing_and_empty_lobes_reported():
    hu, lobes = two_lobe_phantom()
    lobes["RML"] = np.zeros(hu.shape, bool)
    r = D.measure(hu, lobes, None, (1, 1, 1))
    assert r["lobes_missing"] == ["RML", "RLL", "LUL"] and r["lobes_present"] == ["RUL", "LLL"]
    assert r["regions"]["RML"]["mean_hu"] is None


def test_airway_exclusion_counted_and_effective():
    hu, lobes = two_lobe_phantom()
    aw = box(hu.shape, np.s_[8:11, 12:15, 2:28])                  # a tube of air through RUL
    hu[aw] = -1000
    r0 = D.measure(hu, lobes, None, (1, 1, 1))
    r1 = D.measure(hu, lobes, aw, (1, 1, 1))
    assert r0["regions"]["RUL"]["laa_pct"]["-950"] > 0
    assert r1["regions"]["RUL"]["laa_pct"]["-950"] == 0.0             # airway lumen removed (dilated by 1 voxel)
    ex = r1["exclusions"]
    assert ex["removed_by_airway"] > 0 and ex["lung_voxels"] - ex["removed_by_erosion"] - ex["removed_by_airway"] == ex["valid_voxels"]
    assert ex["laa950_pct_without_exclusions"] > 0


def test_overlap_and_value_checks():
    hu, lobes = two_lobe_phantom()
    lobes["RLL"] = box(hu.shape, np.s_[15:20, 2:28, 2:28])
    hu[box(hu.shape, np.s_[5:10, 5:20, 5:20])] = -1024
    r = D.measure(hu, lobes, None, (1, 1, 1))
    assert r["exclusions"]["lobe_overlap_voxels"] == 3 * 26 * 26
    assert r["value_checks"]["exactly_minus_1024_in_lung"] == 5 * 15 * 15


def test_mask_shape_mismatch_raises():
    hu, lobes = two_lobe_phantom()
    lobes["RUL"] = lobes["RUL"][:-1]
    with pytest.raises(ValueError):
        D.measure(hu, lobes, None, (1, 1, 1))


def qc(**kw):
    q = {"ct": {"hu_valid": True, "hu_reason": "ok"}, "laterality": {"verified": True}, "reconstruction": "soft reconstruction (B)"}
    q.update(kw)
    return q


def dens_ok():
    hu, lobes = two_lobe_phantom()
    hu[lobes["RUL"]] = -870
    hu[lobes["LLL"]] = -860
    d = D.measure(hu, lobes, None, (1.2, 1.2, 1.2))
    d["lung_unreduced"]["volume_ml"] = 5000.0
    d["lobes_missing"] = []
    d["exclusions"]["removed_pct_of_lung"] = 8.0      # a real lung loses ~5-10 %; this small phantom loses 25 % to the 1-voxel erosion
    return d


def test_suitability_states():
    d = dens_ok()
    s = Q.assess(qc(), d, CFG, 20.0, INFL, coverage={"first_slice": False, "last_slice": False}, outside_air_voxels=0, thickness_mm=1.0, contrast="non_contrast")
    assert s["status"] == Q.SUITABLE, s
    s = Q.assess(qc(reconstruction="NO soft reconstruction available, kept EA"), d, CFG, 60.0, INFL, thickness_mm=None)
    codes = {r["code"] for r in s["reasons"]}
    assert s["status"] == Q.LIMITED and {"sharp_kernel", "noisy", "thickness_unknown"} <= codes
    s = Q.assess(qc(ct={"hu_valid": False, "hu_reason": "display-scaled"}), d, CFG, 20.0, INFL, thickness_mm=1.0)
    assert s["status"] == Q.UNSUITABLE
    s = Q.assess(qc(laterality={"verified": False, "reason": "inconsistent"}), d, CFG, 20.0, INFL, thickness_mm=1.0)
    assert s["status"] == Q.UNSUITABLE
    assert Q.assess(None, d, CFG, 20.0, INFL)["status"] == Q.UNKNOWN
    s = Q.assess(qc(), d, CFG, None, INFL, thickness_mm=1.0)
    assert s["status"] == Q.LIMITED and any(r["code"] == "noise_unknown" for r in s["reasons"])


def test_suitability_poor_inflation_and_coverage():
    d = dens_ok()
    d["lung_unreduced"]["volume_ml"] = 2500.0
    s = Q.assess(qc(), d, CFG, 20.0, INFL, coverage={"first_slice": True, "last_slice": False}, thickness_mm=1.0)
    codes = {r["code"] for r in s["reasons"]}
    assert {"poor_inflation", "coverage_cut"} <= codes and s["status"] == Q.LIMITED


def test_thickness_parsing_and_kernel_class():
    assert Q.thickness_from_description("Thorax 1,50 Br40 S3") == 1.5
    assert Q.thickness_from_description("THORAX 1.0 B") == 1.0
    assert Q.thickness_from_description("CHEST") is None
    assert Q.kernel_class("soft reconstruction (Br40f)") == "soft"
    assert Q.kernel_class("NO soft reconstruction available, kept EA") == "sharp"
    assert Q.kernel_class(None) == "unknown"
    assert Q.kernel_class(None, "YA") == "sharp (inferred)" and Q.kernel_class(None, "B") == "soft (inferred)"


def test_outside_air_and_coverage_helpers():
    hu = np.full((20, 20, 6), 40, np.int16)
    hu[:3] = -1000                                   # air at the image border (outside the body)
    hu[8:12, 8:12] = -900                            # lung, enclosed by tissue
    lung = np.zeros(hu.shape, bool)
    lung[8:12, 8:12] = True
    assert Q.outside_air_in_lung(hu, lung) == 0
    lung[0:2, 5:7] = True                            # outline leaking into outside air
    assert Q.outside_air_in_lung(hu, lung) == 2 * 2 * 6
    assert Q.coverage_cut(lung, 2) == {"first_slice": True, "last_slice": True}


def test_minus_1024_floor_is_a_note_and_padding_a_limit():
    d = dens_ok()
    d["value_checks"] = {"below_minus_1100_in_lung": 0, "exactly_minus_1024_in_lung": 5000, "exactly_minus_1023_in_lung": 100, "exactly_minus_1025_in_lung": 0}
    s = Q.assess(qc(), d, CFG, 20.0, INFL, thickness_mm=1.0)
    assert s["status"] == Q.SUITABLE and [r["code"] for r in s["reasons"]] == ["floor_at_minus_1024"]
    q = qc()
    q["ct"]["padding_replaced"] = {"voxels": 10, "set_to": -1024}
    s = Q.assess(q, d, CFG, 20.0, INFL, thickness_mm=1.0)
    assert s["status"] == Q.LIMITED and any(r["code"] == "padding_in_lung" for r in s["reasons"])


# ---- Regression tests for the two label-independent QC fixes made during the EM1 pilot (2026-12-21) ----
# Inputs are the values recorded for the real scans in runs/EM1_quant_pilot11_20261221_101538 (no image data in the repo).

def test_regression_clipped_floor_is_not_padding():
    """Fix 1: case077_a_1 has 72,635 lung voxels at exactly -1024, none below, and QC recorded NO padding replacement.
    Before the fix this raised the limit 'padding_in_lung'; it must now be the note 'floor_at_minus_1024' only."""
    d = dens_ok()
    d["value_checks"] = {"below_minus_1100_in_lung": 0, "exactly_minus_1024_in_lung": 72635, "exactly_minus_1023_in_lung": 3189,
                         "exactly_minus_1025_in_lung": 0}
    q = qc(reconstruction="soft reconstruction (B)")          # kernel / noise held clean to isolate the -1024 logic
    assert "padding_replaced" not in q["ct"]
    s = Q.assess(q, d, CFG, 20.0, INFL, thickness_mm=1.0)
    codes = [r["code"] for r in s["reasons"]]
    assert codes == ["floor_at_minus_1024"] and s["status"] == Q.SUITABLE
    assert "padding_in_lung" not in codes and "spike_at_minus_1024" not in codes


def test_regression_spike_with_values_below_floor_stays_a_limit():
    """The note is only for a clean floor: if values below -1024 exist (not clipped) the spike keeps the limit."""
    d = dens_ok()
    d["value_checks"] = {"below_minus_1100_in_lung": 0, "exactly_minus_1024_in_lung": 72635, "exactly_minus_1023_in_lung": 3189,
                         "exactly_minus_1025_in_lung": 2900}
    s = Q.assess(qc(), d, CFG, 20.0, INFL, thickness_mm=1.0)
    assert [r["code"] for r in s["reasons"]] == ["spike_at_minus_1024"] and s["status"] == Q.LIMITED


def test_regression_kernel_from_metadata():
    """Fix 2: case066_a_1's QC record predates the reconstruction note (reconstruction=None); CT-RATE metadata kernel is
    'YA' (sharp). Before the fix the scan showed 'kernel_unknown'; it must now be 'sharp_kernel' marked as inferred."""
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("emphysema_quant", Path(__file__).resolve().parent.parent / "scripts" / "emphysema_quant.py")
    eq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(eq)
    k = eq.kernel_name({"ConvolutionKernel": "YA"})
    assert k == "YA"
    assert eq.kernel_name({"ConvolutionKernel": "['Br40f', '3']"}) == "Br40f" and eq.kernel_name({}) is None
    q = qc(reconstruction=None)
    s = Q.assess(q, dens_ok(), CFG, 20.0, INFL, thickness_mm=1.0, kernel=k)
    r = {x["code"]: x for x in s["reasons"]}
    assert "kernel_unknown" not in r and "sharp_kernel" in r and "inferred" in r["sharp_kernel"]["detail"]
    assert Q.assess(q, dens_ok(), CFG, 20.0, INFL, thickness_mm=1.0)["reasons"][0]["code"] == "kernel_unknown"   # no metadata -> still unknown
    assert Q.kernel_class("soft reconstruction (B)", "YA") == "soft"        # the QC note wins over metadata when both exist


# ---- The quantitative engine reports burden only; the 6 % checklist rule is isolated as a named legacy baseline ----

def test_engine_output_has_no_diagnosis():
    import json
    from pathlib import Path
    hu, lobes = two_lobe_phantom()
    hu[lobes["RUL"]] = -1000                    # 100 % low attenuation in one lobe: still no diagnosis
    r = D.measure(hu, lobes, None, (1, 1, 1))
    r.pop("masks")
    text = json.dumps(r).lower().replace("lobes_present", "lobes_outlined")     # 'lobes_present' = lobe masks with voxels, not a finding
    for word in ("present", "absent", "diagnos", "positive", "negative", "severity", "emphysema_status"):
        assert word not in text, word
    cfg = json.loads((Path(__file__).resolve().parent.parent / "configs" / "emphysema_quant_v1.json").read_text(encoding="utf-8"))
    assert "present_at_least" not in json.dumps(cfg)


def test_legacy_6pct_rule_is_named_and_separate():
    from lung_ct.emphysema import legacy
    assert legacy.LEGACY_RULE_ID == "legacy_checklist_laa950_ge_6pct"
    assert legacy.legacy_checklist_answer(6.0)["answer"] == "legacy_rule_present"
    assert legacy.legacy_checklist_answer(5.99)["answer"] == "legacy_rule_below_limit"
    assert legacy.legacy_checklist_answer(None)["answer"] == "legacy_rule_not_measured"
    assert "not a diagnosis" in legacy.legacy_checklist_answer(10)["note"]
    import lung_ct.emphysema.densitometry as dm, lung_ct.emphysema.quality as qm, inspect
    assert "legacy" not in inspect.getsource(dm) and "legacy" not in inspect.getsource(qm)
