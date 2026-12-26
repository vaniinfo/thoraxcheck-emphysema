"""Lossless CT delivery benchmark for the parenchyma viewer (brief section 6), on every scan measured in a PQ2 run.

Per scan, on the CT reordered losslessly to RAS+ (as the viewer stores it):
  variants   full field or lung crop (lungs + 10 / 20 / 40 mm), each as plain gzip (the earlier page approach), byte shuffle
             + gzip ('s'), z-delta + byte shuffle + gzip ('zds'), and 'auto' = the smaller of s and zds; level 6. Labels (uint16, shuffle + gzip) for the same crops.
  checks     every variant decodes bit-identically (all retained voxels); every lung voxel lies inside every crop; the share
             of trachea / heart / aorta / vessel / airway mask voxels inside the crop (context kept); crop extent in mm
  timing     Python encode and decode time (browser decode time is measured by scripts/test_parenchyma_viewer.py)
No HU value, spacing or voxel is changed: the crop only drops voxels outside the box; the measurements are from the full volume.
Writes runs/PV2_compression_benchmark_<time>/ (per-scan CSV with research codes, summary JSON). CPU, below-normal priority.
Usage: .venv/Scripts/python.exe scripts/parenchyma_compression_benchmark.py --run runs/PQ2_... [--workers 2]
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

MARGINS = (10, 20, 40)


def b64len(n: int) -> int:
    return 4 * ((n + 2) // 3)


def one(item: dict) -> dict:
    import nibabel as nib
    from parenchyma_phase2 import low_priority
    low_priority()
    import build_parenchyma_viewer as V
    from lung_ct.parenchyma import components as C
    from lung_ct.parenchyma import hu as HU
    from lung_ct.parenchyma import methods as M
    code, case = item["code"], item["case"]
    cfg1 = item["cfg1"]
    seg = ROOT / "data/derived" / case / "segmentation"
    man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
    ctp = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
    img = nib.load(str(ctp))
    hu = HU.nifti_native_hu(img).astype(np.int16)

    def L(rel):
        return np.asanyarray(nib.load(str(seg / f"{rel}.nii.gz")).dataobj) > 0
    lobes = {k: L(r) for k, r in cfg1["lobes"].items()}
    structs = {k: L(r) for k, r in cfg1["structures"].items()}
    idx, _ = M.lobe_index(lobes, hu.shape)
    code_v, _ = C.voxel_codes(idx, structs)
    lab = (idx.astype(np.uint16) << 7) | code_v.astype(np.uint16)
    ctx = {"vessels_airways": structs["airway_lumen"] | structs["airway_wall"] | structs["pulmonary_arteries"] | structs["pulmonary_veins"],
           "trachea": structs["trachea"], "heart_aorta": structs["heart"] | structs["aorta"]}
    r, aff = V.to_ras(img, {"hu": hu, "lab": lab, "lung": idx > 0, **ctx})
    del hu, lab, lobes, structs, code_v, idx
    sp = np.diag(aff[:3, :3])
    n_lung = int(r["lung"].sum())
    rows = []
    for crop in ["full"] + [f"lung{m}" for m in MARGINS]:
        box = V.crop_box(r["lung"], sp, 0 if crop == "full" else float(crop[4:]), crop == "full")
        h = r["hu"][box].transpose(2, 1, 0)
        lb = r["lab"][box].transpose(2, 1, 0)
        cov = {"lung_inside_pct": 100.0 * int(r["lung"][box].sum()) / n_lung}
        for k in ctx:
            tot = int(r[k].sum())
            cov[f"{k}_inside_pct"] = 100.0 * int(r[k][box].sum()) / tot if tot else None
        lab_blob, lab_meta = V.encode(lb, zdelta=False, shuffle=True)
        for enc in ("gzip", "s", "zds"):
            t = time.time()
            blob, meta = V.encode(h, zdelta=enc == "zds", shuffle=enc in ("s", "zds"))
            te = time.time() - t
            t = time.time()
            back = V.decode(blob, meta, h.shape)
            td = time.time() - t
            rows.append({"code": code, "crop": crop, "encoding": enc, "dims": "x".join(str(x) for x in h.shape[::-1]),
                         "voxels_kept_pct": round(100.0 * h.size / r["hu"].size, 2), "extent_mm": "x".join(f"{(s.stop - s.start) * d:.0f}" for s, d in zip(box, sp)),
                         "raw_mb": round(h.nbytes / 1e6, 2), "ct_gzip_mb": round(len(blob) / 1e6, 2), "ct_b64_mb": round(b64len(len(blob)) / 1e6, 2),
                         "labels_gzip_mb": round(len(lab_blob) / 1e6, 2), "page_payload_b64_mb": round((b64len(len(blob)) + b64len(len(lab_blob))) / 1e6, 2),
                         "lossless": bool(np.array_equal(back, h)), "encode_s": round(te, 2), "decode_s": round(td, 2),
                         **{k: (round(v, 3) if v is not None else None) for k, v in cov.items()}})
            del back
    nii = ctp.stat().st_size
    for row in rows:
        row["source_nifti_gz_mb"] = round(nii / 1e6, 2)
        row["in_plane"] = int(r["hu"].shape[0])
    return {"code": code, "rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    from parenchyma_phase2 import low_priority
    low_priority()
    run = a.run if a.run.is_absolute() else ROOT / a.run
    cfg1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    rec = list(csv.DictReader(open(run / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8")))
    items = [{"code": r["code"], "case": r["case"], "cfg1": cfg1} for r in rec if r["phase2_status"] == "measured"]
    out = ROOT / "runs" / f"PV2_compression_benchmark_{datetime.now():%Y%m%d_%H%M%S}"
    out.mkdir(parents=True)
    rows = []
    with mp.get_context("spawn").Pool(a.workers) as pl:
        for res in pl.imap_unordered(one, items):
            rows += res["rows"]
            print(res["code"], "done", flush=True)
    for code in {r["code"] for r in rows}:      # 'auto' = the smaller lossless variant per scan and crop (what the viewer builder keeps)
        for crop in {r["crop"] for r in rows}:
            s_, z_ = [next(r for r in rows if r["code"] == code and r["crop"] == crop and r["encoding"] == e) for e in ("s", "zds")]
            rows.append({**min((s_, z_), key=lambda r: r["ct_gzip_mb"]), "encoding": "auto"})
    rows.sort(key=lambda r: (r["code"], r["crop"], r["encoding"]))
    with open(out / "per_scan_variants.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    summ = {"run": str(run.relative_to(ROOT)), "n_scans": len(items), "variants": {}}
    base = {r["code"]: r["page_payload_b64_mb"] for r in rows if r["crop"] == "full" and r["encoding"] == "gzip"}
    base_ct = {r["code"]: r["ct_b64_mb"] for r in rows if r["crop"] == "full" and r["encoding"] == "gzip"}
    for crop in ["full"] + [f"lung{m}" for m in MARGINS]:
        for enc in ("gzip", "s", "zds", "auto"):
            sel = [r for r in rows if r["crop"] == crop and r["encoding"] == enc]
            red = [100.0 * (1 - r["page_payload_b64_mb"] / base[r["code"]]) for r in sel]
            red_ct = [100.0 * (1 - r["ct_b64_mb"] / base_ct[r["code"]]) for r in sel]
            q = lambda v: [round(float(x), 2) for x in np.percentile(v, [0, 25, 50, 75, 100])]
            summ["variants"][f"{crop}/{enc}"] = {
                "n": len(sel), "all_lossless": all(r["lossless"] for r in sel), "lung_inside_min_pct": min(r["lung_inside_pct"] for r in sel),
                "payload_b64_mb_q": q([r["page_payload_b64_mb"] for r in sel]), "ct_b64_mb_q": q([r["ct_b64_mb"] for r in sel]),
                "payload_reduction_vs_full_gzip_pct_q": q(red), "ct_reduction_vs_full_gzip_pct_q": q(red_ct),
                "voxels_kept_pct_q": q([r["voxels_kept_pct"] for r in sel]), "decode_s_q": q([r["decode_s"] for r in sel]),
                "trachea_inside_pct_q": q([r["trachea_inside_pct"] for r in sel if r["trachea_inside_pct"] is not None]),
                "heart_aorta_inside_pct_q": q([r["heart_aorta_inside_pct"] for r in sel if r["heart_aorta_inside_pct"] is not None]),
                "vessels_airways_inside_pct_q": q([r["vessels_airways_inside_pct"] for r in sel if r["vessels_airways_inside_pct"] is not None])}
    summ["by_in_plane_size"] = {}
    for n in sorted({r["in_plane"] for r in rows}):
        sel = [r for r in rows if r["in_plane"] == n and r["crop"] == "lung20" and r["encoding"] == "auto"]
        summ["by_in_plane_size"][str(n)] = {"n_scans": len(sel), "payload_b64_mb_median": round(float(np.median([r["page_payload_b64_mb"] for r in sel])), 1),
                                            "full_gzip_payload_b64_mb_median": round(float(np.median([base[r["code"]] for r in sel])), 1)}
    summ["quantiles"] = "min, 25th, median, 75th, max over scans"
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps(summ["variants"]["lung20/auto"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
