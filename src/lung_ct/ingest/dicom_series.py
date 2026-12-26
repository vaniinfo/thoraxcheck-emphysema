"""DICOM CT series -> native HU volume + RAS affine, with explicit refusal of unsupported or ambiguous input (Phase 3).

Tested on synthetic files (tests/test_dicom_series.py) and on 20 public series (docs/parenchyma/61); no institutional data has been read.
See docs/parenchyma/24_dicom_readiness.md for the supported / unsupported list.

Rules
  * One series at a time. A directory with several CT image series (several reconstructions, kernels or phases) is
    AMBIGUOUS: the candidates are listed and the caller must name the SeriesInstanceUID. Nothing is auto-selected.
  * Supported: single-frame CT Image Storage, MONOCHROME2, 1 sample per pixel, uncompressed or a losslessly compressed
    transfer syntax that pydicom can decode locally. Refused: Enhanced (multi-frame) CT, lossy compression
    (LossyImageCompression = 01 or a lossy transfer syntax), MONOCHROME1, Rescale Type other than HU, other modalities,
    localizer / scout images (skipped when listing candidates), mixed Frame of Reference, and projection or reformatted
    series (MIP, MinIP, average, MPR, volume rendering), recognised from Image Type only. Such a series stays in the
    candidate list with the reason. 'DERIVED' alone is not refused: it is reported, as are projection words in the
    Series or Derivation Description (free text is not reliable enough to refuse a scan).
  * HU = stored value * RescaleSlope + RescaleIntercept, per slice, exactly (lung_ct.parenchyma.hu.stored_to_hu):
    Pixel Representation (signed / unsigned) and Bits Stored honoured; fractional slope or intercept gives float64; no
    rounding, clipping or min-max scaling.
  * Pixel padding: only voxels named by Pixel Padding Value (0028,0120) [and Range Limit (0028,0121)], compared in
    STORED values before rescaling, are treated as padding. Policy (argument): 'air' sets them to -1024 HU and records
    the count; 'keep' leaves the converted values. Values are never guessed to be padding from their magnitude; a
    large share of voxels at one very low value that no tag names is reported as 'suspected untagged padding'.
    The tag is read from every file. If only some files carry it and they all name the same value(s), those values apply
    to the whole series and the files without the tag are counted; if they disagree, the series is refused.
  * Geometry: slices ordered by Image Position (Patient) projected on the slice normal (never by Instance Number or
    file name); identical duplicate files (same SOP Instance UID and pixels) are dropped and reported; two different
    images at one position, missing slices, irregular spacing, gantry tilt, oblique or sheared orientation, and
    inconsistent rows / columns / pixel spacing / orientation are refused.
  * Coordinates: DICOM patient space is LPS. The returned affine is RAS (x and y negated explicitly). Array axes:
    i = column (along the row direction cosine), j = row, k = slice in ascending position along the normal.
  * Acquisition metadata (scanner, kernel, slice thickness, dose descriptors) is kept without identifiers: patient,
    institution, dates and UIDs are not copied (UIDs only as short hashes).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np

from lung_ct.parenchyma.hu import InvalidHU, UnsupportedGeometry, slice_spacing, stored_to_hu

CT_IMAGE_STORAGE = "1.2.840.10008.5.1.4.1.1.2"
ENHANCED_CT = "1.2.840.10008.5.1.4.1.1.2.1"
LOSSY_TS = {"1.2.840.10008.1.2.4.50", "1.2.840.10008.1.2.4.51", "1.2.840.10008.1.2.4.81", "1.2.840.10008.1.2.4.91",
            "1.2.840.10008.1.2.4.201", "1.2.840.10008.1.2.4.203", "1.2.840.10008.1.2.4.100", "1.2.840.10008.1.2.4.101",
            "1.2.840.10008.1.2.4.102", "1.2.840.10008.1.2.4.103"}
ACQ_TAGS = ("Manufacturer", "ManufacturerModelName", "ConvolutionKernel", "FilterType", "SliceThickness", "KVP",
            "XRayTubeCurrent", "Exposure", "CTDIvol", "SpiralPitchFactor", "ReconstructionDiameter", "DataCollectionDiameter",
            "ContrastBolusAgent", "PatientPosition", "BodyPartExamined", "ImageType", "ReconstructionAlgorithm",
            "IterativeReconstructionMethod", "SoftwareVersions")
UNTAGGED_PAD_SHARE = 0.05
# Words of Image Type (0008,0008) that mean the pixels are not original axial CT samples
PROJECTION_WORDS = {"MIP", "MINIP", "MNIP", "MAXIP", "MPR", "MPVR", "REFORMATTED", "PROJECTION", "AVERAGE", "AVERAGED", "MEAN", "VRT",
                    "VOLREN", "SSD", "RAYSUM"}
PROJECTION_PAIRS = {("MIN", "IP"), ("MAX", "IP")}


class UnsupportedSeries(ValueError):
    """Input that the loader refuses on purpose (format, compression, modality, photometric, rescale type)."""


class AmbiguousSeries(ValueError):
    """More than one candidate series; the caller must choose explicitly."""


def _h(uid) -> str | None:
    return None if uid in (None, "") else hashlib.sha256(str(uid).encode()).hexdigest()[:12]


def _get(ds, name, default=None):
    v = getattr(ds, name, default)
    return default if v is None or v == "" else v


def _words(text) -> list[str]:
    return [w for w in re.split(r"[^A-Z0-9]+", str(text).upper()) if w]


def projection_words(text) -> list[str]:
    """Projection / reformat words in a text, compared as whole words ('MIP' matches 'CT_SOM5 MIP', not 'MIPSET')."""
    w = _words(text)
    return sorted({x for x in w if x in PROJECTION_WORDS} | {" ".join(p) for p in zip(w, w[1:]) if p in PROJECTION_PAIRS})


def image_type_problem(ds) -> str | None:
    """Why this image must not be measured as CT, from Image Type alone (None = no objection)."""
    values = [str(x) for x in (_get(ds, "ImageType") or [])]
    hit = sorted({h for v in values for h in projection_words(v)})
    return f"projection or reformatted image, not original CT (Image Type {'/'.join(hit)})" if hit else None


def _series_padding(dss) -> dict:
    """Padding range of the series in stored values, read from every file (never guessed from the pixels)."""
    tags = []
    for d in dss:
        v, lim = _get(d, "PixelPaddingValue"), _get(d, "PixelPaddingRangeLimit")
        tags.append(None if v is None else (int(v), None if lim is None else int(lim)))
    found = sorted({t for t in tags if t is not None}, key=str)
    without = sum(t is None for t in tags)
    if len(found) > 1 and without:
        raise InvalidHU("Pixel Padding Value differs between files and is missing in others: padding cannot be identified safely")
    per_file = [t if t is not None else (found[0] if found else None) for t in tags]
    return {"per_file": per_file, "found": found, "files_without_tag": without if found else None}


def read_headers(root) -> tuple[list[dict], list[dict]]:
    """Headers of every file under root (pixels not read). Returns (dicom_files, skipped) with a reason per skip."""
    import pydicom
    files, skipped = [], []
    for p in sorted(Path(root).rglob("*")):
        if not p.is_file():
            continue
        try:
            ds = pydicom.dcmread(str(p), stop_before_pixels=True)
        except Exception as e:
            skipped.append({"file": p.name, "reason": f"not readable as DICOM ({type(e).__name__})"})
            continue
        files.append({"path": p, "ds": ds})
    return files, skipped


def candidates(root) -> dict:
    """CT image series found under root, with localizers and non-CT files listed separately (nothing selected)."""
    files, skipped = read_headers(root)
    series = {}
    for f in files:
        ds = f["ds"]
        mod, sop = _get(ds, "Modality"), str(_get(ds, "SOPClassUID", ""))
        itype = [str(x).upper() for x in (_get(ds, "ImageType") or [])]
        if mod != "CT":
            skipped.append({"file": f["path"].name, "reason": f"modality {mod}"})
            continue
        if "LOCALIZER" in itype or "SCOUT" in itype:
            skipped.append({"file": f["path"].name, "reason": "localizer / scout image"})
            continue
        uid = str(_get(ds, "SeriesInstanceUID", "unknown"))
        s = series.setdefault(uid, {"series_uid": uid, "series_hash": _h(uid), "files": [], "sop_classes": set(),
                                    "kernels": set(), "slice_thickness": set(), "problems": set(), "series_description": _get(ds, "SeriesDescription")})
        s["files"].append(f["path"])
        s["sop_classes"].add(sop)
        s["problems"].update(filter(None, [image_type_problem(ds)]))
        s["kernels"].add(str(_get(ds, "ConvolutionKernel", "")))
        s["slice_thickness"].add(str(_get(ds, "SliceThickness", "")))
    out = []
    for s in series.values():
        out.append({**s, "n_files": len(s["files"]), "sop_classes": sorted(s["sop_classes"]), "kernels": sorted(s["kernels"]),
                    "slice_thickness": sorted(s["slice_thickness"]), "problems": sorted(s["problems"])})
    return {"series": sorted(out, key=lambda s: s["series_hash"] or ""), "skipped": skipped}


def load(root, series_uid: str | None = None, padding: str = "air") -> dict:
    """Load one CT series. Raises AmbiguousSeries, UnsupportedSeries, UnsupportedGeometry or InvalidHU with a reason."""
    if padding not in ("air", "keep"):
        raise ValueError("padding must be 'air' or 'keep'")
    c = candidates(root)
    ser = c["series"]
    if series_uid is not None:
        ser = [s for s in ser if s["series_uid"] == series_uid]
    if not ser:
        raise UnsupportedSeries("no CT image series found" + (" with that SeriesInstanceUID" if series_uid else ""))
    if len(ser) > 1:
        raise AmbiguousSeries(f"{len(ser)} CT image series (e.g. several reconstructions); choose one SeriesInstanceUID: "
                              + "; ".join(f"{s['series_hash']} n={s['n_files']} kernel={s['kernels']} thickness={s['slice_thickness']}"
                                          + (f" [{'; '.join(s['problems'])}]" if s["problems"] else "") for s in ser))
    return load_files(ser[0]["files"], padding=padding) | {"skipped_files": c["skipped"]}


def _check_format(ds) -> None:
    sop = str(_get(ds, "SOPClassUID", ""))
    if sop == ENHANCED_CT or int(_get(ds, "NumberOfFrames", 1) or 1) > 1:
        raise UnsupportedSeries("Enhanced / multi-frame CT is not supported")
    if sop and sop != CT_IMAGE_STORAGE:
        raise UnsupportedSeries(f"SOP class {sop} is not CT Image Storage")
    if (why := image_type_problem(ds)):
        raise UnsupportedSeries(why)
    ts = str(getattr(getattr(ds, "file_meta", None), "TransferSyntaxUID", "") or "")
    if ts in LOSSY_TS or str(_get(ds, "LossyImageCompression", "00")) == "01":
        raise UnsupportedSeries("lossy compressed pixel data: not acceptable for HU measurement")
    if _get(ds, "PhotometricInterpretation") != "MONOCHROME2":
        raise UnsupportedSeries(f"photometric interpretation {_get(ds, 'PhotometricInterpretation')} (MONOCHROME2 required)")
    if int(_get(ds, "SamplesPerPixel", 1)) != 1:
        raise UnsupportedSeries("more than one sample per pixel")
    rt = _get(ds, "RescaleType")
    if rt not in (None, "HU"):
        raise UnsupportedSeries(f"Rescale Type {rt}: values are not HU")
    for t in ("ImagePositionPatient", "ImageOrientationPatient", "PixelSpacing", "RescaleSlope", "RescaleIntercept"):
        if _get(ds, t) is None:
            raise UnsupportedSeries(f"missing {t}")


def load_files(paths, padding: str = "air") -> dict:
    import pydicom
    dss, report = [], {"duplicates_dropped": 0, "files": len(paths)}
    for p in paths:
        ds = pydicom.dcmread(str(p))
        _check_format(ds)
        dss.append(ds)
    ref = dss[0]
    for key in ("SeriesInstanceUID", "FrameOfReferenceUID"):
        if len({str(_get(d, key, "")) for d in dss}) > 1:
            raise UnsupportedSeries(f"files from more than one {key}")
    for key in ("Rows", "Columns", "BitsAllocated", "BitsStored", "PixelRepresentation"):
        if len({int(_get(d, key, -1)) for d in dss}) > 1:
            raise UnsupportedGeometry(f"inconsistent {key} across slices")
    ps = np.array([[float(x) for x in d.PixelSpacing] for d in dss])
    iop = np.array([[float(x) for x in d.ImageOrientationPatient] for d in dss])
    if np.ptp(ps, axis=0).max() > 1e-4:
        raise UnsupportedGeometry("inconsistent Pixel Spacing across slices")
    if np.ptp(iop, axis=0).max() > 1e-4:
        raise UnsupportedGeometry("inconsistent Image Orientation across slices")
    r, cdir = iop[0, :3], iop[0, 3:]
    if abs(np.linalg.norm(r) - 1) > 1e-3 or abs(np.linalg.norm(cdir) - 1) > 1e-3 or abs(float(r @ cdir)) > 1e-3:
        raise UnsupportedGeometry("image orientation is not orthonormal")
    n = np.cross(r, cdir)
    for v in (r, cdir, n):
        if not np.allclose(np.abs(v), np.round(np.abs(v)), atol=1e-3):
            raise UnsupportedGeometry("oblique image orientation (not aligned with the patient axes); not supported")
    pos = np.array([[float(x) for x in d.ImagePositionPatient] for d in dss])
    # identical duplicates (same SOP Instance UID and same pixels) are dropped; anything else at one position is refused
    keep, seen = [], {}
    for i, d in enumerate(dss):
        key = round(float(pos[i] @ n), 3)
        if key in seen:
            j = seen[key]
            same = str(_get(d, "SOPInstanceUID")) == str(_get(dss[j], "SOPInstanceUID")) and np.array_equal(d.pixel_array, dss[j].pixel_array)
            if not same:
                raise UnsupportedGeometry("two different images at the same slice position (mixed reconstructions or duplicates)")
            report["duplicates_dropped"] += 1
            continue
        seen[key] = i
        keep.append(i)
    dss, pos = [dss[i] for i in keep], pos[keep]
    if len(dss) < 2:
        raise UnsupportedGeometry("fewer than two slices")
    s = pos @ n
    d_sorted = np.diff(np.sort(s))
    med = float(np.median(d_sorted))
    if np.any(d_sorted > 1.5 * med):
        raise UnsupportedGeometry(f"missing slice(s): gap of {float(d_sorted.max()):.3f} mm with median spacing {med:.3f} mm")
    sp = slice_spacing(pos, n)                     # refuses irregular spacing and gantry tilt
    order = sp["order"]
    dss, pos = [dss[i] for i in order], pos[order]
    inst = [int(_get(d, "InstanceNumber", 0) or 0) for d in dss]
    report["instance_number_order"] = ("ascending" if inst == sorted(inst) else "descending" if inst == sorted(inst, reverse=True)
                                       else "not monotonic") + " along the slice normal (ordering used positions)"
    # pixels -> HU per slice
    bs, pr = int(ref.BitsStored), int(ref.PixelRepresentation)
    pad = _series_padding(dss)
    pad_v, pad_l = pad["found"][0] if pad["found"] else (None, None)
    slopes = sorted({float(d.RescaleSlope) for d in dss})
    inters = sorted({float(d.RescaleIntercept) for d in dss})
    integral = all(float(x).is_integer() for x in slopes + inters)
    rows, cols = int(ref.Rows), int(ref.Columns)
    vol = np.zeros((cols, rows, len(dss)), np.int32 if integral else np.float64)
    pad_mask = np.zeros(vol.shape, bool)
    for k, d in enumerate(dss):
        try:
            raw = d.pixel_array
        except Exception as e:
            raise UnsupportedSeries(f"pixel data could not be decoded locally ({type(e).__name__}); transfer syntax "
                                    f"{getattr(d.file_meta, 'TransferSyntaxUID', '?')}") from e
        stored = stored_to_hu(raw, 1, 0, bits_stored=bs, pixel_representation=pr)        # sign / bits only
        if pad["per_file"][k] is not None:
            pv, pl = pad["per_file"][k]
            lo, hi = (pv, pv) if pl is None else sorted((pv, pl))
            if pr == 0 and lo < 0:
                raise InvalidHU("negative Pixel Padding Value with unsigned pixel representation")
            pm = (stored >= lo) & (stored <= hi)
        else:
            pm = np.zeros(stored.shape, bool)
        hu = stored_to_hu(raw, float(d.RescaleSlope), float(d.RescaleIntercept), bits_stored=bs, pixel_representation=pr)
        vol[:, :, k] = hu.T
        pad_mask[:, :, k] = pm.T
    n_pad = int(pad_mask.sum())
    if padding == "air" and n_pad:
        vol[pad_mask] = -1024
    vmin = float(vol[~pad_mask].min()) if (~pad_mask).any() else None
    # Low values that no tag explains. Also checked when a tag exists, because real files name one value and are padded with
    # another (seen in public GE series: tag 32767, corners at stored -2000). Reported, never changed.
    untagged = bool(vmin is not None and vmin < -1024 and float(((vol == vmin) & ~pad_mask).mean()) > UNTAGGED_PAD_SHARE)
    warn = []
    if untagged:
        warn.append(f"many voxels at {vmin:g} HU are not named by a Pixel Padding tag: suspected untagged padding, left unchanged")
    if n_pad and any((lo_hu := t[0] * float(d.RescaleSlope) + float(d.RescaleIntercept)) >= -1024 and lo_hu <= -900
                     for d, t in zip(dss, pad["per_file"]) if t is not None):
        warn.append("the padding value is also a possible value of real air: do not remove padding voxels inside the body from a measurement")
    if any("DERIVED" in [str(x).upper() for x in (_get(d, "ImageType") or [])] for d in dss):
        warn.append("Image Type says DERIVED: confirm that this is an original reconstruction")
    for name in ("SeriesDescription", "DerivationDescription"):
        hit = sorted({h for d in dss for h in projection_words(_get(d, name, ""))})
        if hit:
            warn.append(f"{name} contains {'/'.join(hit)}: confirm that this is not a projection or reformatted series")
    if pad["files_without_tag"]:
        warn.append(f"{pad['files_without_tag']} of {len(dss)} files lack the Pixel Padding tag; the series value was applied")
    if len(pad["found"]) > 1:
        warn.append("Pixel Padding Value differs between files; each file's own value was used")
    col_sp, row_sp = float(ps[0, 1]), float(ps[0, 0])
    lps = np.eye(4)
    lps[:3, 0], lps[:3, 1], lps[:3, 2], lps[:3, 3] = r * col_sp, cdir * row_sp, n * sp["spacing_mm"], pos[0]
    ras = np.diag([-1.0, -1.0, 1.0, 1.0]) @ lps
    acq = {}
    for t in ACQ_TAGS:
        v = _get(ref, t)
        if v is not None:
            acq[t] = [str(x) for x in v] if isinstance(v, (list, tuple)) or type(v).__name__ == "MultiValue" else (float(v) if isinstance(v, (int, float)) else str(v))
    report.update(slices=len(dss), shape=list(vol.shape), spacing_mm=[col_sp, row_sp, sp["spacing_mm"]],
                  slice_spacing_max_deviation_mm=sp["max_deviation_mm"], slice_thickness_mm=_get(ref, "SliceThickness"),
                  rescale_slopes=slopes, rescale_intercepts=inters, hu_dtype=str(vol.dtype), bits_stored=bs,
                  pixel_representation="signed" if pr == 1 else "unsigned",
                  padding={"tag_value": None if pad_v is None else int(pad_v), "range_limit": None if pad_l is None else int(pad_l),
                           "voxels": n_pad, "policy": padding if n_pad else None, "files_without_tag": pad["files_without_tag"],
                           "values_in_series": [list(x) for x in pad["found"]], "suspected_untagged_padding": untagged},
                  hu_min_non_padding=vmin, hu_max=float(vol.max()), voxels_above_3071=int((vol > 3071).sum()),
                  series_hash=_h(_get(ref, "SeriesInstanceUID")), frame_of_reference_hash=_h(_get(ref, "FrameOfReferenceUID")),
                  acquisition=acq, warnings=warn, orientation_note="affine is RAS (DICOM LPS with x and y negated)")
    return {"hu": vol, "affine_ras": ras, "padding_mask": pad_mask, "report": report}


def lung_coverage(lung_mask: np.ndarray, slice_axis: int = 2) -> dict:
    """Complete-coverage check on the slice axis: lung on the first or last slice means the scan may cut the lung."""
    m = np.asarray(lung_mask, bool)
    if not m.any():
        return {"complete": False, "reason": "empty lung mask"}
    planes = np.nonzero(m.any(axis=tuple(a for a in range(3) if a != slice_axis)))[0]
    first, last = bool(planes[0] == 0), bool(planes[-1] == m.shape[slice_axis] - 1)
    return {"complete": not (first or last), "lung_on_first_slice": first, "lung_on_last_slice": last,
            "lung_planes": [int(planes[0]), int(planes[-1])], "planes": int(m.shape[slice_axis])}
