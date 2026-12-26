"""Paired method-by-kernel contrast: known answers on whole counts, and the script's scan measurement on synthetic arrays."""
from fractions import Fraction as F

import numpy as np
import pytest

from lung_ct.qct import paired as P


def c(low, n):
    return {"n": n, "low": low}


def test_contrast_sign_and_value():
    # A: 10 % vs 1 % (gap 9); C: 12 % vs 1 % (gap 11) -> +2 means a larger gap with C
    pair = {"sharp": {"A": c(100, 1000), "C": c(96, 800)}, "soft": {"A": c(10, 1000), "C": c(8, 800)}}
    assert P.gap(pair, "A") == 9 and P.gap(pair, "C") == 11 and P.contrast(pair, "C", "A") == 2 and P.contrast(pair, "A", "C") == -2


def test_decomposition_is_exact_and_separates_the_two_parts():
    d = P.decompose(c(100, 1000), c(100, 800))          # only dense voxels removed
    assert d["removed_low"] == 0 and d["denominator"] == F(25, 10)
    d = P.decompose(c(100, 1000), c(60, 800))
    assert d["denominator"] + d["removed_low"] == F(6000, 800) - 10 and d["removed_low"] == -5


@pytest.mark.parametrize("ref,sub", [(c(1, 10), c(2, 9)), (c(5, 10), c(1, 9)), (c(1, 10), c(1, 11))])
def test_decomposition_refuses_impossible_parts(ref, sub):
    with pytest.raises(ValueError):
        P.decompose(ref, sub)


def test_impossible_counts():
    for x in (c(0, 0), c(5, 4), c(-1, 4)):
        with pytest.raises(ValueError):
            P.laa(x)


def test_summary_is_deterministic_and_counts_directions():
    v = [F(1), F(2), F(-1), F(0), F(3), F(4)]
    a, b = P.summary(v, 2000, 1), P.summary(v, 2000, 1)
    assert a == b and (a["positive"], a["negative"], a["zero"]) == (4, 1, 1) and a["median"] == 1.5 and a["valid_resamples"] == 2000
    assert a["median_ci95"][0] <= 1.5 <= a["median_ci95"][1]
    assert "median_ci95" not in P.summary(v[:3], 100, 1) and P.summary([], 10, 1) == {"n": 0}


def test_scan_counts_match_engine_and_components(monkeypatch):
    import sys
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent.parent / "scripts"))
    sys.modules.pop("kernel_exclusion_pairs", None)
    import kernel_exclusion_pairs as S
    from lung_ct.qct import engine as E
    rng = np.random.default_rng(3)
    hu = rng.integers(-1000, -700, (24, 24, 30)).astype(np.int16)
    hu[5, 5, 5:10] = -950
    lobes = {k: np.zeros(hu.shape, bool) for k in E.LOBES}
    for i, k in enumerate(E.LOBES):
        lobes[k][3:21, 3:21, 2 + 5 * i:7 + 5 * i] = True
    st = {k: np.zeros(hu.shape, bool) for k in E.STRUCTURES}
    st["airway_lumen"][10:12, 10:12, 4:20] = True
    st["pulmonary_veins"][15:17, 5:15, 8] = True
    r = S.counts(hu, np.diag([0.7, 0.7, 1, 1]), lobes, st)
    lung = np.any(list(lobes.values()), axis=0)
    x = st["airway_lumen"] | st["pulmonary_veins"]
    assert r["methods"]["A"]["n"] == lung.sum() and r["methods"]["A"]["le"] == (hu[lung] <= -950).sum() and r["methods"]["A"]["lt"] == (hu[lung] < -950).sum()
    assert r["methods"]["C"]["n"] == (lung & ~x).sum() and r["methods"]["C"]["le"] == (hu[lung & ~x] <= -950).sum()
    assert r["structures"]["Ar"]["n"] == 0 and r["structures"]["V"]["le"] == (hu[lung & st["pulmonary_veins"]] <= -950).sum()


def test_crop_does_not_change_any_count(monkeypatch):
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent.parent / "scripts"))
    import kernel_exclusion_pairs as S
    from lung_ct.qct import engine as E
    rng = np.random.default_rng(5)
    hu = rng.integers(-1000, 100, (30, 26, 28)).astype(np.int16)
    for lo in (0, 6):                                        # lung on the array edge, and away from it
        lobes = {k: np.zeros(hu.shape, bool) for k in E.LOBES}
        for i, k in enumerate(E.LOBES):
            lobes[k][lo + 3 * i:lo + 3 * i + 3, 6:20, lo:20] = True
        st = {k: rng.random(hu.shape) < 0.03 for k in E.STRUCTURES}
        box = S.crop_box(np.any(list(lobes.values()), axis=0))
        full = S.counts(hu, np.diag([0.7, 0.7, 1, 1]), lobes, st)
        cut = S.counts(hu[box], np.diag([0.7, 0.7, 1, 1]), {k: v[box] for k, v in lobes.items()}, {k: v[box] for k, v in st.items()})
        assert full["methods"] == cut["methods"] and full["structures"] == cut["structures"]
