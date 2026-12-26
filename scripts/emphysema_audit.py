"""Technical audit of the emphysema quantitative engine on scans already measured by scripts/emphysema_quant.py.

Recomputes each check from the files on disk (CT, TotalSegmentator masks, QC record) and compares with the EM1 run's
stored values. Writes runs/EM2_audit_<label>_<time>/ (audit.json, audit_table.csv, run_manifest.json).

Checks (one row per scan per check, PASS / WARN / FAIL / NOT_CHECKED, with the measured numbers):
  hu_file_unchanged       CT sha256 equals the hash QC recorded after HU conversion
  hu_header_scaling       stored header has no further slope/intercept (or 1 / 0): values on disk are HU
  hu_air_anchor           median HU of air outside the body (connected to the in-plane border) within -1050..-950
  hu_blood_anchor         aorta median (QC contrast check) within 0..100 HU for a non-contrast scan
  hu_source_voxelwise     voxel-by-voxel comparison with the CT-RATE source file: NOT_CHECKED unless the source is on disk
  mask_grid               every mask on the CT grid (shape and affine within 1e-3) - _load raises otherwise
  mask_anatomy            right-lobe centroid right of left-lobe centroid (RAS x), upper lobes above lower lobes,
                          RML anterior to RLL, median lobe HU in -950..-600
  airway_exclusion        airway voxels inside the lung outline, their median HU (lumen air expected below -900),
                          LAA-950 with and without the airway step
  outside_air             lung-outline voxels that are air connected to outside the body
  lobar_aggregation       sum of lobe valid voxels = whole-lung valid voxels; whole-lung LAA = voxel-weighted lobe LAA
  denominator             whole-lung LAA uses valid voxels (eroded, airways removed) as denominator; removed share
  physical_volume         |det(affine)| = product of column norms (no shear) and = header zooms; lung mL recomputed
  clip_minus_1024         lung voxels at -1024 / -1023 / -1025 and below -1024: clipped floor vs padding
  padding_vs_low_hu       QC padding replacement recorded? padding-like -1024 voxels in lung?
  kernel_identification   QC reconstruction note vs metadata ConvolutionKernel (first entry) agree
  qiba_slice              inferred slice thickness and z spacing vs the 1.0 mm acquisition criterion (flag only)

Usage: .venv/Scripts/python.exe scripts/emphysema_audit.py --em1 runs/EM1_quant_pilot11_20261221_101538 --label pilot11
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lung_ct.agent.conditions import _load  # noqa: E402
from lung_ct.emphysema import densitometry as D  # noqa: E402
from lung_ct.emphysema import quality as Q  # noqa: E402
from emphysema_quant import LOBE_FILES, ctrate_tables, kernel_name, sha, slice_axis  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

SOFT = set(Q.SOFT_KERNELS)


def row(case, check, status, detail, **vals):
    return {"case": case, "check": check, "status": status, "detail": detail, "values": vals}


SOURCE_CACHES = [(CTRATE_DATASETS / "calib400/hf_cache"),
                 (CTRATE_DATASETS / "em_followup/hf_cache")]     # em_followup: fetch_emphysema_followup.bat (needs authorised access)


def source_voxelwise(cid: str, qc: dict, hu: np.ndarray) -> dict:
    """Compare the stored volume voxel by voxel with the CT-RATE source file, converted again with the fetch step's own
    convert() (scripts/ctrate_fetch.py). Only possible when the source is still on disk (calib400 keeps its downloads)."""
    pid, scan = "_".join(cid.split("_")[:2]), "_".join(cid.split("_")[:3])
    src = None
    for c in SOURCE_CACHES:
        src = next(c.glob(f"datasets--ibrahimhamamci--CT-RATE/snapshots/*/dataset/valid_fixed/{pid}/{scan}/{cid}.nii.gz"), None)
        if src:
            break
    if src is None:
        return row(cid, "hu_source_voxelwise", "NOT_CHECKED", "CT-RATE source file not on disk (only its sha256 is recorded); needs a re-download",
                   source_sha256=qc["ct"].get("source_sha256"))
    s = sha(src)
    if qc["ct"].get("source_sha256") and s != qc["ct"]["source_sha256"]:
        return row(cid, "hu_source_voxelwise", "WARN", "a cached source exists but its sha256 differs from the one QC recorded", cached_sha256=s,
                   qc_source_sha256=qc["ct"]["source_sha256"])
    import tempfile
    from ctrate_fetch import convert
    meta, _ = ctrate_tables()
    with tempfile.TemporaryDirectory(dir=str(ROOT / "runs")) as td:
        dst = Path(td) / f"{cid}.nii.gz"
        info = convert(src, dst, meta.get(cid))
        ref = np.asanyarray(nib.load(str(dst)).dataobj).astype(np.float32)
    same_shape = ref.shape == hu.shape
    diff = int((ref != hu).sum()) if same_shape else None
    ok = same_shape and diff == 0
    return row(cid, "hu_source_voxelwise", "PASS" if ok else "FAIL",
               "source file (sha256 equal to QC record) converted again with ctrate_fetch.convert and compared voxel by voxel with the stored volume",
               source=str(src).replace(chr(92), "/"), source_sha256=s, voxels_differing=diff, shapes=[list(ref.shape), list(hu.shape)],
               padding_replaced_on_reconversion=info.get("padding_replaced"), rescale_applied=info.get("rescale_applied"))


def audit_case(cid: str, em1_rec: dict, meta: dict, cfg: dict) -> list[dict]:
    out = []
    run = ROOT / "runs" / em1_rec["agent_run"]
    qc = json.loads((run / "qc.json").read_text(encoding="utf-8"))
    ctp = ROOT / qc["ct"]["file"]
    s = sha(ctp)
    out.append(row(cid, "hu_file_unchanged", "PASS" if s == qc["ct"].get("sha256") else ("WARN" if not qc["ct"].get("sha256") else "FAIL"),
                   "CT hash equals the hash recorded by QC after HU conversion" if s == qc["ct"].get("sha256") else "hash differs or not recorded",
                   sha256=s, qc_sha256=qc["ct"].get("sha256")))
    img = nib.load(str(ctp))
    slope, inter = img.dataobj.slope, img.dataobj.inter
    sc_ok = (slope in (1.0, None) or np.isnan(slope)) and (inter in (0.0, None) or np.isnan(inter))
    out.append(row(cid, "hu_header_scaling", "PASS" if sc_ok else "WARN",
                   "no further scaling in the stored header" if sc_ok else "header applies scaling on read (nibabel applies it; check)",
                   scl_slope=None if slope is None or np.isnan(slope) else float(slope), scl_inter=None if inter is None or np.isnan(inter) else float(inter),
                   dtype=str(img.get_data_dtype())))
    hu = np.asanyarray(img.dataobj).astype(np.float32)
    ax = slice_axis(img.affine)
    hut = hu if ax == 2 else np.moveaxis(hu, ax, 2)
    air = hut < -500
    lab, n = ndimage.label(air)
    border = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel()]))
    outside = np.isin(lab, border[border > 0])
    # padding positions were set to exactly -1024; leave them out of the air anchor
    vals = hut[outside & (hut != -1024)]
    med_air = float(np.median(vals)) if vals.size else None
    out.append(row(cid, "hu_air_anchor", "PASS" if med_air is not None and -1050 <= med_air <= -950 else "WARN",
                   "median HU of air outside the body (exact -1024 values excluded as possible padding); expected about -1000",
                   median_outside_air_hu=med_air, voxels=int(vals.size)))
    cm = qc.get("contrast_measured") or {}
    am = cm.get("aorta_median_hu")
    ok = am is not None and 0 <= am <= 100 and cm.get("status") == "non_contrast"
    out.append(row(cid, "hu_blood_anchor", "PASS" if ok else "WARN" if am is not None else "NOT_CHECKED",
                   "aorta median HU (QC contrast check); unenhanced blood is about 30-60 HU", aorta_median_hu=am, contrast_status=cm.get("status")))
    out.append(source_voxelwise(cid, qc, hu))
    seg = ROOT / "data" / "derived" / cid / "segmentation"
    try:
        lobes = {k: _load(seg, rel, img) for k, rel in LOBE_FILES.items()}
        aw = _load(seg, "lung_vessels/lung_airways", img)
        aff_err = max(float(np.abs(nib.load(str(seg / f"{rel}.nii.gz")).affine - img.affine).max())
                      for rel in [*LOBE_FILES.values(), "lung_vessels/lung_airways"] if (seg / f"{rel}.nii.gz").exists())
        out.append(row(cid, "mask_grid", "PASS", "all lobe and airway masks have the CT shape and affine (no resampling)", max_affine_abs_diff=aff_err))
    except ValueError as e:
        out.append(row(cid, "mask_grid", "FAIL", str(e)))
        return out
    A = img.affine
    cen = {}
    for k, m in lobes.items():
        if m is None or not m.any():
            continue
        ijk = np.array(ndimage.center_of_mass(m))
        cen[k] = (A[:3, :3] @ ijk + A[:3, 3]).round(1).tolist()
    med = {k: float(np.median(hu[m])) for k, m in lobes.items() if m is not None and m.any()}
    checks = {}
    if {"RUL", "RLL", "LUL", "LLL"} <= cen.keys():
        checks["right_lobes_right_of_left_lobes(RAS x)"] = min(cen["RUL"][0], cen["RLL"][0]) > max(cen["LUL"][0], cen["LLL"][0])
        checks["RUL_above_RLL"] = cen["RUL"][2] > cen["RLL"][2]
        checks["LUL_above_LLL"] = cen["LUL"][2] > cen["LLL"][2]
    if {"RML", "RLL"} <= cen.keys():
        checks["RML_anterior_to_RLL(RAS y)"] = cen["RML"][1] > cen["RLL"][1]
    checks["lobe_median_hu_in_-950..-600"] = all(-950 <= v <= -600 for v in med.values())
    out.append(row(cid, "mask_anatomy", "PASS" if checks and all(checks.values()) else "WARN",
                   "lobe positions in world (RAS) coordinates and lobe median HU", checks=checks, centroids_ras_mm=cen, lobe_median_hu=med))
    dens = D.measure(hu.astype(np.int16) if np.all(np.mod(hu[::7, ::7, ::7], 1) == 0) else hu, lobes, aw,
                     np.sqrt((A[:3, :3] ** 2).sum(axis=0)), cfg["thresholds_hu"])
    masks = dens.pop("masks")
    lung = np.any([m for m in lobes.values() if m is not None], axis=0)
    ex = dens["exclusions"]
    aw_in = (aw & lung) if aw is not None else None
    aw_med = float(np.median(hu[aw_in])) if aw_in is not None and aw_in.any() else None
    # LAA-950 without the airway step only (erosion kept), to isolate the airway effect
    er = ndimage.binary_erosion(lung, structure=ndimage.generate_binary_structure(3, 1))
    laa_no_aw = round(100.0 * float((hu[er] < -950).sum()) / max(int(er.sum()), 1), 3)
    out.append(row(cid, "airway_exclusion", "PASS" if aw is not None and (aw_med is None or aw_med < -900) else "WARN",
                   "airway mask dilated 1 voxel removed from the lung region; voxels inside the lung outline should be lumen air",
                   airway_voxels_in_lung=ex["airway_voxels_inside_lung_mask"], airway_in_lung_median_hu=aw_med,
                   removed_by_airway=ex["removed_by_airway"], laa950_eroded_no_airway_step=laa_no_aw,
                   laa950_final=dens["regions"]["lung"]["laa_pct"]["-950"]))
    lungt = lung if ax == 2 else np.moveaxis(lung, ax, 2)
    oa = int((outside & lungt).sum())
    pct = 100.0 * oa / max(ex["lung_voxels"], 1)
    out.append(row(cid, "outside_air", "PASS" if pct <= cfg["suitability"]["max_outside_air_pct"] else "WARN",
                   "lung-outline voxels that are air connected to outside the body", voxels=oa, pct_of_lung=round(pct, 4)))
    R = dens["regions"]
    lob = [k for k in D.LOBES if R.get(k) and R[k]["voxels"]]
    sv = sum(R[k]["voxels"] for k in lob)
    wl = sum(R[k]["laa_pct"]["-950"] * R[k]["voxels"] for k in lob) / max(sv, 1)
    agg_ok = sv == R["lung"]["voxels"] and abs(wl - R["lung"]["laa_pct"]["-950"]) < 0.01
    out.append(row(cid, "lobar_aggregation", "PASS" if agg_ok else "FAIL",
                   "lobe valid voxels add up to the whole lung; whole-lung LAA equals the voxel-weighted lobe LAA (not the mean of lobe %)",
                   sum_lobe_voxels=sv, lung_voxels=R["lung"]["voxels"], weighted_lobe_laa950=round(wl, 4), lung_laa950=R["lung"]["laa_pct"]["-950"],
                   unweighted_mean_of_lobe_laa950=round(float(np.mean([R[k]["laa_pct"]["-950"] for k in lob])), 4)))
    den_ok = R["lung"]["voxels"] == int(masks["valid"].sum()) == ex["valid_voxels"]
    out.append(row(cid, "denominator", "PASS" if den_ok else "FAIL",
                   "denominator = valid lung voxels (lobe union eroded 1 voxel, minus airways dilated 1 voxel)",
                   valid_voxels=ex["valid_voxels"], lung_outline_voxels=ex["lung_voxels"], removed_pct=ex["removed_pct_of_lung"],
                   laa950_valid=R["lung"]["laa_pct"]["-950"], laa950_whole_outline=ex["laa950_pct_without_exclusions"]))
    det = abs(float(np.linalg.det(A[:3, :3])))
    sp = np.sqrt((A[:3, :3] ** 2).sum(axis=0))
    zooms = np.array(img.header.get_zooms()[:3], float)
    vol_ok = abs(det - float(np.prod(sp))) / det < 1e-4 and np.allclose(np.sort(sp), np.sort(zooms), rtol=1e-3)
    ml = ex["lung_voxels"] * det / 1000.0
    out.append(row(cid, "physical_volume", "PASS" if vol_ok and abs(ml - dens["lung_unreduced"]["volume_ml"]) < 0.5 else "FAIL",
                   "voxel volume from the affine (no shear: |det| = product of column lengths; equals header zooms); mL = voxels x mm3 / 1000",
                   voxel_mm3_det=round(det, 5), voxel_mm3_spacing=round(float(np.prod(sp)), 5), header_zooms=zooms.round(4).tolist(),
                   lung_ml_recomputed=round(ml, 1), lung_ml_engine=dens["lung_unreduced"]["volume_ml"]))
    vc = dens["value_checks"]
    out.append(row(cid, "clip_minus_1024", "PASS",
                   "counts only; every such voxel is below all LAA thresholds, so LAA and Perc15 do not depend on whether -1024 is a floor",
                   **vc, min_hu_in_lung=float(hu[lung].min())))
    pr = qc["ct"].get("padding_replaced")
    nb = (vc["exactly_minus_1023_in_lung"] + vc["exactly_minus_1025_in_lung"]) / 2.0
    spike = vc["exactly_minus_1024_in_lung"] > max(cfg["suitability"]["padding_spike_min_voxels"], cfg["suitability"]["padding_spike_ratio"] * nb)
    # padding is set outside the reconstruction circle: -1024 voxels in the lung that touch outside-body air are the suspicious ones
    m1024 = (hut == -1024) & lungt
    touching = int((m1024 & ndimage.binary_dilation(outside, iterations=1)).sum())
    st = "PASS" if not spike or not pr else "WARN"
    out.append(row(cid, "padding_vs_low_hu", st,
                   "QC replaced scanner padding (<= -2000) with -1024 outside the reconstruction circle; a -1024 spike in the lung only "
                   "matters if padding was replaced; -1024 lung voxels touching outside air counted",
                   padding_replaced=pr, spike_at_minus_1024=bool(spike), minus1024_lung_voxels_touching_outside_air=touching))
    k_meta = kernel_name(meta)
    rec = qc.get("reconstruction") or ""
    import re
    m_ = re.search(r"\(([^;)\s]+)", rec) or re.search(r"kept (\S+)", rec) if rec else None
    k_note = m_.group(1) if m_ else None
    cls_note = Q.kernel_class(rec, None)
    cls_meta = ("soft" if k_meta in SOFT else "sharp") if k_meta else None
    if not rec:
        st, det_ = "WARN", "QC record has no reconstruction note; class inferred from metadata only"
    elif k_note == k_meta and cls_note == cls_meta:
        st, det_ = "PASS", "QC note and metadata name the same kernel and class"
    else:
        st, det_ = "WARN", "QC note and metadata first kernel differ"
    out.append(row(cid, "kernel_identification", st, det_, qc_note=rec or None, kernel_from_note=k_note, kernel_metadata_first=k_meta,
                   kernel_metadata_raw=meta.get("ConvolutionKernel"), class_note=cls_note, class_metadata=cls_meta))
    thk = Q.thickness_from_description(meta.get("SeriesDescription"))
    z = float(sp[ax])
    lim = cfg["suitability"]["slice_thickness_max_mm"]
    out.append(row(cid, "qiba_slice", "PASS" if thk is not None and thk <= lim else "FLAG",
                   f"QIBA-type acquisition criterion (<= {lim} mm). Not meeting it = nonconformance with a standardised profile, "
                   "reported and stratified; NOT a reason to exclude from exploratory research",
                   thickness_inferred_mm=thk, series_description=meta.get("SeriesDescription"), z_spacing_mm=round(z, 4)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--em1", required=True, type=Path)
    ap.add_argument("--label", required=True)
    ap.add_argument("--config", default="configs/emphysema_quant_v1.json")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    em1 = a.em1 if a.em1.is_absolute() else ROOT / a.em1
    cfg = json.loads((ROOT / a.config).read_text(encoding="utf-8"))
    meta, _ = ctrate_tables()
    out = ROOT / "runs" / f"EM2_audit_{a.label}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    rows, fails, t0 = [], [], datetime.now(timezone.utc)
    for f in sorted((em1 / "scans").glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))
        cid = rec["case_id"]
        try:
            r = audit_case(cid, rec, meta.get(cid, {}), cfg)
            # engine values in the EM1 run must equal the recomputation
            stored = rec["densitometry"]["regions"]["lung"]["laa_pct"]["-950"]
            new = next((x["values"].get("laa950_final") for x in r if x["check"] == "airway_exclusion"), None)
            r.append(row(cid, "reproducible", "PASS" if new == stored else "FAIL", "EM1 stored whole-lung LAA-950 equals the recomputation",
                         em1=stored, recomputed=new))
            rows += r
            print(f"[{cid}] " + ", ".join(f"{x['check']}={x['status']}" for x in r if x["status"] != "PASS"), flush=True)
        except Exception as e:
            fails.append({"case": cid, "error": f"{type(e).__name__}: {e}"})
            print(f"[{cid}] FAILED {e}", flush=True)
    (out / "audit.json").write_text(json.dumps(rows, indent=1, default=str), encoding="utf-8")
    with open(out / "audit_table.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["case", "check", "status", "detail", "values"])
        for x in rows:
            w.writerow([x["case"], x["check"], x["status"], x["detail"], json.dumps(x["values"], default=str)])
    summ = {}
    for x in rows:
        summ.setdefault(x["check"], {}).setdefault(x["status"], 0)
        summ[x["check"]][x["status"]] += 1
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    man = {"run_id": out.name, "purpose": "technical audit of the emphysema quantitative engine (no labels used)", "command": " ".join(sys.argv),
           "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(), "git_commit": commit, "python": platform.python_version(),
           "em1_run": str(em1.relative_to(ROOT)), "summary_by_check": summ, "failures": fails,
           "code_sha256": {p: sha(ROOT / p) for p in ["scripts/emphysema_audit.py", "src/lung_ct/emphysema/densitometry.py", "src/lung_ct/emphysema/quality.py"]}}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    print(f"-> {out.relative_to(ROOT)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
