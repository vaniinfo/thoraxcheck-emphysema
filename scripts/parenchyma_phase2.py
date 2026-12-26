"""Parenchyma Phase 2 (PQ2): methods A-D and separated mask operations on EVERY eligible non-protected scan with the full
saved mask set (configs/parenchyma_phase2_v1.json, frozen before screening). CPU only, core env.

Uses only saved CT volumes and saved TotalSegmentator masks; runs no segmentation and no model. Patient ids are written ONLY
to <run>/_study_team_only/; every other output uses research codes (PQ-xx). PQ1 (runs/PQ1_parenchyma_feasibility_*) is read,
never modified; its four scans keep their codes and must reproduce exactly.

Usage: .venv/Scripts/python.exe scripts/parenchyma_phase2.py [--workers 3]
Writes runs/PQ2_parenchyma_existing_masks_<time>/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import multiprocessing as mp
import platform
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

CFG1 = "configs/parenchyma_feasibility_v1.json"
CFG2 = "configs/parenchyma_phase2_v1.json"
PQ1 = ROOT / "runs/PQ1_parenchyma_feasibility_20261224_231704"
POOL = ROOT / "runs/EM3_cohort_pool_20261221_120948/pool_measurements.csv"
FLAGS = ROOT / "configs/scan_quality_flags_v2.json"
CMP_KEYS = ("voxels", "volume_ml", "mean_hu", "median_hu", "perc15_hu", "laa950_le_pct")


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
        k.GetCurrentProcess.restype = wintypes.HANDLE          # pseudo-handle -1: must not be truncated to 32 bits
        k.SetPriorityClass.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        k.SetPriorityClass.restype = wintypes.BOOL
        if not k.SetPriorityClass(k.GetCurrentProcess(), 0x4000):      # BELOW_NORMAL_PRIORITY_CLASS
            print("warning: could not lower process priority", flush=True)
    except Exception:
        pass


def jdump(o) -> str:
    return json.dumps(o, indent=1, default=lambda x: x.item() if hasattr(x, "item") else (x.tolist() if hasattr(x, "tolist") else str(x)))


# ------------------------------------------------------------------ worker
def work(item: dict) -> dict:
    import nibabel as nib
    from lung_ct.emphysema import coverage as COV
    from lung_ct.emphysema import densitometry as D
    from lung_ct.emphysema import quality as Q
    from lung_ct.parenchyma import components as C
    from lung_ct.parenchyma import hu as H
    from lung_ct.parenchyma import methods as M

    t0 = time.time()
    out_dir = Path(item["out"])
    code, case = item["code"], item["case"]
    cfg1 = item["cfg1"]
    comp = item["cfg2"]["component_operations"]
    seg = ROOT / "data/derived" / case / "segmentation"
    summary = {"code": code, "status": None, "requirement": None, "reason": None}

    def excluded(req, why):
        summary.update(status="excluded", requirement=req, reason=why, seconds=round(time.time() - t0, 1))
        return summary
    try:
        if not item["qc_ok"]:
            return excluded("E1_qc_record", item["qc_reason"])
        if item["flagged"]:
            return excluded("E2_quality_flags", "listed in scan_quality_flags_v2")
        man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
        ct_path = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
        ct_sha = sha(ct_path)
        if ct_sha != man.get("ct_sha256"):
            return excluded("E3_ct_identity", "CT sha256 differs from the segmentation manifest")
        img = nib.load(str(ct_path))
        try:
            hu = H.nifti_native_hu(img)
            H.check_hu(hu)
        except H.InvalidHU as e:
            return excluded("E4_native_hu", str(e))
        try:
            geo = H.voxel_geometry(img.affine)
        except H.UnsupportedGeometry as e:
            return excluded("E5_geometry", str(e))
        spacing = np.asarray(geo["spacing_mm"])

        def load(rel):
            img2 = nib.load(str(seg / f"{rel}.nii.gz"))
            if img2.shape != img.shape or not np.allclose(img2.affine, img.affine, atol=1e-3):
                raise ValueError(f"{rel} is not on the CT grid")
            return np.asanyarray(img2.dataobj) > 0
        try:
            lobes = {k: load(rel) for k, rel in cfg1["lobes"].items()}
            structs = {k: load(rel) for k, rel in cfg1["structures"].items()}
        except ValueError as e:
            return excluded("E6_masks_on_grid", str(e))
        rel = COV.mask_reliability(lobes, img.affine, spacing)
        if not rel["reliable"]:
            return excluded("E7_lung_mask_plausible", "; ".join(rel["reasons"]))
        lung0 = np.any([m for m in lobes.values()], axis=0)
        hf = COV.head_foot_axis(img.affine)
        cov = Q.coverage_cut(lung0, hf)
        if cov["first_slice"] or cov["last_slice"]:
            return excluded("E8_coverage", f"lung on the {'first' if cov['first_slice'] else 'last'} head-foot image")
        miss = [k for k in ("airway_lumen", "pulmonary_arteries", "pulmonary_veins") if not (structs[k] & lung0).any()]
        if miss:
            return excluded("E9_structures_present", ", ".join(miss) + " empty inside the lung")
        acq = COV.acquisition_cut(lung0, img.affine)
        del lung0

        # ---------------- measurement
        thr = cfg1["thresholds_hu"]
        idx, n_lobe_ov = M.lobe_index(lobes, hu.shape)
        res = M.measure_methods(hu, idx, structs, spacing, thr, cfg1["research_criterion"])
        frozen = D.measure(hu, lobes, structs["airway_lumen"], spacing, thr)
        fz = frozen.pop("masks")
        eq = bool(np.array_equal(fz["valid"], res["_masks"]["B"])) and all(
            res["methods"]["B"][r][k] == frozen["regions"][r][k] for r in list(D.LOBES) + ["lung"] for k in CMP_KEYS) and all(
            res["methods"]["B"][r]["laa_pct"] == frozen["regions"][r]["laa_pct"] for r in list(D.LOBES) + ["lung"])
        if not eq:
            raise RuntimeError("method B differs from the frozen densitometry.measure")
        del fz
        codev, _ = C.voxel_codes(idx, structs)
        table = C.code_table(hu, idx, codev)
        del codev
        regions = list(D.LOBES) + ["lung"]
        for m, ops in C.METHOD_SETS.items():           # the table must reproduce methods A-D exactly
            for li, r in enumerate(regions):
                tt = C.totals(table, ops, None if r == "lung" else li)
                if tt["n"] != res["methods"][m][r]["voxels"] or tt["below950"] != res["methods"][m][r]["n_below_950"]:
                    raise RuntimeError(f"component table differs from method {m} ({r})")
        vml = res["voxel_ml"]
        named = {}
        for name, ops in comp["named_sets"].items():
            named[name] = {}
            for li, r in enumerate(regions):
                lob = None if r == "lung" else li
                k, rm = C.totals(table, ops, lob), C.removed(table, ops, lob)
                named[name][r] = {"voxels": k["n"], "ml": round(k["n"] * vml, 3), "laa950_pct": C.laa(k), "laa910_pct": C.laa(k, "below910"),
                                  "laa950_le_pct": C.laa(k, "le950"), "mean_hu": k["sum_hu"] / k["n"] if k["n"] else None,
                                  "removed_voxels": rm["n"], "removed_ml": round(rm["n"] * vml, 3),
                                  "removed_below950_voxels": rm["below950"], "removed_below950_ml": round(rm["below950"] * vml, 3),
                                  "removed_laa950_pct": C.laa(rm)}
        P_AD = {"erosion": ("E",), "airway_lumen_frozen_dilated": ("L", "R"), "airway_wall": ("W",), "arteries": ("Ar",), "veins": ("V",), "mediastinal": ("M",)}
        P_AC = {"airway_lumen": ("L",), "airway_wall": ("W",), "arteries": ("Ar",), "veins": ("V",), "mediastinal": ("M",)}
        P_BD = {"airway_wall": ("W",), "arteries": ("Ar",), "veins": ("V",), "mediastinal": ("M",)}
        shap, seq = {}, {}
        for li, r in enumerate(regions):
            lob = None if r == "lung" else li
            shap[r] = {"A_to_D": C.shapley(table, P_AD, (), lob), "A_to_C": C.shapley(table, P_AC, (), lob),
                       "B_to_D": C.shapley(table, P_BD, C.METHOD_SETS["B"], lob)}
            seq[r] = {"path_frozen_first": C.sequential(table, [("erosion", ("E",)), ("airway lumen dilated (=B)", ("L", "R")), ("airway wall", ("W",)),
                                                                 ("vessels", ("Ar", "V")), ("mediastinal (=D)", ("M",))], lob),
                      "path_parenchyma_first": C.sequential(table, [("airway lumen + wall", ("L", "W")), ("vessels", ("Ar", "V")), ("mediastinal (=C)", ("M",)),
                                                                     ("erosion + dilation ring (=D)", ("E", "R"))], lob)}
        qc = M.segmentation_qc(hu, idx, structs, res["_parts"], vml)
        lung = idx > 0
        hud = H.describe_hu(hu, lung)
        hists = {}
        for m in M.METHODS:
            mk = res["_masks"][m]
            v, ids = hu[mk], idx[mk]
            hists[m] = {}
            for li, r in enumerate(regions):
                vv = v if r == "lung" else v[ids == li + 1]
                h, _ = np.histogram(vv, bins=D.HIST_EDGES)
                hists[m][r] = {"counts": h.astype(int).tolist(), "below_first_edge": int((vv < D.HIST_EDGES[0]).sum()),
                               "above_last_edge": int((vv > D.HIST_EDGES[-1]).sum())}   # np.histogram's last bin includes +200
            del v, ids
        methods_out = {m: {r: {k: v for k, v in d.items()} for r, d in res["methods"][m].items()} for m in M.METHODS}
        rec = {"code": code, "phase1_code": item.get("phase1"), "meta": item["meta"],
               "geometry": {**geo, "shape": list(img.shape), "orientation": "".join(nib.orientations.aff2axcodes(img.affine)),
                            "head_foot_axis": int(hf), "acquisition_cut": acq, "lung_reliability": rel},
               "hu": hud, "frozen_method_b_identical": eq, "lobe_overlap_voxels": n_lobe_ov,
               "methods": methods_out, "named_sets": named, "shapley": shap, "sequential": seq, "segmentation_qc": qc,
               "histograms": {"edges_hu": D.HIST_EDGES.tolist(), "by_method": hists}, "voxel_ml": vml}
        (out_dir / "cases" / f"{code}.json").write_text(jdump(rec), encoding="utf-8")
        np.savez_compressed(out_dir / "cases" / f"{code}_code_table.npz", **table)
        need = list(cfg1["lobes"].values()) + list(cfg1["structures"].values())
        summary.update(status="measured", seconds=round(time.time() - t0, 1),
                       inputs={"ct": str(ct_path), "ct_sha256": ct_sha, "seg_run": man.get("run_id"),
                               "masks_sha256": {r: sha(seg / f"{r}.nii.gz") for r in need}},
                       laa950={m: res["methods"][m]["lung"]["laa_pct"]["-950"] for m in M.METHODS})
        return summary
    except Exception as e:  # reported, never dropped
        summary.update(status="failed", reason=f"{type(e).__name__}: {e}", seconds=round(time.time() - t0, 1))
        return summary


# ------------------------------------------------------------------ main
def qc_lookup(case: str, pool_row: dict | None, man: dict) -> tuple[bool, str, dict | None]:
    if pool_row and pool_row["seg_mode"].startswith("TotalSegmentator full"):
        ok = pool_row["qc_status"] == "ok" and pool_row["hu_valid"] == "True" and pool_row["laterality_verified"] == "True"
        return ok, "EM3 pool row (full-mode masks): " + ("ok" if ok else f"qc_status={pool_row['qc_status']}, hu_valid={pool_row['hu_valid']}, laterality={pool_row['laterality_verified']}"), None
    run = (man.get("provenance") or {}).get("qc_run")
    if not run:
        return False, "no QC run named in the segmentation provenance", None
    p = ROOT / Path(run.replace("\\", "/")) / "run_manifest.json"
    if not p.exists():
        return False, "QC run manifest missing", None
    q = next((c for c in json.loads(p.read_text(encoding="utf-8"))["cases"] if c["case_id"] == case), None)
    if q is None:
        return False, "scan not in its QC run", None
    if (q.get("ct") or {}).get("sha256") not in (None, man.get("ct_sha256")):
        return False, "QC record is for a different CT file", q
    ok = q.get("status") == "ok" and bool((q.get("ct") or {}).get("hu_valid")) and bool((q.get("laterality") or {}).get("verified"))
    why = "QC run record: " + ("ok" if ok else f"status={q.get('status')}, hu_valid={(q.get('ct') or {}).get('hu_valid')}, laterality verified={(q.get('laterality') or {}).get('verified')} ({(q.get('laterality') or {}).get('reason', '')})")
    return ok, why, q


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: measure only the first N frame scans (output folder marked SMOKE)")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    low_priority()
    from lung_ct.emphysema import quality as Q
    from lung_ct.parenchyma import eligibility as E
    from emphysema_quant import ctrate_tables, kernel_name

    cfg1 = json.loads((ROOT / CFG1).read_text(encoding="utf-8"))
    cfg2 = json.loads((ROOT / CFG2).read_text(encoding="utf-8"))
    t0 = datetime.now(timezone.utc)
    out = ROOT / "runs" / f"PQ2{'_SMOKE' if args.limit else ''}_parenchyma_existing_masks_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    priv = out / "_study_team_only"
    (out / "cases").mkdir(parents=True)
    priv.mkdir()

    cats = E.collect(ROOT, cfg1["protected_sources"])
    protected = set().union(*cats.values())
    need = list(cfg1["lobes"].values()) + list(cfg1["structures"].values())
    full = [d.name for d in sorted((ROOT / "data/derived").iterdir())
            if d.name.startswith("valid_") and all((d / "segmentation" / f"{r}.nii.gz").exists() for r in need)]
    flow = Counter(full_mask_scans=len(full))
    nonprot = [c for c in full if E.patient_of(c) not in protected]
    flow["removed_protected_scans"] = len(full) - len(nonprot)
    by_pat: dict[str, list[str]] = {}
    for c in nonprot:
        by_pat.setdefault(E.patient_of(c), []).append(c)
    rng = np.random.default_rng(20261225)
    frame = sorted(v[int(rng.integers(len(v)))] if len(v) > 1 else v[0] for _, v in sorted(by_pat.items()))
    flow["removed_second_scan_same_patient"] = len(nonprot) - len(frame)
    flow["frame_scans"] = len(frame)

    pool = {r["case"]: r for r in csv.DictReader(open(POOL, encoding="utf-8"))}
    flagged = {f["scan"] for f in real(json.loads(FLAGS.read_text(encoding="utf-8")))["flags"]}
    meta, _ = ctrate_tables()
    pq1 = {r["case"]: r["code"] for r in csv.DictReader(open(PQ1 / "_study_team_only/selection_and_codes.csv", encoding="utf-8"))}
    pq1_rows = {r["case"]: r for r in csv.DictReader(open(PQ1 / "_study_team_only/selection_and_codes.csv", encoding="utf-8"))}
    used = set(pq1.values())
    free = [f"PQ-{c:02d}" for c in np.random.default_rng(20261225).permutation(np.arange(1, 100)) if f"PQ-{c:02d}" not in used]
    items, recon = [], []
    for case in frame:
        man = json.loads((ROOT / "data/derived" / case / "segmentation/seg_manifest.json").read_text(encoding="utf-8"))
        pr = pool.get(case)
        ok, why, qrec = qc_lookup(case, pr, man)
        if pr is None:
            origin = "not in the EM3 pool (no A1 QC record when the pool was built)"
        elif pr["seg_mode"].startswith("TotalSegmentator full"):
            origin = "in the Phase 1 frame (EM3 pool row with full-mode masks)"
        else:
            origin = "EM3 pool row measured on fast-mode masks; full masks added later"
        in_p1 = bool(pr and pr["seg_mode"].startswith("TotalSegmentator full") and pr["qc_status"] == "ok" and pr["hu_valid"] == "True"
                     and pr["laterality_verified"] == "True" and pr["coverage_cut"] == "False" and pr["lobes_missing"] == "" and pr["proxy_laa950_pct"] not in ("", None))
        m = meta.get(case, {})
        kclass = pr["kernel_class"] if pr else Q.kernel_class((qrec or {}).get("reconstruction"), kernel_name(m))
        code = pq1.get(case) or free.pop(0)
        mi = {"kernel_class": (kclass or "").split(" ")[0] or None, "manufacturer": m.get("Manufacturer"),
              "slice_thickness_mm": m.get("SliceThickness"), "seg_run": man.get("run_id")}
        items.append({"code": code, "case": case, "phase1": pq1.get(case), "qc_ok": ok, "qc_reason": why, "flagged": case in flagged,
                      "meta": mi, "out": str(out), "cfg1": cfg1, "cfg2": cfg2})
        recon.append({"code": code, "case": case, "patient": E.patient_of(case), "origin": origin, "in_phase1_eligible_30": in_p1,
                      "phase1_selected": pq1.get(case) or "", "seg_run": man.get("run_id"), "qc_source": why})
    if args.limit:
        keep = [i for i in items if i["phase1"]][:args.limit]
        items, recon = keep, [r for r in recon if r["code"] in {i["code"] for i in keep}]
    print(f"frame {len(frame)} scans; measuring with {args.workers} workers", flush=True)
    results = []
    with mp.get_context("spawn").Pool(args.workers, initializer=low_priority) as pl:
        for r in pl.imap_unordered(work, items):
            results.append(r)
            print(f"[{r['code']}] {r['status']} {r.get('requirement') or ''} {r.get('reason') or ''} {r.get('laa950') or ''} ({r.get('seconds')} s)", flush=True)
    results.sort(key=lambda r: r["code"])
    st = {r["code"]: r for r in results}
    for row in recon:
        r = st[row["code"]]
        row.update(phase2_status=r["status"], failed_requirement=r.get("requirement") or "", reason=r.get("reason") or "")
    with open(priv / "reconciliation_with_ids.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(recon[0].keys()))
        w.writeheader(); w.writerows(recon)
    pub = [{k: row[k] for k in ("code", "origin", "in_phase1_eligible_30", "phase1_selected", "phase2_status", "failed_requirement")} for row in recon]
    pub = sorted(pub, key=lambda r: r["code"])
    with open(out / "reconciliation.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(pub[0].keys()))
        w.writeheader(); w.writerows(pub)
    (priv / "inputs_with_ids.json").write_text(jdump({row["case"]: st[row["code"]].get("inputs") for row in recon}), encoding="utf-8")
    flow["measured"] = sum(r["status"] == "measured" for r in results)
    flow["excluded"] = sum(r["status"] == "excluded" for r in results)
    flow["failed"] = sum(r["status"] == "failed" for r in results)
    excl = Counter(r["requirement"] for r in results if r["status"] == "excluded")
    excl_reason = [{"code": r["code"], "requirement": r["requirement"], "reason": r["reason"]} for r in results if r["status"] == "excluded"]
    fails = [{"code": r["code"], "reason": r["reason"]} for r in results if r["status"] == "failed"]

    # PQ1 reproducibility
    repro = {}
    for case, c1 in pq1.items():
        p1 = json.loads((PQ1 / "cases" / f"{c1}.json").read_text(encoding="utf-8"))
        p2f = out / "cases" / f"{c1}.json"
        if not p2f.exists():
            repro[c1] = {"identical": False, "reason": "not measured in PQ2"}
            continue
        p2 = json.loads(p2f.read_text(encoding="utf-8"))
        diffs = [(m, r, k) for m in ("A", "B", "C", "D") for r in p1["methods"][m] for k in ("voxels", "laa_pct", "mean_hu", "perc15_hu", "removed_voxels")
                 if p1["methods"][m][r].get(k) != p2["methods"][m][r].get(k)]
        repro[c1] = {"identical": not diffs, "differences": diffs[:20]}
    (out / "pq1_reproducibility.json").write_text(jdump(repro), encoding="utf-8")
    sel_flow = {"flow": dict(flow), "protected_patients_total": len(protected), "protected_by_category": {k: len(v) for k, v in cats.items()},
                "excluded_by_requirement": dict(excl), "excluded": excl_reason, "failures": fails,
                "origin_counts": dict(Counter(r["origin"] for r in recon)),
                "phase1_eligible_30_in_frame": sum(r["in_phase1_eligible_30"] for r in recon)}
    (out / "eligibility_flow.json").write_text(jdump(sel_flow), encoding="utf-8")
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = None
    import nibabel as nib
    import scipy
    manifest = {"run_id": out.name, "purpose": "Phase 2 existing-mask evaluation: methods A-D and separated mask operations; exploratory, not clinical validation",
                "command": " ".join(sys.argv), "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(),
                "git_commit": commit, "git_dirty": True, "python": platform.python_version(),
                "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "nibabel": nib.__version__},
                "configs": {CFG1: sha(ROOT / CFG1), CFG2: sha(ROOT / CFG2)},
                "code_sha256": {p: sha(ROOT / p) for p in ["src/lung_ct/parenchyma/methods.py", "src/lung_ct/parenchyma/components.py", "src/lung_ct/parenchyma/hu.py",
                                                           "src/lung_ct/parenchyma/eligibility.py", "src/lung_ct/emphysema/densitometry.py", "scripts/parenchyma_phase2.py"]},
                "workers": args.workers, "worker_priority": "below normal",
                "measured": flow["measured"], "excluded": flow["excluded"], "failed": flow["failed"], "pq1_reproduced": all(v["identical"] for v in repro.values()),
                "no_segmentation_or_model_run": True, "cohort_c_accessed": False, "pq1_run_modified": False,
                "ids": "patient ids only in _study_team_only/; other files use research codes"}
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"done: measured {flow['measured']}, excluded {flow['excluded']}, failed {flow['failed']}; PQ1 reproduced: {manifest['pq1_reproduced']} -> {out.relative_to(ROOT)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
