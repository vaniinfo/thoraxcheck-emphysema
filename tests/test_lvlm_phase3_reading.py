"""Readers and slice selection of scripts/emphysema_lvlm_phase3.py (PX06 / PX07 / PX08), frozen as phase3_reader_v1."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import emphysema_lvlm_phase3 as P  # noqa: E402

PAI = {"present": "present", "absent": "absent", "indeterminate": "indeterminate"}
YN_NEG = {"yes": "absent", "no": "present", "indeterminate": "indeterminate"}


def test_first_word_basic_and_punctuation():
    assert P.first_word_answer("Present\nCentrilobular lucencies in both upper lobes.", PAI)["answer"] == "present"
    assert P.first_word_answer("**Absent.** The lungs are clear.", PAI)["answer"] == "absent"
    assert P.first_word_answer("Indeterminate: motion.", PAI)["answer"] == "indeterminate"


def test_negative_question_mapping():
    assert P.first_word_answer("Yes\nNo low attenuation.", YN_NEG)["answer"] == "absent"
    assert P.first_word_answer("No, there are lucencies.", YN_NEG)["answer"] == "present"


def test_two_options_is_ambiguous_and_none_is_unreadable():
    assert P.first_word_answer("Present or absent, hard to say", PAI)["answer"] == "ambiguous"
    assert P.first_word_answer("The lungs show emphysema.", PAI)["answer"] == "unreadable"
    assert P.first_word_answer("", PAI)["answer"] == "unreadable"


def test_morphology_first_reads_last_classification_line():
    raw = "There are small centrilobular lucencies in the upper lobes.\nClassification: Present"
    r = P.first_word_answer(raw, PAI, "classification:")
    assert r["answer"] == "present" and "lucencies" in r["description"]
    assert P.first_word_answer("No classification line here.", PAI, "classification:")["answer"] == "unreadable"


def test_medgemma_contradictions():
    assert P.medgemma_contradiction("present", "There is no evidence of emphysema.") == "present_but_text_denies"
    assert P.medgemma_contradiction("absent", "There is mild centrilobular emphysema in the upper lobes.") == "absent_but_text_asserts"
    assert P.medgemma_contradiction("absent", "No emphysema. Subcutaneous emphysema in the chest wall.") == ""
    assert P.medgemma_contradiction("present", "Mild centrilobular emphysema.") == ""
    assert P.medgemma_contradiction("present", "There are no areas of low attenuation.", morphology_first=True) == "present_but_text_denies"


def test_lenient_and_strict_fields_and_contradiction_layers():
    raw = ('{"presence": "absent", "morphology": "Mild centrilobular emphysema in the upper lobes", "subtype": ["centrilobular"], '
           '"severity": "mild", "location": ["RUL", "LUL"], "predominance": "upper", "limitations": "none"}')
    lf = P.lenient_fields(raw)
    sf, how = P.strict_fields(raw)
    assert lf["presence"] == "absent" and lf["location"] == ["RUL", "LUL"] and sf is not None
    assert P.contradictions(lf) == ["C1", "C2", "C3", "C6"] == P.contradictions(sf)
    vf, changed = P.validate_fields(sf)
    assert P.contradictions(vf) == ["C6"]          # validation cannot remove a contradiction inside the free text
    assert set(changed) == {"subtype", "severity", "location", "predominance"}


def test_present_without_severity_and_unparseable():
    raw = '{"presence": "present", "morphology": "lucencies", "subtype": [], "severity": "none", "location": [], "predominance": "none", "limitations": "none"}'
    sf, _ = P.strict_fields(raw)
    assert P.contradictions(sf) == ["C4", "C5"]
    vf, changed = P.validate_fields(sf)
    assert P.contradictions(vf) == [] and vf["severity"] == "indeterminate"
    bad = 'presence: present, severity mild'
    assert P.strict_fields(bad)[0] is None and P.lenient_fields(bad)["presence"] is None


def test_out_of_vocabulary_recorded_not_coerced():
    raw = '{"presence": "likely", "morphology": "x", "subtype": ["bullous"], "severity": "minimal", "location": ["right"], "predominance": "none", "limitations": "none"}'
    sf, _ = P.strict_fields(raw)
    assert set(sf["_out_of_vocabulary"]) == {"presence", "subtype", "severity", "location"} and sf["presence"] == "likely"


def _phantom(nz=240):
    rng = np.random.default_rng(0)
    hu = rng.normal(-860, 30, (48, 48, nz)).astype(np.float32)
    valid = np.zeros_like(hu, bool)
    valid[6:42, 6:42, 5:235] = True      # 230 mm of lung at 1 mm slices
    hu[14:24, 14:24, 120] = -990         # low-attenuation spot on slice 120 only
    return hu, valid


def test_selection_counts_order_and_hotspot():
    hu, valid = _phantom()
    cfg = {"images_per_input": 16, "neighbour_mm": 2.5, "centre_min_separation_mm": 15}
    sel, info = P.select_all(hu, valid, 1.0, (1.0, 1.0), cfg)
    assert set(sel) == {"S1", "S2", "S3", "S4", "S5", "S2n"}
    for k, v in sel.items():
        assert len(v) == 16 and v == sorted(v) and len(set(v)) == 16, k
        assert all(5 <= j < 235 for j in v), k
    assert 120 in sel["S2"] and 120 in sel["S3"] and 120 in sel["S5"]
    assert 120 not in sel["S2n"]
    assert sel["S1"][0] == 5 and sel["S1"][-1] == 234
    assert info["slice_laa950_pct"][120] > 1.0
    assert all(v == 0 for v in info["topped_up_from_uniform"].values())
    c = sel["S2"]                         # centre + neighbour 2 slices (2.5 mm) below; centres >= 15 mm apart
    cen = c[::2]
    assert all(c[2 * i + 1] - c[2 * i] == 2 for i in range(8)) and all(b - a >= 15 for a, b in zip(cen, cen[1:]))


def test_uniform_does_not_use_measurements():
    hu, valid = _phantom()
    cfg = {"images_per_input": 16, "neighbour_mm": 2.5, "centre_min_separation_mm": 15}
    s_a, _ = P.select_all(hu, valid, 1.0, (1.0, 1.0), cfg)
    hu2 = hu.copy()
    hu2[14:24, 14:24, 120] = -860
    s_b, _ = P.select_all(hu2, valid, 1.0, (1.0, 1.0), cfg)
    assert s_a["S1"] == s_b["S1"]


def test_short_lung_relaxes_separation_instead_of_padding():
    rng = np.random.default_rng(1)
    hu = rng.normal(-860, 30, (32, 32, 40)).astype(np.float32)
    valid = np.zeros_like(hu, bool)
    valid[4:28, 4:28, 2:38] = True
    sel, info = P.select_all(hu, valid, 1.0, (1.0, 1.0), {"images_per_input": 16, "neighbour_mm": 2.5, "centre_min_separation_mm": 15})
    assert all(len(v) == 16 for v in sel.values())
    assert info["topped_up_from_uniform"]["S2"] == 0


def test_morphology_first_uses_first_classification_line_v2():
    raw = ("The lung parenchyma appears normal.\nClassification: Absent\n\nSecond, describe the liver: any areas of abnormally low "
           "attenuation.\nThe liver shows low attenuation.\nClassification: Present")
    r = P.first_word_answer(raw, PAI, "classification:")
    assert r["answer"] == "absent" and "liver" not in r["description"]
    assert P.medgemma_contradiction(r["answer"], r["description"], morphology_first=True) == ""


def test_px08b_line_reader():
    raw = ("Presence: absent\nMorphology: none\nSubtype: none\nSeverity: mild\nLocation: RUL, LUL\n"
           "Predominance: none\nLimitations: none")
    f = P.lines_fields(raw)
    assert f["presence"] == "absent" and f["subtype"] == [] and f["location"] == ["RUL", "LUL"]
    g, how = P.lines_strict(f)
    assert g is not None and P.contradictions(g) == ["C2", "C3"]
    assert P.lines_strict(P.lines_fields("No emphysematous changes."))[0] is None
    f2 = P.lines_fields("**Presence:** present\n**Subtype:** centrilobular and paraseptal\n")
    assert f2["presence"] == "present" and f2["subtype"] == ["centrilobular", "paraseptal"] and f2["severity"] is None
