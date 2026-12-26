"""checklist_v3_13: lung nodule 'present' only when three sources agree (nodule outline, NV-Reason-CT present, COLIPRI above 0.9808);
medical material, hiatal hernia and bronchiectasis 'present' from NV-Reason-CT again (as in v3_11); everything else as in checklist_v3_12."""
from pathlib import Path

import pytest

from lung_ct.agent.checklist import assessment_category, build_checklist, load_checklist_config
from test_v3_6 import _ev36
from test_v3_11 import _reader

ROOT = Path(__file__).resolve().parent.parent
V312 = load_checklist_config(ROOT / "configs" / "checklist_v3_12.json")
V313 = load_checklist_config(ROOT / "configs" / "checklist_v3_13.json")
CUT = 0.9808


def _ev(n, p=None):
    e = _ev36(0.0, 0.0)
    if n is not None:
        e["rows"] += [{"id": "E97", "group": "nodule candidates", "name": "count", "value": n, "unit": "candidates"},
                      {"id": "E98", "group": "nodule candidates", "name": "list", "value": "x", "unit": None, "where": "RUL, LLL" if n else None}]
    if p is not None:
        e["rows"] = [r for r in e["rows"] if not (r.get("group") == "classifier" and r.get("ckey") == "lung_nodule")]
        e["rows"].append({"id": "C9", "group": "classifier", "ckey": "lung_nodule", "value": p, "name": "lung_nodule"})
    return e


def _nod(n, p, reader, ck=V313):
    return next(i for i in build_checklist(_ev(n, p), _reader({"lung_nodule"} if reader else set()), ck)["items"] if i["key"] == "lung_nodule")


def test_only_nodule_and_the_three_reader_conditions_differ_from_v3_12():
    a, b = {c["key"]: c for c in V312["conditions"]}, {c["key"]: c for c in V313["conditions"]}
    assert list(a) == list(b) and V312["measurements"] == V313["measurements"]
    for k in a:
        if k not in ("lung_nodule",) + ("medical_material", "hiatal_hernia", "bronchiectasis"):
            assert a[k] == b[k], k
    assert {k: c.get("reader_decides_present") for k, c in b.items() if c.get("reader_decides_present")} == {k: "NV-Reason-CT" for k in ("medical_material", "hiatal_hernia", "bronchiectasis")}
    for k in ("medical_material", "hiatal_hernia", "bronchiectasis"):
        assert {x: y for x, y in b[k].items() if x != "reader_decides_present"} == a[k], k
    r = b["lung_nodule"]["two_source_present"]
    assert r["classifier_above"] == CUT and r["measured_at_least"] == 1 and r["all_required"] is True and r["reader"] == "NV-Reason-CT"
    strip = lambda d: {x: y for x, y in d.items() if x not in ("two_source_present", "mask_wording")}  # noqa: E731
    assert strip(a["lung_nodule"]) == strip(b["lung_nodule"])


def test_three_sources_agree_gives_present():
    it = _nod(32, 0.993, True)
    assert it["status"] == "present" and it["display"] == "present" and assessment_category(it) == "present"
    assert it["decision_basis"] == "three sources agree" and it["statement"].startswith("Lung nodule: present, RUL, LLL. Three sources agree")
    assert "32 candidate region(s)" in it["statement"] and "0.99" in it["statement"] and "mask_only_positive" not in it
    assert it["two_source"]["rule"] == "three_source_nodule_v1" and len(it["two_source"]["agreeing"]) == 2


@pytest.mark.parametrize("n,p,reader", [(32, CUT - 0.01, True), (32, 0.999, False), (0, 0.999, True), (None, 0.999, True), (32, None, True)])
def test_any_source_missing_is_cannot_tell(n, p, reader):
    it = _nod(n, p, reader)
    assert it["status"] == "cannot tell" and "two_source" not in it and "needs all of them" in it["basis"]
    assert "one source alone" not in it["statement"].lower()
    if n:
        assert "Here: AI reader NV-Reason-CT answers" in it["statement"] and "three sources to agree" in it["statement"]


def test_v3_12_unchanged_for_the_same_case():
    assert _nod(32, 0.993, True, V312)["status"] == "cannot tell"


def test_other_two_source_conditions_still_say_two():
    ev = _ev(None)
    ev["rows"].append({"id": "C8", "group": "classifier", "ckey": "coronary_calcification", "value": 0.5, "name": "coronary_calcification"})
    it = next(i for i in build_checklist(ev, _reader({"coronary_calcification"}), V313)["items"] if i["key"] == "coronary_calcification")
    if it["status"] == "present" and it.get("two_source"):
        assert it["decision_basis"] == "two sources agree" and "Two sources agree" in it["statement"]


@pytest.mark.parametrize("key,want", [("medical_material", "present"), ("hiatal_hernia", "present"), ("bronchiectasis", "present"), ("emphysema", "cannot tell")])
def test_reader_decides_the_three_conditions_only(key, want):
    it = next(i for i in build_checklist(_ev(None), _reader({key}, 0.97), V313)["items"] if i["key"] == key)
    assert it["status"] == want
    if want == "present":
        assert it["decision_basis"] == "AI reader NV-Reason-CT" and it["reader_decided"]["reader"] == "NV-Reason-CT" and "two_source" not in it
    absent = next(i for i in build_checklist(_ev(None), _reader(set()), V313)["items"] if i["key"] == key)
    assert absent["status"] == "cannot tell"            # the reader's 'absent' never gives 'absent'
