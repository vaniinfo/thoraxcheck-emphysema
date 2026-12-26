"""Regression of the versioned QCT engine (src/lung_ct/qct/engine.py, configs/qct_engine_v1.json) against the 33 Phase 2
measurements (runs/PQ2_parenchyma_existing_masks_20261225_074000). Reads PQ2 read-only; never rewrites historical results.

Expected: identical voxel counts, volumes, LAA, LAV, mean / median / SD / Perc15 and removal attribution for methods A-D,
whole lung and every lobe. One documented, expected difference: histogram binning. The stored PQ2 histograms (as written by
that run) used np.histogram (last bin closed, [190, 200]) AND an 'above' count of HU >= +200, so voxels at exactly +200 HU
were counted twice (docs/parenchyma/13 section 6). The engine uses half-open bins [190, 200) and counts '>= 200' once.
Required relation: all bins except the last identical; below-range identical; engine '>= 200' == PQ2 'above';
PQ2 last bin - engine last bin == n(+200) == PQ2 histogram total - measured voxels (the double count). Nothing else may differ.

Usage: .venv/Scripts/python.exe scripts/qct_engine_regression.py [--workers 2]
Writes runs/QE1_qct_engine_regression_<time>/ (no patient ids outside _study_team_only/).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import multiprocessing as mp
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
PQ2 = ROOT / "runs/PQ2_parenchyma_existing_masks_20261225_074000"
CFG = ROOT / "configs/qct_engine_v1.json"
CFG1 = ROOT / "configs/parenchyma_feasibility_v1.json"
EXACT = ("voxels", "volume_ml", "mean_hu", "median_hu", "sd_hu", "perc15_hu", "segmented_voxels", "removed_voxels", "erosion_voxels",
         "airway_voxels", "vessel_voxels", "mediastinal_voxels", "airway_any_voxels", "vessel_any_voxels", "airway_vessel_overlap_voxels",
         "n_below_950", "n_below_910")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def low_priority():
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.SetPriorityClass.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)
    except Exception:
        pass


def work(item: dict) -> dict:
    from lung_ct.qct import engine as E
    t0 = time.time()
    code, case, inp = item["code"], item["case"], item["inputs"]
    cfg = E.load_config(CFG)
    cfg1 = json.loads(CFG1.read_text(encoding="utf-8"))
    seg = ROOT / "data/derived" / case / "segmentation"
    out = {"code": code, "differences": [], "histogram_moved_at_plus200": {}, "seconds": None}
    ct = Path(inp["ct"]) if Path(inp["ct"]).is_absolute() else ROOT / inp["ct"]
    if sha(ct) != inp["ct_sha256"]:
        out["differences"].append("CT sha256 differs from PQ2 inputs")
        return out
    for rel, h in inp["masks_sha256"].items():
        if sha(seg / f"{rel}.nii.gz") != h:
            out["differences"].append(f"mask {rel} sha256 differs from PQ2 inputs")
    if out["differences"]:
        return out
    hu, aff, lobes, st = E.load_nifti_inputs(ct, {k: seg / f"{v}.nii.gz" for k, v in cfg1["lobes"].items()},
                                             {k: seg / f"{v}.nii.gz" for k, v in cfg1["structures"].items()}, cfg)
    res = E.measure(hu, aff, lobes, st, cfg, provenance={"code": code, "ct_sha256": inp["ct_sha256"]})
    res2 = E.measure(hu, aff, lobes, st, cfg, provenance={"code": code, "ct_sha256": inp["ct_sha256"]})
    out["deterministic"] = res["result_sha256"] == res2["result_sha256"]
    E.write_outputs(code, res, Path(item["out"]) / "engine_results")
    old = json.loads((PQ2 / "cases" / f"{code}.json").read_text(encoding="utf-8"))
    out["status"] = res["status"]
    if res["status"] != "measured":
        out["differences"].append(f"engine status {res['status']}: {res['reason']}")
        return out
    out["consistency_checks"] = res["consistency"]["checks"]
    n_cmp = 0
    for m in "ABCD":
        for r in ("RUL", "RML", "RLL", "LUL", "LLL", "lung"):
            n, o = res["methods"][m]["regions"][r], old["methods"][m][r]
            nn = dict(n, n_below_950=n["n_below"]["-950"], n_below_910=n["n_below"]["-910"])
            for k in EXACT:
                n_cmp += 1
                if nn[k] != o[k]:
                    out["differences"].append(f"{m}/{r} {k}: engine {nn[k]} vs PQ2 {o[k]}")
            for k in ("laa_pct", "lav_ml"):
                n_cmp += 1
                if n[k] != o[k]:
                    out["differences"].append(f"{m}/{r} {k}: engine {n[k]} vs PQ2 {o[k]}")
            n_cmp += 1
            if n["laa_le_primary_pct"] != o["laa950_le_pct"]:
                out["differences"].append(f"{m}/{r} laa950_le_pct differs")
            if r == "lung":
                n_cmp += 1
                if n.get("research_classification") != o.get("research_classification"):
                    out["differences"].append(f"{m} research classification differs")
            hn, ho = n["histogram"], old["histograms"]["by_method"][m][r]
            moved = ho["counts"][-1] - hn["counts"][-1]
            pq2_total = sum(ho["counts"]) + ho["below_first_edge"] + ho["above_last_edge"]
            ok = (hn["counts"][:-1] == ho["counts"][:-1] and hn["below_lo"] == ho["below_first_edge"] and moved >= 0
                  and hn["at_or_above_hi"] == ho["above_last_edge"] and pq2_total - n["voxels"] == moved)
            n_cmp += 1
            if not ok:
                out["differences"].append(f"{m}/{r} histogram differs beyond the documented +200 HU edge rule")
            out["histogram_moved_at_plus200"][f"{m}/{r}"] = moved
    out["fields_compared"] = n_cmp
    out["result_sha256"] = res["result_sha256"]
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    low_priority()
    from lung_ct.qct import engine as E
    t0 = datetime.now(timezone.utc)
    out = ROOT / "runs" / f"QE1{'_SMOKE' if a.limit else ''}_qct_engine_regression_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    inputs = json.loads((PQ2 / "_study_team_only/inputs_with_ids.json").read_text(encoding="utf-8"))
    rec = list(csv.DictReader(open(PQ2 / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8")))
    items = [{"code": r["code"], "case": r["case"], "inputs": inputs[r["case"]], "out": str(out)}
             for r in sorted(rec, key=lambda r: r["code"]) if r["phase2_status"] == "measured"]
    if a.limit:
        items = items[:a.limit]
    print(f"{len(items)} PQ2 measured scans; engine {E.ENGINE_VERSION}", flush=True)
    res = []
    with mp.get_context("spawn").Pool(a.workers, initializer=low_priority) as pl:
        for r in pl.imap_unordered(work, items):
            res.append(r)
            print(f"[{r['code']}] {len(r['differences'])} differences, moved@+200 total {sum(r['histogram_moved_at_plus200'].values())} ({r['seconds']} s)", flush=True)
    res.sort(key=lambda r: r["code"])
    summ = {"engine": {"name": E.ENGINE_NAME, "version": E.ENGINE_VERSION, "config": str(CFG.relative_to(ROOT)),
                       "config_sha256": E.config_sha256(E.load_config(CFG)), "config_file_sha256": sha(CFG)},
            "reference_run": str(PQ2.relative_to(ROOT)), "reference_modified": False,
            "scans": len(res), "scans_identical_apart_from_documented_histogram_edge": sum(not r["differences"] for r in res),
            "fields_compared": sum(r.get("fields_compared", 0) for r in res),
            "all_deterministic": all(r.get("deterministic") for r in res),
            "regions_with_voxels_at_plus200_moved": sum(v > 0 for r in res for v in r["histogram_moved_at_plus200"].values()),
            "voxels_at_plus200_moved_whole_lung_method_A_total": sum(r["histogram_moved_at_plus200"].get("A/lung", 0) for r in res),
            "per_scan": res, "environment": E.environment(),
            "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat()}
    (out / "regression.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summ.items() if k not in ("per_scan",)}, indent=1))
    return 0 if summ["scans_identical_apart_from_documented_histogram_edge"] == summ["scans"] else 1


if __name__ == "__main__":
    sys.exit(main())
