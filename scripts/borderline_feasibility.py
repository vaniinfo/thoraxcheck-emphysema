"""BF1: can existing data fill the strata near 5 %? (configs/borderline_feasibility_v1.json, docs/parenchyma/76). Method A only, saved
CTs and lobe masks, CPU. Not a cohort selection. Reads neither report labels nor older density values. Per-scan values stay local.

Usage: .venv/Scripts/python.exe scripts/borderline_feasibility.py --out runs/BF1_<name> [--workers 8]"""
from __future__ import annotations

import argparse
import csv
import json
import math
import multiprocessing as mp
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
CONFIG = ROOT / "configs/borderline_feasibility_v1.json"


def stratum(low: int, n: int, strata) -> str:
    """Lower limit included, upper limit excluded; whole counts."""
    if n <= 0 or not 0 <= low <= n:
        raise ValueError("impossible counts")
    for name, a, b in strata:
        if a * n <= 100 * low < b * n:
            return name
    raise ValueError("outside all strata")


def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 1.0]
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [max(0.0, (c - h) / d), min(1.0, (c + h) / d)]


def frame(cfg) -> tuple[list[dict], dict]:
    from lung_ct.parenchyma.eligibility import collect, patient_of
    gate = json.loads((ROOT / cfg["gates"]["protected_config"]).read_text(encoding="utf-8"))["protected_sources"]
    protected = set()
    for s in gate:
        if s["category"] not in cfg["gates"]["unavailable_here"]:
            protected |= set().union(*collect(ROOT, [s]).values())
    used = set()
    for run in cfg["gates"]["already_analysed"]:
        for p in (ROOT / run / "_study_team_only").iterdir():
            used |= {f"valid_{x}" for x in re.findall(r"valid_(\d+)", p.read_text(encoding="utf-8", errors="ignore"))}
    with open(ROOT / cfg["frame"]["file"], encoding="utf-8", newline="") as f:
        rows = [{k: r[k] for k in cfg["frame"]["columns_read"]} for r in csv.DictReader(f)]
    by = {}
    for r in rows:
        by.setdefault(patient_of(r["case"]), []).append(r)
    flow = {"scans in the frame": len(rows), "patients": len(by)}
    left = {p: v for p, v in by.items() if p not in protected}
    flow["removed: protected or seen by readers"] = len(by) - len(left)
    n = len(left)
    left = {p: v for p, v in left.items() if p not in used}
    flow["removed: already in the 33 + 5 scan analyses frame"] = n - len(left)
    flow["patients left"] = len(left)
    e = cfg["eligible_main"]
    out, why, sharp = [], Counter(), 0
    for p in sorted(left):
        r = sorted(left[p], key=lambda x: x["case"])[0]
        if r["qc_status"] != "ok" or r["hu_valid"] != "True" or r["laterality_verified"] != "True" or r["lobes_missing"] or r["coverage_cut"] != "False":
            why["quality check not passed"] += 1
        elif r["contrast"] != e["contrast"]:
            why["contrast not confirmed absent"] += 1
        elif float(r["z_spacing_mm"]) > e["max_z_spacing_mm"]:
            why["slice spacing above 3 mm"] += 1
        elif r["kernel_class"] != e["kernel_class"]:
            sharp += 1
        else:
            out.append(r)
    flow.update(why)
    flow["sharp kernel (separate group, not measured)"] = sharp
    flow["eligible, main group"] = len(out)
    flow["mask type of the main group"] = dict(Counter(r["seg_mode"].split(",")[0] for r in out))
    return out, flow


def measure(r: dict) -> dict:
    import nibabel as nib
    from _paths import CTRATE_DATASETS
    from lung_ct.parenchyma import methods as M
    from lung_ct.parenchyma.hu import check_hu, nifti_native_hu
    from lung_ct.qct.engine import spacing_from_affine
    t0 = time.time()
    out = {"case": r["case"], "poor_inflation_flag": r["poor_inflation_flag"], "status": "measured", "reason": None}
    try:
        base = Path(CTRATE_DATASETS) / "calib400"
        seg = base / "derived" / r["case"]
        seg = seg if (seg / "total").exists() else seg / "segmentation"
        img = nib.load(str(base / "volumes" / f"{r['case']}.nii.gz"))
        hu = nifti_native_hu(img)
        check_hu(hu)
        spacing_from_affine(img.affine, 1e-4)
        lobes = {}
        for k, rel in json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))["lobes"].items():
            m = nib.load(str(seg / f"{rel}.nii.gz"))
            if m.shape != img.shape or not np.allclose(m.affine, img.affine, atol=1e-3):
                raise ValueError("mask not on the CT grid")
            lobes[k] = np.asanyarray(m.dataobj) > 0
            if not lobes[k].any():
                raise ValueError("empty lobe mask")
        idx, _ = M.lobe_index(lobes, hu.shape)
        v = hu[idx > 0]
        out.update(n=int(v.size), low=int((v <= -950).sum()))
    except Exception as e:  # reported, never dropped
        out.update(status="failed", reason=f"{type(e).__name__}: {str(e)[:120]}")
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    out = a.out if a.out.is_absolute() else ROOT / a.out
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    g = lambda *x: subprocess.run(["git", *x], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    if g("status", "--porcelain", "--", "configs/borderline_feasibility_v1.json", "scripts/borderline_feasibility.py"):
        raise SystemExit("design or code is not committed")
    el, flow = frame(cfg)
    order = np.random.default_rng(cfg["order"]["seed"]).permutation(len(el))[:cfg["cap"]]
    todo = [el[i] for i in order]
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with mp.get_context("spawn").Pool(a.workers) as pl:
        res = pl.map(measure, todo, chunksize=1)
    (out / "per_scan_local.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    ok = [r for r in res if r["status"] == "measured"]

    def table(rs):
        k = Counter(stratum(r["low"], r["n"], cfg["strata"]) for r in rs)
        t = {}
        for name, *_ in cfg["strata"]:
            ci, target = wilson(k[name], len(rs)), cfg["targets"][name]
            t[name] = {"patients": k[name], "share_pct": round(100 * k[name] / len(rs), 1) if rs else None, "ci95_pct": [round(100 * x, 1) for x in ci], "target": target,
                       "patients_to_screen": round(target * len(rs) / k[name]) if k[name] else None, "range": [round(target / ci[1]), round(target / ci[0]) if ci[0] > 1e-9 else None]}
        near = k["3 to below 5 %"] + k["5 to below 8 %"]
        return {"n": len(rs), "strata": t, "from_3_to_below_8": {"patients": near, "ci95_pct": [round(100 * x, 1) for x in wilson(near, len(rs))]}}
    agg = {"config_id": cfg["config_id"], "git_commit": g("rev-parse", "HEAD"), "flow": flow, "measured": len(ok), "failed": dict(Counter(r["reason"] for r in res if r["status"] != "measured")),
           "all": table(ok), "inflation_flag_false": table([r for r in ok if r["poor_inflation_flag"] == "False"]), "inflation_flag_true": table([r for r in ok if r["poor_inflation_flag"] == "True"]),
           "wall_s": round(time.time() - t0), "cpu_s_sum": round(sum(r["seconds"] for r in res))}
    (out / "aggregate.json").write_text(json.dumps(agg, indent=1), encoding="utf-8")
    print(json.dumps({k: agg[k] for k in ("flow", "measured", "failed", "wall_s")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
