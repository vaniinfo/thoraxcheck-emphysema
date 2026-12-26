"""Unit tests of the D3 statistics helpers (scripts/emphysema_d3.py): AUROC, paired bootstrap, summaries."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import emphysema_d3 as D  # noqa: E402


def test_auroc_perfect_and_reversed():
    y = [0, 0, 1, 1]
    assert D.auroc(y, [0.1, 0.2, 0.8, 0.9]) == 1.0
    assert D.auroc(y, [0.9, 0.8, 0.2, 0.1]) == 0.0


def test_auroc_ties_half():
    assert D.auroc([0, 1], [0.5, 0.5]) == 0.5


def test_auroc_single_class_none():
    assert D.auroc([1, 1, 1], [0.1, 0.2, 0.3]) is None


def test_paired_identical_arms_zero_difference():
    rng = np.random.default_rng(0)
    y = (rng.random(80) < 0.3).astype(int)
    s = rng.random(80) + y
    r = D.paired_auroc(y, s, s)
    assert r["B_minus_A"] == 0.0 and r["B_minus_A_ci"] == [0.0, 0.0] and r["A"] == r["B"]


def test_summ_median_and_ci_bracket():
    r = D.summ([1.0, 2.0, 3.0, None])
    assert r["n"] == 3 and r["median"] == 2.0 and r["ci_median"][0] <= 2.0 <= r["ci_median"][1]
