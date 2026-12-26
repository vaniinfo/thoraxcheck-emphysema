import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "configs/borderline_feasibility_v1.json").read_text(encoding="utf-8"))["strata"]


@pytest.fixture
def B(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import borderline_feasibility
    return borderline_feasibility


@pytest.mark.parametrize("low,want", [(0, "below 1 %"), (99, "below 1 %"), (100, "1 to below 3 %"), (299, "1 to below 3 %"), (300, "3 to below 5 %"), (499, "3 to below 5 %"),
                                      (500, "5 to below 8 %"), (800, "8 to below 15 %"), (1499, "8 to below 15 %"), (1500, "15 % or more"), (10000, "15 % or more")])
def test_every_value_is_in_exactly_one_stratum(B, low, want):
    assert B.stratum(low, 10000, S) == want


def test_a_rounded_five_percent_stays_below(B):
    assert B.stratum(499996, 10_000_000, S) == "3 to below 5 %"


def test_impossible_counts_and_wilson(B):
    with pytest.raises(ValueError):
        B.stratum(1, 0, S)
    lo, hi = B.wilson(0, 100)
    assert lo < 1e-12 and abs(hi - 0.0370) < 1e-3
    assert [round(x, 3) for x in B.wilson(7, 34)] == [0.103, 0.368]
