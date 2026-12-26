"""PX05 first-line reader (scripts/emphysema_lvlm_probe.py): regression tests for the one-line answer format missed by reader v1,
and for the v3 rule that an answer naming two options stays 'ambiguous'. Uses real first lines seen in the PX05 runs."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("px05_probe", ROOT / "scripts" / "emphysema_lvlm_probe.py")
probe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probe)

P2 = {"first_line": ["Yes", "No", "Uncertain"]}
P7 = {"first_line": ["none", "trace", "mild", "moderate", "confluent", "advanced destructive", "uncertain"]}


def ans(p, raw, version=probe.PARSER_VERSION):
    return probe.read_answer(p, raw, version)["first_line_answer"]


def test_parser_version_is_frozen_v3():
    assert probe.PARSER_VERSION == "px05_reader_v3"
    assert probe.read_answer(P2, "No")["parser_version"] == "px05_reader_v3"


@pytest.mark.parametrize("raw,expected", [
    ("Yes. Emphysema is present, with findings consistent with panlobular emphysema in both lungs.", "yes"),   # valid_90013_a_2 P2
    ("Yes. Diffuse emphysematous change is present in both lungs, with bulla formation", "yes"),               # valid_90014_a_2 P2
    ("Yes: emphysema", "yes"), ("Yes; centrilobular", "yes"), ("No.", "no"), ("Uncertain. Motion artefact", "uncertain"),
])
def test_one_line_answer_with_punctuation_is_read(raw, expected):
    assert ans(P2, raw) == expected


def test_reader_v1_missed_the_one_line_format():
    assert ans(P2, "Yes. Emphysema is present.", "px05_reader_v1") == "unreadable"     # the documented defect
    assert ans(P2, "Yes, emphysema is present.", "px05_reader_v1") == "yes"
    assert ans(P7, "mild; emphysema is seen in the form of centrilobular emphysema", "px05_reader_v1") == "unreadable"   # valid_90015_a_2 P7
    assert ans(P7, "mild; emphysema is seen in the form of centrilobular emphysema") == "mild"


@pytest.mark.parametrize("raw", ["No", "No\n\nThe lungs are clear.", "<think>x</think>\nNo"])
def test_plain_answers_unchanged(raw):
    assert ans(P2, raw) == "no" and ans(P2, raw, "px05_reader_v1") == "no"


def test_two_options_on_one_line_is_ambiguous_not_forced():
    assert ans(P7, "Trace: Mild centrilobular emphysema.") == "ambiguous"       # MedGemma, all 12 dev scans
    assert ans(P7, "Trace: Mild centrilobular emphysema.", "px05_reader_v2") == "trace"
    assert ans(P7, "Moderate; widespread centriacinar emphysema is observed") == "moderate"
    assert ans(P2, "Yes. Emphysema is present; no bullae.") == "yes"            # 'no' as a negation word is not a second option


@pytest.mark.parametrize("raw", ["Yesterday", "Maybe", "", "The lungs show emphysema. Yes."])
def test_not_an_option_on_the_first_line_is_unreadable(raw):
    assert ans(P2, raw) == "unreadable"
