"""Paired sharp / soft comparison of LAA-950 between measurement methods (configs/kernel_exclusion_pairs_v1.json).

Pure functions on whole voxel counts; no file access, no threshold on the percentage. counts = {"n": voxels, "low": low voxels}."""
from __future__ import annotations

from fractions import Fraction

import numpy as np


def laa(c: dict) -> Fraction:
    if c["n"] <= 0 or not 0 <= c["low"] <= c["n"]:
        raise ValueError("impossible counts")
    return Fraction(100 * int(c["low"]), int(c["n"]))


def gap(pair: dict, m: str) -> Fraction:
    """pair: {'sharp': {method: counts}, 'soft': {...}} -> sharp minus soft, percentage points."""
    return laa(pair["sharp"][m]) - laa(pair["soft"][m])


def contrast(pair: dict, m: str, ref: str) -> Fraction:
    """Difference between two methods in the sharp - soft gap."""
    return gap(pair, m) - gap(pair, ref)


def decompose(ref: dict, sub: dict) -> dict:
    """LAA(sub) - LAA(ref) when sub is ref minus removed voxels: smaller denominator + removed low voxels, exact."""
    low_removed = ref["low"] - sub["low"]
    if sub["n"] > ref["n"] or low_removed < 0 or low_removed > ref["n"] - sub["n"]:
        raise ValueError("sub is not a part of ref")
    den = 100 * ref["low"] * (Fraction(1, int(sub["n"])) - Fraction(1, int(ref["n"])))
    rem = -Fraction(100 * int(low_removed), int(sub["n"]))
    if den + rem != laa(sub) - laa(ref):
        raise AssertionError("decomposition does not add up")
    return {"denominator": den, "removed_low": rem}


def summary(values, resamples: int, seed: int) -> dict:
    """Signed summary with percentile bootstrap over patients. Direction is counted on the exact fractions."""
    v = np.asarray([float(x) for x in values])
    n = len(v)
    if n == 0:
        return {"n": 0}
    out = {"n": n, "median": float(np.median(v)), "mean": float(v.mean()), "min": float(v.min()), "max": float(v.max()),
           "q25": float(np.percentile(v, 25)), "q75": float(np.percentile(v, 75)),
           "positive": sum(x > 0 for x in values), "negative": sum(x < 0 for x in values), "zero": sum(x == 0 for x in values)}
    if n < 5:
        return {**out, "bootstrap": "not calculated (fewer than 5 patients)"}
    s = v[np.random.default_rng(seed).integers(0, n, (resamples, n))]
    med, mean = np.median(s, axis=1), s.mean(axis=1)
    ok = np.isfinite(med) & np.isfinite(mean)
    out.update(valid_resamples=int(ok.sum()), median_ci95=np.percentile(med[ok], [2.5, 97.5]).tolist(), mean_ci95=np.percentile(mean[ok], [2.5, 97.5]).tolist())
    return out
