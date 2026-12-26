"""Same CT, same mask: our engine against 3D Slicer and CIP (configs/software_comparison_v1.json, docs/parenchyma/63 stage 1).

  prepare   write masks and our values                 (project environment)
  run       start Slicer without a window on the prepared cases (scripts/software_comparison_slicer.py)
  compare   compare and write aggregate + local tables (project environment)
Everything stays on this computer. Outputs hold research codes only; job files with paths stay in <run>/local.
Usage: .venv/Scripts/python.exe scripts/software_comparison.py prepare|run|compare --run runs/SC1_... [--tools <folder with slicer_5.12.4, src, cip_deps>]"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from lung_ct.parenchyma import methods as M  # noqa: E402
from lung_ct.qct import criterion as K  # noqa: E402
from lung_ct.qct import engine as E0  # noqa: E402
from lung_ct.qct import engine_v1_1 as E1  # noqa: E402

CFG = json.loads((ROOT / "configs/software_comparison_v1.json").read_text(encoding="utf-8"))
PQ2 = ROOT / "runs/PQ2_parenchyma_existing_masks_20261225_074000"
EDGES = np.arange(-1100, 201, 10)


def ours(hu, mask, vml):
    v = hu[mask].astype(np.float64)
    n = v.size
    h = np.histogram(v[(v >= EDGES[0]) & (v < EDGES[-1])], bins=EDGES)[0]
    return {"n": n, "lt": int((v < -950).sum()), "le": int((v <= -950).sum()), "volume_ml": n * vml, "perc15": float(np.percentile(v, 15)), "mean": float(v.mean()),
            "median": float(np.median(v)), "sd": float(v.std()), "hist": h.astype(int).tolist()}


def save_mask(m, aff, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    nib.save(nib.Nifti1Image(m.astype(np.uint8), aff), p)


def corners(aff, shape):
    return [(aff @ [i, j, k, 1])[:3].tolist() for i in (0, shape[0] - 1) for j in (0, shape[1] - 1) for k in (0, shape[2] - 1)]


def centroid(aff, m):
    return (aff @ np.append(np.argwhere(m).mean(0), 1))[:3].tolist()


def synthetic(run: Path) -> list[dict]:
    """Counts are fixed by construction (known), not measured."""
    out = []
    specs = [("S1", [0.7, 0.8, 2.5], (1, 1, 1), (np.int16, 1, 0), 480, 20), ("S2", [0.9, 0.9, 1.0], (-1, -1, 1), (np.int16, 1, 0), 499, 1), ("S3", [0.6, 0.7, 5.0], (-1, 1, -1), (np.uint16, 1, -1024), 499, 0),
             ("S4", [1.0, 0.5, 1.25], (1, -1, 1), (np.int16, 2, -1000), 0, 0)]
    for name, sp, sign, (dt, slope, inter), low, at in specs:
        rng = np.random.default_rng(sum(map(ord, name)))
        hu = np.full((40, 36, 30), 40, np.int32)
        m = np.zeros(hu.shape, bool)
        m[4:24, 7:27, 2:27] = True                                                     # 20 x 20 x 25 = 10,000 voxels, off-centre
        v = np.concatenate([np.full(low, -980), np.full(at, -950), -940 + 2 * rng.integers(0, 60, 10000 - low - at)])
        hu[m] = rng.permutation(v)
        hu[:3] = -1000                                                                 # air outside the mask must not be counted
        aff = np.diag([s * g for s, g in zip(sp, sign)] + [1.0])
        aff[:3, 3] = [-20.5, 13.25, -101.0]
        img = nib.Nifti1Image(((hu - inter) // slope).astype(dt), aff)
        img.header.set_slope_inter(slope, inter)
        p = run / "local/synthetic" / f"{name}_ct.nii.gz"
        p.parent.mkdir(parents=True, exist_ok=True)
        nib.save(img, p)
        q = run / "local/synthetic" / f"{name}_mask.nii.gz"
        save_mask(m, aff, q)
        vml = float(np.prod(sp)) / 1000
        got = ours(np.rint(np.asanyarray(nib.load(p).dataobj)).astype(np.int32), m, vml)
        out.append({"code": name, "kind": "synthetic", "ct": str(p), "masks": {"A": str(q)}, "corners": corners(aff, hu.shape), "ours": {"A": got}, "centroid": {"A": centroid(aff, m)},
                    "known": {"n": 10000, "lt": low, "le": low + at, "volume_ml": 10000 * vml}})
    return out


def one_scan(a):
    code, case, run = a
    c1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    e0 = E0.load_config(ROOT / "configs/qct_engine_v1.json")
    crit = K.load_criterion(ROOT / "configs/research_criterion_v1.json")
    seg = ROOT / "data/derived" / case / "segmentation"
    ct = Path(json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))["ct_file"])
    ct = ct if ct.is_absolute() else ROOT / ct
    f = lambda d: {k: seg / f"{r}.nii.gz" for k, r in d.items()}  # noqa: E731
    hu, aff, lobes, st = E0.load_nifti_inputs(ct, f(c1["lobes"]), f(c1["structures"]), e0)
    rec = json.loads((PQ2 / "cases" / f"{code}.json").read_text(encoding="utf-8"))
    sp = E0.spacing_from_affine(aff, 1e-4)
    r = E1.measure(hu, aff, lobes, st, e0, crit, {"kernel_group": rec["meta"]["kernel_class"], "slice_spacing_mm": sp[int(np.argmax(np.abs(aff[2, :3])))]})
    idx, _ = M.lobe_index(lobes, hu.shape)
    masks = M.method_masks(idx, st)["masks"]
    vml, res = E0.voxel_ml(sp), {}
    for m, k in masks.items():
        save_mask(k, aff, Path(run) / "local/masks" / f"{code}_{m}.nii.gz")
        res[m] = ours(hu, k, vml)
        w, old = r["methods"][m]["regions"]["lung"], rec["methods"][m]["lung"]
        if (res[m]["n"], res[m]["lt"], res[m]["le"]) != (w["voxels"], w["n_below"]["-950"], w["n_at_or_below_primary"]) or (w["voxels"], w["n_below"]["-950"]) != (old["voxels"], old["n_below_950"]):
            raise RuntimeError(f"{code} {m}: engine 1.1.0, the masks and the archived run do not agree")
    return {"code": code, "kind": "scan", "ct": str(ct), "masks": {m: str(Path(run) / "local/masks" / f"{code}_{m}.nii.gz") for m in masks}, "corners": corners(aff, hu.shape), "ours": res,
            "centroid": {m: centroid(aff, k) for m, k in masks.items()}, "kernel": rec["meta"]["kernel_class"]}


def select() -> tuple[list, dict]:
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(PQ2 / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    groups, n = {"soft": [], "sharp": []}, 0
    for p in sorted((PQ2 / "cases").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        ok = all(d["methods"].get(m, {}).get("lung", {}).get("voxels") for m in "ABCD")
        n += ok
        g = groups.get(d["meta"]["kernel_class"])
        if ok and g is not None and len(g) < 5:
            g.append((d["code"], ids[d["code"]]))
    return groups["soft"] + groups["sharp"], {"eligible": n, "soft": len(groups["soft"]), "sharp": len(groups["sharp"])}


def prepare(run):
    (run / "local").mkdir(parents=True, exist_ok=True)
    cases = synthetic(run)
    sel, info = select()
    with ProcessPoolExecutor(5) as ex:
        cases += list(ex.map(one_scan, [(c, i, str(run)) for c, i in sel]))
    (run / "local/jobs.json").write_text(json.dumps(cases), encoding="utf-8")
    (run / "selection.json").write_text(json.dumps({**info, "rule": CFG["stage_scans"]["rule"]}, indent=1), encoding="utf-8")
    print(info, len(cases), "cases; engine 1.1.0 = archived run for every selected scan")


def start(run, tools, workers=5):
    n = len(json.loads((run / "local/jobs.json").read_text(encoding="utf-8")))
    tmp = Path(tools) / "tmp"
    tmp.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")} | {"TMP": str(tmp), "TEMP": str(tmp), "SC_TOOLS": str(tools), "SC_RUN": str(run)}
    P = []
    for w in range(workers):
        P.append(subprocess.Popen([f"{tools}/slicer_5.12.4/Slicer.exe", "--no-main-window", "--no-splash", "--disable-settings", "--ignore-slicerrc", "--testing", "--python-script",
                                   str(ROOT / "scripts/software_comparison_slicer.py")], env=env | {"SC_PART": ",".join(str(i) for i in range(w, n, workers))},
                                  stdout=open(run / "local" / f"slicer_{w}.log", "w"), stderr=subprocess.STDOUT))
    print("exit codes", [p.wait(timeout=540) for p in P])


def compare(run):
    X, rows = CFG["expected"], []
    for c in json.loads((run / "local/jobs.json").read_text(encoding="utf-8")):
        p = run / "local/slicer" / f"{c['code']}.json"
        if not p.exists():
            rows.append({"code": c["code"], "kind": c["kind"], "method": "-", "failed": "no result from Slicer"})
            continue
        s = json.loads(p.read_text(encoding="utf-8"))
        dc = float(np.abs(np.array(sorted(map(tuple, np.round(c["corners"], 6)))) - np.array(sorted(map(tuple, np.round(s["corners"], 6))))).max())
        for m, o in c["ours"].items():
            t = s["methods"][m]
            v, st, cp = t["vtk"], t["segment_statistics"], t["cip"]
            r = {"code": c["code"], "kind": c["kind"], "method": m, "corner_mm": dc, "centroid_mm": float(np.abs(np.array(c["centroid"][m]) - t["centroid"]).max()),
                 "n_slicer": st["voxel_count"] - o["n"], "n_vtk": v["n"] - o["n"], "lt_vtk": v["lt"] - o["lt"], "le_vtk": v["le"] - o["le"], "lt_cip": round(cp["LAA950"] * o["n"]) - o["lt"],
                 "laa_cip_points": 100 * cp["LAA950"] - 100 * o["lt"] / o["n"], "volume_slicer_rel": st["volume_mm3"] / 1000 / o["volume_ml"] - 1, "volume_cip_rel": cp["Volume"] * 1000 / o["volume_ml"] - 1,
                 "lav_ml": v["lt"] * t["voxel_mm3"] / 1000 - o["lt"] * o["volume_ml"] / o["n"], "perc15_cip": cp["Perc15"] - o["perc15"], "mean_slicer": st["mean"] - o["mean"], "mean_cip": cp["HUMean"] - o["mean"],
                 "median_slicer": st["median"] - o["median"], "median_cip": cp["HUMedian"] - o["median"], "sd_slicer": st["stdev"] - o["sd"], "sd_cip": cp["HUStd"] - o["sd"],
                 "histogram": sum(a != b for a, b in zip(v["hist"], o["hist"]))}
            if "known" in c:
                k = c["known"]
                r["known_ok"] = (o["n"], o["lt"], o["le"]) == (k["n"], k["lt"], k["le"]) and (v["n"], v["lt"], v["le"]) == (k["n"], k["lt"], k["le"]) and abs(st["volume_mm3"] / 1000 / k["volume_ml"] - 1) < 1e-6
            r["as_expected"] = all(r[q] == 0 for q in ("n_slicer", "n_vtk", "lt_vtk", "le_vtk", "lt_cip", "histogram")) and all(abs(r[q]) <= X["volume_relative"] for q in ("volume_slicer_rel", "volume_cip_rel")) \
                and abs(r["laa_cip_points"]) <= X["laa_points"] and abs(r["perc15_cip"]) <= X["perc15_hu"] and max(abs(r["mean_slicer"]), abs(r["mean_cip"])) <= X["mean_hu"] and max(dc, r["centroid_mm"]) <= X["corner_mm"]
            rows.append(r)
    (run / "local/differences.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    agg = {}
    for kind in ("synthetic", "scan"):
        q = [r for r in rows if r["kind"] == kind and "failed" not in r]
        agg[kind] = {"cases": len({r["code"] for r in q}), "comparisons": len(q), "as_expected": sum(r["as_expected"] for r in q), "failed_cases": sum("failed" in r for r in rows if r["kind"] == kind),
                     "known_answer_ok": sum(r.get("known_ok", False) for r in q) if kind == "synthetic" else None, "largest_absolute_difference": {k: max(abs(r[k]) for r in q) for k in q[0] if isinstance(q[0][k], (int, float)) and k not in ("as_expected", "known_ok")}}
    (run / "aggregate.json").write_text(json.dumps(agg, indent=1), encoding="utf-8")
    print(json.dumps(agg, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["prepare", "run", "compare"])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--tools", help="folder with slicer_5.12.4, src/ChestImagingPlatform and cip_deps; needed for run")
    a = ap.parse_args()
    if a.stage == "run" and not a.tools:
        ap.error("run needs --tools")
    run = a.run if a.run.is_absolute() else ROOT / a.run
    {"prepare": lambda: prepare(run), "run": lambda: start(run, a.tools), "compare": lambda: compare(run)}[a.stage]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
