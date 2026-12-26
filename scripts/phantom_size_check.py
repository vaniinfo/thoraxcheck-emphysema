"""PH1: physical size of known phantom lesions after DICOM reading (configs/phantom_size_check_v1.json, docs/parenchyma/78).
Usage: .venv/Scripts/python.exe scripts/phantom_size_check.py --series <folder with the one series> --out runs/PH1_<name>"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
CONFIG = ROOT / "configs/phantom_size_check_v1.json"


def ball(radius_mm: float, sp) -> np.ndarray:
    r = [int(radius_mm / s) for s in sp]
    g = np.meshgrid(*[np.arange(-k, k + 1) * s for k, s in zip(r, sp)], indexing="ij")
    return sum(x ** 2 for x in g) <= radius_mm ** 2 + 1e-9


def core_hu(hu, pos, sp) -> float:
    d = distance(hu.shape, pos, sp, box := box_around(hu.shape, pos, sp, 2.0))
    return float(np.median(hu[box][d <= 2.0]))


def box_around(shape, pos, sp, r):
    return tuple(slice(max(0, int(np.floor(p - r / s)) - 1), min(n, int(np.ceil(p + r / s)) + 2)) for p, s, n in zip(pos, sp, shape))


def distance(shape, pos, sp, box):
    g = np.meshgrid(*[(np.arange(b.start, b.stop) - p) * s for b, p, s in zip(box, pos, sp)], indexing="ij")
    return np.sqrt(sum(x ** 2 for x in g))


def lesion(hu, pos, sp, nominal_r: float) -> dict:
    """Mask of one lesion (primary: vessels cut by an opening), in a local box. Returns counts, never a tuned value."""
    core = core_hu(hu, pos, sp)
    if core < -800:
        return {"found": False, "core_hu": core}
    box = box_around(hu.shape, pos, sp, nominal_r + 10)
    v, d = hu[box], distance(hu.shape, pos, sp, box)
    shell = v[(d >= nominal_r + 3) & (d <= nominal_r + 8) & (v < -850)]
    if not shell.size:
        return {"found": False, "core_hu": core, "reason": "no air around the lesion"}
    bg = float(np.median(shell))
    thr = (core + bg) / 2
    raw = (v >= thr) & (d <= nominal_r + 5)

    def nearest(m):
        lab, n = ndimage.label(m)
        if not n:
            return np.zeros_like(m)
        i = np.unravel_index(np.argmin(np.where(m, d, np.inf)), m.shape)
        return lab == lab[i]
    cut = nearest(ndimage.binary_opening(raw, structure=ball(2.0, sp)))
    return {"found": True, "core_hu": core, "background_hu": bg, "threshold_hu": thr, "voxels": int(cut.sum()), "voxels_no_opening": int(nearest(raw).sum()), "box": box, "mask": cut}


def choose_direction(hu, lesions, sp) -> dict:
    nz = hu.shape[2]
    n = {k: sum(core_hu(hu, (c, r, f(i)), sp) >= -800 for _, _, c, r, i, _ in lesions) for k, f in (("from_first", lambda i: i - 1), ("from_last", lambda i: nz - i))}
    return {"found": n, "used": max(n, key=n.get), "tie": len(set(n.values())) == 1}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--series", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    out = a.out if a.out.is_absolute() else ROOT / a.out
    if subprocess.run(["git", "status", "--porcelain", "--", "configs/phantom_size_check_v1.json", "scripts/phantom_size_check.py"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        raise SystemExit("design or code is not committed")
    import dicom_reference_reader as R
    import SimpleITK as sitk
    from lung_ct.ingest import dicom_series as D
    from lung_ct.qct.engine import spacing_from_affine, voxel_ml
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    ours = D.load(a.series, padding="keep")
    hu, sp = np.asarray(ours["hu"]), spacing_from_affine(ours["affine_ras"], 1e-4)     # x to the left, y to the back, z to the head
    heads = sorted((R.parse(p) for p in a.series.glob("*.dcm")), key=lambda h: R.ds(h["ImagePositionPatient"])[2])
    ref = np.stack([(R.stored(h) * float(h["RescaleSlope"]) + float(h["RescaleIntercept"])).T for h in heads], axis=2)
    z = [R.ds(h["ImagePositionPatient"])[2] for h in heads]
    ps = R.ds(heads[0]["PixelSpacing"])
    ref_mm3 = ps[0] * ps[1] * (z[-1] - z[0]) / (len(z) - 1)
    if ref.shape != hu.shape or (ref != hu).any():
        raise SystemExit("loader and reference reader differ; stop")
    L = cfg["reference"]["lesions"]
    way = choose_direction(hu, L, sp)
    rows = []
    for no, side, c, r, i, true in L:
        k = i - 1 if way["used"] == "from_first" else hu.shape[2] - i
        big = true >= 2000
        m, m2 = (lesion(x, (c, r, k), sp, 10.0 if big else 5.0) for x in (hu, ref))
        row = {"lesion": no, "side": side, "class": "large" if big else "small", "true_ul": true, "found": m["found"], "core_hu": m["core_hu"]}
        if m["found"]:
            vol = 1000 * voxel_ml(sp) * m["voxels"]
            im = sitk.GetImageFromArray(m["mask"].astype(np.uint8).transpose(2, 1, 0))
            im.SetSpacing(sp)
            f = sitk.LabelShapeStatisticsImageFilter()
            f.Execute(im)
            row.update(background_hu=m["background_hu"], volume_ul=vol, error_pct=100 * (vol / true - 1), error_no_opening_pct=100 * (1000 * voxel_ml(sp) * m["voxels_no_opening"] / true - 1),
                       tools_agree=bool(m["voxels"] == m2["voxels"] == f.GetNumberOfPixels(1) and abs(m2["voxels"] * ref_mm3 / vol - 1) < 1e-6 and abs(f.GetPhysicalSize(1) / vol - 1) < 1e-6),
                       left_side_correct=bool((ours["affine_ras"] @ [c, r, k, 1])[0] < 0) == (side == "left"))
        rows.append(row)
    e = {g: [x["error_pct"] for x in rows if x["found"] and x["class"] == g] for g in ("large", "small")}
    res = {"P1": len(e["large"]) + len(e["small"]) == 12, "P2": bool(e["large"]) and abs(float(np.median(e["large"]))) <= 5, "P3": len(e["large"]) == 8 and max(map(abs, e["large"])) <= 10.4,
           "P4": len(e["small"]) == 4 and max(map(abs, e["small"])) <= 20, "P5": all(x.get("tools_agree") for x in rows)}
    o = {"config_id": cfg["config_id"], "direction": way, "voxel_mm": sp, "acceptance": res, "median_error_pct": {g: float(np.median(v)) if v else None for g, v in e.items()}, "lesions": rows}
    out.mkdir(parents=True, exist_ok=True)
    (out / "phantom_result.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in o.items() if k != "lesions"}))
    for x in rows:
        print({k: round(v, 1) if isinstance(v, float) else v for k, v in x.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
