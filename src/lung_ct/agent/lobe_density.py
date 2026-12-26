"""Average CT density (HU) per lung lobe.

Two regions per lobe, both from the TotalSegmentator lobe masks on the CT's own grid:

- whole lobe: every voxel of the lobe mask (closest to drawing the lobe outline on PACS);
- core: the lung eroded by 1 voxel, minus the airways dilated by 1 voxel, then split by lobe. This is the same region as
  our emphysema measure (LAA-950, evidence rows E31 / E32), so it leaves out the lung edge (partial volume with chest wall
  and fissures) and the air inside the bronchi.

Per lobe and region: voxels, volume (mL), mean HU, median HU, SD; for the core also the 15th percentile (Perc15, a common
emphysema density measure) and LAA-950 (% of voxels below -950 HU). HU must already be verified per scan; nothing here
rescales intensities. Descriptive measurements only: no threshold, no normal range, not validated against readers.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

LAA_HU = -950.0


def _stats(v: np.ndarray, vml: float, core: bool) -> dict:
    if v.size == 0:
        return {"voxels": 0, "volume_ml": 0.0, "mean_hu": None, "median_hu": None, "sd_hu": None,
                **({"perc15_hu": None, "laa950_pct": None} if core else {})}
    out = {"voxels": int(v.size), "volume_ml": round(v.size * vml, 1), "mean_hu": round(float(v.mean()), 1),
           "median_hu": round(float(np.median(v)), 1), "sd_hu": round(float(v.std()), 1)}
    if core:
        out["perc15_hu"] = round(float(np.percentile(v, 15)), 1)
        out["laa950_pct"] = round(100.0 * float((v < LAA_HU).sum()) / v.size, 1)
    return out


def lobe_hu_stats(hu: np.ndarray, lobe_masks: dict[str, np.ndarray], airway: np.ndarray | None, voxel_ml: float) -> dict:
    """{lobe name: {"whole": stats, "core": stats}} plus "_lung" for all lobes together. Masks and HU on the same grid."""
    names = list(lobe_masks)
    lobe_idx = np.zeros(hu.shape, np.uint8)
    for i, n in enumerate(names, start=1):
        if lobe_masks[n] is not None:
            lobe_idx[lobe_masks[n]] = i
    lung = lobe_idx > 0
    core = ndimage.binary_erosion(lung, iterations=1)
    if airway is not None and airway.any():
        core &= ~ndimage.binary_dilation(airway, iterations=1)
    out = {}
    for i, n in enumerate(names, start=1):
        m = lobe_idx == i
        out[n] = {"whole": _stats(hu[m], voxel_ml, False), "core": _stats(hu[m & core], voxel_ml, True)}
    out["_lung"] = {"whole": _stats(hu[lung], voxel_ml, False), "core": _stats(hu[core], voxel_ml, True)}
    return out
