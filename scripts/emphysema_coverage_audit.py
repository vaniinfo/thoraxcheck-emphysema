"""EM16: model input lung coverage audit (Phase 4 interim brief §3, §6). Supersedes the EM14 approximation.

Inputs
  --windows <model>=<json>   per-model input windows from scripts/model_input_windows.py (the models' own preprocessing)
  --scans-file <txt>         every scan to report (scored scans); scans without lobe masks are reported as 'unknown'
Per scan and model: whole / left / right / lobe / superior-half / inferior-half coverage, excluded lung mL, the window
in world coordinates (RAS mm) and as source-index ranges, mask reliability, acquisition cut, and the §6 flag.
Masks: data/derived/<scan>/segmentation/total (TotalSegmentator predictions). Nothing about labels or model scores is read.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lung_ct.emphysema import coverage as C  # noqa: E402


def load_lobes(cid: str):
    seg = ROOT / "data" / "derived" / cid / "segmentation" / "total"
    if not (seg / "lung_upper_lobe_left.nii.gz").exists():
        return None, None, None
    lobes, img = {}, None
    for k, fn in C.LOBES.items():
        p = seg / f"{fn}.nii.gz"
        if p.exists():
            img = nib.load(str(p))
            lobes[k] = np.asanyarray(img.dataobj) > 0
        else:
            lobes[k] = None
    return lobes, img.affine, [float(s) for s in img.header.get_zooms()[:3]]


def index_ranges(src_affine, win_affine, win_shape, src_shape):
    """Source-index range covered by the window along each source axis (axis-aligned case); None if oblique."""
    M = C.index_map(src_affine, win_affine)
    R = np.abs(M[:3, :3]) > 1e-6
    if not all(R[:, a].sum() == 1 for a in range(3)):
        return None
    rng = []
    for a in range(3):
        b = int(np.nonzero(R[:, a])[0][0])
        s, o = M[b, a], M[b, 3]
        lo, hi = (-0.5 - o) / s, (win_shape[b] - 0.5 - o) / s
        lo, hi = min(lo, hi), max(lo, hi)
        rng.append([max(0, int(np.ceil(lo))), min(int(src_shape[a]) - 1, int(np.ceil(hi)) - 1)])
    return rng


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+", required=True)
    ap.add_argument("--scans-file", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    wins = {}
    for w in a.windows:
        m, p = w.split("=", 1)
        wins[m] = json.loads(Path(p).read_text(encoding="utf-8"))
    scans = [s for s in Path(a.scans_file).read_text().split() if s.strip()]
    recs, t0 = [], time.time()
    for cid in scans:
        lobes, A, sp = load_lobes(cid)
        r = {"scan": cid}
        if lobes is None:
            r["mask"] = "none"
            for m in wins:
                r[m] = {"flag": C.coverage_flag(None, None, None)}
            recs.append(r)
            continue
        lung = C.union(lobes.values())
        rel = C.mask_reliability(lobes, A, sp)
        acq = C.acquisition_cut(lung, A)
        hf = C.head_foot_axis(A)
        idx = [np.nonzero(lung.any(axis=tuple(j for j in range(3) if j != i)))[0] for i in range(3)]
        r.update({"mask": "TotalSegmentator", "source_shape": list(lung.shape), "spacing_mm": [round(s, 4) for s in sp],
                  "scan_extent_mm": [round(lung.shape[i] * sp[i], 1) for i in range(3)], "head_foot_axis": hf,
                  "lung_bbox_mm": [round(float((ix.max() - ix.min() + 1) * sp[i]), 1) for i, ix in enumerate(idx)],
                  "lung_bbox_index": [[int(ix.min()), int(ix.max())] for ix in idx],
                  "reliability": rel, "acquisition_cut": acq})
        for m, W in wins.items():
            if cid not in W:
                r[m] = {"flag": {"status": "unknown", "band": "unknown", "limitation": "model window not computed"}}
                continue
            w = W[cid]
            if not np.allclose(np.asarray(w["source_affine"]), A, atol=1e-3) or list(w["source_shape"]) != list(lung.shape):
                r[m] = {"flag": {"status": "unknown", "band": "unknown",
                                 "limitation": "mask and CT geometry differ; coverage not computed"}}
                continue
            cov = C.coverage(lobes, A, sp, np.asarray(w["affine"]), w["shape"])
            sp_out = np.linalg.norm(np.asarray(w["affine"])[:3, :3], axis=0)
            r[m] = {"coverage": cov, "flag": C.coverage_flag(cov, rel, acq),
                    "input_shape": w["shape"], "input_spacing_mm": [round(float(s), 4) for s in sp_out],
                    "input_extent_mm": [round(float(s * n), 1) for s, n in zip(sp_out, w["shape"])],
                    "window_world": C.window_corners_world(np.asarray(w["affine"]), w["shape"]),
                    "window_source_index_ranges": index_ranges(A, np.asarray(w["affine"]), w["shape"], lung.shape),
                    "lung_detection_fallback": w.get("lung_detection_fallback")}
        recs.append(r)
        print(f"[{cid}] " + " · ".join(f"{m} {r[m].get('coverage', {}).get('whole')} % {r[m]['flag']['status']}" for m in wins)
              + ("" if rel["reliable"] else f" · MASK: {'; '.join(rel['reasons'])}"), flush=True)
    (out / "coverage_audit.json").write_text(json.dumps(recs, indent=1), encoding="utf-8")
    # flat table
    cols = ["scan", "mask", "mask_reliable", "mask_reasons", "lung_bbox_hf_mm", "scan_extent_hf_mm", "acq_cut_head_foot", "acq_cut_in_plane"]
    for m in wins:
        cols += [f"{m}_{k}" for k in ("whole", "left", "right", "superior_half", "inferior_half", "LUL", "LLL", "RUL", "RML", "RLL",
                                      "excluded_ml", "status", "band", "hf_source_index_range")]
    with open(out / "coverage_audit.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=cols)
        wr.writeheader()
        for r in recs:
            row = {"scan": r["scan"], "mask": r["mask"]}
            if r["mask"] != "none":
                hf = r["head_foot_axis"]
                row.update({"mask_reliable": r["reliability"]["reliable"], "mask_reasons": "; ".join(r["reliability"]["reasons"]),
                            "lung_bbox_hf_mm": r["lung_bbox_mm"][hf], "scan_extent_hf_mm": r["scan_extent_mm"][hf],
                            "acq_cut_head_foot": r["acquisition_cut"]["cut_head_foot"], "acq_cut_in_plane": r["acquisition_cut"]["cut_in_plane"]})
            for m in wins:
                e = r[m]
                cov = e.get("coverage") or {}
                row.update({f"{m}_{k}": cov.get(k) for k in ("whole", "left", "right", "superior_half", "inferior_half", "excluded_ml")})
                row.update({f"{m}_{k}": (cov.get("lobes") or {}).get(k) for k in ("LUL", "LLL", "RUL", "RML", "RLL")})
                row[f"{m}_status"], row[f"{m}_band"] = e["flag"]["status"], e["flag"]["band"]
                rng = e.get("window_source_index_ranges")
                row[f"{m}_hf_source_index_range"] = rng[r["head_foot_axis"]] if rng and r["mask"] != "none" else None
            wr.writerow(row)
    # distribution summary
    summ = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "script": "scripts/emphysema_coverage_audit.py", "scans": len(recs),
            "with_masks": sum(r["mask"] != "none" for r in recs), "unreliable_masks": [(r["scan"], r["reliability"]["reasons"]) for r in recs
                                                                                       if r["mask"] != "none" and not r["reliability"]["reliable"]],
            "acquisition_cut_head_foot": sum(1 for r in recs if r["mask"] != "none" and r["acquisition_cut"]["cut_head_foot"]),
            "acquisition_cut_in_plane": sum(1 for r in recs if r["mask"] != "none" and r["acquisition_cut"]["cut_in_plane"]),
            "band_edges_exploratory": C.BAND_EDGES, "models": {}, "seconds": round(time.time() - t0, 1)}
    for m in wins:
        st, bd, wh = {}, {}, []
        for r in recs:
            f = r[m]["flag"]
            st[f["status"]] = st.get(f["status"], 0) + 1
            bd[f["band"]] = bd.get(f["band"], 0) + 1
            c = r[m].get("coverage")
            if c and r["mask"] != "none" and r["reliability"]["reliable"]:
                wh.append(c["whole"])
        wh = np.array(wh)
        summ["models"][m] = {"status_counts": st, "band_counts_worst_of_whole_and_lobes": bd,
                             "whole_lung_pct_reliable_masks": {"n": int(wh.size), "min": float(wh.min()) if wh.size else None,
                                                                "p1": float(np.percentile(wh, 1)) if wh.size else None,
                                                                "p5": float(np.percentile(wh, 5)) if wh.size else None,
                                                                "median": float(np.median(wh)) if wh.size else None},
                             "misleading_whole_lung": sorted([(r["scan"], r[m]["coverage"]["whole"]) for r in recs
                                                              if r[m]["flag"]["status"] == "partial" and r[m]["flag"]["band"] == "partial_major"],
                                                             key=lambda x: x[1])}
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summ.items() if k != "unreliable_masks"}, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
