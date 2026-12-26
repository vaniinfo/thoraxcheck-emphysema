"""Suitability of one scan for quantitative lung densitometry (Phase 1, emphysema research extension).

Status (one per scan, with every reason listed):
  UNSUITABLE                HU not established, laterality not verified, or no lung outline: no densitometry reported
  SUITABLE_WITH_LIMITATIONS measured and reported for exploratory research, with each limitation named
  SUITABLE                  no limitation found by the checks below
  UNKNOWN                   the HU check itself is missing (no QC record)

The limits are ENGINEERING CHECKS taken from this repository's existing rules or from docs/emphysema/01_literature_review.md;
they are provisional, are not clinical cut-offs and were not tuned on outcome labels. Missing metadata is a limitation,
never a silent pass and never an automatic rejection.
"""
from __future__ import annotations

import re

import numpy as np
from scipy import ndimage

SUITABLE, LIMITED, UNSUITABLE, UNKNOWN = "SUITABLE", "SUITABLE_WITH_LIMITATIONS", "UNSUITABLE", "UNKNOWN"


SOFT_KERNELS = ("B", "A", "Br36d", "Br40f", "Br44f", "SB", "SA")   # same list as scripts/ctrate_fetch.py (soft-kernel choice at fetch)


def kernel_class(reconstruction: str | None, kernel: str | None = None) -> str:
    """'soft' / 'sharp' from the QC reconstruction note; if the note is missing (older QC records), 'soft (inferred)' /
    'sharp (inferred)' from the metadata kernel name with the fetch step's soft-kernel list; else 'unknown'."""
    r = (reconstruction or "").lower()
    if r.startswith("soft reconstruction"):
        return "soft"
    if r.startswith("no soft reconstruction"):
        return "sharp"
    if kernel:
        return "soft (inferred)" if kernel in SOFT_KERNELS else "sharp (inferred)"
    return "unknown"


def thickness_from_description(desc: str | None) -> float | None:
    """Slice thickness written in a series description such as 'Thorax 1,50 Br40 S3' -> 1.5. None if not found.
    Always reported as INFERRED: CT-RATE metadata has no SliceThickness field."""
    if not desc:
        return None
    m = re.search(r"(?<![\d.,])(\d{1,2}[.,]\d{1,3})(?![\d.,])", desc)
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    return v if 0.3 <= v <= 10 else None


def outside_air_in_lung(hu: np.ndarray, lung: np.ndarray, air_below_hu: float = -500.0) -> int:
    """Lung-mask voxels that belong to air connected to the in-plane border of the image (air outside the body).
    Axis 2 is taken as the slice axis only to define 'in-plane border'; callers pass arrays whose first two axes are in-plane."""
    air = hu < air_below_hu
    lab, n = ndimage.label(air)
    if n == 0:
        return 0
    border = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel()]))
    border = border[border > 0]
    out = np.isin(lab, border)
    return int((out & lung).sum())


def coverage_cut(lung: np.ndarray, slice_axis: int) -> dict:
    """Is lung outlined on the first or last image along the slice axis (lung may be cut off by the scan range)?"""
    prof = lung.any(axis=tuple(i for i in range(3) if i != slice_axis))
    return {"first_slice": bool(prof[0]), "last_slice": bool(prof[-1])}


def assess(qc: dict | None, dens: dict | None, cfg: dict, noise_sd_hu: float | None, inflation_limits: dict,
           coverage: dict | None = None, outside_air_voxels: int | None = None, thickness_mm: float | None = None,
           thickness_source: str | None = None, contrast: str | None = None, kernel: str | None = None) -> dict:
    """Status + reasons. Each reason: {code, severity ('block'|'limit'|'note'), detail}; a note never changes the status."""
    reasons = []

    def add(code, severity, detail):
        reasons.append({"code": code, "severity": severity, "detail": detail})
    if qc is None:
        return {"status": UNKNOWN, "reasons": [{"code": "no_qc", "severity": "block", "detail": "no QC record: HU scale not established"}]}
    ct = qc.get("ct", {})
    if not ct.get("hu_valid"):
        add("hu_not_valid", "block", f"HU scale not established: {ct.get('hu_reason')}")
    if not (qc.get("laterality") or {}).get("verified"):
        add("laterality_not_verified", "block", f"left / right not verified: {(qc.get('laterality') or {}).get('reason')}")
    if dens is None or not dens.get("lobes_present"):
        add("no_lung_outline", "block", "no lobe mask with voxels")
    k = kernel_class(qc.get("reconstruction"), kernel)
    if k.startswith("sharp"):
        add("sharp_kernel", "limit", f"sharp reconstruction kernel ({qc.get('reconstruction') or kernel}{', inferred from metadata' if 'inferred' in k else ''}); noise pushes lung voxels below "
                                     "-950 HU, so LAA is overestimated")
    elif k == "unknown":
        add("kernel_unknown", "limit", "reconstruction kernel not recorded in the QC entry")
    tmax = cfg["slice_thickness_max_mm"]
    if thickness_mm is None:
        add("thickness_unknown", "limit", "slice thickness not available (CT-RATE metadata has no SliceThickness field)")
    elif thickness_mm > tmax:
        add("thick_slices", "limit", f"slice thickness {thickness_mm} mm ({thickness_source}) is above {tmax} mm; partial volume raises lung HU, so LAA is underestimated")
    nl = cfg["noise_sd_limit_hu"]
    if noise_sd_hu is None:
        add("noise_unknown", "limit", "image noise not measured (no aorta mask)")
    elif noise_sd_hu > nl:
        add("noisy", "limit", f"image noise {noise_sd_hu} HU (blood SD in aorta) is above {nl} HU; LAA is overestimated")
    if dens:
        un = dens["lung_unreduced"]
        poor = (un["median_hu"] is not None and un["median_hu"] > inflation_limits["median_hu_above"]) or un["volume_ml"] < inflation_limits["volume_ml_below"]
        if poor:
            add("poor_inflation", "limit", f"lungs may not be fully inflated (volume {un['volume_ml']:.0f} mL, median {un['median_hu']} HU; limits "
                                           f"{inflation_limits['volume_ml_below']} mL / {inflation_limits['median_hu_above']} HU); LAA is underestimated")
        if dens["lobes_missing"] and dens["lobes_present"]:
            add("lobes_missing", "limit", "no outline for " + ", ".join(dens["lobes_missing"]) + "; whole-lung values cover the outlined lobes only")
        ex = dens["exclusions"]
        if ex["removed_pct_of_lung"] is not None and ex["removed_pct_of_lung"] > cfg["max_removed_pct_of_lung"]:
            add("large_exclusion", "limit", f"{ex['removed_pct_of_lung']} % of the lung outline removed by edge erosion and airway exclusion")
        if ex["lobe_overlap_voxels"] > 0:
            add("lobe_overlap", "limit", f"{ex['lobe_overlap_voxels']} voxels lie in two lobe masks (kept in the first lobe of RUL, RML, RLL, LUL, LLL)")
        vc = dens["value_checks"]
        nb = (vc["exactly_minus_1023_in_lung"] + vc["exactly_minus_1025_in_lung"]) / 2.0
        spike = vc["exactly_minus_1024_in_lung"] > max(cfg["padding_spike_min_voxels"], cfg["padding_spike_ratio"] * nb)
        if spike and ct.get("padding_replaced"):
            add("padding_in_lung", "limit", f"{vc['exactly_minus_1024_in_lung']} lung voxels at exactly -1024 HU (neighbours about {nb:.0f}) and the "
                                            "fetch step replaced scanner padding with -1024: padding may lie inside the lung outline")
        elif spike and vc["exactly_minus_1025_in_lung"] == 0 and vc["below_minus_1100_in_lung"] == 0:
            add("floor_at_minus_1024", "note", f"{vc['exactly_minus_1024_in_lung']} lung voxels at exactly -1024 HU and none below: the scanner stores "
                                               "values clipped at -1024. LAA and Perc15 are unaffected (all such voxels are below every threshold); "
                                               "mean and SD are very slightly raised")
        elif spike:
            add("spike_at_minus_1024", "limit", f"{vc['exactly_minus_1024_in_lung']} lung voxels at exactly -1024 HU (neighbours about {nb:.0f}); origin unknown")
        if outside_air_voxels is not None and ex["lung_voxels"]:
            pct = 100.0 * outside_air_voxels / ex["lung_voxels"]
            if pct > cfg["max_outside_air_pct"]:
                add("outside_air_in_lung", "limit", f"{pct:.2f} % of the lung outline is air connected to outside the body")
    if coverage and (coverage["first_slice"] or coverage["last_slice"]):
        add("coverage_cut", "limit", "lung outlined on the " + " and ".join(s for s, v in (("first", coverage["first_slice"]), ("last", coverage["last_slice"])) if v)
            + " image: part of the lung may be outside the scan")
    if contrast and contrast not in ("non_contrast",):
        add("contrast", "limit", f"contrast status: {contrast}; contrast raises lung HU slightly")
    status = (UNSUITABLE if any(r["severity"] == "block" for r in reasons) else
              LIMITED if any(r["severity"] == "limit" for r in reasons) else SUITABLE)     # 'note' never changes the status
    return {"status": status, "reasons": reasons}
