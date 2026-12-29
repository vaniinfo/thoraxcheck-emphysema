"""Comparison of two lung masks on the same native CT (configs/independent_segmentation_v1.json, study SC2).

Pure functions, no file access. HU are only counted, never changed. Neither mask is the truth: every result is a difference."""
from __future__ import annotations

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

EDGES = np.arange(-1100, 201, 10)


def box(*masks, pad: int = 1) -> tuple:
    """Slices around the union of the masks."""
    u = np.logical_or.reduce(masks)
    out = []
    for ax in range(3):
        i = np.flatnonzero(u.any(axis=tuple(a for a in range(3) if a != ax)))
        if not i.size:
            raise ValueError("empty masks")
        out.append(slice(max(0, i[0] - pad), min(u.shape[ax], i[-1] + 1 + pad)))
    return tuple(out)


def counts(v: np.ndarray) -> dict:
    return {"n": int(v.size), "lt": int((v < -950).sum()), "le": int((v <= -950).sum())}


def laa(c: dict, rule: str = "lt") -> float | None:
    return 100.0 * c[rule] / c["n"] if c["n"] else None


def density(hu: np.ndarray, mask: np.ndarray, vml: float) -> dict:
    v = hu[mask].astype(np.float64)
    c = counts(v)
    out = {**c, "at_950": c["le"] - c["lt"], "volume_ml": c["n"] * vml, "lav_ml": c["lt"] * vml, "lav_le_ml": c["le"] * vml, "laa": laa(c), "laa_le": laa(c, "le")}
    if not v.size:
        return {**out, "perc15": None, "mean": None, "median": None, "sd": None, "hist": None, "below_hist": 0, "above_hist": 0}
    h = np.histogram(v[(v >= EDGES[0]) & (v < EDGES[-1])], bins=EDGES)[0]
    return {**out, "perc15": float(np.percentile(v, 15)), "mean": float(v.mean()), "median": float(np.median(v)), "sd": float(v.std()),
            "hist": h.astype(int).tolist(), "below_hist": int((v < EDGES[0]).sum()), "above_hist": int((v >= EDGES[-1]).sum())}


def recount(hu: np.ndarray, mask: np.ndarray) -> dict:
    """The same counts by another way: one bin for each whole HU value. Whole-number HU only."""
    v = hu[mask]
    if not np.issubdtype(v.dtype, np.integer):
        raise ValueError("whole-number HU needed")
    b = np.bincount(v.astype(np.int64) + 2048, minlength=6144)
    return {"n": int(b.sum()), "lt": int(b[:2048 - 950].sum()), "le": int(b[:2048 - 949].sum())}


def overlap(a: np.ndarray, b: np.ndarray, vml: float) -> dict:
    na, nb, i = int(a.sum()), int(b.sum()), int((a & b).sum())
    if not na or not nb:
        return {"dice": None, "jaccard": None, "volume_difference_ml": (nb - na) * vml, "volume_difference_pct": None, "symmetric_difference_ml": (na + nb - 2 * i) * vml}
    return {"dice": 2 * i / (na + nb), "jaccard": i / (na + nb - i), "volume_difference_ml": (nb - na) * vml, "volume_difference_pct": 100 * (nb - na) / na,
            "symmetric_difference_ml": (na + nb - 2 * i) * vml}


def surface(m: np.ndarray) -> np.ndarray:
    return m & ~ndimage.binary_erosion(m, structure=ndimage.generate_binary_structure(3, 1))


def _points(m: np.ndarray, spacing) -> np.ndarray:
    return np.argwhere(m).astype(np.float64) * np.asarray(spacing, float)


def surface_distance(a: np.ndarray, b: np.ndarray, spacing, workers: int = 4) -> dict:
    if not a.any() or not b.any():
        return {"mean_symmetric_mm": None, "hd95_mm": None}
    pa, pb = _points(surface(a), spacing), _points(surface(b), spacing)
    d1, d2 = cKDTree(pb).query(pa, workers=workers)[0], cKDTree(pa).query(pb, workers=workers)[0]
    return {"mean_symmetric_mm": float((d1.sum() + d2.sum()) / (d1.size + d2.size)), "hd95_mm": float(max(np.percentile(d1, 95), np.percentile(d2, 95)))}


def regions(hu: np.ndarray, base: np.ndarray, cand: np.ndarray, spacing, near_mm: float, workers: int = 4) -> dict:
    """Common, baseline-only and candidate-only voxels; the last two also near / far from the baseline surface."""
    out = {"common": counts(hu[base & cand])}
    tree = cKDTree(_points(surface(base), spacing)) if base.any() else None
    for name, m in (("baseline_only", base & ~cand), ("candidate_only", cand & ~base)):
        v = hu[m]
        out[name] = counts(v)
        if tree is not None and v.size:
            near = tree.query(_points(m, spacing), workers=workers)[0] <= near_mm
            out[name + "_near"], out[name + "_far"] = counts(v[near]), counts(v[~near])
        else:
            out[name + "_near"] = out[name + "_far"] = counts(v[:0])
    return out


def side_of_5(c: dict) -> str:
    """Exact whole counts, 'at or below -950 HU'."""
    if c["n"] <= 0:
        raise ValueError("no lung voxels")
    return "at or above" if 20 * c["le"] >= c["n"] else "below"


def crossing(base: dict, cand: dict) -> str:
    a, b = side_of_5(base), side_of_5(cand)
    return "none" if a == b else "up" if b == "at or above" else "down"


def critical(right: np.ndarray, left: np.ndarray, affine: np.ndarray, vml: float, limits) -> list[str]:
    """Reasons why a candidate mask cannot be evaluated (empty list = evaluable). Side comes from the affine (RAS+ mm)."""
    if not right.any() or not left.any():
        return ["right or left lung empty"]
    out = []
    if (right & left).any():
        out.append("right and left lung overlap")
    x = [float((affine @ np.append([s.mean() for s in np.nonzero(m)], 1.0))[0]) for m in (right, left)]
    if not x[0] > x[1]:                                     # NIfTI world x grows towards the patient's right
        out.append("right lung label is not on the patient's right")
    vol = (int(right.sum()) + int(left.sum())) * vml
    if not limits[0] <= vol <= limits[1]:
        out.append("total volume outside the limits")
    return out
