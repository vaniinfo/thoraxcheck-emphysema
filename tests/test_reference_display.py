"""Viewer v1.18: the 5 % research reference shown for comparison (docs/parenchyma/88). Synthetic values only."""
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

from lung_ct.qct import criterion_v2 as K
from lung_ct.qct import reference_display as R

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
CRIT = K.load_criterion(ROOT / "configs/research_criterion_v2.json")
PATH = ROOT / "configs/viewer_reference_display_v1.json"
CFG = R.load(PATH, CRIT)
GOOD = {"kernel_group": "soft", "slice_spacing_mm": 1.0, "slice_thickness_mm": 1.0, "contrast": False, "inspiration": "adequate", "geometry_valid": True}


def rec(n, lt, le, **change):
    return {"voxels": n, "n_below_950": lt, "n_le_950": le, "laa950": 100 * lt / n if n else None, "laa950_le": round(100 * le / n, 3) if n else None, **change}


def check(failures=(), **change):
    return K.assess(CRIT, {k: [K.entry(v, "synthetic record")] for k, v in {**GOOD, **change}.items()}, failures)


def page(a, b=None, c=None, d=None):
    return {m: {"lung": x or a} for m, x in zip("ABCD", (a, b, c, d))}


@pytest.mark.parametrize("n,le,want", [
    (1_000_000, 0, "below"), (1_000_000, 49_999, "below"), (1_000_000, 50_000, "equal"), (1_000_000, 50_001, "above"), (1_000_000, 1_000_000, "above"),
    (10_000_000, 499_960, "below"),          # shown as 5.00 %
    (10_000_000, 500_040, "above"),          # shown as 5.00 %
    (19, 1, "above"), (20, 1, "equal"), (21, 1, "below")])
def test_whole_counts_decide(n, le, want):
    assert R.whole_lung(rec(n, 0, le), CFG)["primary"] == {"n_low": le, "relation": want}


def test_labels_say_at_or_above_and_name_exactly_5():
    lab = CFG["labels"]
    assert lab["above"] == "At or above 5% research reference" and lab["below"] == "Below 5% research reference" and lab["equal"].startswith(lab["above"]) and "exactly 5%" in lab["equal"]


@pytest.mark.parametrize("change,state", [
    ({}, "confirmed"), ({"contrast": None}, "incomplete"), (dict.fromkeys(GOOD), "incomplete"), ({"kernel_group": "sharp"}, "unsuitable"), ({"slice_thickness_mm": 5.0}, "unsuitable"), ({"contrast": True}, "unsuitable")])
@pytest.mark.parametrize("le,want", [(499, "below"), (500, "equal"), (501, "above")])
def test_shown_in_every_acquisition_state_without_changing_the_check(change, state, le, want):
    ck = check(**change)
    before = copy.deepcopy(ck)
    d = R.describe(page(rec(10_000, 0, le)), ck, CFG)
    assert ck == before and d["acquisition_state"] == state == ck["state"]
    assert [x["primary"]["relation"] for x in d["methods"].values()] == [want] * 4
    not_applied = "Research reference shown for comparison only; acquisition requirements not met or not confirmed. Criterion not applied for interpretation."
    assert (d["notice"] == not_applied) == (state != "confirmed")
    if state == "confirmed":
        assert "does not verify the anatomy, clinical suitability or clinical validity" in d["notice"]


def test_records_that_disagree_stay_incomplete():
    ck = K.assess(CRIT, {**{k: [K.entry(v, "synthetic record")] for k, v in GOOD.items()}, "slice_thickness_mm": [K.entry(1.0, "one"), K.entry(2.0, "two")]})
    assert R.describe(page(rec(100, 1, 1)), ck, CFG)["acquisition_state"] == "incomplete"


def test_strict_count_is_kept_apart():
    x = R.whole_lung(rec(1000, 49, 50), CFG)
    assert x["primary"] == {"n_low": 50, "relation": "equal"} and x["alternative"] == {"n_low": 49, "relation": "below"}


def test_methods_differ():
    hi, lo, eq, empty = rec(1000, 80, 80), rec(1000, 10, 10), rec(1000, 50, 50), rec(0, 0, 0)
    f = lambda *m: R.describe(page(*m), check(), CFG)["methods_differ"]  # noqa: E731
    assert f(hi, hi, lo, lo) is True and f(hi, eq, hi, hi) is False and f(lo, lo, lo, lo) is False and f(eq, lo, lo, lo) is True
    assert f(hi, empty, empty, empty) is None                       # one measured method: nothing to compare
    assert f(hi, hi, hi, empty) is False                            # an empty method never counts as below
    assert f(hi, hi, hi, rec(1000, 10, 2000)) is False              # nor does an impossible one


@pytest.mark.parametrize("bad", [
    None, {}, rec(1000, 10, 20, voxels=None), rec(1000, 10, 20, voxels=1000.0), rec(1000, 10, 20, voxels=True), rec(1000, 10, 20, voxels=-5), rec(1000, 10, 20, n_le_950="20"),
    rec(1000, 10, 20, n_le_950=1001), rec(1000, 10, 20, n_le_950=9), rec(1000, 10, 20, n_below_950=-1), rec(0, 0, 0, n_le_950=1),
    rec(1000, 10, 20, laa950_le=7.0), rec(1000, 10, 20, laa950_le=None), rec(1000, 10, 20, laa950=float("nan"))])
def test_missing_impossible_or_contradictory_values_give_no_comparison(bad):
    x = R.whole_lung(bad, CFG)
    assert x["status"] == "unavailable" and x["reason"] and x["primary"] is x["alternative"] is x["n"] is None


def test_empty_measurement_is_not_measurable():
    assert R.whole_lung(rec(0, 0, 0), CFG)["status"] == "not measurable"


@pytest.mark.parametrize("ck,word", [(check(geometry_valid=False), "image geometry not valid"), (check(failures=("lung cut off at the first or last image",)), "lung cut off")])
def test_a_failed_technical_check_is_never_overridden(ck, word):
    d = R.describe(page(rec(1000, 80, 80)), ck, CFG)
    assert all(x["status"] == "unavailable" and word in x["reason"] for x in d["methods"].values()) and d["methods_differ"] is None


@pytest.mark.parametrize("k,v", [("value_pct", 6), ("voxel_hu", -910), ("primary_count_rule", "<"), ("criterion_id", "other"), ("scan_rule", ">")])
def test_configuration_must_match_the_criterion(k, v, tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({**json.loads(PATH.read_text(encoding="utf-8")), k: v}), encoding="utf-8")
    with pytest.raises(ValueError):
        R.load(p, CRIT)


def test_earlier_versions_are_unchanged():
    for name in ("data_viewer_v1_17_predecessors.json", "data_viewer_v1_18_predecessors.json"):
        for p, h in json.loads((ROOT / "tests" / name).read_text(encoding="utf-8")).items():
            assert hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == h, p


def test_page_code_changes_only_the_listed_places():
    import parenchyma_viewer_assets_v1_17 as A17
    import parenchyma_viewer_assets_v1_18 as A18
    back = A18.JS
    for new, old in ((A18.REF_JS, ""), (A18.CRIT_JS, A17.CRIT_JS), ("  refCsv(add);\n", ""), ("version:'v1.18'", "version:'v1.17'")):
        assert back.count(new) == 1
        back = back.replace(new, old)
    assert back == A17.JS and A18.CSS.startswith(A17.CSS)
    text = A18.REF_JS + A18.CRIT_JS + A18.CSS[len(A17.CSS):] + PATH.read_text(encoding="utf-8")
    assert not re.search(r"\b(normal|abnormal|emphysema|positive|negative|disease|red|green)\b", text, re.I)
