"""checklist_v3_14: the legacy 6 % emphysema rule is gone from current decisions. LAA-950 is shown beside the answer and never
sets present or absent; classifier, readers and measurement stay visible side by side; the answer can be indeterminate.
Everything except the emphysema item is unchanged from v3_13. The legacy rule stays reproducible (lung_ct.emphysema.legacy)."""
from pathlib import Path

import pytest

from lung_ct.agent.checklist import assessment_category, build_checklist, load_checklist_config
from lung_ct.emphysema.legacy import LEGACY_RULE_ID, legacy_checklist_answer
from test_v3_6 import _ev36
from test_v3_11 import _reader

ROOT = Path(__file__).resolve().parent.parent
V313 = load_checklist_config(ROOT / "configs" / "checklist_v3_13.json")
V314 = load_checklist_config(ROOT / "configs" / "checklist_v3_14.json")


def _ev(laa=None, p=None, poor=False, row="E31"):
    e = _ev36(0.0, 0.0)
    e["rows"] = [r for r in e["rows"] if r["id"] not in ("E30", "E31", "E96")
                 and not (r.get("group") == "classifier" and r.get("ckey") == "emphysema")]
    if laa is not None or row is None:
        e["rows"].append({"id": row or "E31", "group": "emphysema", "name": "LAA-950", "value": laa, "unit": "% of lung"})
    e["rows"].append({"id": "E96", "group": "inflation", "name": "median lung HU", "value": -700 if poor else -850,
                      "unit": "HU", "note": "POOR inflation" if poor else "ok"})
    if p is not None:
        e["rows"].append({"id": "C3", "group": "classifier", "ckey": "emphysema", "value": p, "name": "emphysema"})
    return e


def _emph(laa=None, p=None, readers=None, ck=V314, **kw):
    return next(i for i in build_checklist(_ev(laa, p, **kw), readers or {}, ck)["items"] if i["key"] == "emphysema")


def test_only_the_emphysema_item_differs_from_v3_13():
    a, b = {c["key"]: c for c in V313["conditions"]}, {c["key"]: c for c in V314["conditions"]}
    assert list(a) == list(b) and V313["measurements"] == V314["measurements"]
    for k in a:
        if k != "emphysema":
            assert a[k] == b[k], k
    e = b["emphysema"]
    assert "present_at_least" not in e and "absent_below" not in e and "grey_text" not in e and "absent_text" not in e
    assert e["measurement_shown"]["rows"] == ["E31", "E30"]
    assert "6" not in e["measurement_shown"]["statement"].replace("-950", "")


@pytest.mark.parametrize("laa", [6.0, 12.5, 38.1])
def test_laa950_at_or_above_6_does_not_establish_emphysema(laa):
    it = _emph(laa)
    assert it["status"] == "cannot tell" and assessment_category(it) != "present"
    assert it["measured_value"] == laa and it["measurement_shown"]["decides_answer"] is False
    assert f"{laa:g} % of lung below -950 HU" in it["statement"] and "does not decide" in it["statement"]
    assert _emph(laa, ck=V313)["status"] == "present"                       # the historical rule, for contrast
    assert legacy_checklist_answer(laa)["answer"] == "legacy_rule_present"  # still reproducible, under its own name


@pytest.mark.parametrize("laa", [0.0, 0.015, 5.99])
def test_laa950_below_6_does_not_establish_absence(laa):
    it = _emph(laa)
    assert it["status"] == "cannot tell" and it["status"] != "absent"
    assert "cannot tell" in it["statement"] and "below the tool's limit" not in it["statement"]


def test_classifier_and_reader_cannot_turn_a_measurement_into_a_diagnosis():
    reader_present = _reader({"emphysema"})
    for laa, p in ((20.0, 0.99), (0.01, 0.99), (20.0, 0.01)):
        it = _emph(laa, p, reader_present)
        assert it["status"] == "cannot tell", (laa, p)


def test_quantitative_and_visual_disagreement_stays_visible():
    it = _emph(25.0, 0.10, _reader(set()))              # measurement high, classifier low, reader absent
    side = it["sources_side_by_side"]
    assert side[0].startswith("measured 25 % of lung") and any("COLIPRI 0.10" in s for s in side)
    assert any("answers absent" in s for s in side)
    assert any(f.startswith("shown side by side, not reconciled") for f in it["flags"])
    it = _emph(0.015, 0.95, _reader({"emphysema"}))     # measurement near zero, classifier high, reader present
    assert any("answers present" in s for s in it["sources_side_by_side"]) and it["status"] == "cannot tell"


def test_indeterminate_when_not_measured():
    it = _emph(None, row=None)                           # row present, value None (e.g. over the noise limit)
    assert it["status"] == "cannot tell" and it["measurement_shown"]["value"] is None
    assert "not measured" in it["statement"].lower()
    it = _emph(None)                                     # no row at all
    assert it["status"] == "cannot tell" and it["measurement_shown"]["row"] is None


def test_e30_used_when_e31_missing():
    it = _emph(7.5, row="E30")
    assert it["measurement_shown"]["row"] == "E30" and it["status"] == "cannot tell"


def test_poor_inflation_still_never_gives_absent():
    assert _emph(0.0, poor=True)["status"] == "cannot tell"


def test_legacy_rule_id_unchanged():
    assert LEGACY_RULE_ID == "legacy_checklist_laa950_ge_6pct"
