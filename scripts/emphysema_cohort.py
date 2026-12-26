"""Exploratory physician-review cohort for the emphysema research extension (enriched, NOT a validation cohort).

Step "measure": a SAMPLING PROXY of whole-lung LAA-950 (and Perc15, volume, noise, acquisition) for every eligible scan in
the local pool, with the Phase 1 engine (lung/emphysema/densitometry.py). Pool = CT-RATE validation scans on disk with
lobe masks and a QC record whose HU and laterality checks passed:
  - calib400 (<datasets>/ct_rate/calib400; TotalSegmentator fast mode; airway exclusion = trachea only)
  - local repository scans (data/derived/<case>/segmentation; full mode; airway exclusion = lung_airways)
The proxy is used ONLY to sort scans into sampling strata. It is not the reported measurement and not a cut-off.

Step "select": one scan per patient; patients whose pages the readers have already seen (with tool answers) are left out
of the blinded cohort; strata from the report-derived label and tertiles of the proxy WITHIN each label group of the pool
(no model output is read); seeded random draw; then the remaining patients are split into a RESERVE (untouched, for later
model-error enrichment) and a DEVELOPMENT set (the only scans Phase 2 prompt selection may use).

Usage:
  .venv/Scripts/python.exe scripts/emphysema_cohort.py measure --workers 8
  .venv/Scripts/python.exe scripts/emphysema_cohort.py select --pool runs/EM3_cohort_pool_<time>/pool_measurements.csv
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
CALIB = (CTRATE_DATASETS / "calib400")
CALIB_QC = ROOT / "runs/P1_qc_verified_P1_qc_ctrate_calib400_20261126_214335_010411/run_manifest.json"
LOBES = {"RUL": "lung_upper_lobe_right", "RML": "lung_middle_lobe_right", "RLL": "lung_lower_lobe_right",
         "LUL": "lung_upper_lobe_left", "LLL": "lung_lower_lobe_left"}
DEV4 = ["case023_a_2", "case064_a_2", "case046_a_2", "case067_a_2"]
EXCLUDED = {"case047": "laterality not verified (lead decision 2026-12-21: excluded until resolved)"}
SEED = 20261221


def patient(cid: str) -> str:
    return "_".join(cid.split("_")[:2])


def best_local_qc(cid: str):
    best = None
    for d in glob.glob(str(ROOT / f"runs/A1_agent_{cid}_*")):
        q = Path(d) / "qc.json"
        if not q.exists():
            continue
        j = json.loads(q.read_text(encoding="utf-8"))
        key = (bool((j.get("laterality") or {}).get("verified")), "shape" in j.get("ct", {}), d)
        if best is None or key > best[0]:
            best = (key, j, d)
    return best


def build_pool() -> list[dict]:
    pool = {}
    for q in json.loads(CALIB_QC.read_text(encoding="utf-8"))["cases"]:
        pool[q["case_id"]] = {"case": q["case_id"], "source": f"calib400 ({q.get('part')})", "seg_dir": str(CALIB / "derived" / q["case_id"]),
                              "airway_rel": "total/trachea", "seg_mode": "TotalSegmentator fast (3 mm), airway = trachea", "qc": q}
    local = sorted({Path(p).parent.name for p in glob.glob(str(ROOT / "data/derived/valid_*/segmentation"))})
    for cid in local:
        seg = ROOT / "data/derived" / cid / "segmentation"
        if not seg.exists():
            continue
        b = best_local_qc(cid)
        if not b:
            continue
        pool[cid] = {"case": cid, "source": "local", "seg_dir": str(seg), "airway_rel": "lung_vessels/lung_airways",
                     "seg_mode": "TotalSegmentator full, airway = lung_airways", "qc": b[1], "qc_run": Path(b[2]).name}
    return list(pool.values())


def measure_one(item: dict) -> dict:
    from lung_ct.agent.conditions import _load, image_noise
    from lung_ct.emphysema import densitometry as D
    from lung_ct.emphysema import quality as Q
    from emphysema_quant import ctrate_tables, kernel_name
    t = time.time()
    q, cid = item["qc"], item["case"]
    out = {"case": cid, "patient": patient(cid), "pool_source": item["source"], "seg_mode": item["seg_mode"], "qc_run": item.get("qc_run", "calib400 verified QC"),
           "hu_valid": bool(q.get("ct", {}).get("hu_valid")), "laterality_verified": bool((q.get("laterality") or {}).get("verified")),
           "qc_status": q.get("status"), "error": ""}
    try:
        if not out["hu_valid"] or not out["laterality_verified"] or q.get("status") == "failed":
            raise RuntimeError("QC: HU or laterality not established")
        ctp = Path(q["ct"]["file"]) if Path(q["ct"]["file"]).is_absolute() else ROOT / q["ct"]["file"]
        img = nib.load(str(ctp))
        hu = np.asanyarray(img.dataobj).astype(np.int16)
        seg = Path(item["seg_dir"])
        lobes = {k: _load(seg, ("total/" + v), img) for k, v in LOBES.items()}
        aw = _load(seg, item["airway_rel"], img)
        sp = np.sqrt((img.affine[:3, :3] ** 2).sum(axis=0))
        d = D.measure(hu, lobes, aw, sp, (-950, -910))
        d.pop("masks")
        ck = json.loads((ROOT / "configs/checklist_v3_13.json").read_text(encoding="utf-8"))
        _, _, ninfo = image_noise(hu, img, seg, ck)
        meta, lab = ctrate_tables()
        m = meta.get(cid, {})
        R = d["regions"]
        un = d["lung_unreduced"]
        infl = ck["measurements"]["lung_inflation"]
        ax = int(np.argmax(np.abs(img.affine[2, :3])))
        cov = Q.coverage_cut(np.any([x for x in lobes.values() if x is not None], axis=0), ax)
        out.update({
            "report_label_emphysema": (lab.get(cid) or {}).get("Emphysema"),
            "proxy_laa950_pct": R["lung"]["laa_pct"]["-950"], "proxy_laa910_pct": R["lung"]["laa_pct"]["-910"],
            "proxy_perc15_hu": R["lung"]["perc15_hu"], "lung_volume_ml": un["volume_ml"], "median_lung_hu": un["median_hu"],
            "poor_inflation_flag": bool((un["median_hu"] is not None and un["median_hu"] > infl["median_hu_above"]) or un["volume_ml"] < infl["volume_ml_below"]),
            "lobes_missing": ";".join(d["lobes_missing"]), "coverage_cut": bool(cov["first_slice"] or cov["last_slice"]),
            "kernel_class": Q.kernel_class(q.get("reconstruction"), kernel_name(m)), "kernel": kernel_name(m),
            "series_description": m.get("SeriesDescription"), "thickness_mm_inferred": Q.thickness_from_description(m.get("SeriesDescription")),
            "z_spacing_mm": round(float(sp[ax]), 3), "pixel_mm": round(float(sp[0]), 3), "manufacturer": m.get("Manufacturer"),
            "model": m.get("ManufacturerModelName"), "noise_sd_hu": ninfo["sd_hu"] if ninfo else None,
            "contrast": (q.get("contrast_measured") or {}).get("status") or "not measured (CT-RATE: non-contrast per dataset)",
            "seconds": round(time.time() - t, 1)})
    except Exception as e:  # reported, never dropped
        out["error"] = f"{type(e).__name__}: {e}"
    return out


def cmd_measure(a) -> int:
    from multiprocessing import Pool
    pool = build_pool()
    out = ROOT / "runs" / f"EM3_cohort_pool_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    t0 = datetime.now(timezone.utc)
    print(f"pool: {len(pool)} scans", flush=True)
    rows = []
    with Pool(a.workers) as p:
        for i, r in enumerate(p.imap_unordered(measure_one, pool), 1):
            rows.append(r)
            if i % 20 == 0 or r["error"]:
                print(f"{i}/{len(pool)} {r['case']} {r['error'] or r.get('proxy_laa950_pct')}", flush=True)
    rows.sort(key=lambda r: r["case"])
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "pool_measurements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys, restval="")
        w.writeheader()
        w.writerows(rows)
    man = {"run_id": out.name, "purpose": "sampling-proxy measurements for the exploratory physician-review cohort (not reported measurements)",
           "command": " ".join(sys.argv), "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(),
           "pool_scans": len(rows), "measured": sum(not r["error"] for r in rows), "failed": [{"case": r["case"], "error": r["error"]} for r in rows if r["error"]],
           "note": "calib400 scans use fast-mode masks and trachea-only airway exclusion; local scans full-mode masks and lung_airways. "
                   "Proxy values from the two modes are not interchangeable and are only used for sampling strata."}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)} measured {man['measured']} failed {len(man['failed'])}")
    return 0


def exposures() -> dict:
    """{patient: [exposure strings]} from local records (no model output values are read)."""
    ex = {}

    def add(cid, s):
        ex.setdefault(patient(cid), set()).add(s)
    rs = json.loads((ROOT / "runs/RS01_review_sample_20261127/sample.json").read_text(encoding="utf-8"))
    for p in rs["pages"]:
        add(p["scan"], "RS01 reader pages (tool answers visible)")
    for c in real(DEV4):
        add(c, "development cases graded by a reader (tool answers visible)")
    gt = json.loads((ROOT / "data/raw/ct_rate/cases.json").read_text(encoding="utf-8"))
    for cid, v in gt["cases"].items():
        add(cid, f"local set {v.get('set')} (A1 pipeline)")
    for q in json.loads(CALIB_QC.read_text(encoding="utf-8"))["cases"]:
        add(q["case_id"], f"TR02 calib400 {q.get('part')} half (NV-Reason-CT and COLIPRI run; cut-offs fitted on the fit half)")
    if (ROOT / "runs/E21_ctclip_85cases_comparison.csv").exists():
        for r in csv.DictReader(open(ROOT / "runs/E21_ctclip_85cases_comparison.csv", encoding="utf-8")):
            add(r["case_id"], "E21 CT-CLIP 85-case run")
    for f in glob.glob(str(ROOT / "runs/A1_agent_valid_*")):
        n = Path(f).name.split("A1_agent_")[1]
        cid = "_".join(n.split("_")[:4])
        add(cid, "A1 pipeline run (checklist incl. legacy 6 % rule; model outputs)")
    for f in glob.glob(str(ROOT / "runs/EM1_quant_*/scans/*.json")):
        add(Path(f).stem, "EM1 emphysema quantitative run")
    return {k: sorted(v) for k, v in ex.items()}


def cmd_select(a) -> int:
    rows = list(csv.DictReader(open(a.pool, encoding="utf-8")))
    rng = random.Random(SEED)
    ex = exposures()
    reader_seen = {p for p, v in ex.items() if any("tool answers visible" in s for s in v)}
    phase2_used = {patient(c["case"]) for f in ("cases_em_pilot11.json", "cases_em_recon_pairs15.json")
                   for c in json.loads((ROOT / "runs/test_logs" / f).read_text(encoding="utf-8"))}
    ok = [r for r in rows if not r["error"] and r["report_label_emphysema"] in ("0", "1")]
    excl = []
    for r in rows:
        if r["error"]:
            excl.append({"case": r["case"], "patient": r["patient"], "reason": f"not measured: {r['error']}"})
    # one scan per patient: local full-mode scan first, then a seeded random choice
    byp = {}
    for r in ok:
        byp.setdefault(r["patient"], []).append(r)
    per_patient, label_conflict = {}, set()
    for p, rs in sorted(byp.items()):
        if len({x["report_label_emphysema"] for x in rs}) > 1:
            label_conflict.add(p)
        loc = [x for x in rs if x["pool_source"] == "local"]
        cand = sorted(loc or rs, key=lambda x: x["case"])
        per_patient[p] = cand[rng.randrange(len(cand))] if len(cand) > 1 else cand[0]
    eligible = {}
    for p, r in per_patient.items():
        if p in real(EXCLUDED):
            excl.append({"case": r["case"], "patient": p, "reason": real(EXCLUDED)[p]})
        elif p in reader_seen:
            excl.append({"case": r["case"], "patient": p, "reason": "readers already saw this patient's pages with tool answers: not blinded"})
        elif p in phase2_used:
            excl.append({"case": r["case"], "patient": p, "reason": "used in this phase's model / densitometry experiments (EM1 pilot, EM4 reconstruction pairs, EM5 case study): kept out so model outputs cannot inform the cohort"})
        elif r["lobes_missing"]:
            excl.append({"case": r["case"], "patient": p, "reason": f"segmentation incomplete: no outline for {r['lobes_missing']}"})
        else:
            eligible[p] = r
    # tertiles of the proxy within each report-label group of the eligible pool (sampling only)
    cuts = {}
    for lab in ("1", "0"):
        v = np.array([float(r["proxy_laa950_pct"]) for r in eligible.values() if r["report_label_emphysema"] == lab])
        cuts[lab] = {"n": int(v.size), "p33": round(float(np.percentile(v, 100 / 3)), 3), "p67": round(float(np.percentile(v, 200 / 3)), 3)}
    want = {("1", "high"): 12, ("1", "low"): 12, ("0", "high"): 12, ("0", "low"): 12}
    chosen, strata_avail = [], {}
    for (lab, lev), n in want.items():
        c = cuts[lab]
        pool = sorted([r for r in eligible.values() if r["report_label_emphysema"] == lab and
                       (float(r["proxy_laa950_pct"]) >= c["p67"] if lev == "high" else float(r["proxy_laa950_pct"]) <= c["p33"])], key=lambda r: r["case"])
        strata_avail[f"{lab}|{lev}"] = len(pool)
        pick = rng.sample(pool, min(n, len(pool)))
        for r in pick:
            chosen.append({**r, "stratum": f"report-{'positive' if lab == '1' else 'negative'} / proxy {lev} (tertile within label group)",
                           "selection_reason": f"seeded random draw (seed {SEED}) from the {'top' if lev == 'high' else 'bottom'} tertile of the sampling proxy "
                                               f"among eligible report-{'positive' if lab == '1' else 'negative'} patients"})
            del eligible[r["patient"]]
    rest = sorted(eligible.values(), key=lambda r: r["case"])
    for r in rng.sample(rest, 12):
        chosen.append({**r, "stratum": "random", "selection_reason": f"seeded random draw (seed {SEED}) from all remaining eligible patients"})
        del eligible[r["patient"]]
    rest = sorted(eligible.values(), key=lambda r: r["case"])
    reserve = rng.sample(rest, min(60, len(rest)))
    res_p = {r["patient"] for r in reserve}
    dev = [r for r in rest if r["patient"] not in res_p]
    out = ROOT / "runs" / f"EM3_cohort_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    order = list(range(len(chosen)))
    rng.shuffle(order)
    ann = {}
    gd = ROOT / "runs" / "grades_received"
    if (gd / "AUTHENTICATED_EXPORTS.json").exists():
        from emphysema_quant import reader_grades
        ann = reader_grades()

    def mrow(r, extra):
        return {"deid_patient_id": r["patient"], "scan_id": r["case"], "report_label_emphysema_ctrate": r["report_label_emphysema"],
                "report_label_conflict_across_scans": r["patient"] in label_conflict,
                "proxy_laa950_pct": r["proxy_laa950_pct"], "proxy_laa910_pct": r["proxy_laa910_pct"], "proxy_perc15_hu": r["proxy_perc15_hu"],
                "lung_volume_ml": r["lung_volume_ml"], "median_lung_hu": r["median_lung_hu"], "poor_inflation_flag": r["poor_inflation_flag"],
                "coverage_cut": r["coverage_cut"], "noise_sd_hu": r["noise_sd_hu"], "kernel": r["kernel"], "kernel_class": r["kernel_class"],
                "thickness_mm_inferred": r["thickness_mm_inferred"], "z_spacing_mm": r["z_spacing_mm"], "pixel_mm": r["pixel_mm"],
                "manufacturer": r["manufacturer"], "model": r["model"], "contrast": r["contrast"], "seg_mode": r["seg_mode"], "pool_source": r["pool_source"],
                **extra, "prior_experiment_exposure": " | ".join(ex.get(r["patient"], [])) or "none recorded",
                "physician_annotation_available": "yes" if ann.get(r["case"]) else "no"}
    man_rows = []
    for i, k in enumerate(order, 1):
        r = chosen[k]
        man_rows.append(mrow(r, {"reading_id": f"EMR{i:02d}", "stratum": r["stratum"], "selection_reason": r["selection_reason"]}))
    man_rows.sort(key=lambda x: x["reading_id"])

    def wcsv(name, rs):
        keys = list(dict.fromkeys(k for x in rs for k in x))
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, keys, restval="")
            w.writeheader()
            w.writerows(rs)
    wcsv("cohort_manifest_NOT_FOR_READERS.csv", man_rows)
    wcsv("reading_list_blinded.csv", [{"reading_id": x["reading_id"], "scan_id": x["scan_id"]} for x in man_rows])
    wcsv("reserve_model_error_enrichment.csv", [mrow(r, {"set": "RESERVE: do not use for prompt development or tuning"}) for r in reserve])
    wcsv("development_set.csv", [mrow(r, {"set": "DEVELOPMENT: Phase 2 prompt selection allowed"}) for r in dev])
    wcsv("excluded.csv", excl)
    comp = {}
    for x in man_rows:
        for k in ("stratum", "kernel_class", "thickness_mm_inferred", "manufacturer", "report_label_emphysema_ctrate", "poor_inflation_flag"):
            comp.setdefault(k, {}).setdefault(str(x[k]), 0)
            comp[k][str(x[k])] += 1
    sel = {"run_id": out.name, "created_utc": datetime.now(timezone.utc).isoformat(), "seed": SEED, "pool_file": str(Path(a.pool)),
           "rule": "one scan per patient (local full-mode scan preferred, else seeded random); exclude reader-seen patients, case047, "
                   "missing lobes; tertiles of the sampling proxy within each report-label group of the eligible pool; 12 per stratum + 12 random; "
                   "no CT-CLIP / COLIPRI / LVLM output read",
           "tertile_cuts_proxy_laa950_pct": cuts, "stratum_pool_sizes": strata_avail, "requested": sum(want.values()) + 12,
           "selected": len(man_rows), "unique_patients": len({x['deid_patient_id'] for x in man_rows}),
           "eligible_patients_before_draw": len(per_patient) - len([e for e in excl if not e["reason"].startswith("not measured")]),
           "reserve": len(reserve), "development": len(dev), "excluded": len(excl), "composition": comp,
           "caveat": "Enriched exploratory cohort. Cannot estimate prevalence, sensitivity in the population, or predictive values; not powered "
                     "as a validation cohort. The proxy tertile cuts are sampling devices, not clinical thresholds."}
    (out / "selection.json").write_text(json.dumps(sel, indent=2), encoding="utf-8")
    print(json.dumps({k: sel[k] for k in ("tertile_cuts_proxy_laa950_pct", "stratum_pool_sizes", "selected", "unique_patients", "reserve", "development", "excluded")}, indent=1))
    print(json.dumps(comp, indent=1))
    print(f"-> {out.relative_to(ROOT)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    m = sp.add_parser("measure")
    m.add_argument("--workers", type=int, default=8)
    s = sp.add_parser("select")
    s.add_argument("--pool", required=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return cmd_measure(a) if a.cmd == "measure" else cmd_select(a)


if __name__ == "__main__":
    sys.exit(main())
