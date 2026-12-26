"""Quantitative parenchyma viewer page (page type v1.15 by default; --page-version v1.10 ... v1.14 rebuild the earlier pages unchanged;
docs/REVIEW_PAGE_FORMAT.md): NOT the blinded physician
assessment viewer (frozen, untouched) and not the v1.9 demonstration page. One self-contained HTML file per scan, offline.

  * CT        native HU (int16), voxels reordered losslessly to RAS+ (axis permutation / flips only; oblique refused),
              cropped to the lungs + a margin (default 20 mm; --crop full keeps the whole field), encoded losslessly:
              --encoding auto (default) = the smaller of byte shuffle + gzip and z-delta + byte shuffle + gzip; zds, s
              (shuffle only) or plain gzip (the earlier page approach) on request.
  * Labels    uint16: lobe (bits 7-9) and the seven mask-operation bits of src/lung_ct/parenchyma/components.py, so the
              page derives methods A-D and every overlay from the same voxels the numbers were computed on.
  * Numbers   copied from the PQ2 run (runs/PQ2_parenchyma_existing_masks_*/cases/<code>.json). Before writing, the builder
              recomputes voxel counts and LAA-950 of all four methods from the CROPPED arrays and stops unless they equal
              the run's values (the crop loses no measured voxel), and decodes the payload again and stops unless it is
              bit-identical (lossless).
  * Regions   (v1.15) the ten regions of the original demonstration page (whole lung, right, left, upper = RUL + LUL, lower = RLL + LLL,
              five lobes; RML in neither group), every value from the cropped voxels with the frozen statistics; whole lung and lobes must
              equal the run in every field, combined regions are checked against exact sums of the run's lobes (regions_v115).
  * Scan info (v1.15) recorded metadata only (CT-RATE metadata row, stored grid, existing noise measurements); missing = not available.
  * Modes     clinical (default overlays: below -950 HU only) and qc (study-team segmentation QC: three synchronised views,
              lung / lobe / vessel / airway overlays on). Same page type, same data.
No model is run, nothing is re-segmented. No scan id is written into the page (research code only). Research values only;
not a diagnosis; the 15 % criterion is a research criterion, not a validated threshold.

Usage: .venv/Scripts/python.exe scripts/build_parenchyma_viewer.py --run runs/PQ2_... --codes PQ-21 PQ-05 --mode clinical
       [--crop lung|full] [--margin-mm 20] [--encoding zds|gzip] [--out runs/PV1_parenchyma_viewer_<time>]
"""
from __future__ import annotations

import argparse
import base64
import csv
import gzip
import hashlib
import html as H
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lung_ct.parenchyma import components as C  # noqa: E402
from lung_ct.parenchyma import hu as HU  # noqa: E402
from lung_ct.parenchyma import methods as M  # noqa: E402
import parenchyma_viewer_assets as A  # noqa: E402
import parenchyma_viewer_assets_v1_10 as A10  # noqa: E402  (frozen v1.10 page code)
import parenchyma_viewer_assets_v1_11 as A11  # noqa: E402  (frozen v1.11 page code)
import parenchyma_viewer_assets_v1_12 as A12  # noqa: E402  (frozen v1.12 page code)
import parenchyma_viewer_assets_v1_13 as A13  # noqa: E402  (frozen v1.13 page code)
import parenchyma_viewer_assets_v1_14 as A14  # noqa: E402  (frozen v1.14 page code)
import parenchyma_viewer_assets_v1_15 as A15  # noqa: E402  (frozen v1.15 page code: final physician demonstration candidate)
from lung_ct.emphysema import densitometry as DEN  # noqa: E402  (frozen statistics, _stats, and the frozen region groups)

PAGE_TYPE = "quantitative_parenchyma_viewer_v1"
FORMAT_VERSION = "v1.15"
ASSETS = {"v1.10": A10, "v1.11": A11, "v1.12": A12, "v1.13": A13, "v1.14": A14, "v1.15": A15}
# v1.15: the ten regions of the original physician demonstration (QD1 DEMO_GROUPS = the frozen densitometry.GROUPS):
# upper = RUL + LUL, lower = RLL + LLL; the right middle lobe is in neither (reported alone, and in right / whole lung)
REGIONS = ["lung", "right", "left", "upper", "lower", "RUL", "RML", "RLL", "LUL", "LLL"]
REGION_LOBES = {r: tuple(DEN.GROUPS[r]) if r in DEN.GROUPS else (r,) for r in REGIONS}
assert REGION_LOBES["upper"] == ("RUL", "LUL") and REGION_LOBES["lower"] == ("RLL", "LLL") and REGION_LOBES["right"] == ("RUL", "RML", "RLL")
REGION_SHORT = {"lung": "Whole lung", "right": "Right lung", "left": "Left lung", "upper": "Upper lobes", "lower": "Lower lobes",
                "RUL": "RUL", "RML": "RML", "RLL": "RLL", "LUL": "LUL", "LLL": "LLL"}
REGION_NAME = {"lung": "Whole lung (all five lobes)", "right": "Right lung (RUL + RML + RLL)", "left": "Left lung (LUL + LLL)",
               "upper": "Upper lobes (RUL + LUL)", "lower": "Lower lobes (RLL + LLL)", "RUL": "Right upper lobe (RUL)", "RML": "Right middle lobe (RML)",
               "RLL": "Right lower lobe (RLL)", "LUL": "Left upper lobe (LUL)", "LLL": "Left lower lobe (LLL)"}
REGION_NOTE = ("Upper lobes = RUL + LUL; lower lobes = RLL + LLL. The right middle lobe is in neither group (it counts in the right lung and the "
               "whole lung), as in the original demonstration page and the frozen measurement definitions. Combined regions are measured from "
               "their own voxels: percentages, medians and percentiles are never averaged across lobes.")
HIGHLIGHT_COLOUR = "#38bdf8"
# every regional value on a v1.15 page: key, label, unit, definition (also the CSV export)
EXPORT_FIELDS = [
    ("voxels", "Measured voxels", "voxels", "native CT voxels inside the method's mask and the region"),
    ("volume_ml", "Measured volume", "mL", "measured voxels x voxel volume"),
    ("segmented_volume_ml", "Segmented volume, before exclusions", "mL", "all voxels of the region's segmented lobes"),
    ("laa950", "LAA-950", "%", "100 x measured voxels with HU strictly below -950 / measured voxels"),
    ("laa950_le", "LAA-950 (at or below -950)", "%", "same with HU at or below -950 (COPDGene / Fleischner wording); reported beside the primary value"),
    ("lav950_ml", "LAV-950", "mL", "volume of the measured voxels below -950 HU"),
    ("laa910", "LAA-910", "%", "100 x measured voxels with HU strictly below -910 / measured voxels"),
    ("lav910_ml", "LAV-910", "mL", "volume of the measured voxels below -910 HU"),
    ("mean_hu", "Mean", "HU", "mean of the measured voxels' native HU"),
    ("median_hu", "Median", "HU", "median of the measured voxels' native HU"),
    ("sd_hu", "SD", "HU", "standard deviation of the measured voxels' native HU (population SD, divisor n)"),
    ("perc15_hu", "Perc15", "HU", "15th percentile of the measured voxels' native HU (numpy.percentile, linear interpolation)"),
    ("removed_ml", "Not measured, total", "mL", "segmented volume minus measured volume"),
    ("erosion_ml", "Not measured: outer boundary (erosion)", "mL", "attributed once, in the order erosion, airway, vessel, mediastinal"),
    ("airway_ml", "Not measured: airway lumen / ring / wall", "mL", "attributed once (see above)"),
    ("vessel_ml", "Not measured: pulmonary arteries and veins", "mL", "attributed once (see above)"),
    ("mediastinal_ml", "Not measured: trachea / aorta / heart", "mL", "attributed once (see above)"),
]
METHOD_SHORT = {"A": "whole lung mask", "B": "frozen method (edge eroded, airway lumen out)",
                "C": "vessels and airways out", "D": "frozen method + vessels and airways out"}
# v1.13 physician-facing names (identifiers A-D stay in descriptions, research exports and run files)
METHOD_NAME = {"A": "Whole lung", "B": "Edge-trimmed lung", "C": "Lung minus segmented vessels and airways",
               "D": "Edge-trimmed lung minus segmented vessels and airways"}
METHOD_DEF_V113 = {
    "A": "Every voxel of the five segmented lobes. Nothing is removed.",
    "B": "The frozen research method. Boundary erosion: the lung mask is shrunk by one voxel all round its outer surface, removing the "
         "partial-volume edge where lung meets chest wall, mediastinum and diaphragm. The segmented airway lumen, widened by one voxel, is "
         "also removed. Vessels are NOT removed.",
    "C": "The lung mask minus the airway lumen, airway wall, pulmonary arteries and pulmonary veins that the automatic segmentation found "
         "(and trachea / aorta / heart where they touch the lung mask). No boundary erosion. Smaller vessels and airways that the "
         "segmentation did not find stay in the measurement.",
    "D": "The edge-trimmed lung (as above, one-voxel boundary erosion) minus the segmented airway wall, pulmonary arteries and veins "
         "(and trachea / aorta / heart). Smaller vessels and airways that the segmentation did not find stay in the measurement.",
}
ROI_SPEC = {"colour": "#ffff00", "padding_below_hu": -1500}
METHOD_DEF = {
    "A": "Every voxel of the five segmented lobes. Nothing removed.",
    "B": "The frozen research method: the lung mask shrunk by one voxel at its outer boundary (removes the partial-volume edge against chest wall, mediastinum and fissure surfaces), minus the airway lumen widened by one voxel.",
    "C": "The lung mask minus the segmented airway lumen, airway wall, pulmonary arteries and pulmonary veins (and trachea / aorta / heart where they touch the lung). No edge erosion. Small vessels and airways that the segmentation did not find remain in the measurement.",
    "D": "Method B minus the segmented airway wall, pulmonary arteries and veins (and trachea / aorta / heart). Small vessels and airways that the segmentation did not find remain in the measurement.",
}
EXCLUDED_MATRIX = [  # structure, A, B, C, D  ('yes', 'no', 'part')
    ("Outer lung boundary (1 voxel)", "no", "yes", "no", "yes"),
    ("Airway lumen (segmented)", "no", "yes", "yes", "yes"),
    ("1-voxel ring around the airway lumen", "no", "yes", "no", "yes"),
    ("Airway wall (segmented)", "no", "part", "yes", "yes"),
    ("Pulmonary arteries (segmented)", "no", "no", "yes", "yes"),
    ("Pulmonary veins (segmented)", "no", "no", "yes", "yes"),
    ("Trachea / aorta / heart inside the lung mask", "no", "no", "yes", "yes"),
    ("Unsegmented small vessels and airways", "no", "no", "no", "no"),
]
OVERLAYS = [  # key, label, colour, group (main | qc | outline), default on (clinical), default on (qc)
    ("below950", "Below −950 HU (measured)", "#f59e0b", "main", True, True),
    ("parenchyma", "Measured parenchyma", "#22d3ee", "main", False, False),
    ("airways", "Airways (lumen + wall)", "#22c55e", "main", False, False),
    ("vessels", "Vessels (arteries + veins)", "#ef4444", "main", False, False),
    ("lung", "Lung outline", "#ffffff", "outline", False, True),
    ("lobes", "Lobe boundaries", "#facc15", "outline", False, True),
    ("arteries", "Pulmonary arteries", "#ef4444", "qc", False, True),
    ("veins", "Pulmonary veins", "#3b82f6", "qc", False, True),
    ("lumen", "Airway lumen", "#22c55e", "qc", False, True),
    ("wall", "Airway wall", "#a3e635", "qc", False, False),
    ("mediastinal", "Trachea / aorta / heart", "#a855f7", "qc", False, False),
    ("removed", "Not measured by this method", "#e879f9", "qc", False, False),
    ("removed950", "Not measured and below −950 HU", "#ff006e", "qc", False, False),
]
REMOVED_ROWS = [("erosion_ml", "Outer boundary (erosion)"), ("airway_ml", "Airway lumen / ring / wall"), ("vessel_ml", "Pulmonary arteries and veins"),
                ("mediastinal_ml", "Trachea / aorta / heart")]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def shuffle16(a: np.ndarray) -> bytes:
    b = np.ascontiguousarray(a).view(np.uint8).reshape(-1, 2)
    return np.concatenate([b[:, 0], b[:, 1]]).tobytes()


def unshuffle16(raw: bytes, dtype) -> np.ndarray:
    u = np.frombuffer(raw, np.uint8)
    n = u.size // 2
    o = np.empty(u.size, np.uint8)
    o[0::2], o[1::2] = u[:n], u[n:]
    return o.view(dtype)


def encode(arr_zyx: np.ndarray, zdelta: bool, shuffle: bool, level: int = 6) -> tuple[bytes, dict]:
    a = np.ascontiguousarray(arr_zyx)
    if zdelta:
        d = a.copy()
        d[1:] = a[1:] - a[:-1]          # int16 / uint16 wrap-around, undone exactly by the cumulative sum
        a = d
    raw = shuffle16(a) if shuffle else a.astype(a.dtype.newbyteorder("<"), copy=False).tobytes()
    return gzip.compress(raw, compresslevel=level, mtime=0), {"zdelta": zdelta, "shuffle": shuffle, "dtype": str(arr_zyx.dtype)}


def decode(blob: bytes, meta: dict, shape_zyx) -> np.ndarray:
    raw = gzip.decompress(blob)
    dt = np.dtype(meta["dtype"]).newbyteorder("<")
    a = unshuffle16(raw, dt) if meta["shuffle"] else np.frombuffer(raw, dt)
    a = a.reshape(shape_zyx).copy()
    if meta["zdelta"]:
        a = np.cumsum(a, axis=0, dtype=a.dtype)
    return a


def to_ras(img, arrays: dict) -> tuple[dict, np.ndarray]:
    HU.voxel_geometry(img.affine)                                   # refuses oblique / sheared grids
    ornt = nib.orientations.io_orientation(img.affine)
    out = {k: nib.orientations.apply_orientation(v, ornt) for k, v in arrays.items()}
    aff = img.affine @ nib.orientations.inv_ornt_aff(ornt, img.shape)
    if not np.allclose(aff[:3, :3], np.diag(np.diag(aff[:3, :3])), atol=1e-4) or np.any(np.diag(aff[:3, :3]) <= 0):
        raise ValueError("reoriented affine is not diagonal RAS+")
    return out, aff


def crop_box(lung: np.ndarray, spacing, margin_mm: float, full: bool) -> tuple[slice, ...]:
    if full:
        return tuple(slice(0, n) for n in lung.shape)
    nz = np.argwhere(lung)
    lo, hi = nz.min(0), nz.max(0) + 1
    m = np.ceil(margin_mm / np.asarray(spacing)).astype(int)
    return tuple(slice(max(0, int(a - k)), min(n, int(b + k))) for a, b, k, n in zip(lo, hi, m, lung.shape))


def method_counts(hu_c: np.ndarray, lab_c: np.ndarray) -> dict:
    lobe = lab_c >> 7
    inl = lobe > 0
    code = (lab_c & 127).astype(np.uint8)
    out = {}
    for m, ops in C.METHOD_SETS.items():
        k = inl & ((code & C.mask_of(ops)) == 0)
        out[m] = {"voxels": int(k.sum()), "below950": int((hu_c[k] < -950).sum()),
                  "lobes": {i: (int((k & (lobe == i)).sum()), int((k & (lobe == i) & (hu_c < -950)).sum())) for i in range(1, 6)}}
    return out


def measurements(rec: dict) -> dict:
    out = {}
    for m in M.METHODS:
        out[m] = {}
        for r, v in rec["methods"][m].items():
            out[m][r] = {"volume_ml": v["volume_ml"], "laa950": v["laa_pct"]["-950"], "lav950_ml": v["lav_ml"]["-950"], "perc15_hu": v["perc15_hu"],
                         "mean_hu": v["mean_hu"], "median_hu": v["median_hu"], "segmented_volume_ml": v["segmented_volume_ml"], "removed_ml": v["removed_ml"],
                         "erosion_ml": v["erosion_ml"], "airway_ml": v["airway_ml"], "vessel_ml": v["vessel_ml"], "mediastinal_ml": v["mediastinal_ml"]}
    return out


def regions_v115(hu_c: np.ndarray, lab_c: np.ndarray, rec: dict, edges: np.ndarray) -> tuple[dict, dict, dict]:
    """All values of the ten regions for methods A-D from the page's own (cropped, lossless) voxels, with the frozen statistics
    (densitometry._stats). Whole lung and lobes must equal the run in every field (same definitions, same voxels); combined regions
    are measured from their own voxels and checked against exact sums of the run's lobe counts. Stops on any difference."""
    vml = float(rec["voxel_ml"])
    lobe = (lab_c >> 7).astype(np.uint8)
    code = (lab_c & 127).astype(np.uint8)
    meas, hists, log = {}, {}, {"lobes_equal_run": True, "combined_checks": []}
    run_keys = {"voxels": "voxels", "volume_ml": "volume_ml", "mean_hu": "mean_hu", "median_hu": "median_hu", "sd_hu": "sd_hu", "perc15_hu": "perc15_hu",
                "n_below_950": "n_below_950", "n_below_910": "n_below_910", "laa950_le": "laa950_le_pct", "segmented_volume_ml": "segmented_volume_ml",
                "removed_ml": "removed_ml", "erosion_ml": "erosion_ml", "airway_ml": "airway_ml", "vessel_ml": "vessel_ml", "mediastinal_ml": "mediastinal_ml"}
    parts = ("segmented", "removed", "erosion", "airway", "vessel", "mediastinal")
    for m, ops in C.METHOD_SETS.items():
        keep = (lobe > 0) & ((code & C.mask_of(ops)) == 0)
        vals, ids = hu_c[keep], lobe[keep]
        R = rec["methods"][m]
        meas[m], hists[m] = {}, {}
        for reg in ["lung"] + list(M.LOBES) + [r for r in REGIONS if r != "lung" and r not in M.LOBES]:   # lobes before the combined regions
            ln = REGION_LOBES[reg]
            v = vals if reg == "lung" else vals[np.isin(ids, [M.LOBES.index(x) + 1 for x in ln])]
            s = DEN._stats(v, vml, (-950, -910))
            vox = {p: sum(int(R[x][f"{p}_voxels"]) for x in ln) for p in parts}
            row = {"voxels": s["voxels"], "volume_ml": s["volume_ml"], "laa950": s["laa_pct"]["-950"], "laa950_le": s["laa950_le_pct"],
                   "lav950_ml": s["lav_ml"]["-950"], "laa910": s["laa_pct"]["-910"], "lav910_ml": s["lav_ml"]["-910"], "mean_hu": s["mean_hu"],
                   "median_hu": s["median_hu"], "sd_hu": s["sd_hu"], "perc15_hu": s["perc15_hu"], "n_below_950": int((v < -950).sum()),
                   "n_below_910": int((v < -910).sum())}
            row["segmented_volume_ml"] = round(vox["segmented"] * vml, 2)
            for p in parts[1:]:
                row[f"{p}_ml"] = round(vox[p] * vml, 2)
            h, _ = np.histogram(v, bins=edges)
            hh = {"counts": h.astype(int).tolist(), "below_first_edge": int((v < edges[0]).sum()), "above_last_edge": int((v > edges[-1]).sum())}
            if sum(hh["counts"]) + hh["below_first_edge"] + hh["above_last_edge"] != row["voxels"]:
                raise RuntimeError(f"histogram {m} {reg} does not add up")
            if reg == "lung" or reg in M.LOBES:      # identical to the run, every field
                ref = R[reg]
                diff = {k: (row[k], ref[rk]) for k, rk in run_keys.items() if row[k] != ref[rk]}
                diff.update({k: (row[k], ref[a][b]) for k, a, b in (("laa950", "laa_pct", "-950"), ("laa910", "laa_pct", "-910"),
                                                                    ("lav950_ml", "lav_ml", "-950"), ("lav910_ml", "lav_ml", "-910")) if row[k] != ref[a][b]})
                if diff:
                    raise RuntimeError(f"method {m} {reg}: page voxels differ from the run: {diff}")
            if reg != "lung" and reg not in M.LOBES:  # combined region: exact sums of the run's lobes
                lob = [R[x] for x in ln]
                n = sum(x["voxels"] for x in lob)
                wmean = sum(x["voxels"] * x["mean_hu"] for x in lob) / n if n else None
                lh = [hists[m][x] for x in ln]
                ck = {"method": m, "region": reg, "voxels_equal_sum": row["voxels"] == n,
                      "below950_equal_sum": row["n_below_950"] == sum(x["n_below_950"] for x in lob),
                      "below910_equal_sum": row["n_below_910"] == sum(x["n_below_910"] for x in lob),
                      "volume_equal": row["volume_ml"] == round(n * vml, 2),
                      "mean_within_rounding_of_weighted_lobe_means": wmean is None or abs(row["mean_hu"] - wmean) <= 0.0101,   # lobe means and combined mean each rounded to 0.01
                      "histogram_equal_sum_of_lobes": all(hh["counts"][i] == sum(x["counts"][i] for x in lh) for i in range(len(hh["counts"])))
                      and hh["below_first_edge"] == sum(x["below_first_edge"] for x in lh) and hh["above_last_edge"] == sum(x["above_last_edge"] for x in lh),
                      "perc15_between_lobe_extremes": n == 0 or min(x["perc15_hu"] for x in lob if x["voxels"]) - 1e-9 <= row["perc15_hu"] <= max(x["perc15_hu"] for x in lob if x["voxels"]) + 1e-9,
                      "median_between_lobe_extremes": n == 0 or min(x["median_hu"] for x in lob if x["voxels"]) - 1e-9 <= row["median_hu"] <= max(x["median_hu"] for x in lob if x["voxels"]) + 1e-9}
                if not all(v_ for k_, v_ in ck.items() if k_ not in ("method", "region")):
                    raise RuntimeError(f"combined region check failed: {ck}")
                log["combined_checks"].append(ck)
            meas[m][reg] = row
            hists[m][reg] = hh
        meas[m] = {r: meas[m][r] for r in REGIONS}
        hists[m] = {r: hists[m][r] for r in REGIONS}
    return meas, hists, log


_CTRATE = {}


def ctrate_meta(case: str) -> dict:
    """The scan's row of the CT-RATE validation metadata (already on disk; read only)."""
    if not _CTRATE:
        snap = next((ROOT / "data/raw/ct_rate/hf_cache").glob("datasets--ibrahimhamamci--CT-RATE/snapshots/*/dataset"))
        for r in csv.DictReader(open(snap / "metadata/validation_metadata.csv", encoding="utf-8")):
            _CTRATE[r["VolumeName"].replace(".nii.gz", "")] = r
    return _CTRATE.get(case, {})


def scan_info_v115(code: str, case: str, rec: dict, sp_ras) -> list:
    """[label, value or None, source / definition]: recorded metadata only, nothing inferred. None = not available (shown as such)."""
    m = ctrate_meta(case)

    def g(k):
        v = (m.get(k) or "").strip()
        return None if v.lower() in ("", "nan", "none", "null") else v

    def num(k, fmt, unit):
        v = g(k)
        try:
            return (fmt.format(float(v)) + unit) if v is not None else None
        except ValueError:
            return v
    src = "CT-RATE scan metadata (as recorded)"
    nr = "not recorded in the source metadata"
    rows = [["Scanner manufacturer", g("Manufacturer"), src if g("Manufacturer") else nr],
            ["Scanner model", g("ManufacturerModelName"), src if g("ManufacturerModelName") else nr],
            ["Reconstruction kernel", g("ConvolutionKernel"), src if g("ConvolutionKernel") else nr],
            ["Kernel group (soft / sharp)", (rec.get("meta") or {}).get("kernel_class"), "project rule applied to the kernel name (configs/parenchyma_feasibility_v1.json); not a scanner field"],
            ["Slice thickness", None, nr + " (the image spacing below is not the slice thickness)"],
            ["Slice spacing (head-foot)", f"{sp_ras[2]:.3g} mm", "stored image grid" + (f"; source metadata ZSpacing {g('ZSpacing')}" if g("ZSpacing") else "")],
            ["Pixel spacing", f"{sp_ras[0]:.4g} x {sp_ras[1]:.4g} mm", "stored image grid" + (f"; source metadata XYSpacing {g('XYSpacing')}" if g("XYSpacing") else "")],
            ["Contrast", None, nr + "; not inferred from the image"],
            ["CTDIvol", num("CTDIvol", "{:.2f}", " mGy"), src if g("CTDIvol") else nr],
            ["Tube voltage (kVp)", None, nr],
            ["Tube current", num("XRayTubeCurrent", "{:.0f}", " mA"), src if g("XRayTubeCurrent") else nr],
            ["Exposure", num("Exposure", "{:.0f}", " mAs"), src if g("Exposure") else nr],
            ["Exposure modulation", g("ExposureModulationType"), src if g("ExposureModulationType") else nr],
            ["Reconstruction diameter", num("ReconstructionDiameter", "{:.0f}", " mm"), src if g("ReconstructionDiameter") else nr],
            ["Reconstruction algorithm (iterative / filtered back projection)", None, nr]]
    noise = []
    q = ROOT / "runs/PV3_viewer_quality_20261225_134512/quality.json"
    if q.exists():
        z = (json.loads(q.read_text(encoding="utf-8"))["scans"].get(code) or {}).get("noise_sd_hu_aorta")
        if z and isinstance(z.get("native"), (int, float)):
            noise.append([f"{z['native']:.1f} HU", "SD of native HU inside the aorta mask eroded by 2 voxels (blood); real variation in the blood adds to it, "
                          "so it is an upper bound on noise. Source: runs/PV3_viewer_quality_20261225_134512 (docs/parenchyma/22)"])
    for f in sorted(ROOT.glob(f"runs/EM1_quant_*/scans/{case}.json"))[-1:]:
        a = (json.loads(f.read_text(encoding="utf-8")).get("acquisition") or {}).get("noise_sd_hu")
        if isinstance(a, (int, float)):
            noise.append([f"{a:.1f} HU", f"robust SD (1.4826 x median absolute deviation) of native HU in the aorta mask eroded by 3 voxels. Source: {f.parent.parent.name}"])
    if noise:
        for i, (v, d) in enumerate(noise):
            rows.append(["Image noise" + (f" ({i + 1})" if len(noise) > 1 else ""), v, d])
    else:
        rows.append(["Image noise", None, "no noise measurement exists for this scan; none was computed for this page"])
    return rows


TB_V110 = ' <div class="tb">\n  <div class="grp"><label class="lab">View</label><button class="b" id="bv_ax">Axial</button><button class="b" id="bv_co">Coronal</button><button class="b" id="bv_sa">Sagittal</button><button class="b" id="bv_3">3 views</button></div>\n  <div class="grp"><label class="lab">Zoom</label><button class="b big" id="bZout" title="Zoom out (−)">− Zoom out</button><button class="b big" id="bZin" title="Zoom in (+)">+ Zoom in</button><button class="b" id="bFit" title="Fit to window (0)">Fit</button><button class="b" id="b11" title="One screen pixel per voxel">1:1</button></div>\n  <div class="grp"><button class="b" id="bFull" title="Full screen (F)">⛶<span class="lng"> Full screen</span></button><button class="b exit" id="bExit">✕ Exit full screen</button><button class="b" id="bPanel">Hide measurements</button></div>\n  <div class="grp"><label class="lab">Window</label><button class="b" id="bw_lung">Lung</button><button class="b" id="bw_mediastinum">Mediastinum</button></div>\n  <div class="grp"><label class="lab">Method</label><button class="b" id="bm_A">A</button><button class="b" id="bm_B">B</button><button class="b" id="bm_C">C</button><button class="b" id="bm_D">D</button></div>\n </div>\n <div class="toolbarovl"><div class="ovl" id="ovmain"></div>\n  <details {QC_OPEN}><summary>More outlines (segmentation check)</summary><div class="ovl" id="ovqc"></div></details>\n  <label class="lab">Opacity <input type="range" id="opac" min="10" max="90" value="55"></label>\n  <label class="lab">Image <input type="range" id="slice" min="0" max="1" value="0" style="width:40%"></label></div>\n <div id="vstat">Loading…</div>\n <div id="views"></div>\n <div id="status"></div>\n'
TB_V111 = ' <div class="tb">\n  <div class="grp"><label class="lab">View</label><button class="b" id="bv_ax">Axial</button><button class="b" id="bv_co">Coronal</button><button class="b" id="bv_sa">Sagittal</button><button class="b" id="bv_3">3 views</button></div>\n  <div class="grp"><label class="lab">Zoom</label><button class="b big" id="bZout" title="Zoom out (−)">− Zoom out</button><button class="b big" id="bZin" title="Zoom in (+)">+ Zoom in</button><button class="b" id="bFit" title="Largest image that fits, physical proportions kept (0)">Fit</button><button class="b" id="b11" title="One CT pixel per screen (device) pixel">1:1</button></div>\n  <div class="grp"><button class="b" id="bFull" title="Full screen (F)">⛶<span class="lng"> Full screen</span></button><button class="b exit" id="bExit">✕ Exit full screen</button><button class="b" id="bPanel">Hide measurements</button></div>\n  <div class="grp"><label class="lab">Method</label><button class="b" id="bm_A">A</button><button class="b" id="bm_B">B</button><button class="b" id="bm_C">C</button><button class="b" id="bm_D">D</button></div>\n  <div class="grp"><label class="lab">Window</label><button class="b" id="bw_lung">Lung</button><button class="b" id="bw_mediastinum">Mediastinum</button><label class="lab">L <input type="number" id="wl_l" step="10"></label><label class="lab">W <input type="number" id="wl_w" min="1" step="10"></label></div>\n  <div class="grp"><label class="lab" title="Display only: measurements always use the native images">Image</label><button class="b" data-slab="0" title="The stored images">Native</button><button class="b" data-slab="2.5" title="Mean of neighbouring native images, display only">2.5 mm</button><button class="b" data-slab="3" title="Mean of neighbouring native images, display only">3 mm</button><button class="b" data-slab="5" title="Mean of neighbouring native images, display only">5 mm</button><button class="b" id="bSmooth" title="On: the enlarged or reduced image is smoothed by the browser. Off: every CT pixel is a sharp square">Smooth display: on</button><button class="b" id="bReset" title="Native images, smoothing on, lung window, fit (R)">Reset display</button></div>\n </div>\n <div class="toolbarovl" id="ovwrap"><div class="ovl" id="ovmain"></div>\n  <details {QC_OPEN}><summary>More outlines (segmentation check)</summary><div class="ovl" id="ovqc"></div></details>\n  <label class="lab">Opacity <input type="range" id="opac" min="10" max="90" value="55"></label><span id="ovnote"></span></div>\n <div id="vstat">Loading…</div>\n <div id="views"></div>\n <div id="srow"><input type="range" id="slice" min="0" max="1" value="0" title="Image"><div id="status"></div></div>\n'


def page_html(code: str, mode: str, data: dict, ct_b64: str, ct_meta: dict, lab_b64: str, lab_meta: dict, ver: str = FORMAT_VERSION) -> str:
    AS = ASSETS[ver]
    qc = mode == "qc"
    mtx = "".join(f"<tr><td>{H.escape(s)}</td>" + "".join(f"<td class='{x}'>{ {'yes': '✓', 'no': '–', 'part': 'partly'}[x] }</td>" for x in row) + "</tr>"
                  for s, *row in EXCLUDED_MATRIX)
    crop_txt = (f"Image shown: the lungs plus a {data['crop']['margin_mm']:.0f} mm margin "
                f"({data['crop']['extent_mm'][0]:.0f} × {data['crop']['extent_mm'][1]:.0f} × {data['crop']['extent_mm'][2]:.0f} mm of the scan). "
                if data["crop"]["mode"] == "lung" else "Image shown: the full scanned field. ")
    lobe_opts = "".join(f"<option value='{r}'>{'Whole lung' if r == 'lung' else r}</option>" for r in ["lung"] + list(M.LOBES))
    title = "Segmentation QC (study team)" if qc else "Quantitative lung parenchyma viewer"
    if ver == "v1.15":
        return page_html_v115(code, mode, data, ct_b64, ct_meta, lab_b64, lab_meta, crop_txt, title, qc)
    if ver in ("v1.13", "v1.14"):
        return page_html_v113(code, mode, data, ct_b64, ct_meta, lab_b64, lab_meta, crop_txt, lobe_opts, title, qc, ver)
    TOOLBAR = (TB_V110 if ver == "v1.10" else TB_V111).replace("{QC_OPEN}", "open" if qc else "")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="page-type" content="{PAGE_TYPE}"><meta name="format-version" content="{ver}">
<title>ThoraxCheck — {H.escape(title)} — {H.escape(code)}</title>
<style>{AS.CSS}</style></head>
<body>
<div id="top"><h1>ThoraxCheck — {H.escape(title)}</h1><span class="badge">{H.escape(code)}</span>
<span class="badge{' qc' if qc else ''}">{'study-team QC page' if qc else 'research use only — not a diagnosis'}</span><span class="sp"></span>
<span class="badge">CT-RATE development scan</span></div>
<div id="app">
<section id="vwrap">
{TOOLBAR}</section>
<aside id="panel">
 <h2>Measurement method</h2>
 <div class="methods"><button id="pm_A" onclick="__pv.setMethod('A')">A</button><button id="pm_B" onclick="__pv.setMethod('B')">B</button><button id="pm_C" onclick="__pv.setMethod('C')">C</button><button id="pm_D" onclick="__pv.setMethod('D')">D</button></div>
 <div class="mdef" id="mdef"></div>
 <details><summary>What each method leaves out</summary><table class="t"><tr><th>Structure</th><th>A</th><th>B</th><th>C</th><th>D</th></tr>{mtx}</table>
 <div class="note">Structures are removed only where a segmentation mask (or the frozen edge erosion) marks them. No voxel is removed because of its HU value. Vessel and airway masks are automatic and not complete.</div></details>
 <h2>Measurements (whole lung and lobes)</h2>
 <table class="t" id="mtab"></table>
 <div class="crit" id="crit"></div>
 <details><summary>Compare methods A–D</summary><table class="t" id="cmp"></table></details>
 <details><summary>Not measured, by reason</summary><table class="t" id="removed"></table></details>
 <h2>HU histogram <select id="hreg">{lobe_opts}</select></h2>
 <canvas id="hist"></canvas><div id="htip"></div><div class="note" id="hnote"></div>
 <h2>About these numbers</h2>
 <div class="note">All measurements use every voxel of the native CT volume inside the method's mask (no sampling, no resampling, HU as stored).
 LAA-950 = share of measured voxels with HU strictly below −950. LAV-950 = their volume. Perc15 = 15th percentile of measured HU.
 {H.escape(crop_txt)}Measurements come from the full volume, not from the displayed region. Masks: TotalSegmentator 2.18.0 (saved).
 3D rendering is not included in this page type. Research values only; low attenuation is not a diagnosis of emphysema.
 Source run: {H.escape(data['run_id'])}; build {H.escape(data['build'])}.</div>
</aside>
</div>
<script type="application/json" id="pvdata">{json.dumps(data, separators=(',', ':'))}</script>
<script type="application/octet-stream" id="ct" data-meta='{json.dumps(ct_meta)}'>{ct_b64}</script>
<script type="application/octet-stream" id="lab" data-meta='{json.dumps(lab_meta)}'>{lab_b64}</script>
<script>{AS.JS}</script>
</body></html>
"""

TB_V113 = (TB_V111
           .replace('<div class="grp"><label class="lab">Method</label><button class="b" id="bm_A">A</button><button class="b" id="bm_B">B</button><button class="b" id="bm_C">C</button><button class="b" id="bm_D">D</button></div>',
                    '<div class="grp"><label class="lab">Measured lung</label>' + "".join(
                        f'<button class="b" id="bm_{m}" title="Method {m}: {H.escape(METHOD_NAME[m])}">{H.escape(METHOD_NAME[m])}</button>' for m in "ABCD") + '</div>')
           .replace('<button class="b" id="bReset" title="Native images, smoothing on, lung window, fit (R)">Reset display</button></div>',
                    '<button class="b" id="bReset" title="This page\'s default display (R)">Reset display</button></div>\n'
                    '  <div class="grp"><button class="b roi" id="bRoi" title="Draw a circle on the image to measure the native HU inside it (switches to native images)">◯ <span class="lng">Measure </span>ROI</button>'
                    '<button class="b" id="bRoiClr" title="Remove the circle (Delete)">Clear ROI</button><button class="b" id="bRoiExit" title="Back to moving the image and choosing points (Esc)">Exit measurement mode</button></div>'))


_SLAB_V111 = ('<div class="grp"><label class="lab" title="Display only: measurements always use the native images">Image</label><button class="b" data-slab="0" title="The stored images">Native</button>'
             '<button class="b" data-slab="2.5" title="Mean of neighbouring native images, display only">2.5 mm</button><button class="b" data-slab="3" title="Mean of neighbouring native images, display only">3 mm</button>'
             '<button class="b" data-slab="5" title="Mean of neighbouring native images, display only">5 mm</button>')
TB_V114 = TB_V113.replace(_SLAB_V111,
    '<div class="grp"><label class="lab" title="Display only: measurements always use the native HU of the stored images">Display</label>'
    '<button class="b" data-slab="0" title="The stored images">Native slice</button>'
    '<button class="b" data-slab="2.5" title="Mean of neighbouring native images, about 2.5 mm; display only">Average 2.5 mm</button>'
    '<button class="b" data-slab="3" title="Mean of neighbouring native images, about 3 mm; display only">Average 3 mm</button>'
    '<button class="b" data-slab="5" title="Mean of neighbouring native images, about 5 mm; display only">Average 5 mm</button>'
    '<button class="b" data-slab="10" data-proj="mip" title="Maximum intensity projection: the highest HU through about 10 mm (shows vessels); display only">MIP 10 mm</button>'
    '<button class="b" data-slab="10" data-proj="minip" title="Minimum intensity projection: the lowest HU through about 10 mm (shows low-attenuation areas and airways); display only">MinIP 10 mm</button>')


def page_html_v113(code, mode, data, ct_b64, ct_meta, lab_b64, lab_meta, crop_txt, lobe_opts, title, qc, ver="v1.13") -> str:
    AS = ASSETS[ver]
    tb = TB_V113 if ver == "v1.13" else TB_V114
    if TB_V113 == TB_V111 or TB_V114 == TB_V113:
        raise RuntimeError("toolbar replacement failed")
    hdr = "".join(f"<th title='{H.escape(METHOD_NAME[m])}'>{m}</th>" for m in "ABCD")
    mtx = "".join(f"<tr><td>{H.escape(s)}</td>" + "".join(f"<td class='{x}'>{ {'yes': '✓', 'no': '–', 'part': 'partly'}[x] }</td>" for x in row) + "</tr>"
                  for s, *row in EXCLUDED_MATRIX)
    legend = "; ".join(f"{m} = {H.escape(METHOD_NAME[m])}" for m in "ABCD")
    btns = "".join(f'<button id="pm_{m}" onclick="__pv.setMethod(\'{m}\')">{H.escape(METHOD_NAME[m])}<small>method {m}</small></button>' for m in "ABCD")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="page-type" content="{PAGE_TYPE}"><meta name="format-version" content="{ver}">
<title>ThoraxCheck — {H.escape(title)} — {H.escape(code)}</title>
<style>{AS.CSS}</style></head>
<body>
<div id="top"><h1>ThoraxCheck — {H.escape(title)}</h1><span class="badge">{H.escape(code)}</span>
<span class="badge{' qc' if qc else ''}">{'study-team QC page' if qc else 'research use only — not a diagnosis'}</span><span class="sp"></span>
<span class="badge">CT-RATE development scan</span></div>
<div id="app">
<section id="vwrap">
{tb.replace("{QC_OPEN}", "open" if qc else "")}</section>
<aside id="panel">
 <div class="head" id="headline"></div>
 <h2>Which lung is measured</h2>
 <div class="methods">{btns}</div>
 <div class="mdef" id="mdef"></div>
 <div class="note">Only vessels and airways that the automatic segmentation found are removed (methods C and D). Smaller vessels and airways
 stay in every measurement: no method removes all pulmonary vessels or airways. No voxel is removed because of its HU value.</div>
 <details><summary>What each method leaves out</summary><table class="t"><tr><th>Structure</th>{hdr}</tr>{mtx}</table>
 <div class="note">{legend}. Vessel and airway masks are automatic and not complete.</div></details>
 <h2>Whole lung and lobes (detailed)</h2>
 <table class="t" id="mtab"></table>
 <div class="crit" id="crit"></div>
 <details><summary>Compare the four measurements</summary><table class="t" id="cmp"></table></details>
 <details><summary>Not measured, by reason</summary><table class="t" id="removed"></table></details>
 <h2>HU histogram <select id="hreg">{lobe_opts}</select></h2>
 <canvas id="hist"></canvas><div id="htip"></div><div class="note" id="hnote"></div>
 <h2>About these numbers</h2>
 <div class="note">All measurements use every voxel of the native CT volume inside the method's mask (no sampling, no resampling, HU as stored).
 LAA-950 = share of measured voxels with HU strictly below −950. LAV-950 = their volume. Perc15 = 15th percentile of measured HU.
 {H.escape(crop_txt)}Measurements come from the full volume, not from the displayed region. {'Averages, MIP and MinIP projections and smoothing change the picture only; no measurement, mask or LAA-950 uses them.' if ver == 'v1.14' else 'Display thickness and smoothing change the picture only.'}
 An ROI gives local values on one image and changes no number in this panel. Masks: TotalSegmentator 2.18.0 (saved).
 3D rendering is not included in this page type. Research values only; low attenuation is not a diagnosis of emphysema.
 Source run: {H.escape(data['run_id'])}; build {H.escape(data['build'])}.</div>
</aside>
</div>
<script type="application/json" id="pvdata">{json.dumps(data, separators=(',', ':'))}</script>
<script type="application/octet-stream" id="ct" data-meta='{json.dumps(ct_meta)}'>{ct_b64}</script>
<script type="application/octet-stream" id="lab" data-meta='{json.dumps(lab_meta)}'>{lab_b64}</script>
<script>{AS.JS}</script>
</body></html>
"""


DISPLAY_V115 = [("0:mean", "Native slice", "The stored images"),
                ("2.5:mean", "Average 2.5 mm", "Mean of neighbouring native images, about 2.5 mm; display only"),
                ("3:mean", "Average 3 mm", "Mean of neighbouring native images, about 3 mm; display only"),
                ("5:mean", "Average 5 mm", "Mean of neighbouring native images, about 5 mm; display only"),
                ("10:mip", "MIP 10 mm", "Maximum intensity projection: the highest HU through about 10 mm (shows vessels); display only"),
                ("10:minip", "MinIP 10 mm", "Minimum intensity projection: the lowest HU through about 10 mm (shows low-attenuation areas and airways); display only")]
TB_V115 = (
    ' <div class="tb" id="tb">\n'
    '  <div class="grp" role="group" aria-label="View"><span class="gl">View</span><button class="b" id="bv_ax" title="Axial (A)">Axial</button>'
    '<button class="b" id="bv_co" title="Coronal (C)">Coronal</button><button class="b" id="bv_sa" title="Sagittal (S)">Sagittal</button>'
    '<button class="b" id="bv_3" title="Axial, coronal and sagittal side by side, linked by the cross-hair">3 views</button></div>\n'
    '  <div class="grp" role="group" aria-label="Display"><span class="gl">Display</span><select id="dsel" title="Display only: measurements always use the native HU of the stored images">'
    + "".join(f'<option value="{v}" title="{H.escape(t)}">{H.escape(n)}</option>' for v, n, t in DISPLAY_V115) + '</select>'
    '<button class="b" id="bSmooth" title="On: the enlarged or reduced image is smoothed by the browser. Off: every CT pixel is a sharp square">Smooth: on</button></div>\n'
    '  <div class="grp" role="group" aria-label="Window"><span class="gl">Window</span><button class="b" id="bw_lung" title="Lung window (level −600, width 1500)">Lung</button>'
    '<button class="b" id="bw_mediastinum" title="Mediastinal window (level 50, width 350)">Mediastinum</button>'
    '<label class="lab" title="Window level (HU)">L <input type="number" id="wl_l" step="10"></label><label class="lab" title="Window width (HU)">W <input type="number" id="wl_w" min="1" step="10"></label></div>\n'
    '  <div class="grp" role="group" aria-label="Zoom"><span class="gl">Zoom</span><button class="b big" id="bZout" title="Zoom out (−)">−</button>'
    '<button class="b big" id="bZin" title="Zoom in (+)">+</button><button class="b" id="bFit" title="Largest image that fits, physical proportions kept (0)">Fit</button>'
    '<button class="b" id="b11" title="One CT pixel per screen (device) pixel">1:1</button><button class="b" id="bReset" title="This page\'s default display (R)">Reset</button></div>\n'
    '  <div class="grp" role="group" aria-label="Measurement tools"><span class="gl">Tools</span>'
    '<button class="b roi" id="bRoi" title="Draw a circle on the image to measure the native HU inside it (switches to native images)">◯ <span class="lng">Measure </span>ROI</button>'
    '<button class="b" id="bRoiClr" title="Remove the circle (Delete)">Clear ROI</button><button class="b" id="bRoiExit" title="Back to moving the image and choosing points (Esc)">Exit ROI</button>'
    '<button class="b" id="bCross" title="Show or hide the cross-hair (X)">✛ Cross-hair</button></div>\n'
    '  <div class="grp" role="group" aria-label="Overlays"><span class="gl">Overlays</span><details class="pop" id="ovpop"><summary class="b" id="bOv" title="Choose outlines and overlays">Outlines ▾</summary>'
    '<div class="popc" id="ovwrap"><div class="ovl" id="ovmain"></div><details {QC_OPEN}><summary>More outlines (segmentation check)</summary><div class="ovl" id="ovqc"></div></details>'
    '<label class="lab">Opacity <input type="range" id="opac" min="10" max="90" value="55"></label><div id="ovnote"></div></div></details>'
    '<button class="b" id="bClear" title="Hide every outline, the −950 HU overlay and the region highlight">Clear <span class="lng">all </span>overlays</button></div>\n'
    '  <div class="grp" role="group" aria-label="Screen"><button class="b" id="bFull" title="Full screen (F)">⛶<span class="lng"> Full screen</span></button><button class="b exit" id="bExit">✕ Exit full screen</button>'
    '<button class="b" id="bPanel">Hide measurements</button></div>\n'
    ' </div>\n'
    ' <div id="vstat"><span id="vtxt">Loading the page…</span><div id="pbar"><i></i></div></div>\n'
    ' <div id="views"></div>\n'
    ' <div id="srow"><button class="b" id="sPrev" title="Previous image (↑)">◀</button><input type="range" id="slice" min="0" max="1" value="0" title="Image">'
    '<button class="b" id="sNext" title="Next image (↓)">▶</button><span id="snum"></span></div>\n'
    ' <div id="status"></div>\n')


def page_html_v115(code, mode, data, ct_b64, ct_meta, lab_b64, lab_meta, crop_txt, title, qc) -> str:
    AS = ASSETS["v1.15"]
    hdr = "".join(f"<th title='{H.escape(METHOD_NAME[m])}'>{m}</th>" for m in "ABCD")
    mtx = "".join(f"<tr><td>{H.escape(s)}</td>" + "".join(f"<td class='{x}'>{ {'yes': '✓', 'no': '–', 'part': 'partly'}[x] }</td>" for x in row) + "</tr>"
                  for s, *row in EXCLUDED_MATRIX)
    legend = "; ".join(f"{m} = {H.escape(METHOD_NAME[m])}" for m in "ABCD")
    opts = "".join(f'<option value="{m}">{H.escape(METHOD_NAME[m])} (method {m})</option>' for m in "ABCD")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="page-type" content="{PAGE_TYPE}"><meta name="format-version" content="v1.15">
<title>ThoraxCheck — {H.escape(title)} — {H.escape(code)}</title>
<style>{AS.CSS}</style></head>
<body>
<div id="top"><h1>ThoraxCheck — {H.escape(title)}</h1><span class="badge">{H.escape(code)}</span>
<span class="badge{' qc' if qc else ''}">{'study-team QC page' if qc else 'research use only — not a diagnosis'}</span><span class="sp"></span>
<span class="badge">CT-RATE development scan</span></div>
<div id="app">
<section id="vwrap">
{TB_V115.replace("{QC_OPEN}", "open" if qc else "")}</section>
<div id="split" title="Drag to make the image or the measurements wider. Double-click: default (image 67 %)"></div>
<aside id="panel">
 <div class="ptools"><span>Text size</span><button id="tzDown" title="Smaller text in this panel">A−</button><span id="tzVal">100 %</span><button id="tzUp" title="Larger text in this panel">A+</button></div>
 <div class="head" id="headline"></div>
 <div class="msel"><label for="msel">Measured lung</label><select id="msel">{opts}</select></div>
 <details id="mdet"><summary>What this measurement includes</summary><div class="mdef" id="mdef"></div>
 <div class="note">Only vessels and airways that the automatic segmentation found are removed (methods C and D). Smaller vessels and airways
 stay in every measurement: no method removes all pulmonary vessels or airways. No voxel is removed because of its HU value.</div>
 <table class="t"><tr><th>Structure left out</th>{hdr}</tr>{mtx}</table>
 <div class="note">{legend}. Vessel and airway masks are automatic and not complete.</div></details>
 <div class="crit" id="crit"></div>
 <h2>Regions <button class="minibtn" id="bRegClr" title="Back to the whole lung; removes the highlight">Clear selection</button></h2>
 <div class="tw"><table class="t" id="mtab"></table></div>
 <div class="note" id="regnote"></div>
 <details id="rdet"><summary>All values: <span id="rdname"></span></summary><div class="tw"><table class="t kvt" id="rdtab"></table></div></details>
 <details id="hdet" open><summary>HU histogram: <span id="hname"></span></summary><canvas id="hist"></canvas><div id="htip"></div><div class="note" id="hnote"></div></details>
 <details id="cdet"><summary>Compare the four measurements</summary><div class="tw"><table class="t" id="cmp"></table></div></details>
 <details id="xdet"><summary>Not measured, by reason</summary><div class="tw"><table class="t" id="removed"></table></div></details>
 <details id="sdet"><summary>Scan information</summary><div class="tw"><table class="t kvt" id="scaninfo"></table></div>
 <div class="note">Recorded metadata only. Nothing is inferred from the image. "Not available" = not recorded in the source.
 These factors change the measured HU themselves; display smoothing and slabs do not correct them.</div></details>
 <details id="edet"><summary>Export</summary><button id="bCsv">Download measurements (CSV)</button>
 <div class="note">A local file, made in this browser: the ten regions for all four methods, the ROI values if a circle is drawn, the scan information,
 units and definitions. Research code only; no patient identifier, file name, image or pixel data. Nothing is sent anywhere.</div></details>
 <details id="adet"><summary>About these numbers</summary>
 <div class="note">All measurements use every voxel of the native CT volume inside the method's mask (no sampling, no resampling, HU as stored).
 LAA-950 = share of measured voxels with HU strictly below −950. LAV-950 = their volume. Perc15 = 15th percentile of measured HU.
 {H.escape(crop_txt)}Measurements come from the full volume, not from the displayed region. Averages, MIP and MinIP projections and smoothing change the picture only; no measurement, mask or LAA-950 uses them.
 An ROI gives local values on one image and changes no number in this panel. Masks: TotalSegmentator 2.18.0 (saved).
 3D rendering is not included in this page type. Research values only; low attenuation is not a diagnosis of emphysema.
 Source run: {H.escape(data['run_id'])}; build {H.escape(data['build'])}.</div></details>
</aside>
</div>
<script type="application/json" id="pvdata">{json.dumps(data, separators=(',', ':'))}</script>
<script type="application/octet-stream" id="ct" data-meta='{json.dumps(ct_meta)}'>{ct_b64}</script>
<script type="application/octet-stream" id="lab" data-meta='{json.dumps(lab_meta)}'>{lab_b64}</script>
<script>{AS.JS}</script>
</body></html>
"""


def build_one(run: Path, code: str, case: str, mode: str, crop: str, margin_mm: float, enc: str, out_dir: Path, ver: str = FORMAT_VERSION) -> dict:
    t0 = time.time()
    rec = json.loads((run / "cases" / f"{code}.json").read_text(encoding="utf-8"))
    cfg1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    seg = ROOT / "data/derived" / case / "segmentation"
    man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
    ct_path = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
    img = nib.load(str(ct_path))
    hu = HU.nifti_native_hu(img)
    if not np.issubdtype(hu.dtype, np.integer) or hu.min() < -32768 or hu.max() > 32767:
        raise ValueError("viewer stores int16 HU; this scan's HU are not int16-representable (measurements unaffected)")
    hu = hu.astype(np.int16, copy=False)

    def load(rel):
        m = nib.load(str(seg / f"{rel}.nii.gz"))
        if m.shape != img.shape or not np.allclose(m.affine, img.affine, atol=1e-3):
            raise ValueError(f"{rel} not on the CT grid")
        return np.asanyarray(m.dataobj) > 0
    lobes = {k: load(r) for k, r in cfg1["lobes"].items()}
    structs = {k: load(r) for k, r in cfg1["structures"].items()}
    idx, _ = M.lobe_index(lobes, hu.shape)
    code_v, _ = C.voxel_codes(idx, structs)
    lab = (idx.astype(np.uint16) << 7) | code_v.astype(np.uint16)
    del lobes, structs, code_v
    r, aff = to_ras(img, {"hu": hu, "lab": lab, "lung": idx > 0})
    sp = np.diag(aff[:3, :3])
    box = crop_box(r["lung"], sp, margin_mm, crop == "full")
    hu_c, lab_c = r["hu"][box], r["lab"][box]
    lung_total = int(r["lung"].sum())
    if int((lab_c >> 7 > 0).sum()) != lung_total:
        raise RuntimeError("crop lost lung voxels")
    # numbers recomputed from the CROPPED arrays must equal the run
    mc = method_counts(hu_c, lab_c)
    for m in M.METHODS:
        L = rec["methods"][m]["lung"]
        if mc[m]["voxels"] != L["voxels"] or mc[m]["below950"] != L["n_below_950"]:
            raise RuntimeError(f"method {m}: cropped arrays give {mc[m]} but the run has {L['voxels']} / {L['n_below_950']}")
        for i, ln in enumerate(M.LOBES, start=1):
            if mc[m]["lobes"][i] != (rec["methods"][m][ln]["voxels"], rec["methods"][m][ln]["n_below_950"]):
                raise RuntimeError(f"method {m} {ln}: crop differs from the run")
    off = np.array([s.start for s in box])
    aff_c = aff.copy()
    aff_c[:3, 3] = aff[:3, 3] + aff[:3, :3] @ off
    hu_zyx, lab_zyx = hu_c.transpose(2, 1, 0), lab_c.transpose(2, 1, 0)
    t_enc = time.time()
    if enc == "auto":       # both lossless; keep the smaller (z-delta helps smooth kernels, hurts noisy sharp kernels)
        cands = [encode(hu_zyx, zdelta=False, shuffle=True), encode(hu_zyx, zdelta=True, shuffle=True)]
        ct_blob, ct_meta = min(cands, key=lambda bm: len(bm[0]))
        del cands
    else:
        ct_blob, ct_meta = encode(hu_zyx, zdelta=(enc == "zds"), shuffle=(enc in ("zds", "s")))
    lab_blob, lab_meta = encode(lab_zyx, zdelta=False, shuffle=True)
    t_enc = time.time() - t_enc
    t_dec = time.time()
    ok_ct = np.array_equal(decode(ct_blob, ct_meta, hu_zyx.shape), hu_zyx)
    ok_lab = np.array_equal(decode(lab_blob, lab_meta, lab_zyx.shape), lab_zyx)
    t_dec = time.time() - t_dec
    if not (ok_ct and ok_lab):
        raise RuntimeError("lossless round trip failed")
    lc = np.argwhere(lab_c >> 7 > 0)
    cen = np.round(lc.mean(0)).astype(int).tolist()
    # histograms recomputed from the page's own voxels (np.histogram bins [e_i, e_i+1), last bin closed at +200 HU; outside counts
    # strictly below -1100 / above +200), checked to add up to the run's measured voxel count. Replaces the run's per-case histogram,
    # whose 'above_last_edge' double-counted voxels of exactly +200 HU (run note NOTE_histogram_edge.txt).
    edges = np.asarray(rec["histograms"]["edges_hu"])
    lobe_c, code_c = lab_c >> 7, (lab_c & 127).astype(np.uint8)
    hists = {}
    for m, ops in C.METHOD_SETS.items():
        keep = (lobe_c > 0) & ((code_c & C.mask_of(ops)) == 0)
        hists[m] = {}
        for reg in ["lung"] + list(M.LOBES):
            sel = keep if reg == "lung" else keep & (lobe_c == M.LOBES.index(reg) + 1)
            vv = hu_c[sel]
            h, _ = np.histogram(vv, bins=edges)
            hh = {"counts": h.astype(int).tolist(), "below_first_edge": int((vv < edges[0]).sum()), "above_last_edge": int((vv > edges[-1]).sum())}
            if sum(hh["counts"]) + hh["below_first_edge"] + hh["above_last_edge"] != rec["methods"][m][reg]["voxels"]:
                raise RuntimeError(f"histogram {m} {reg} does not add up to the measured voxels")
            hists[m][reg] = hh
    del lobe_c, code_c
    data = {"code": code, "mode": mode, "dims": [int(n) for n in hu_c.shape], "spacing_mm": [float(s) for s in sp],
            "affine_ras": aff_c.tolist(), "start_ijk": cen, "lobes": list(M.LOBES), "default_method": "B",
            "method_short": METHOD_SHORT, "method_definition": METHOD_DEF, "measurements": measurements(rec),
            "histograms": hists, "hist_edges": rec["histograms"]["edges_hu"], "criterion": cfg1["research_criterion"],
            "overlays": [[k, lab_, col, grp, (on_c if mode == "clinical" else on_q)] for k, lab_, col, grp, on_c, on_q in OVERLAYS],
            "removed_rows": REMOVED_ROWS, "run_id": run.name, "build": f"{PAGE_TYPE}/{enc}/{crop}",
            "crop": {"mode": crop, "margin_mm": margin_mm, "box_ras_index": [[s.start, s.stop] for s in box], "full_dims_ras": list(r["hu"].shape),
                     "extent_mm": [float((s.stop - s.start) * d) for s, d in zip(box, sp)],
                     "fraction_of_voxels": float(np.prod(hu_c.shape) / np.prod(r["hu"].shape))}}
    if ver in ("v1.13", "v1.14", "v1.15"):   # added only to v1.13+ pages, so a v1.12 rebuild stays byte-identical
        data["method_name"] = METHOD_NAME
        data["method_definition"] = METHOD_DEF_V113
        data["roi"] = ROI_SPEC
    region_log = None
    if ver == "v1.15":   # ten regions, every value, from the page's own voxels; lung and lobes must equal the run (regions_v115)
        t_reg = time.time()
        meas, hist10, region_log = regions_v115(hu_c, lab_c, rec, edges)
        for m in M.METHODS:
            for reg in ["lung"] + list(M.LOBES):
                if hist10[m][reg] != hists[m][reg]:
                    raise RuntimeError(f"histogram {m} {reg} differs from the v1.14 computation")
        region_log["seconds"] = round(time.time() - t_reg, 1)
        data["measurements"] = meas
        data["histograms"] = hist10
        data["regions"] = {"order": REGIONS, "short": REGION_SHORT, "name": REGION_NAME, "lobes": {r: list(v) for r, v in REGION_LOBES.items()},
                           "note": REGION_NOTE, "highlight_colour": HIGHLIGHT_COLOUR}
        data["export_fields"] = EXPORT_FIELDS
        data["scan_info"] = scan_info_v115(code, case, rec, sp)
        data["criterion"] = cfg1["research_criterion"]
    ct_b64, lab_b64 = base64.b64encode(ct_blob).decode(), base64.b64encode(lab_blob).decode()
    page = page_html(code, mode, data, ct_b64, ct_meta, lab_b64, lab_meta, ver)
    name = f"{code}_{mode}" + ("" if (crop, enc) == ("lung", "auto") else f"_{crop}_{enc}") + ".html"
    out = out_dir / name
    out.write_text(page, encoding="utf-8")
    pb = out.read_bytes()
    if case in pb.decode("utf-8", errors="ignore"):
        out.unlink()
        raise RuntimeError("scan id found in page")
    ck = [int(np.sum(hu_zyx.astype(np.int64) & 0xFFFF) % 2**32), int(np.sum(lab_zyx.astype(np.int64)) % 2**32)]
    return {"code": code, "page_version": ver, "mode": mode, "crop": crop, "encoding": enc, "margin_mm": margin_mm, "file": str(out.relative_to(ROOT)), "bytes": len(pb), "ct_encoding_used": ("zds" if ct_meta["zdelta"] else "s") if ct_meta["shuffle"] else "gzip",
            "sha256": sha(pb), "ct_gzip_bytes": len(ct_blob), "lab_gzip_bytes": len(lab_blob), "ct_raw_bytes": int(hu_zyx.nbytes),
            "full_volume_raw_bytes": int(r["hu"].nbytes), "dims": data["dims"], "full_dims": list(r["hu"].shape), "spacing_mm": data["spacing_mm"],
            "crop_fraction": data["crop"]["fraction_of_voxels"], "lossless_roundtrip": True, "numbers_equal_run": True,
            "python_encode_s": round(t_enc, 2), "python_decode_s": round(t_dec, 2), "checksum": ck, "build_s": round(time.time() - t0, 1),
            "start_ijk": cen, **({"regions_check": region_log} if region_log else {})}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--codes", nargs="+", required=True)
    ap.add_argument("--mode", choices=["clinical", "qc"], default="clinical")
    ap.add_argument("--crop", choices=["lung", "full"], default="lung")
    ap.add_argument("--margin-mm", type=float, default=20.0)
    ap.add_argument("--encoding", choices=["auto", "zds", "s", "gzip"], default="auto")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--page-version", choices=sorted(ASSETS), default=FORMAT_VERSION, help="earlier page versions use their frozen page code, unchanged")
    ap.add_argument("--ids-csv", type=Path, help="code -> case map (default: <run>/_study_team_only/reconciliation_with_ids.csv)")
    a = ap.parse_args()
    from parenchyma_phase2 import low_priority
    low_priority()
    run = a.run if a.run.is_absolute() else ROOT / a.run
    ids_csv = a.ids_csv or run / "_study_team_only/reconciliation_with_ids.csv"
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(ids_csv if ids_csv.is_absolute() else ROOT / ids_csv, encoding="utf-8"))}
    out_dir = a.out or ROOT / "runs" / f"PV1_parenchyma_viewer_{datetime.now():%Y%m%d_%H%M%S}"
    out_dir = out_dir if out_dir.is_absolute() else ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    man_p = out_dir / "build_manifest.json"

    def merge():   # one <page>.build.json per page (safe with parallel builders), merged into build_manifest.json
        pages = [json.loads(q.read_text(encoding="utf-8")) for q in sorted(out_dir.glob("*.build.json"))]
        man = {"page_type": PAGE_TYPE, "format_version": a.page_version, "run": str(run.relative_to(ROOT)),
               "note": "local pages; not sent; no scan id in any page", "pages": pages}
        man_p.write_text(json.dumps(man, indent=1), encoding="utf-8")
    for code in a.codes:
        info = build_one(run, code, ids[code], a.mode, a.crop, a.margin_mm, a.encoding, out_dir, a.page_version)
        info["built_utc"] = datetime.now(timezone.utc).isoformat()
        (out_dir / f"{Path(info['file']).stem}.build.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        merge()
        print(f"{info['file']}: {info['bytes'] / 1e6:.1f} MB (CT {info['ct_gzip_bytes'] / 1e6:.1f} MB gz, labels {info['lab_gzip_bytes'] / 1e6:.1f} MB gz; "
              f"crop {100 * info['crop_fraction']:.0f} % of voxels) {info['build_s']} s", flush=True)
    merge()
    return 0


if __name__ == "__main__":
    sys.exit(main())
