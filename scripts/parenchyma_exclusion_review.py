"""Phase 3, brief section 2: technical review of the PQ2 exclusions (HU range E4, laterality E1) (core env).

Evidence only, collected BEFORE any revised eligibility rule is frozen. It computes no LAA, no percentile and no
measurement below -950 HU, so the review cannot be steered by the outcome.

For every scan of the PQ2 frame (42; the 33 measured scans give the reference distribution):
  metadata   CT-RATE DICOM metadata (manufacturer, kernel, PatientPosition, ImageOrientationPatient, rescale, spacing,
             number of slices) and the fetch QC record (rescale applied, padding replaced, front/back fix, affine source);
  extremes   voxels above +3071 HU (beyond the conventional 12-bit CT scale) and above +4095, grouped into 3D
             components; for each: volume, maximum, inside the body or not, inside the lung or not, distance to the lung;
             voxels below -1024 HU, by location (lung / body / outside body);
  reference  median HU of the trachea lumen (air), the heart and the aorta (blood), outside-body air: a wrong HU
             conversion shifts these;
  artifact   lung volume within 20 mm and 50 mm of a component above +3071 HU; lung share on axial planes that contain
             one; share of lung voxels below -1024 HU near (<= 50 mm) vs far from such a component;
  corruption non-finite values, constant planes inside the body, jumps of the median body HU between adjacent planes;
  geometry   axis-aligned affine, header vs metadata spacing, number of planes vs metadata.
For the scans that failed or lack the anatomical left/right check: the existing check (anatomy_contrast_check.check_case,
unchanged) plus additional evidence (lobe sides, heart share left of the trachea, liver volume and head-foot extent,
coverage of the liver at the image edge).

Writes runs/PQ3_exclusion_review_<time>/ (codes only) and <run>/_study_team_only/ (dataset ids).
Usage: python scripts/parenchyma_exclusion_review.py --pq2 runs/PQ2_parenchyma_existing_masks_20261225_074000
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

METAL_HU = 3071          # top of the conventional 12-bit CT scale (-1024..3071)
EXT_HU = 4095            # PQ2 rule E4 upper limit
LOW_HU = -1024
NEAR_MM = (20.0, 50.0)
META_COLS = ("Manufacturer", "ManufacturerModelName", "ConvolutionKernel", "PatientPosition", "ImageOrientationPatient",
             "RescaleIntercept", "RescaleSlope", "RescaleType", "XYSpacing", "ZSpacing", "NumberofSlices", "Rows", "Columns",
             "ReconstructionDiameter", "SeriesDescription")


def jdump(o) -> str:
    return json.dumps(o, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))


def body_mask(hu: np.ndarray, spacing) -> np.ndarray:
    """Largest connected component above -500 HU, holes filled plane by plane (axial = last array axis after RAS)."""
    from scipy import ndimage
    b = hu > -500
    lab, n = ndimage.label(b)
    if n == 0:
        return b
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    b = lab == int(np.argmax(sizes))
    for k in range(b.shape[2]):
        b[:, :, k] = ndimage.binary_fill_holes(b[:, :, k])
    return b


def work(item: dict) -> dict:
    t0 = time.time()
    try:
        return _work(item)
    except Exception as e:            # reported per scan, never dropped
        return {"code": item["code"], "pq2_status": item["pq2_status"], "pq2_requirement": item["pq2_requirement"],
                "review_error": f"{type(e).__name__}: {e}", "seconds": round(time.time() - t0, 1)}


def _work(item: dict) -> dict:
    import nibabel as nib
    from scipy import ndimage
    from lung_ct.parenchyma import hu as H
    from parenchyma_phase2 import low_priority
    low_priority()
    t0 = time.time()
    case, code = item["case"], item["code"]
    seg = ROOT / "data/derived" / case / "segmentation"
    man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
    ct_path = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
    img0 = nib.load(str(ct_path))
    img = nib.as_closest_canonical(img0)            # RAS+, lossless axis permutation / flip; affine kept
    hu = H.nifti_native_hu(img)
    out = {"code": code, "pq2_status": item["pq2_status"], "pq2_requirement": item["pq2_requirement"],
           "dtype_on_disk": str(img0.get_data_dtype()),
           "header_scaling": [None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
                              for v in img0.header.get_slope_inter()]}
    try:
        geo = H.voxel_geometry(img.affine)
        out["geometry"] = {"axis_aligned": True, "spacing_mm": [round(float(s), 4) for s in geo["spacing_mm"]]}
    except H.UnsupportedGeometry as e:
        out["geometry"] = {"axis_aligned": False, "reason": str(e)}
        geo = {"spacing_mm": np.sqrt((img.affine[:3, :3] ** 2).sum(axis=0))}
    sp = np.asarray(geo["spacing_mm"], dtype=float)
    vml = float(np.prod(sp)) / 1000.0
    m = item["meta"]
    try:
        xy = [float(v) for v in str(m.get("XYSpacing", "")).strip("[]").replace("'", "").split(",") if v.strip()]
        z = float(str(m.get("ZSpacing", "nan")))
        msp = np.array([xy[0], xy[1], z]) if len(xy) >= 2 else None
    except ValueError:
        msp = None
    out["geometry"]["metadata_spacing_mm"] = None if msp is None else [round(float(v), 4) for v in msp]
    out["geometry"]["spacing_agrees_with_metadata"] = None if msp is None else bool(np.all(np.abs(np.sort(sp) - np.sort(msp)) / np.sort(msp) < 0.02))
    try:
        out["geometry"]["planes_vs_metadata"] = [int(img.shape[2]), int(float(m.get("NumberofSlices")))]
    except (TypeError, ValueError):
        out["geometry"]["planes_vs_metadata"] = [int(img.shape[2]), None]

    def load(rel):
        p = seg / f"{rel}.nii.gz"
        if not p.exists():
            return None
        mi = nib.as_closest_canonical(nib.load(str(p)))
        if mi.shape != img.shape or not np.allclose(mi.affine, img.affine, atol=1e-3):
            raise ValueError(f"{rel} not on the CT grid")
        return np.asanyarray(mi.dataobj) > 0
    lobes = {k: load(rel) for k, rel in item["lobes"].items()}
    lung = np.any([v for v in lobes.values()], axis=0)
    organs = {k: load(f"total/{k}") for k in ("trachea", "heart", "aorta", "liver")}
    body = body_mask(hu, sp)

    # ---------------- value extremes
    fin = np.isfinite(hu)
    out["corruption"] = {"non_finite_voxels": int((~fin).sum())}
    out["range_hu"] = [float(hu[fin].min()), float(hu[fin].max())]
    hi = hu > METAL_HU
    out["above_3071"] = {"voxels": int(hi.sum()), "in_lung": int((hi & lung).sum()), "in_body": int((hi & body).sum()),
                         "outside_body": int((hi & ~body).sum()), "above_4095": int((hu > EXT_HU).sum()),
                         "at_or_above_32000": int((hu >= 32000).sum())}
    comps = []
    if hi.any():
        lab, n = ndimage.label(hi, structure=np.ones((3, 3, 3)))
        objs = ndimage.find_objects(lab)
        dist_to_lung = ndimage.distance_transform_edt(~lung, sampling=sp) if lung.any() else None
        for i, sl in enumerate(objs, start=1):
            cm = lab[sl] == i
            vox = int(cm.sum())
            vals = hu[sl][cm]
            dl = float(dist_to_lung[sl][cm].min()) if dist_to_lung is not None else None
            comps.append({"voxels": vox, "ml": round(vox * vml, 4), "max_hu": float(vals.max()),
                          "inside_body_share": round(float(body[sl][cm].mean()), 3),
                          "in_lung_voxels": int(lung[sl][cm].sum()), "min_distance_to_lung_mm": None if dl is None else round(dl, 1),
                          "z_planes": [int(sl[2].start), int(sl[2].stop - 1)]})
        del dist_to_lung
        comps.sort(key=lambda c: -c["voxels"])
    out["above_3071"]["components"] = len(comps)
    out["above_3071"]["largest_components"] = comps[:8]
    lo = hu < LOW_HU
    out["below_minus1024"] = {"voxels": int(lo.sum()), "in_lung": int((lo & lung).sum()),
                              "in_body_not_lung": int((lo & body & ~lung).sum()), "outside_body": int((lo & ~body).sum()),
                              "min_hu": float(hu[fin].min())}
    # ---------------- reference tissues (a wrong conversion shifts these)
    ref = {}
    for k, msk in (("trachea", organs["trachea"]), ("heart", organs["heart"]), ("aorta", organs["aorta"])):
        if msk is not None and msk.any():
            core = ndimage.binary_erosion(msk, iterations=1)
            core = core if core.sum() > 100 else msk
            ref[k + "_median_hu"] = round(float(np.median(hu[core])), 1)
    air_out = (~body) & (hu > -2000)
    # outside-body voxels above -2000 HU (excludes padding values); a rough air reference only
    ref["outside_body_air_median_hu"] = round(float(np.median(hu[air_out])), 1) if air_out.any() else None
    ref["lung_voxels"] = int(lung.sum())
    out["reference_tissues"] = ref
    # ---------------- artifact reach into the lung (no -950 quantity)
    art = {"lung_ml": round(int(lung.sum()) * vml, 1)}
    if comps:
        metal_in_body = hi & body
        if metal_in_body.any():
            dmet = ndimage.distance_transform_edt(~metal_in_body, sampling=sp)
            dl = dmet[lung]
            for r in NEAR_MM:
                art[f"lung_within_{int(r)}mm_of_body_metal_pct"] = round(100 * float((dl <= r).mean()), 3)
            near = dl <= NEAR_MM[1]
            lol = hu[lung] < LOW_HU
            art["lung_below_minus1024_pct_near_50mm"] = round(100 * float(lol[near].mean()), 4) if near.any() else None
            art["lung_below_minus1024_pct_far"] = round(100 * float(lol[~near].mean()), 4) if (~near).any() else None
            planes = np.unique(np.nonzero(metal_in_body)[2])
            lung_planes = lung[:, :, planes].sum()
            art["lung_share_on_planes_with_body_metal_pct"] = round(100 * float(lung_planes) / max(int(lung.sum()), 1), 2)
            del dmet
        else:
            art["note"] = "all voxels above +3071 HU lie outside the body"
    out["artifact_reach"] = art
    # ---------------- corruption: constant planes and abrupt plane-to-plane jumps inside the body
    meds, const = [], 0
    for k in range(hu.shape[2]):
        b = body[:, :, k]
        if b.sum() < 100:
            meds.append(np.nan)
            continue
        v = hu[:, :, k][b]
        const += int(v.std() == 0)
        meds.append(float(np.median(v)))
    meds = np.array(meds)
    d = np.abs(np.diff(meds))
    out["corruption"].update(constant_body_planes=const, max_plane_to_plane_median_jump_hu=None if np.all(np.isnan(d)) else round(float(np.nanmax(d)), 1),
                             body_planes=int(np.sum(~np.isnan(meds))))
    # ---------------- organ-based left/right evidence (scans in item["laterality"])
    if item["laterality"]:
        from anatomy_contrast_check import check_case
        out["laterality_existing_check"] = check_case(case, man["ct_file"])["laterality"]
        aff = img.affine

        def xyz(mask):
            idx = np.argwhere(mask)
            return None if idx.size == 0 else (aff @ np.append(idx.mean(axis=0), 1.0))[:3]
        ev = {}
        right = lobes["RUL"] | lobes["RML"] | lobes["RLL"]
        left = lobes["LUL"] | lobes["LLL"]
        ev["three_lobe_lung_on_patient_right"] = bool(xyz(right)[0] > xyz(left)[0])  # RAS: +x = patient right
        tr, he, li = organs["trachea"], organs["heart"], organs["liver"]
        if tr is not None and tr.any() and he is not None and he.any():
            tx = xyz(tr)[0]
            hidx = np.argwhere(he)
            hx = (aff @ np.c_[hidx, np.ones(len(hidx))].T)[0]
            ev["trachea_x_mm"] = round(float(tx), 1)
            ev["heart_share_left_of_trachea_pct"] = round(100 * float((hx < tx).mean()), 1)
            ev["heart_centroid_left_of_trachea_mm"] = round(float(tx - xyz(he)[0]), 1)
        if li is not None:
            ev["liver_ml"] = round(int(li.sum()) * vml, 1)
            if li.any():
                zs = np.nonzero(li.any(axis=(0, 1)))[0]
                hz = np.nonzero(he.any(axis=(0, 1)))[0] if he is not None and he.any() else None
                lz = np.nonzero(lung.any(axis=(0, 1)))[0]
                ev["liver_planes"] = [int(zs.min()), int(zs.max())]
                ev["heart_planes"] = None if hz is None else [int(hz.min()), int(hz.max())]
                ev["lung_planes"] = [int(lz.min()), int(lz.max())]
                ev["liver_touches_first_or_last_plane"] = bool(zs.min() == 0 or zs.max() == hu.shape[2] - 1)
                ev["liver_right_of_trachea"] = bool(xyz(li)[0] > ev.get("trachea_x_mm", -1e9))
        out["laterality_evidence"] = ev
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pq2", required=True)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from emphysema_quant import ctrate_tables
    from parenchyma_phase2 import low_priority
    low_priority()
    pq2 = ROOT / args.pq2
    recon = list(csv.DictReader(open(pq2 / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8")))
    cfg1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    meta, _ = ctrate_tables()
    out = ROOT / "runs" / f"PQ3_exclusion_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    priv = out / "_study_team_only"
    priv.mkdir(parents=True)
    items = []
    for r in recon:
        m = meta.get(r["case"], {})
        items.append({"case": r["case"], "code": r["code"], "pq2_status": r["phase2_status"], "pq2_requirement": r["failed_requirement"],
                      "lobes": cfg1["lobes"], "meta": {k: m.get(k) for k in META_COLS},
                      "laterality": r["failed_requirement"] == "E1_qc_record"})
    t0 = datetime.now(timezone.utc)
    with mp.get_context("spawn").Pool(args.workers) as pool:
        res = []
        for i, o in enumerate(pool.imap(work, items), 1):
            res.append(o)
            print(f"{i}/{len(items)} {o['code']} {o['seconds']} s", flush=True)
    by = {o["code"]: o for o in res}
    for it in items:
        by[it["code"]]["dicom_metadata"] = it["meta"]
        man = json.loads((ROOT / "data/derived" / it["case"] / "segmentation/seg_manifest.json").read_text(encoding="utf-8"))
        q = (man.get("provenance") or {}).get("qc_run")
        rec = None
        if q and (ROOT / q.replace("\\", "/") / "run_manifest.json").exists():
            rec = next((c for c in json.loads((ROOT / q.replace("\\", "/") / "run_manifest.json").read_text(encoding="utf-8"))["cases"]
                        if c["case_id"] == it["case"]), None)
        ctrec = (rec or {}).get("ct") or {}
        by[it["code"]]["fetch_record"] = {k: ctrec.get(k) for k in ("rescale_applied", "padding_replaced", "ap_flip_applied", "affine_source",
                                                                    "intensity_range", "hu_valid", "hu_reason", "metadata_spacing", "header_zooms")}
    cases = out / "cases"
    cases.mkdir()
    for c, o in sorted(by.items()):
        # dataset ids never written here; SeriesDescription can hold free text, so it stays study-team only
        o2 = dict(o)
        o2["dicom_metadata"] = {k: v for k, v in o["dicom_metadata"].items() if k != "SeriesDescription"}
        (cases / f"{c}.json").write_text(jdump(o2), encoding="utf-8")
    (priv / "codes_with_ids.csv").write_text("code,case\n" + "".join(f"{it['code']},{it['case']}\n" for it in items), encoding="utf-8")
    (priv / "series_descriptions.json").write_text(jdump({it["code"]: it["meta"].get("SeriesDescription") for it in items}), encoding="utf-8")
    (out / "run_manifest.json").write_text(jdump({
        "run": out.name, "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(),
        "pq2_run": args.pq2, "scans": len(items), "kind": "evidence for the exclusion review; no LAA or -950 quantity computed",
        "thresholds": {"metal_range_hu_above": METAL_HU, "pq2_e4_upper": EXT_HU, "low_hu_below": LOW_HU, "near_mm": NEAR_MM},
        "python": sys.version.split()[0], "numpy": np.__version__}), encoding="utf-8")
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
