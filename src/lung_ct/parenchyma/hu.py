"""Native HU handling for the parenchyma workstream (Phase 2, brief section 4).

Why this exists: the frozen quantitative script (scripts/emphysema_quant.py, line 120) casts a float CT to int16 when a
1-in-343 subsample ([::7, ::7, ::7]) is integral. A volume with decimal HU elsewhere would be truncated toward zero
(-950.6 -> -950, which is then NOT counted as below -950). The frozen code is kept unchanged (its historical inputs are
int16 on disk with slope 1 / intercept 0; see docs/parenchyma/13). This module is what the NEW parenchyma code uses:

  * HU = stored * slope + intercept, computed exactly. Integer slope and intercept keep an integer array (int32, no
    overflow); a fractional slope or intercept gives float64. Nothing is rounded, clipped or cast to a narrower type.
  * DICOM stored values: Pixel Representation 1 = two's-complement signed, 0 = unsigned, with Bits Stored honoured.
  * Strict below-threshold counting (HU < -950): exactly -950 is NOT counted; -950.0001 is.
  * Geometry: voxel volume from the affine; oblique / sheared grids and irregular slice spacing are refused
    (UnsupportedGeometry), never silently resampled.
"""
from __future__ import annotations

import numpy as np

PRIMARY_HU = -950
HU_MIN_PLAUSIBLE, HU_MAX_PLAUSIBLE = -2048, 4095


class UnsupportedGeometry(ValueError):
    pass


class InvalidHU(ValueError):
    pass


def _integral(x: float) -> bool:
    return float(x) == float(np.round(x))


def stored_to_hu(stored: np.ndarray, slope: float = 1.0, intercept: float = 0.0, bits_stored: int | None = None,
                 pixel_representation: int | None = None) -> np.ndarray:
    """HU from stored pixel values (DICOM Modality LUT: HU = SV * RescaleSlope + RescaleIntercept).

    stored                raw stored values as read from the file (any integer dtype)
    bits_stored           DICOM (0028,0101); if given, values are masked to that many bits first
    pixel_representation  DICOM (0028,0103): 0 unsigned, 1 two's complement signed (needs bits_stored)
    """
    a = np.asarray(stored)
    if not np.issubdtype(a.dtype, np.integer):
        raise InvalidHU("stored values must be integers")
    if slope is None or not np.isfinite(slope) or slope == 0:
        raise InvalidHU(f"invalid rescale slope {slope}")
    if intercept is None or not np.isfinite(intercept):
        raise InvalidHU(f"invalid rescale intercept {intercept}")
    v = a.astype(np.int64)
    if bits_stored is not None:
        if not 1 <= int(bits_stored) <= 32:
            raise InvalidHU(f"invalid bits stored {bits_stored}")
        b = int(bits_stored)
        v = v & ((1 << b) - 1)
        if pixel_representation == 1:
            v = np.where(v >= (1 << (b - 1)), v - (1 << b), v)
        elif pixel_representation not in (0, None):
            raise InvalidHU(f"invalid pixel representation {pixel_representation}")
    elif pixel_representation == 1 and np.issubdtype(a.dtype, np.unsignedinteger):
        raise InvalidHU("signed pixel representation with unsigned storage needs bits_stored")
    if _integral(slope) and _integral(intercept):
        out = v * int(round(slope)) + int(round(intercept))
        if out.min(initial=0) < np.iinfo(np.int32).min or out.max(initial=0) > np.iinfo(np.int32).max:
            raise InvalidHU("HU outside int32")
        return out.astype(np.int32)
    return v.astype(np.float64) * float(slope) + float(intercept)


def nifti_native_hu(img) -> np.ndarray:
    """Exact HU of a NIfTI image: the stored array with the header scl_slope / scl_inter applied once, exactly.

    nibabel treats slope 0 / NaN as 'no scaling' (NIfTI rule). Float storage is returned unchanged as float64 (never
    cast to an integer type). Integer storage with integer scaling stays integer (int32)."""
    raw = np.asanyarray(img.dataobj.get_unscaled()) if hasattr(img.dataobj, "get_unscaled") else np.asanyarray(img.dataobj)
    slope = getattr(img.dataobj, "slope", 1.0)
    inter = getattr(img.dataobj, "inter", 0.0)
    slope = 1.0 if slope is None or not np.isfinite(slope) or slope == 0 else float(slope)
    inter = 0.0 if inter is None or not np.isfinite(inter) else float(inter)
    if np.issubdtype(raw.dtype, np.integer):
        if slope == 1.0 and inter == 0.0:
            return raw if raw.dtype in (np.int16, np.int32) else raw.astype(np.int32)
        return stored_to_hu(raw, slope, inter)
    if not np.issubdtype(raw.dtype, np.floating):
        raise InvalidHU(f"unsupported data type {raw.dtype}")
    out = raw.astype(np.float64) * slope + inter
    if not np.all(np.isfinite(out)):
        raise InvalidHU("non-finite HU values")
    return out


def describe_hu(hu: np.ndarray, region: np.ndarray | None = None) -> dict:
    """Facts about the HU array used in QC (no value is changed)."""
    v = hu if region is None else hu[region]
    integral = bool(np.issubdtype(v.dtype, np.integer)) or bool(np.all(np.mod(v, 1) == 0))
    mn, mx = float(v.min()), float(v.max())
    n_min = int((v == v.min()).sum())
    return {"dtype": str(v.dtype), "integral": integral, "min": mn, "max": mx,
            "voxels_at_min": n_min, "pct_at_min": round(100.0 * n_min / max(v.size, 1), 4),
            "floor_clipping_suspected": bool(n_min / max(v.size, 1) > 0.001 and mn > HU_MIN_PLAUSIBLE),
            "voxels_exactly_minus_950": int((v == PRIMARY_HU).sum()),
            "plausible_range": bool(mn >= HU_MIN_PLAUSIBLE and mx <= HU_MAX_PLAUSIBLE)}


def check_hu(hu: np.ndarray) -> None:
    if np.issubdtype(hu.dtype, np.floating) and not np.all(np.isfinite(hu)):
        raise InvalidHU("non-finite HU")
    mn, mx = float(hu.min()), float(hu.max())
    if mn < HU_MIN_PLAUSIBLE or mx > HU_MAX_PLAUSIBLE:
        raise InvalidHU(f"HU range [{mn}, {mx}] outside [{HU_MIN_PLAUSIBLE}, {HU_MAX_PLAUSIBLE}]: not native HU")


def count_below(v: np.ndarray, threshold: float = PRIMARY_HU) -> int:
    """Strict: HU < threshold. Works on integer and fractional HU without any cast."""
    return int((v < threshold).sum())


def voxel_geometry(affine: np.ndarray, atol: float = 1e-4) -> dict:
    """Spacing (mm) and voxel volume (mL) from a 4x4 affine. Refuses oblique and sheared grids (UnsupportedGeometry)."""
    A = np.asarray(affine, float)[:3, :3]
    sp = np.sqrt((A ** 2).sum(axis=0))
    if np.any(sp <= 0) or not np.all(np.isfinite(sp)):
        raise UnsupportedGeometry(f"non-positive voxel spacing {sp}")
    U = A / sp
    if not np.allclose(U.T @ U, np.eye(3), atol=atol):
        raise UnsupportedGeometry("sheared (non-orthogonal) voxel axes")
    if not np.allclose(np.abs(U), np.round(np.abs(U)), atol=atol):
        raise UnsupportedGeometry("oblique voxel axes (not aligned with the patient axes)")
    det = abs(float(np.linalg.det(A)))
    vol = float(np.prod(sp))
    if not np.isclose(det, vol, rtol=1e-6):
        raise UnsupportedGeometry("voxel volume from |det| differs from the product of spacings")
    return {"spacing_mm": [float(s) for s in sp], "voxel_mm3": vol, "voxel_ml": vol / 1000.0}


def slice_spacing(positions_mm, normal=None, rel_tol: float = 0.01, abs_tol_mm: float = 0.01) -> dict:
    """Regular slice spacing from DICOM Image Position (Patient) of every slice of a series.

    positions_mm  (n, 3) positions; normal = slice normal (cross product of the row / column direction cosines).
    Refuses (UnsupportedGeometry): fewer than 2 slices, duplicate positions, gaps or irregular spacing beyond the
    tolerance (max |d - median d| > max(rel_tol * median, abs_tol_mm)), slices off the normal line (gantry tilt)."""
    P = np.asarray(positions_mm, float)
    if P.ndim != 2 or P.shape[1] != 3 or len(P) < 2:
        raise UnsupportedGeometry("need at least two slice positions")
    if normal is None:
        normal = P[-1] - P[0]
    n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    s = P @ n
    order = np.argsort(s)
    s, P = s[order], P[order]
    d = np.diff(s)
    if np.any(d <= abs_tol_mm):
        raise UnsupportedGeometry("duplicate or overlapping slice positions")
    med = float(np.median(d))
    dev = float(np.max(np.abs(d - med)))
    if dev > max(rel_tol * med, abs_tol_mm):
        raise UnsupportedGeometry(f"irregular slice spacing: median {med:.4f} mm, max deviation {dev:.4f} mm")
    lateral = P - np.outer(s, n)
    if np.max(np.linalg.norm(lateral - lateral[0], axis=1)) > max(rel_tol * med, abs_tol_mm) * 10:
        raise UnsupportedGeometry("slice positions do not lie on the slice normal (gantry tilt or mixed series)")
    return {"n_slices": int(len(P)), "spacing_mm": med, "max_deviation_mm": dev, "order": order.tolist()}
