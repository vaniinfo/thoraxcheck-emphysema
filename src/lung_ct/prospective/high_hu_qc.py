"""PROSPECTIVE DESIGN, not a production rule: how a CT with HU above 4095 could be sorted for quality control
(configs/high_hu_qc_design_v1.json, docs/parenchyma/81). The existing guards stay as they are and keep refusing such scans.

It returns one of four outcomes and never "accepted":
  not_triggered           nothing above 4095; the existing rules decide
  refused                 invalid scaling, padding, geometry, overflow, non-finite values, or below the lower bound
  indeterminate           provenance not confirmed, or high values in or next to the lung, or at the storage limit
  eligible_for_human_qc   documented encoding and all high values away from the lung mask. A person must still review the scan

It contains no density measurement and no cause (metal, contrast, artifact): neither can be read from size or position of a value.
No voxel, mask or limit is changed."""
from __future__ import annotations

import math

import numpy as np

from lung_ct.parenchyma.hu import InvalidHU, UnsupportedGeometry, stored_to_hu, voxel_geometry

NOT_TRIGGERED, REFUSED, INDETERMINATE, HUMAN_QC = "not_triggered", "refused", "indeterminate", "eligible_for_human_qc"
LIMITS = {"high_hu_above": 4095, "lower_bound_hu": -2048, "band_mm": 5.0, "untagged_low_share": 0.05, "untagged_low_below_hu": -1024}
CODES = {
    "S1_non_finite": REFUSED, "S2_scaling_invalid": REFUSED, "S3_scaling_ambiguous": REFUSED, "S4_bits_overflow": REFUSED, "S5_outside_documented_range": REFUSED,
    "P1_below_lower_bound": REFUSED, "P2_suspected_unnamed_padding": REFUSED, "P3_named_padding_in_lung": REFUSED, "G1_geometry_or_mask_invalid": REFUSED,
    "E1_encoding_not_source_confirmed": INDETERMINATE, "E2_at_storage_limit": INDETERMINATE, "L1_high_in_lung": INDETERMINATE, "L2_high_at_lung_boundary": INDETERMINATE,
    "L3_no_lung_mask": INDETERMINATE}


class ScalingProblem(ValueError):
    def __init__(self, code: str, text: str):
        super().__init__(text)
        self.code = code


def _finite(x) -> bool:
    return x is not None and not isinstance(x, bool) and math.isfinite(float(x))


def stored_range(bits_stored: int, pixel_representation: int) -> tuple[int, int]:
    return (-(1 << (bits_stored - 1)), (1 << (bits_stored - 1)) - 1) if pixel_representation == 1 else (0, (1 << bits_stored) - 1)


def documented_range(enc: dict) -> tuple[float, float]:
    """Smallest and largest HU that the documented encoding can hold."""
    a, b = (v * float(enc["slope"]) + float(enc["intercept"]) for v in stored_range(int(enc["bits_stored"]), int(enc["pixel_representation"])))
    return min(a, b), max(a, b)


def source_confirmed(enc: dict | None) -> bool:
    """All facts read from the source image header itself: bits, sign, slope, intercept and HU as unit. A table or a file name is not enough."""
    return bool(enc) and enc.get("source") == "dicom_header" and enc.get("rescale_type") in ("HU", None) and enc.get("modality") == "CT" \
        and enc.get("bits_stored") is not None and enc.get("pixel_representation") in (0, 1) and _finite(enc.get("slope")) and _finite(enc.get("intercept"))


def decode(stored: np.ndarray, enc: dict) -> np.ndarray:
    """Stored values -> HU with the project's exact conversion, after checks that the existing conversion does not make: bits above
    Bits Stored are refused here (stored_to_hu masks them), and contradictory or missing scaling is never guessed."""
    a = np.asarray(stored)
    if not np.issubdtype(a.dtype, np.integer):
        raise ScalingProblem("S2_scaling_invalid", "stored values must be integers")
    if enc.get("modality_lut_sequence"):
        raise ScalingProblem("S2_scaling_invalid", "a Modality LUT table is not a linear HU scale")
    if enc.get("rescale_type") not in ("HU", None):
        raise ScalingProblem("S2_scaling_invalid", f"Rescale Type {enc['rescale_type']} is not HU")
    if not _finite(enc.get("slope")) or not _finite(enc.get("intercept")) or float(enc["slope"]) == 0:
        raise ScalingProblem("S2_scaling_invalid", "slope or intercept missing, zero or not finite")
    for s, i in enc.get("other_records", ()):                        # e.g. a metadata table beside the header
        if (float(s), float(i)) != (float(enc["slope"]), float(enc["intercept"])):
            raise ScalingProblem("S3_scaling_ambiguous", "the records give different scaling")
    b, pr = enc.get("bits_stored"), enc.get("pixel_representation")
    if b is None or pr not in (0, 1):
        raise ScalingProblem("S3_scaling_ambiguous", "Bits Stored or Pixel Representation unknown")
    lo, hi = stored_range(int(b), int(pr))
    v = a.astype(np.int64)
    if pr == 1 and np.issubdtype(a.dtype, np.unsignedinteger):
        ok = (v >= 0) & (v < (1 << int(b)))                           # two's complement in an unsigned container
    else:
        ok = (v >= lo) & (v <= hi)
    if not ok.all():
        raise ScalingProblem("S4_bits_overflow", "stored values use bits above Bits Stored")
    try:
        return stored_to_hu(a, float(enc["slope"]), float(enc["intercept"]), int(b), int(pr))
    except InvalidHU as e:
        raise ScalingProblem("S4_bits_overflow", str(e)) from e


def distance_to_mask_mm(points: np.ndarray, mask: np.ndarray, spacing) -> np.ndarray:
    """Distance in mm from voxel centres (n x 3 indices) to the nearest voxel centre of the mask; 0 inside it."""
    from scipy import ndimage
    from scipy.spatial import cKDTree
    d = np.zeros(len(points))
    out = ~mask[tuple(points.T)]
    if out.any():
        surface = mask & ~ndimage.binary_erosion(mask)                 # array border counts as outside, so edge voxels stay
        sp = np.asarray(spacing, float)
        d[out] = cKDTree(np.argwhere(surface) * sp).query(points[out] * sp)[0]
    return d


def locate(hu: np.ndarray, lung: np.ndarray, spacing, bands_mm=(5.0,), above: float = LIMITS["high_hu_above"], ignore=None) -> dict:
    """Counts of high voxels inside the mask, in each outside band, and in total. Position only; no cause."""
    high = hu > above
    if ignore is not None:
        high &= ~ignore
    p = np.argwhere(high)
    d = distance_to_mask_mm(p, lung, spacing) if len(p) else np.zeros(0)
    inside = lung[tuple(p.T)] if len(p) else np.zeros(0, bool)
    return {"high": int(len(p)), "inside": int(inside.sum()), "within_mm": {f"{b:g}": int(((~inside) & (d <= b + 1e-9)).sum()) for b in bands_mm}, "fraction_of_volume": len(p) / hu.size}


def assess(hu: np.ndarray, affine, lung, enc: dict | None, padding_mask=None) -> dict:
    """hu: decoded values, unchanged. enc: record of the encoding (see source_confirmed) or None. padding_mask: voxels NAMED as padding by the source."""
    hu, L, codes = np.asarray(hu), LIMITS, []
    out = {"outcome": None, "codes": codes, "location": None, "needs": ["review of the CT and the lung mask by a qualified person", "independent check of the DICOM values"]}

    def done():
        sev = [CODES[c] for c in codes]
        out["outcome"] = REFUSED if REFUSED in sev else INDETERMINATE if INDETERMINATE in sev else HUMAN_QC
        return out
    if np.issubdtype(hu.dtype, np.floating) and not np.isfinite(hu).all():
        codes.append("S1_non_finite")
        return done()
    pad = np.zeros(hu.shape, bool) if padding_mask is None else np.asarray(padding_mask, bool)
    try:
        spacing = voxel_geometry(affine)["spacing_mm"]
        if pad.shape != hu.shape or (lung is not None and np.shape(lung) != hu.shape):
            raise UnsupportedGeometry("mask not on the CT grid")
    except (UnsupportedGeometry, np.linalg.LinAlgError):
        codes.append("G1_geometry_or_mask_invalid")
        return done()
    lung = None if lung is None else np.asarray(lung, bool)
    real = hu[~pad]
    if real.size == 0:
        codes.append("G1_geometry_or_mask_invalid")
        return done()
    lo, hi = float(real.min()), float(real.max())
    if lo < L["lower_bound_hu"]:
        codes.append("P1_below_lower_bound")
    if lo < L["untagged_low_below_hu"] and float((real == lo).mean()) > L["untagged_low_share"]:
        codes.append("P2_suspected_unnamed_padding")
    if lung is not None and (pad & lung).any():
        codes.append("P3_named_padding_in_lung")
    if hi <= L["high_hu_above"]:
        if codes:
            return done()
        out["outcome"] = NOT_TRIGGERED
        return out
    if not source_confirmed(enc):
        codes.append("E1_encoding_not_source_confirmed")
    else:
        a, b = documented_range(enc)
        if lo < a or hi > b:
            codes.append("S5_outside_documented_range")
        elif hi == b:
            codes.append("E2_at_storage_limit")
    if lung is None or not lung.any():
        codes.append("L3_no_lung_mask")
        return done()
    loc = out["location"] = locate(hu, lung, spacing, (L["band_mm"],), ignore=pad)
    if loc["inside"]:
        codes.append("L1_high_in_lung")
    if loc["within_mm"][f"{L['band_mm']:g}"]:
        codes.append("L2_high_at_lung_boundary")
    return done()
