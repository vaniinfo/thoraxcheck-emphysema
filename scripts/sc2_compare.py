"""SC2: compare separately produced lung masks with the saved baseline (configs/independent_segmentation_v1.json, docs/parenchyma/92).

  synthetic  write a body phantom in several storage orders for the model check, no patient data
  gate       judge the model output on the phantom
  prepare    confirm the ten SC1 scans and write the job list
  measure    counts on the native CT, mask differences, checks (one result file per scan, local)
  report     aggregate.json without scan codes, and local tables
Per-scan values stay in <run>/local. Usage: .venv/Scripts/python.exe scripts/sc2_compare.py <stage> --run runs/SC2_..."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import software_comparison as SC1  # noqa: E402
from lung_ct.parenchyma import methods as M  # noqa: E402
from lung_ct.qct import engine as E0  # noqa: E402
from lung_ct.qct import paired as P  # noqa: E402
from lung_ct.qct import segcompare as G  # noqa: E402

CFG_FILE = ROOT / "configs/independent_segmentation_v1.json"
CFG = json.loads(CFG_FILE.read_text(encoding="utf-8"))
RUN1 = ROOT / "runs/SC1_software_comparison_20261226"
IDS = [c["id"] for c in CFG["candidates"]]


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ phantom
def phantom() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Chest-like phantom in RAS order, 1.4 mm in-plane and 2.5 mm slices: skin, fat, muscle, ribs, spine, sternum, heart, aorta,
    trachea, liver dome, stomach side, branching vessels. Drawn, not taken from a patient. Labels 1 right lung, 2 left lung."""
    sh, sp = (260, 210, 130), np.array([1.4, 1.4, 2.5])
    x, y, z = [((np.arange(n) - (n - 1) / 2) * s).astype(np.float32) for n, s in zip(sh, sp)]
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij")
    e = lambda c, r: ((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2 < 1  # noqa: E731
    rng = np.random.default_rng(5)
    taper = np.clip(1 - np.maximum(Z - 40, 0) / 260, 0.5, 1)                         # narrower towards the neck
    r = np.sqrt((X / (165 * taper)) ** 2 + (Y / (112 * taper)) ** 2)
    hu = np.full(sh, -1000.0, np.float32)
    body = r < 1
    hu[body], hu[r < 0.9] = -95, 50
    cage = np.sqrt((X / (138 * taper)) ** 2 + (Y / (90 * taper)) ** 2)
    ribs = (cage > 0.96) & (cage < 1.04) & (((Z + 0.35 * Y + 400) % 26) < 9)
    lungs = np.zeros(sh, np.uint8)
    dome_r, dome_l = Z > -95 - 0.004 * ((X - 68) ** 2 + Y ** 2) + 28, Z > -105 - 0.004 * ((X + 70) ** 2 + Y ** 2) + 25
    heart = e((-28, 28, -38), (56, 44, 58))
    med = (np.abs(X) < 24) & (Y > -45) | (np.abs(X) < 20)
    inside = cage < 0.93
    lungs[inside & (X > 0) & ~med & ~heart & dome_r & (Z < 128)] = 1
    lungs[inside & (X < 0) & ~med & ~heart & dome_l & (Z < 128)] = 2
    hu[lungs > 0] = -860 - 25 * (Y[lungs > 0] / 90)
    for side in (1, -1):                                                              # vessels from the hilum outwards
        for _ in range(45):
            v = np.array([side * rng.uniform(.3, 1), rng.uniform(-.8, .8), rng.uniform(-1, 1)])
            v /= np.linalg.norm(v)
            q = [X - side * 24, Y + 5, Z - 5]
            t = q[0] * v[0] + q[1] * v[1] + q[2] * v[2]
            d2 = q[0] ** 2 + q[1] ** 2 + q[2] ** 2 - t ** 2
            hu[(t > 0) & (d2 < np.clip(5.5 - t / 22, 0.9, None) ** 2) & (lungs > 0)] = 45
    hu[heart] = 45
    hu[ribs] = 420
    hu[(X ** 2 + (Y + 62) ** 2 < 19 ** 2)] = np.where(((Z + 400) % 27) < 22, 260, 80)[(X ** 2 + (Y + 62) ** 2 < 19 ** 2)]
    hu[(np.abs(X) < 16) & (np.abs(Y - 86 * taper) < 6) & (Z > -40) & (Z < 95)] = 250
    hu[((X + 22) ** 2 + (Y + 40) ** 2 < 12 ** 2)] = 48
    hu[(np.abs(X) > 24) & (cage < 0.93) & (X > 0) & ~dome_r] = 60
    hu[(X ** 2 + (Y + 18) ** 2 < 9 ** 2) & (Z > 18)] = -990
    hu += rng.normal(0, 14, sh).astype(np.float32) * body
    return np.rint(hu).astype(np.int16), lungs, np.diag([*sp, 1.0])


def stored(a: np.ndarray, aff: np.ndarray, perm, flip) -> tuple[np.ndarray, np.ndarray]:
    """The same scan in another storage order; the affine follows."""
    b, f = a.transpose(perm), aff[:, [*perm, 3]].copy()
    for ax in range(3):
        if flip[ax]:
            f[:3, 3] += f[:3, ax] * (b.shape[ax] - 1)
            f[:3, ax] *= -1
            b = np.flip(b, ax)
    return np.ascontiguousarray(b), f


ORDERS = {"RAS": ((0, 1, 2), (0, 0, 0)), "LPS": ((0, 1, 2), (1, 1, 0)), "LAS": ((0, 1, 2), (1, 0, 0)), "LPS_repeat": ((0, 1, 2), (1, 1, 0)), "PRI": ((1, 0, 2), (1, 0, 1))}


def synthetic(run: Path) -> None:
    hu, lab, aff = phantom()
    d = run / "local/synthetic"
    d.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, (perm, flip) in ORDERS.items():
        for kind, a in (("ct", hu), ("lungs", lab)):
            b, f = stored(a, aff, perm, flip)
            nib.save(nib.Nifti1Image(b, f), d / f"{name}_{kind}.nii.gz")
        jobs.append({"code": name, "kind": "synthetic", "ct": str(d / f"{name}_ct.nii.gz"), "truth": str(d / f"{name}_lungs.nii.gz")})
    (run / "local/jobs_synthetic.json").write_text(json.dumps(jobs), encoding="utf-8")
    print(len(jobs), "phantom files")


def gate(run: Path) -> dict:
    """The phantom is not anatomy: the gate asks for position, side and repeatability, not for quality."""
    out, ref = {}, {}
    for m in IDS:
        rows, d = {}, run / "local/synthetic_masks" / m
        for name in ORDERS:
            rec = json.loads((d / f"{name}.json").read_text(encoding="utf-8"))
            if rec["status"] != "ok":
                rows[name] = {"status": rec["status"], "error": rec.get("error")}
                continue
            t, c = nib.load(run / "local/synthetic" / f"{name}_lungs.nii.gz"), nib.load(d / f"{name}_lungs.nii.gz")
            T, C = np.asanyarray(t.dataobj), np.asanyarray(c.dataobj)
            rows[name] = {"status": "ok", "grid": T.shape == C.shape and bool(np.allclose(t.affine, c.affine, atol=1e-3)), "dice_right": G.overlap(T == 1, C == 1, 1)["dice"], "dice_left": G.overlap(T == 2, C == 2, 1)["dice"],
                          "side_swapped_dice": max(G.overlap(T == 1, C == 2, 1)["dice"] or 0, G.overlap(T == 2, C == 1, 1)["dice"] or 0), "hash": rec["lungs_array_sha256"], "position_check_dice": rec.get("position_check_dice")}
            u = nib.as_closest_canonical(c)
            w = np.asanyarray(u.dataobj)
            ref.setdefault(m, w)
            rows[name]["agreement_with_first_order"] = G.overlap(ref[m] > 0, w > 0, 1)["dice"]
        g = CFG["synthetic_gate"]
        good = []
        for r in rows.values():
            if r["status"] == "ok" and r["grid"] and r["dice_right"] and r["dice_left"]:
                pos = r["position_check_dice"]
                good.append(pos >= g["position_dice_at_least"] and min(r["dice_right"], r["dice_left"]) > g["recognised_dice_above"] and r["side_swapped_dice"] < g["side_swapped_dice_below"])
        ok = [x for x in good if x]
        out[m] = {"orders": len(rows), "passed": len(ok), "repeat_identical": rows["LPS"].get("hash") is not None and rows["LPS"].get("hash") == rows["LPS_repeat"].get("hash"), "rows": rows}
    (run / "local/gate.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
    return out


# ------------------------------------------------------------------ scans
def prepare(run: Path) -> None:
    old = [c for c in json.loads((RUN1 / "local/jobs.json").read_text(encoding="utf-8")) if c["kind"] == "scan"]
    sel, _ = SC1.select()
    if [c["code"] for c in old] != [c for c, _ in sel] or len({i.rsplit("_", 2)[0] for _, i in sel}) != len(sel):
        raise SystemExit("the SC1 selection cannot be reproduced, or a patient occurs twice")
    jobs = []
    for c, (code, case) in zip(old, sel):
        seg, why = ROOT / "data/derived" / case / "segmentation", []
        man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
        if Path(c["ct"]).resolve() != (Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]).resolve():
            why.append("CT path differs from SC1")
        h = sha(c["ct"])
        if h != man["ct_sha256"]:
            why.append("CT hash differs from the baseline segmentation")
        jobs.append({"code": code, "kind": "scan", "case": case, "kernel": c["kernel"], "ct": c["ct"], "ct_sha256": h, "expected_A": {k: c["ours"]["A"][k] for k in ("n", "lt", "le")}, "ineligible": why,
                     "baseline_provenance": {k: man.get(k) for k in ("run_id", "tasks", "provenance", "status")}})
    (run / "local").mkdir(parents=True, exist_ok=True)
    (run / "local/jobs_all.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    (run / "local/jobs.json").write_text(json.dumps([j for j in jobs if not j["ineligible"]], indent=1), encoding="utf-8")
    print(len(jobs), "requested;", sum(not j["ineligible"] for j in jobs), "eligible;", dict(Counter(j["kernel"] for j in jobs)))


def compare_masks(hu, sp, vml, base, cand, structures) -> dict:
    """base, cand: 1 = right, 2 = left. All values for one candidate."""
    A, C = base > 0, cand > 0
    b = G.box(A, C, pad=2)
    h, A, C, X = hu[b], A[b], C[b], structures[b]
    out = {"whole": G.density(h, C, vml), "right": G.density(h, cand[b] == 1, vml), "left": G.density(h, cand[b] == 2, vml), "overlap": G.overlap(A, C, vml),
           "surface": G.surface_distance(A, C, sp), "regions": G.regions(h, A, C, sp, CFG["surface"]["near_shell_mm"]), "structures_removed": G.density(h, C & ~X, vml)}
    r = out["regions"]
    for k, names in (("whole", ("common", "candidate_only")),):
        if any(sum(r[n][q] for n in names) != out[k][q] for q in ("n", "lt", "le")):
            raise RuntimeError("regions do not add up to the mask")
    out["recount_equal"] = G.recount(h, C) == {q: out["whole"][q] for q in ("n", "lt", "le")}
    return out


def flags(hu, base, cand, cmp_) -> list[str]:
    w, out, C = CFG["warnings"], [], cand > 0
    if cmp_["overlap"]["dice"] < w["dice_below"]:
        out.append("low overlap with the baseline")
    r = cmp_["whole"]["n"] / int((base > 0).sum())
    if not w["volume_ratio_outside"][0] <= r <= w["volume_ratio_outside"][1]:
        out.append("volume differs much from the baseline")
    for s, name in ((1, "right"), (2, "left")):
        lab, k = ndimage.label(cand == s, structure=np.ones((3, 3, 3)))
        c = np.bincount(lab.ravel())[1:]
        if 100 * (1 - c.max() / c.sum()) > w["outside_largest_component_pct_above"]:
            out.append(f"{name} lung in several parts")
    if 100 * float((hu[C] > w["dense_hu_above"]).mean()) > w["dense_pct_above"]:
        out.append("much dense tissue inside")
    return out


def one(a) -> dict:
    job, run = a
    run, code = Path(run), job["code"]
    c1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    e0 = E0.load_config(ROOT / "configs/qct_engine_v1.json")
    seg = ROOT / "data/derived" / job["case"] / "segmentation"
    f = lambda d: {k: seg / f"{r}.nii.gz" for k, r in d.items()}  # noqa: E731
    hu, aff, lobes, st = E0.load_nifti_inputs(job["ct"], f(c1["lobes"]), f(c1["structures"]), e0)
    if not np.issubdtype(hu.dtype, np.integer) or hu.min() < -2048 or hu.max() > 4095:
        raise RuntimeError("not native whole-number HU in the permitted range")
    sp = E0.spacing_from_affine(aff, 1e-4)
    vml = E0.voxel_ml(sp)
    idx, _ = M.lobe_index(lobes, hu.shape)
    base = np.where(np.isin(idx, (1, 2, 3)), 1, np.where(idx > 0, 2, 0)).astype(np.uint8)            # LOBES order RUL, RML, RLL, LUL, LLL
    masks = M.method_masks(idx, st)["masks"]
    X = np.logical_or.reduce([np.asarray(m).astype(bool) for m in st.values() if m is not None])
    if any(m is None for m in st.values()) or not np.array_equal(masks["C"], (idx > 0) & ~X):
        raise RuntimeError("Method C is not baseline minus the saved structures")
    A = G.density(hu, base > 0, vml)
    if {k: A[k] for k in ("n", "lt", "le")} != job["expected_A"]:
        raise RuntimeError("baseline counts differ from SC1")
    z = int(np.argmax(np.abs(aff[2, :3])))
    rec = {"code": code, "kernel": job["kernel"], "spacing_mm": sp, "voxel_ml": vml, "TS": {"whole": A, "right": G.density(hu, base == 1, vml), "left": G.density(hu, base == 2, vml), "structures_removed": G.density(hu, masks["C"], vml),
           "recount_equal": G.recount(hu, base > 0) == {k: A[k] for k in ("n", "lt", "le")}}, "models": {}}
    for m in CFG["candidates"]:
        d = run / "local/masks" / m["id"]
        info = json.loads((d / f"{code}.json").read_text(encoding="utf-8")) if (d / f"{code}.json").exists() else {"status": "missing"}
        r = {"status": info["status"], "seconds": info.get("seconds"), "peak_gpu_mb": info.get("peak_gpu_mb"), "attempt": (info.get("attempt") or {}).get("number"), "reasons": []}
        rec["models"][m["id"]] = r
        if info["status"] != "ok":
            r["reasons"] = [info.get("error") or info["status"]]
            continue
        im = nib.load(d / f"{code}_lungs.nii.gz")
        if im.shape != hu.shape or not np.allclose(im.affine, aff, atol=CFG["geometry"]["mask_affine_atol"]):
            r.update(status="not evaluable", reasons=["grid or affine differs from the CT"])
            continue
        cand = np.asanyarray(im.dataobj).astype(np.uint8)
        why = G.critical(cand == 1, cand == 2, aff, vml, CFG["critical_failures"]["volume_ml"])
        if why:
            r.update(status="not evaluable", reasons=why)
            continue
        r.update(compare_masks(hu, sp, vml, base, cand, X))
        r["warnings"] = flags(hu, base, cand, r)
        ends = np.moveaxis(cand > 0, z, 0)
        if ends[0].any() or ends[-1].any():
            r["warnings"].append("mask reaches the first or last slice")
        if m["id"] == "NV":                                                       # second path: the unchanged engine on the model's own lobes
            raw = np.asanyarray(nib.load(d / f"{code}_raw.nii.gz").dataobj)
            q = E0.measure(hu, aff, {n: raw == v for n, v in zip(("RUL", "RML", "RLL", "LUL", "LLL"), (30, 31, 32, 28, 29))}, {}, e0)["methods"]["A"]["regions"]["lung"]
            r["engine_equal"] = (q["voxels"], q["n_below"]["-950"], q["n_at_or_below_primary"]) == tuple(r["whole"][k] for k in ("n", "lt", "le"))
        r["crossing"] = G.crossing(A, r["whole"])
    (run / "local/cases").mkdir(parents=True, exist_ok=True)
    (run / "local/cases" / f"{code}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


def measure(run: Path) -> None:
    jobs = json.loads((run / "local/jobs.json").read_text(encoding="utf-8"))
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one, [(j, str(run)) for j in jobs]):
            print(r["code"], {m: (v["status"], v.get("warnings"), v.get("recount_equal"), v.get("engine_equal")) for m, v in r["models"].items()}, flush=True)


def summary(v) -> dict:
    v = np.asarray(v, float)
    return {"n": int(v.size), "median": float(np.median(v)), "q25": float(np.percentile(v, 25)), "q75": float(np.percentile(v, 75)), "mean": float(v.mean()), "median_absolute": float(np.median(np.abs(v)))} if v.size else {"n": 0}


def report(run: Path) -> None:
    jobs = json.loads((run / "local/jobs_all.json").read_text(encoding="utf-8"))
    rec = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((run / "local/cases").glob("*.json"))}
    b, rows = CFG["statistics"]["bootstrap"], []
    agg = {"config_sha256": sha(CFG_FILE), "requested": len(jobs), "eligible": sum(not j["ineligible"] for j in jobs), "measured_files": len(rec), "recount_equal": all(r["TS"]["recount_equal"] for r in rec.values()), "models": {}}
    q = {"laa_points": lambda r, m: m["whole"]["laa"] - r["TS"]["whole"]["laa"], "laa_inclusive_points": lambda r, m: m["whole"]["laa_le"] - r["TS"]["whole"]["laa_le"],
         "laa_right_points": lambda r, m: m["right"]["laa"] - r["TS"]["right"]["laa"], "laa_left_points": lambda r, m: m["left"]["laa"] - r["TS"]["left"]["laa"],
         "laa_structures_removed_points": lambda r, m: m["structures_removed"]["laa"] - r["TS"]["structures_removed"]["laa"],
         "volume_ml": lambda r, m: m["overlap"]["volume_difference_ml"], "volume_pct": lambda r, m: m["overlap"]["volume_difference_pct"], "lav_ml": lambda r, m: m["whole"]["lav_ml"] - r["TS"]["whole"]["lav_ml"],
         "perc15_hu": lambda r, m: m["whole"]["perc15"] - r["TS"]["whole"]["perc15"], "mean_hu": lambda r, m: m["whole"]["mean"] - r["TS"]["whole"]["mean"], "median_hu": lambda r, m: m["whole"]["median"] - r["TS"]["whole"]["median"],
         "sd_hu": lambda r, m: m["whole"]["sd"] - r["TS"]["whole"]["sd"], "dice": lambda r, m: m["overlap"]["dice"], "jaccard": lambda r, m: m["overlap"]["jaccard"], "symmetric_difference_ml": lambda r, m: m["overlap"]["symmetric_difference_ml"],
         "surface_mean_mm": lambda r, m: m["surface"]["mean_symmetric_mm"], "hd95_mm": lambda r, m: m["surface"]["hd95_mm"],
         "difference_near_surface_pct": lambda r, m: 100 * (m["regions"]["baseline_only_near"]["n"] + m["regions"]["candidate_only_near"]["n"]) / max(1, m["regions"]["baseline_only"]["n"] + m["regions"]["candidate_only"]["n"]),
         "baseline_only_ml": lambda r, m: m["regions"]["baseline_only"]["n"] * r["voxel_ml"], "candidate_only_ml": lambda r, m: m["regions"]["candidate_only"]["n"] * r["voxel_ml"],
         "baseline_only_low_ml": lambda r, m: m["regions"]["baseline_only"]["lt"] * r["voxel_ml"], "candidate_only_low_ml": lambda r, m: m["regions"]["candidate_only"]["lt"] * r["voxel_ml"]}
    for i in IDS:
        full = [(r, r["models"][i]) for r in rec.values() if r["models"][i]["status"] == "ok"]
        for r, m in full:
            rows.append({"code": r["code"], "kernel": r["kernel"], "model": i, "laa_baseline": r["TS"]["whole"]["laa"], "laa_candidate": m["whole"]["laa"], "laa_le_baseline": r["TS"]["whole"]["laa_le"], "laa_le_candidate": m["whole"]["laa_le"],
                         "crossing": m["crossing"], "warnings": "; ".join(m["warnings"]), **{k: f(r, m) for k, f in q.items()}})
        d = [q["laa_points"](r, m) for r, m in full]
        s = P.summary(d, b["resamples"], b["seed"])
        agg["models"][i] = {"complete_pairs": len(full), "missing_or_not_evaluable": dict(Counter(x for r in rec.values() if r["models"][i]["status"] != "ok" for x in r["models"][i]["reasons"])),
                            "recount_equal": all(m["recount_equal"] for _, m in full), "engine_equal": all(m.get("engine_equal", True) for _, m in full), "second_attempts": sum((r["models"][i]["attempt"] or 1) > 1 for r in rec.values()),
                            "differences": {k: summary([f(r, m) for r, m in full]) for k, f in q.items()}, "direction_laa": {k: s.get(k) for k in ("positive", "negative", "zero")}, "mean_ci95_exploratory": s.get("mean_ci95"),
                            "by_kernel": {k: {n: summary([q[n](r, m) for r, m in full if r["kernel"] == k]) for n in ("laa_points", "volume_pct", "dice")} for k in ("soft", "sharp")},
                            "reference_5pct": {"compared": len(full), "crossings": dict(Counter(m["crossing"] for _, m in full))}, "warnings": dict(Counter(w for _, m in full for w in m["warnings"])),
                            "seconds": summary([m["seconds"] for _, m in full]), "peak_gpu_mb_max": max([m["peak_gpu_mb"] for _, m in full], default=None)}
    (run / "aggregate.json").write_text(json.dumps(agg, indent=1), encoding="utf-8")
    if rows:
        with open(run / "local/per_scan.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print(json.dumps(agg, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["synthetic", "gate", "prepare", "measure", "report"])
    ap.add_argument("--run", type=Path, required=True)
    a = ap.parse_args()
    globals()[a.stage](a.run if a.run.is_absolute() else ROOT / a.run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
