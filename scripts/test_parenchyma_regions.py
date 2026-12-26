"""Independent cross-check of the ten regional measurements of v1.15 viewer pages against the native voxel distributions.

For each page the values embedded by the page builder (scripts/build_parenchyma_viewer.py, regions_v115: cropped RAS arrays, stored
label bits, densitometry._stats) are recomputed here along a different path:
  * the ORIGINAL CT NIfTI in its original orientation (no crop, no reorientation), native HU via parenchyma.hu.nifti_native_hu;
  * the original lobe and structure masks, method masks A-D from the engine's morphology (parenchyma.methods.method_masks:
    erosion / dilation with scipy), not from the page's stored bits;
  * statistics with plain numpy written here (mean, median, population SD, np.percentile 15 'linear', strict < for LAA, <= for LAA_le).
Compared for every method x region: voxel counts and voxels below -950 / -910 exactly; volume, LAA, LAV, mean, median, SD, Perc15
within the page's rounding (2 decimals for HU and mL, 3 for %); segmented voxels exactly; not-measured total = segmented - measured.
Upper = RUL + LUL and lower = RLL + LLL (RML in neither) are re-declared here, not imported from the builder.
Usage: .venv/Scripts/python.exe scripts/test_parenchyma_regions.py --pages runs/PV9_.../clinical/PQ-05_clinical.html ... [--out runs/PV9_.../test_logs/regions]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from lung_ct.parenchyma import hu as HU  # noqa: E402
from lung_ct.parenchyma import methods as M  # noqa: E402

LOBES = ["RUL", "RML", "RLL", "LUL", "LLL"]
GROUPS = {"lung": LOBES, "right": ["RUL", "RML", "RLL"], "left": ["LUL", "LLL"], "upper": ["RUL", "LUL"], "lower": ["RLL", "LLL"], **{k: [k] for k in LOBES}}


def page_data(p: Path) -> dict:
    with open(p, encoding="utf-8") as f:
        for line in f:
            if line.startswith('<script type="application/json" id="pvdata">'):
                return json.loads(re.match(r'<script type="application/json" id="pvdata">(.*)</script>', line.strip()).group(1))
    raise ValueError("no page data")


def check_page(p: Path, run: Path, ids: dict, cfg1: dict) -> dict:
    t0 = time.time()
    d = page_data(p)
    code = d["code"]
    if "regions" not in d:
        return {"page": str(p.relative_to(ROOT)), "code": code, "error": "not a v1.15 page (no regions)"}
    rec = json.loads((run / "cases" / f"{code}.json").read_text(encoding="utf-8"))
    seg = ROOT / "data/derived" / ids[code] / "segmentation"
    man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
    ctp = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
    img = nib.load(str(ctp))
    hu = HU.nifti_native_hu(img)

    def load(rel):
        return np.asanyarray(nib.load(str(seg / f"{rel}.nii.gz")).dataobj) > 0
    lobes = {k: load(r) for k, r in cfg1["lobes"].items()}
    structs = {k: load(r) for k, r in cfg1["structures"].items()}
    idx, _ = M.lobe_index(lobes, hu.shape)
    masks = M.method_masks(idx, structs)["masks"]
    del lobes, structs
    vml = float(np.prod(np.sqrt((img.affine[:3, :3] ** 2).sum(0)))) / 1000.0
    res = {"page": str(p.relative_to(ROOT)), "code": code, "checks": 0, "failures": [], "voxel_ml_rel_diff": abs(vml - rec["voxel_ml"]) / rec["voxel_ml"]}
    tol = {"volume_ml": 0.005, "mean_hu": 0.005, "median_hu": 0.005, "sd_hu": 0.005, "perc15_hu": 0.005, "laa950": 0.0005, "laa950_le": 0.0005, "laa910": 0.0005,
           "lav950_ml": 0.005, "lav910_ml": 0.005, "segmented_volume_ml": 0.005}
    for m in "ABCD":
        mk = masks[m]
        vals_all, ids_all = hu[mk], idx[mk]
        for reg, ln in GROUPS.items():
            sel = np.isin(ids_all, [LOBES.index(x) + 1 for x in ln])
            v = vals_all[sel].astype(np.float64)
            n = v.size
            seg_n = int(np.isin(idx, [LOBES.index(x) + 1 for x in ln]).sum())
            ref = {"voxels": n, "n_below_950": int((v < -950).sum()), "n_below_910": int((v < -910).sum()),
                   "volume_ml": n * rec["voxel_ml"], "mean_hu": v.mean(), "median_hu": np.median(v), "sd_hu": v.std(), "perc15_hu": np.percentile(v, 15),
                   "laa950": 100.0 * (v < -950).sum() / n, "laa950_le": 100.0 * (v <= -950).sum() / n, "laa910": 100.0 * (v < -910).sum() / n,
                   "lav950_ml": (v < -950).sum() * rec["voxel_ml"], "lav910_ml": (v < -910).sum() * rec["voxel_ml"], "segmented_volume_ml": seg_n * rec["voxel_ml"]}
            pg = d["measurements"][m][reg]
            for k, want in ref.items():
                res["checks"] += 1
                got = pg[k]
                good = (got == want) if k in ("voxels", "n_below_950", "n_below_910") else abs(got - want) <= tol[k] + 1e-9
                if not good:
                    res["failures"].append({"method": m, "region": reg, "value": k, "page": got, "independent": float(want)})
            res["checks"] += 2
            if abs(pg["removed_ml"] - (seg_n - n) * rec["voxel_ml"]) > 0.0051:
                res["failures"].append({"method": m, "region": reg, "value": "removed_ml", "page": pg["removed_ml"], "independent": (seg_n - n) * rec["voxel_ml"]})
            parts = pg["erosion_ml"] + pg["airway_ml"] + pg["vessel_ml"] + pg["mediastinal_ml"]
            if abs(parts - pg["removed_ml"]) > 0.021:
                res["failures"].append({"method": m, "region": reg, "value": "reasons add up to removed", "page": parts, "independent": pg["removed_ml"]})
    res["seconds"] = round(time.time() - t0, 1)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pages", nargs="+", required=True, type=Path)
    ap.add_argument("--run", default=Path("runs/PQ2_parenchyma_existing_masks_20261225_074000"), type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    run = a.run if a.run.is_absolute() else ROOT / a.run
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(run / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    cfg1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    out = a.out or ROOT / "runs" / "test_logs" / f"parenchyma_regions_{datetime.now():%Y%m%d_%H%M%S}"
    out = out if out.is_absolute() else ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    allres = []
    for p in a.pages:
        p = p if p.is_absolute() else ROOT / p
        r = check_page(p, run, ids, cfg1)
        allres.append(r)
        (out / f"{p.stem}.json").write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
        print(f"{'PASS' if not r.get('failures') and not r.get('error') else 'FAIL'} {r['code']} {p.name}: {r.get('checks', 0)} values, "
              f"{len(r.get('failures', []))} differences {r.get('error', '')} ({r.get('seconds')} s)", flush=True)
    n_fail = sum(1 for r in allres if r.get("failures") or r.get("error"))
    print(f"{len(allres) - n_fail}/{len(allres)} pages agree with the independent recomputation -> {out.relative_to(ROOT)}")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
