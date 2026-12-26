"""Lung densitometry for the emphysema research extension (Phase 1, quantitative CT engine).

Inputs (all on the ORIGINAL CT grid, no resampling, no smoothing, no clipping):
  hu      CT values in HU, verified per scan by QC (hu_valid); never a windowed or normalised image
  lobes   {"RUL","RML","RLL","LUL","LLL"} -> bool mask or None (TotalSegmentator lobe masks)
  airway  bool mask of the airway lumen or None (TotalSegmentator lung_vessels/lung_airways)
  spacing voxel size in mm (x, y, z), from the affine

Measured region ("valid lung"):
  lung   = union of the lobe masks
  valid  = binary_erosion(lung, 1 iteration, 6-connected)  minus  binary_dilation(airway, 1 iteration)
  The same region as evidence rows E31 / E32 and lung_ct.agent.lobe_density "core". Erosion removes the partial-volume
  edge against chest wall, mediastinum and fissures; airway exclusion removes the air inside the bronchi. Both removals
  are counted and reported (`exclusions`), and LAA-950 of the unreduced lung is reported as a sensitivity value.

Definitions (documented choices):
  LAA-t (%)   = 100 * count(valid voxels with HU < t) / count(valid voxels). Comparison is STRICT (<): a voxel of exactly
                -950 HU is not counted. Whole-lung and grouped values use voxel counts, never an average of lobe percentages.
  LAV-t (mL)  = count(valid voxels with HU < t) * voxel volume (mm^3) / 1000.
  Perc15 (HU) = 15th percentile of valid-voxel HU, numpy.percentile with the default 'linear' method (interpolation
                between the two nearest order statistics).
  Volume (mL) = voxel count * voxel volume (mm^3) / 1000, voxel volume from the physical spacing.
  Groups      right = RUL+RML+RLL; left = LUL+LLL; upper = RUL+LUL; lower = RLL+LLL; RML is in neither upper nor lower and
              is reported on its own (lingula is part of LUL in TotalSegmentator).

Nothing is excluded by value: there is no clipping and no removal of 'noise' voxels. Values below -1100 HU and a spike of
voxels at exactly -1024 HU (the value the CT-RATE fetch step gives scanner padding) are COUNTED for the quality check.

Research measurements only: low attenuation is not emphysema, and no percentage here is a severity grade.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

LOBES = ("RUL", "RML", "RLL", "LUL", "LLL")
GROUPS = {"right": ("RUL", "RML", "RLL"), "left": ("LUL", "LLL"), "upper": ("RUL", "LUL"), "lower": ("RLL", "LLL"), "middle": ("RML",),
          "lung": LOBES}
DEFAULT_THRESHOLDS = (-970, -960, -950, -940, -930, -920, -910)
PRIMARY_HU = -950
SECONDARY_HU = -910
PADDING_HU = -1024           # value given to scanner padding by scripts/ctrate_fetch.py
IMPLAUSIBLE_BELOW_HU = -1100
HIST_EDGES = np.arange(-1100, 210, 10)   # 10 HU bins from -1100 to +200; values outside are counted separately


def voxel_ml(spacing_mm) -> float:
    s = [float(x) for x in spacing_mm]
    if len(s) != 3 or min(s) <= 0:
        raise ValueError(f"voxel spacing must be 3 positive numbers in mm, got {spacing_mm}")
    return s[0] * s[1] * s[2] / 1000.0


def _stats(v: np.ndarray, vml: float, thresholds) -> dict:
    if v.size == 0:
        return {"voxels": 0, "volume_ml": 0.0, "mean_hu": None, "median_hu": None, "sd_hu": None, "perc15_hu": None,
                "laa_pct": {str(t): None for t in thresholds}, "lav_ml": {str(t): None for t in thresholds}, "laa950_le_pct": None}
    v64 = v.astype(np.float64)
    out = {"voxels": int(v.size), "volume_ml": round(v.size * vml, 2), "mean_hu": round(float(v64.mean()), 2),
           "median_hu": round(float(np.median(v64)), 2), "sd_hu": round(float(v64.std()), 2),
           "perc15_hu": round(float(np.percentile(v64, 15)), 2), "laa_pct": {}, "lav_ml": {}}
    for t in thresholds:
        n = int((v < t).sum())
        out["laa_pct"][str(t)] = round(100.0 * n / v.size, 3)
        out["lav_ml"][str(t)] = round(n * vml, 2)
    # same at the primary threshold with '<=' (COPDGene / Fleischner 2025 wording "-950 HU or less"); see 05_quantitative_measurements.md
    out["laa950_le_pct"] = round(100.0 * float((v <= PRIMARY_HU).sum()) / v.size, 3)
    return out


def measure(hu: np.ndarray, lobes: dict, airway: np.ndarray | None, spacing_mm, thresholds=DEFAULT_THRESHOLDS) -> dict:
    """Per lobe, per group (right, left, upper, lower, middle) and whole lung, on the valid-lung region."""
    thresholds = tuple(sorted(int(t) for t in thresholds))
    vml = voxel_ml(spacing_mm)
    shape = hu.shape
    lobe_idx = np.zeros(shape, np.uint8)
    present, overlap = [], np.zeros(shape, np.uint8)
    for i, n in enumerate(LOBES, start=1):
        m = lobes.get(n)
        if m is None:
            continue
        if m.shape != shape:
            raise ValueError(f"{n} mask shape {m.shape} differs from the CT {shape}")
        m = m.astype(bool)
        if m.any():
            present.append(n)
        overlap += m
        lobe_idx[m & (lobe_idx == 0)] = i        # first lobe in LOBES order keeps an overlapping voxel; overlap is counted
    lung = lobe_idx > 0
    n_overlap = int((overlap > 1).sum())
    del overlap
    eroded = ndimage.binary_erosion(lung, iterations=1)
    aw_dil = ndimage.binary_dilation(airway, iterations=1) if airway is not None and airway.any() else None
    valid = eroded & ~aw_dil if aw_dil is not None else eroded.copy()
    n_lung, n_eroded, n_valid = int(lung.sum()), int(eroded.sum()), int(valid.sum())
    aw_in_lung = int((airway & lung).sum()) if airway is not None else None
    lung_vals = hu[lung]
    raw_laa = round(100.0 * float((lung_vals < PRIMARY_HU).sum()) / n_lung, 3) if n_lung else None
    unreduced = {"volume_ml": round(n_lung * vml, 2), "median_hu": round(float(np.median(lung_vals)), 2) if n_lung else None,
                 "mean_hu": round(float(lung_vals.astype(np.float64).mean()), 2) if n_lung else None}
    qa_values = {"below_minus_1100_in_lung": int((lung_vals < IMPLAUSIBLE_BELOW_HU).sum()),
                 "exactly_minus_1024_in_lung": int((lung_vals == PADDING_HU).sum()),
                 "exactly_minus_1023_in_lung": int((lung_vals == PADDING_HU + 1).sum()),
                 "exactly_minus_1025_in_lung": int((lung_vals == PADDING_HU - 1).sum())}
    del lung_vals, eroded
    vals = hu[valid]
    ids = lobe_idx[valid]
    regions = {}
    for i, n in enumerate(LOBES, start=1):
        regions[n] = _stats(vals[ids == i], vml, thresholds)
    for g, members in GROUPS.items():
        sel = np.isin(ids, [LOBES.index(m) + 1 for m in members])
        regions[g] = _stats(vals[sel], vml, thresholds)
    hist, _ = np.histogram(vals, bins=HIST_EDGES)
    # whole-lobe (unreduced) volumes: lobe size as segmented
    lobe_volume_ml = {n: round(float((lobe_idx == i).sum()) * vml, 2) for i, n in enumerate(LOBES, start=1)}
    return {
        "definitions": {"laa": "100 * count(valid voxels with HU < t) / count(valid voxels); strict '<'",
                        "laa950_le": "same at -950 with '<=' (COPDGene / Fleischner 2025 wording), reported beside the primary value",
                        "perc15": "numpy.percentile(valid HU, 15), method 'linear'",
                        "valid_lung": "lobe union eroded 1 voxel (6-connected), minus airway lumen dilated 1 voxel",
                        "groups": {k: list(v) for k, v in GROUPS.items()},
                        "middle_lobe": "RML is reported alone and is in neither 'upper' nor 'lower'",
                        "primary_hu": PRIMARY_HU, "secondary_hu": SECONDARY_HU, "thresholds_hu": list(thresholds)},
        "voxel_ml": vml, "spacing_mm": [round(float(s), 5) for s in spacing_mm],
        "lobes_present": present, "lobes_missing": [n for n in LOBES if n not in present],
        "lobe_volume_ml_as_segmented": lobe_volume_ml,
        "lung_unreduced": unreduced,
        "exclusions": {"lung_voxels": n_lung, "removed_by_erosion": n_lung - n_eroded,
                       "removed_by_airway": n_eroded - n_valid, "valid_voxels": n_valid,
                       "removed_pct_of_lung": round(100.0 * (n_lung - n_valid) / n_lung, 2) if n_lung else None,
                       "airway_voxels_inside_lung_mask": aw_in_lung, "airway_mask": airway is not None,
                       "lobe_overlap_voxels": n_overlap,
                       "laa950_pct_without_exclusions": raw_laa},
        "value_checks": qa_values,
        "regions": regions,
        "threshold_curve": [{"hu": t, "laa_pct": regions["lung"]["laa_pct"][str(t)], "lav_ml": regions["lung"]["lav_ml"][str(t)]} for t in thresholds],
        "histogram": {"edges_hu": HIST_EDGES.tolist(), "counts": hist.astype(int).tolist(),
                      "below_first_edge": int((vals < HIST_EDGES[0]).sum()), "above_last_edge": int((vals >= HIST_EDGES[-1]).sum())},
        "masks": {"valid": valid, "low_primary": valid & (hu < PRIMARY_HU)},   # for overlays; removed before JSON output
    }
