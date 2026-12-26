"""EM14: does each model's fixed input crop keep the whole lung? (Phase 4 brief §9: cropping and coverage)

For every scan with TotalSegmentator lobe masks under data/derived/<scan>/segmentation/total, the share of lung
voxels that falls inside each model's input window is computed from the mask geometry alone (no CT, no model weights):

- CT-CLIP (scripts/run_ctclip.py to_tensor): array axes as stored; resize to int(n * spacing / target) voxels with target
  0.75 x 0.75 x 1.5 mm; centre crop (start = (n_new - size) // 2) to 480 x 480 x 240, i.e. 360 x 360 x 360 mm.
- COLIPRI (colipri configs/processor/image_transform/default.yaml): reorient, resample to 2 mm, torchio CropOrPad to
  192^3 = 384 mm per axis, centred. Reorientation only permutes / flips axes, so a centred crop per array axis gives the
  same window. The resampled size is approximated as round(n * spacing / 2); the window edge may differ by 1 voxel (2 mm).
- NV-Reason-CT (configs/nvreason_ct_v1.json): 2 mm, crop 192^3 centred in-plane and centred on the detected lungs
  head-to-foot. Modelled as: in-plane centred like COLIPRI; along the head-foot axis centred on the lung mask extent.

Positions are voxel centres; a voxel counts as inside when its centre lies inside the window. Output: coverage.csv and
summary.json. Masks are predictions (TotalSegmentator), not references.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LOBES = ["lung_upper_lobe_left", "lung_lower_lobe_left", "lung_upper_lobe_right", "lung_middle_lobe_right", "lung_lower_lobe_right"]


def axis_inside(n: int, sp: float, tgt: float, size: int, mode: str) -> np.ndarray:
    """Boolean per original voxel index along one axis: is its centre inside the centred crop on the resampled grid?"""
    if mode == "ctclip":
        n_new = int(n * sp / tgt)
    else:
        n_new = int(round(n * sp / tgt))
    start = max((n_new - size) // 2, 0)
    stop = min(start + size, n_new)
    pos = (np.arange(n) + 0.5) * sp / tgt - 0.5          # voxel centre in resampled index units (align_corners=False)
    return (pos >= start - 0.5) & (pos < stop - 0.5)


def one(cid: str) -> dict:
    seg = ROOT / "data" / "derived" / cid / "segmentation" / "total"
    lung = None
    for k in LOBES:
        p = seg / f"{k}.nii.gz"
        if not p.exists():
            return {"scan": cid, "status": f"missing {k}"}
        img = nib.load(str(p))
        m = np.asanyarray(img.dataobj) > 0
        lung = m if lung is None else (lung | m)
    sp = [float(s) for s in img.header.get_zooms()[:3]]
    A = img.affine
    # head-foot axis = the array axis whose direction is closest to world z
    hf = int(np.argmax(np.abs(A[2, :3]) / np.linalg.norm(A[:3, :3], axis=0)))
    n = lung.shape
    tot = int(lung.sum())
    if tot == 0:
        return {"scan": cid, "status": "empty lung mask"}
    idx = [np.nonzero(lung.any(axis=tuple(j for j in range(3) if j != i)))[0] for i in range(3)]
    ext_mm = [round(float((ix.max() - ix.min() + 1) * sp[i]), 1) for i, ix in enumerate(idx)]
    out = {"scan": cid, "status": "ok", "shape": list(n), "spacing_mm": [round(s, 4) for s in sp], "head_foot_axis": hf,
           "scan_extent_mm": [round(n[i] * sp[i], 1) for i in range(3)], "lung_extent_mm": ext_mm, "lung_voxels": tot}
    # CT-CLIP: axes as stored; targets 0.75, 0.75 (in-plane), 1.5 (third axis), sizes 480, 480, 240
    tg = {"ctclip": [(0.75, 480), (0.75, 480), (1.5, 240)], "colipri": [(2.0, 192)] * 3}
    for model, spec in tg.items():
        ins = [axis_inside(n[i], sp[i], spec[i][0], spec[i][1], model) for i in range(3)]
        cov = lung & ins[0][:, None, None] & ins[1][None, :, None] & ins[2][None, None, :]
        out[f"{model}_lung_inside_pct"] = round(100 * float(cov.sum()) / tot, 2)
        lost_axes = [i for i in range(3) if lung.any(axis=tuple(j for j in range(3) if j != i))[~ins[i]].any()]
        out[f"{model}_axes_cutting_lung"] = lost_axes
    # NV-Reason-CT: in-plane centred (as COLIPRI), head-foot centred on the lung extent
    ins = [axis_inside(n[i], sp[i], 2.0, 192, "colipri") for i in range(3)]
    lo, hi = idx[hf].min(), idx[hf].max()
    c = (lo + hi + 1) / 2 * sp[hf]
    pos = (np.arange(n[hf]) + 0.5) * sp[hf]
    ins[hf] = np.abs(pos - c) <= 192.0
    cov = lung & ins[0][:, None, None] & ins[1][None, :, None] & ins[2][None, None, :]
    out["nvreason_lung_inside_pct"] = round(100 * float(cov.sum()) / tot, 2)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--scans", nargs="*", help="default: every data/derived/<scan> with lobe masks")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    scans = a.scans or sorted(p.parents[2].name for p in (ROOT / "data" / "derived").glob("*/segmentation/total/lung_upper_lobe_left.nii.gz"))
    rows = []
    t0 = time.time()
    for cid in scans:
        r = one(cid)
        rows.append(r)
        if r["status"] == "ok" and min(r["ctclip_lung_inside_pct"], r["colipri_lung_inside_pct"], r["nvreason_lung_inside_pct"]) < 100:
            print(f"[{cid}] lung inside: CT-CLIP {r['ctclip_lung_inside_pct']} %, COLIPRI {r['colipri_lung_inside_pct']} %, "
                  f"NV-Reason-CT {r['nvreason_lung_inside_pct']} %; scan extent {r['scan_extent_mm']} mm", flush=True)
    keys = ["scan", "status", "shape", "spacing_mm", "head_foot_axis", "scan_extent_mm", "lung_extent_mm", "lung_voxels",
            "ctclip_lung_inside_pct", "ctclip_axes_cutting_lung", "colipri_lung_inside_pct", "colipri_axes_cutting_lung", "nvreason_lung_inside_pct"]
    with open(out / "coverage.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    ok = [r for r in rows if r["status"] == "ok"]
    summ = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "script": "scripts/emphysema_model_coverage.py", "scans": len(rows), "ok": len(ok),
            "not_ok": [(r["scan"], r["status"]) for r in rows if r["status"] != "ok"], "seconds": round(time.time() - t0, 1)}
    for m in ("ctclip", "colipri", "nvreason"):
        v = np.array([r[f"{m}_lung_inside_pct"] for r in ok])
        summ[m] = {"scans_with_lung_cut": int((v < 100).sum()), "scans_below_99pct": int((v < 99).sum()), "scans_below_95pct": int((v < 95).sum()),
                   "min_pct": float(v.min()) if len(v) else None,
                   "cut_scans": sorted([(r["scan"], r[f"{m}_lung_inside_pct"]) for r in ok if r[f"{m}_lung_inside_pct"] < 100], key=lambda x: x[1])}
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if k not in ("ctclip", "colipri", "nvreason") else {kk: vv for kk, vv in v.items() if kk != "cut_scans"}) for k, v in summ.items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
