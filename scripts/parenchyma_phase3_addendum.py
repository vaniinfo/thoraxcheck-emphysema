"""Phase 3 exclusion audit and ADDENDUM measurement (configs/parenchyma_phase3_addendum_v1.json, frozen before measuring).

Step 1 (audit): applies the frozen rules A (replaces the E4 upper bound) and B (replaces the E1 record for laterality) to the
evidence of the 7 PQ2 exclusions (runs/PQ3_exclusion_review_*), and writes a category and decision per scan.
Step 2 (addendum): measures ONLY the scans that the rules make eligible, with the unchanged PQ2 code path
(scripts/parenchyma_phase2.work); only the E4 upper bound (lifted to the int16 limit) and the E1 record (replaced by rule B)
differ. Every other PQ2 requirement (E2, E3, E5-E9) applies unchanged. The 33-scan PQ2 run is read, never changed.
The QCT engine 1.0.0 is run on the same inputs as a cross-check (hu_range lifted the same way; recorded).

Usage: .venv/Scripts/python.exe scripts/parenchyma_phase3_addendum.py --review runs/PQ3_exclusion_review_<time> [--workers 2]
Writes runs/PQ3A_addendum_<time>/ (patient ids only in _study_team_only/).
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
PQ2 = ROOT / "runs/PQ2_parenchyma_existing_masks_20261225_074000"
ACFG = ROOT / "configs/parenchyma_phase3_addendum_v1.json"
INT16_MAX = 32767


def classify(ev: dict, cfg: dict) -> dict:
    A, B = cfg["rule_A_replaces_E4_upper_bound"], cfg["rule_B_replaces_E1_for_laterality"]
    fails, flags, cats = [], [], []
    rng = ev["range_hu"]
    if rng[0] < -2048:
        fails.append("A1 minimum below -2048 HU")
    hi = ev["above_3071"]
    if hi["voxels"]:
        cats.append("legitimate_extended_range" if hi["voxels"] < 200 and hi["components"] <= 2 else "metal_or_metal_artifact")
    if hi["in_lung"] > 0:
        fails.append("A2b voxels above +3071 HU inside the lung")
    if hi.get("at_or_above_32000"):
        flags.append(f"{hi['at_or_above_32000']} voxels >= 32000 HU (possible saturation near the int16 limit), all outside the lung" if hi["in_lung"] == 0
                     else "values near the int16 limit inside the lung")
    ref = ev["reference_tissues"]
    air, aorta = ref.get("outside_body_air_median_hu"), ref.get("aorta_median_hu")
    if air is None or not (-1050 <= air <= -900) or aorta is None or not (-100 <= aorta <= 500):
        fails.append(f"A3 reference tissues implausible (air {air}, aorta {aorta}): invalid HU conversion suspected")
        cats.append("invalid_hu_conversion")
    art = ev.get("artifact_reach", {})
    m = A["A4_artifact_reach_material_if_any"]
    lung_vox = max(ref.get("lung_voxels") or 1, 1)
    below = 100.0 * ev["below_minus1024"]["in_lung"] / lung_vox
    reach = []
    if (art.get("lung_within_20mm_of_body_metal_pct") or 0) >= m["lung_within_20mm_of_body_metal_pct_ge"]:
        reach.append(f"{art['lung_within_20mm_of_body_metal_pct']} % of lung within 20 mm of body metal")
    if (art.get("lung_within_50mm_of_body_metal_pct") or 0) >= m["lung_within_50mm_of_body_metal_pct_ge"]:
        reach.append(f"{art['lung_within_50mm_of_body_metal_pct']} % of lung within 50 mm of body metal")
    if below > m["lung_below_minus1024_pct_gt"]:
        reach.append(f"{below:.3f} % of lung below -1024 HU")
    if reach:
        fails.append("A4 artifact may materially affect the lung: " + "; ".join(reach))
    if (art.get("lung_within_50mm_of_body_metal_pct") or 0) > 0:
        flags.append(f"A7 metal within 50 mm of {art['lung_within_50mm_of_body_metal_pct']} % of the lung: Level 2 visual QA required")
    if ev.get("fetch_record", {}).get("padding_replaced"):
        cats.append("pixel_padding")
        flags.append(f"padding replaced at conversion: {ev['fetch_record']['padding_replaced']['voxels']} voxels set to -1024 (outside the field)")
    c, cz = ev["corruption"], A["A5_corruption_if_any"]
    if c["non_finite_voxels"] > cz["non_finite_voxels_gt"] or c["constant_body_planes"] > cz["constant_body_planes_gt"] or \
            (c["max_plane_to_plane_median_jump_hu"] or 0) > cz["max_plane_to_plane_median_jump_hu_gt"]:
        fails.append(f"A5 corruption sign (non-finite {c['non_finite_voxels']}, constant planes {c['constant_body_planes']}, "
                     f"max plane-to-plane median jump {c['max_plane_to_plane_median_jump_hu']} HU)")
        cats.append("corruption")
    g = ev["geometry"]
    if not (g.get("axis_aligned") and g.get("spacing_agrees_with_metadata") and g["planes_vs_metadata"][0] == g["planes_vs_metadata"][1]):
        fails.append("A6 geometry disagrees with the metadata")
        cats.append("geometry_or_orientation_error")
    lat = None
    if "laterality_evidence" in ev:
        e, meta = ev["laterality_evidence"], ev["dicom_metadata"]
        iop = [float(x) for x in str(meta.get("ImageOrientationPatient", "")).strip("[]").split(",") if x.strip()]
        b = {"B1_metadata_geometry": bool(g.get("axis_aligned")) and len(iop) == 6 and all(abs(a - b_) < 1e-3 for a, b_ in zip(iop, [1, 0, 0, 0, 1, 0]))
             and bool(meta.get("PatientPosition")) and not ev.get("fetch_record", {}).get("ap_flip_applied"),
             "B2_three_lobe_lung_right": bool(e.get("three_lobe_lung_on_patient_right")),
             "B3_liver_right": bool(e.get("liver_right_of_trachea")),
             "B4_head_foot": bool(ev["laterality_existing_check"]["checks"].get("trachea_above_heart"))}
        lat = {"checks": b, "existing_check_failed_items": [k for k, v in ev["laterality_existing_check"]["checks"].items() if not v]}
        if not all(b.values()):
            fails.append("B laterality not resolved by metadata, geometry and anatomy: pending local human review")
            cats.append("geometry_or_orientation_error")
        for k in lat["existing_check_failed_items"]:
            flags.append(f"existing anatomical check item '{k}' false (recorded; not a laterality test under rule B)")
        if e.get("heart_planes") and e.get("lung_planes"):
            hp = e["heart_planes"][1] - e["heart_planes"][0] + 1
            flags.append(f"heart mask spans {hp} image planes")
    decision = "eligible_for_addendum" if not fails else "remains_excluded_pending_local_human_review"
    if not cats:
        cats.append("laterality_record_only" if lat else "none")
    return {"code": ev["code"], "pq2_requirement": ev["pq2_requirement"], "categories": sorted(set(cats)), "decision": decision,
            "reasons_not_eligible": fails, "flags": flags, "laterality_rule_B": lat,
            "evidence_summary": {"range_hu": rng, "voxels_above_3071": hi["voxels"], "components_above_3071": hi["components"],
                                 "above_3071_in_lung": hi["in_lung"], "lung_within_20mm_of_body_metal_pct": art.get("lung_within_20mm_of_body_metal_pct"),
                                 "lung_within_50mm_of_body_metal_pct": art.get("lung_within_50mm_of_body_metal_pct"),
                                 "lung_below_minus1024_pct": round(below, 3), "air_median_hu": air, "aorta_median_hu": aorta,
                                 "max_plane_to_plane_jump_hu": c["max_plane_to_plane_median_jump_hu"], "manufacturer": ev["dicom_metadata"].get("Manufacturer"),
                                 "kernel": ev["dicom_metadata"].get("ConvolutionKernel"), "rescale_intercept": ev["dicom_metadata"].get("RescaleIntercept")}}


def addendum_work(item: dict) -> dict:
    from lung_ct.parenchyma import hu as H
    import parenchyma_phase2 as P2
    H.HU_MAX_PLAUSIBLE = INT16_MAX        # rule A2: the E4 upper bound only; lower bound and every other requirement unchanged
    r = P2.work(item)
    if r["status"] == "measured":
        r["engine_cross_check"] = engine_check(item, r)
    return r


def engine_check(item: dict, r: dict) -> dict:
    from lung_ct.qct import engine as E
    cfg = E.load_config(ROOT / "configs/qct_engine_v1.json")
    cfg["hu_range"]["max"] = INT16_MAX
    cfg1 = item["cfg1"]
    seg = ROOT / "data/derived" / item["case"] / "segmentation"
    hu, aff, lobes, st = E.load_nifti_inputs(r["inputs"]["ct"], {k: seg / f"{v}.nii.gz" for k, v in cfg1["lobes"].items()},
                                             {k: seg / f"{v}.nii.gz" for k, v in cfg1["structures"].items()}, cfg)
    res = E.measure(hu, aff, lobes, st, cfg)
    old = json.loads((Path(item["out"]) / "cases" / f"{item['code']}.json").read_text(encoding="utf-8"))
    diffs = []
    for m in "ABCD":
        for reg in ("RUL", "RML", "RLL", "LUL", "LLL", "lung"):
            n, o = res["methods"][m]["regions"][reg], old["methods"][m][reg]
            for k in ("voxels", "mean_hu", "median_hu", "sd_hu", "perc15_hu", "removed_voxels"):
                if n[k] != o[k]:
                    diffs.append(f"{m}/{reg}/{k}")
            if n["laa_pct"] != o["laa_pct"]:
                diffs.append(f"{m}/{reg}/laa_pct")
    return {"engine_status": res["status"], "differences": diffs, "config_note": "qct_engine_v1 with hu_range.max lifted to 32767 (rule A2)"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", required=True, type=Path)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--audit-only", action="store_true", help="print the audit; measure nothing; write nothing")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from parenchyma_phase2 import low_priority, qc_lookup, jdump
    from lung_ct.emphysema import quality as Q
    from emphysema_quant import ctrate_tables, kernel_name
    low_priority()
    cfg = json.loads(ACFG.read_text(encoding="utf-8"))
    review = a.review if a.review.is_absolute() else ROOT / a.review
    t0 = datetime.now(timezone.utc)
    rec = {r["code"]: r for r in csv.DictReader(open(PQ2 / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    targets = sorted(c for c, r in rec.items() if r["failed_requirement"] in ("E4_native_hu", "E1_qc_record"))
    audit = []
    for c in targets:
        ev = json.loads((review / "cases" / f"{c}.json").read_text(encoding="utf-8"))
        audit.append(classify(ev, cfg))
    if a.audit_only:
        print(json.dumps(audit, indent=1))
        return 0
    out = ROOT / "runs" / f"PQ3A_addendum_{datetime.now():%Y%m%d_%H%M%S}"
    (out / "cases").mkdir(parents=True)
    priv = out / "_study_team_only"
    priv.mkdir()
    (out / "exclusion_audit.json").write_text(jdump({"rules": str(ACFG.relative_to(ROOT)), "evidence_run": str(review.relative_to(ROOT)),
                                                     "scans": audit}), encoding="utf-8")
    for x in audit:
        print(x["code"], x["pq2_requirement"], x["decision"], x["categories"], "|", "; ".join(x["reasons_not_eligible"]))
    elig = [x["code"] for x in audit if x["decision"] == "eligible_for_addendum"]
    cfg1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    cfg2 = json.loads((ROOT / "configs/parenchyma_phase2_v1.json").read_text(encoding="utf-8"))
    pool = {r["case"]: r for r in csv.DictReader(open(ROOT / "runs/EM3_cohort_pool_20261221_120948/pool_measurements.csv", encoding="utf-8"))}
    flagged = {f["scan"] for f in real(json.loads((ROOT / "configs/scan_quality_flags_v2.json").read_text(encoding="utf-8")))["flags"]}
    meta, _ = ctrate_tables()
    items = []
    for c in elig:
        case = rec[c]["case"]
        man = json.loads((ROOT / "data/derived" / case / "segmentation/seg_manifest.json").read_text(encoding="utf-8"))
        pr = pool.get(case)
        ok, why, qrec = qc_lookup(case, pr, man)
        m = meta.get(case, {})
        kclass = pr["kernel_class"] if pr else Q.kernel_class((qrec or {}).get("reconstruction"), kernel_name(m))
        mi = {"kernel_class": (kclass or "").split(" ")[0] or None, "manufacturer": m.get("Manufacturer"),
              "slice_thickness_mm": m.get("SliceThickness"), "seg_run": man.get("run_id")}
        if rec[c]["failed_requirement"] == "E1_qc_record":
            ok, why = True, "laterality resolved under addendum rule B (metadata, geometry and anatomy); visual confirmation pending"
        items.append({"code": c, "case": case, "phase1": None, "qc_ok": ok, "qc_reason": why, "flagged": case in flagged,
                      "meta": mi, "out": str(out), "cfg1": cfg1, "cfg2": cfg2})
    results = []
    if items:
        with mp.get_context("spawn").Pool(a.workers, initializer=low_priority) as pl:
            for r in pl.imap_unordered(addendum_work, items):
                results.append(r)
                print(f"[{r['code']}] {r['status']} {r.get('requirement') or ''} {r.get('reason') or ''} engine {r.get('engine_cross_check')}", flush=True)
    results.sort(key=lambda r: r["code"])
    with open(priv / "reconciliation_with_ids.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["code", "case", "phase2_status", "failed_requirement", "addendum_status"])
        w.writeheader()
        st = {r["code"]: r for r in results}
        for c in targets:
            w.writerow({"code": c, "case": rec[c]["case"], "phase2_status": rec[c]["phase2_status"], "failed_requirement": rec[c]["failed_requirement"],
                        "addendum_status": st[c]["status"] if c in st else "not eligible under addendum rules"})
    (priv / "inputs_with_ids.json").write_text(jdump({rec[r["code"]]["case"]: r.get("inputs") for r in results}), encoding="utf-8")
    summ = {"run": out.name, "label": "ADDENDUM: measured separately; the 33-scan PQ2 analysis is unchanged",
            "rules": str(ACFG.relative_to(ROOT)), "reviewed": len(targets), "eligible_under_rules": len(elig),
            "measured": sum(r["status"] == "measured" for r in results), "excluded_at_measurement": [
                {"code": r["code"], "requirement": r.get("requirement"), "reason": r.get("reason")} for r in results if r["status"] != "measured"],
            "engine_cross_check_all_identical": all(not r.get("engine_cross_check", {}).get("differences") for r in results if r["status"] == "measured"),
            "per_scan_status": [{"code": r["code"], "status": r["status"], "engine_cross_check": r.get("engine_cross_check")} for r in results],
            "pq2_run_read_only": str(PQ2.relative_to(ROOT)), "e4_upper_bound_used": INT16_MAX,
            "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(), "python": sys.version.split()[0]}
    (out / "run_manifest.json").write_text(jdump(summ), encoding="utf-8")
    (out / "addendum_results_local.json").write_text(jdump([{k: r.get(k) for k in ("code", "status", "requirement", "reason", "laa950", "seconds")}
                                                            for r in results]), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
