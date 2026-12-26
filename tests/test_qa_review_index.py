"""Rules of the human QA register: nothing is filled by the tool, incomplete reviews are refused (synthetic rows only)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_qa_review_index as Q  # noqa: E402

FIELDS = ["code", "qa_level", "qc_page_v115", "visual_qa_status", "reviewer_role", "physician_review_needed", "reviewer_initials",
          "review_date", *Q.L1, *Q.L2, "overall", "comments"]


def register():
    return [{**dict.fromkeys(FIELDS, ""), "code": c, "qa_level": lv, "visual_qa_status": Q.PENDING, "qc_page_v115": f"runs\\x\\{c}_qc.html"}
            for c, lv in (("PQ-01", "1"), ("PQ-04", "1+2"), ("PQ-05", "1+2"))]


def answer(code="PQ-01", role="technical", **kw):
    items = Q.L1 if role == "technical" else Q.L2
    return {"code": code, "reviewer_role": role, "reviewer_initials": "XX", "review_date": "2026-12-26", "looked": "yes",
            **dict.fromkeys(items, "PASS"), **kw}


def test_complete_technical_review_is_recorded_and_others_stay_pending():
    rows, _ = Q.merge(FIELDS, register(), [answer()])
    assert rows[0]["visual_qa_status"] == "DONE - technical" and rows[0]["overall"] == "PASS" and rows[0]["physician_review_needed"] == "no"
    assert not any(rows[0][k] for k in Q.L2)
    assert [r["visual_qa_status"] for r in rows[1:]] == [Q.PENDING] * 2


@pytest.mark.parametrize("kw", [{"L1_coverage": ""}, {"L1_missing": "ok"}, {"looked": ""}, {"reviewer_initials": " "}, {"review_date": "26/12/2026"},
                                {"code": "PQ-00"}, {"reviewer_role": "assistant"}])
def test_incomplete_or_invalid_review_is_refused_and_register_unchanged(kw):
    rows = register()
    with pytest.raises(ValueError):
        Q.merge(FIELDS, rows, [answer("PQ-04"), answer(**kw)])
    assert rows == register()


def test_concern_goes_to_physician_then_qualified_reader_completes():
    rows, _ = Q.merge(FIELDS, register(), [answer(L1_leakage="CONCERN")])
    assert rows[0]["physician_review_needed"] == "yes" and rows[0]["overall"] == "CONCERN"
    rows, _ = Q.merge(FIELDS, rows, [answer(role="qualified reader", lobes="FAIL")])
    assert rows[0]["visual_qa_status"] == "DONE - qualified reader" and rows[0]["overall"] == "FAIL"
    assert rows[0]["physician_review_needed"] == "no" and rows[0]["L1_leakage"] == "CONCERN"


def test_recorded_answers_are_never_replaced():
    rows, _ = Q.merge(FIELDS, register(), [answer()])
    with pytest.raises(ValueError, match="already recorded"):
        Q.merge(FIELDS, rows, [answer(L1_coverage="FAIL")])


def test_every_register_item_is_explained_and_demo_scans_come_first():
    assert set(Q.GUIDE) == set(Q.L1 + Q.L2)
    order = [s["code"] for s in Q.scans(register(), {})]
    assert order == ["PQ-05", "PQ-04", "PQ-01"]
