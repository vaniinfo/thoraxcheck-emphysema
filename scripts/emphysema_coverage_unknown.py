"""EM21: coverage audit of the 298 scored scans whose model-input coverage was 'unknown' in EM16 (Phase 5 brief section 5, D2).

Stage `manifest` (core env, no GPU; run BEFORE any segmentation; the output is frozen by its SHA-256):
  * the 298 = EM16 scans with colipri_status 'unknown' (runs/EM16_coverage_audit_20261221_220452/coverage_audit.csv);
  * cohort role of each scan: EM6 development set, Cohort A (EM3 physician characterisation cohort), EM3 reserve
    (held back for later model-error enrichment), Cohort C pool patient (EM13), or other;
  * eligibility rules, applied in this order (first failing rule is the reason):
      R1 not a Cohort C pool patient (EM13 patients.csv)                     -> 'cohort C reserve: not accessed'
      R2 not in the EM3 reserve (reserved; needs the lead's approval)        -> 'EM3 reserve: excluded unless approved'
      R3 not excluded in configs/scan_quality_flags_v2.json                  -> 'geometry exclusion (D4)'
      R4 a verified Phase 1 QC record exists, status not failed, HU valid and laterality verified -> 'QC: ...'
      R5 the CT file exists and its SHA-256 equals the QC record             -> 'CT missing / hash mismatch'
  * writes runs/EM21_coverage_unknown_manifest_<time>/{manifest.csv, frozen.json, run_manifest.json} and a Phase 1 QC run
    runs/P1_qc_EM21_unknown_<time>/run_manifest.json (verified QC records copied unchanged, eligible scans only) for
    scripts/segment_totalseg.py --qc-run.
Nothing about report labels, model scores or measurements is read or written. Cohort A scans are eligible (the cohort is
not a reserve) and flagged in the manifest.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

ROOT = Path(__file__).resolve().parents[1]
EM16 = ROOT / "runs/EM16_coverage_audit_20261221_220452/coverage_audit.csv"
EM3 = ROOT / "runs/EM3_cohort_20261221_130429"
EM13 = ROOT / "runs/EM13_cohortC_exposure_20261221_192410/patients.csv"
FLAGS = ROOT / "configs/scan_quality_flags_v2.json"
QC_RUNS = [ROOT / "runs/P1_qc_verified_P1_qc_ctrate_calib400_20261126_214335_010411/run_manifest.json",
           ROOT / "runs/P1_qc_verified_emcaseN064sharp_20261221_182236/run_manifest.json"]


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rows(p: Path) -> list[dict]:
    return list(csv.DictReader(open(p, encoding="utf-8")))


def cmd_manifest(a) -> int:
    unknown = [r["scan"] for r in rows(EM16) if r["colipri_status"] == "unknown"]
    dev = {r["scan_id"] for r in rows(EM3 / "development_set.csv")}
    cohort_a = {r["scan_id"] for r in rows(EM3 / "cohort_manifest_NOT_FOR_READERS.csv")}
    reserve = {r["scan_id"] for r in rows(EM3 / "reserve_model_error_enrichment.csv")}
    cohort_c = {r["patient_id"] for r in rows(EM13)}
    flagged = {f["scan"]: f["status"] for f in real(json.loads(FLAGS.read_text(encoding="utf-8")))["flags"] if f["status"].startswith("EXCLUDED")}
    qc = {}
    for p in real(QC_RUNS):
        for c in json.loads(p.read_text(encoding="utf-8"))["cases"]:
            qc.setdefault(c["case_id"], (c, p))
    out_rows, qc_cases = [], []
    for s in unknown:
        pid = "_".join(s.split("_")[:2])
        role = ("EM6 development" if s in dev else "Cohort A (EM3 physician characterisation)" if s in cohort_a
                else "EM3 reserve" if s in reserve else "Cohort C pool patient" if pid in cohort_c else "other")
        reason = ""
        rec, src = qc.get(s, (None, None))
        if pid in cohort_c:
            reason = "cohort C reserve: not accessed"
        elif s in reserve:
            reason = "EM3 reserve: excluded unless approved"
        elif s in flagged:
            reason = "geometry exclusion (D4)"
        elif rec is None:
            reason = "QC: no verified Phase 1 record"
        elif rec.get("status") == "failed" or not rec["ct"].get("hu_valid") or not (rec.get("laterality") or {}).get("verified"):
            reason = "QC: failed, HU not valid or laterality not verified"
        else:
            ct = Path(rec["ct"]["file"]) if Path(rec["ct"]["file"]).is_absolute() else ROOT / rec["ct"]["file"]
            if not ct.exists():
                reason = "CT missing"
            elif not a.skip_hash and sha(ct) != rec["ct"]["sha256"]:
                reason = "CT hash mismatch"
        out_rows.append({"scan": s, "patient": pid, "cohort_role": role, "qc_source": src.parent.name if src else "",
                         "ct_file": rec["ct"]["file"] if rec else "", "eligible": not reason, "exclusion_reason": reason})
        if not reason:
            qc_cases.append(rec)
    t = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / "runs" / f"EM21_coverage_unknown_manifest_{t}"
    qcdir = ROOT / "runs" / f"P1_qc_EM21_unknown_{t}"
    out.mkdir(parents=True)
    qcdir.mkdir(parents=True)
    with open(out / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    (qcdir / "run_manifest.json").write_text(json.dumps({
        "run_id": qcdir.name, "created_utc": datetime.now(timezone.utc).isoformat(),
        "note": "verified Phase 1 QC records copied unchanged for the EM21-eligible scans; laterality to be rechecked after full-mode segmentation",
        "sources": [str(p.relative_to(ROOT)) for p in QC_RUNS], "cases": qc_cases}, indent=1), encoding="utf-8")
    from collections import Counter
    summ = {"scans": len(out_rows), "eligible": sum(r["eligible"] for r in out_rows),
            "by_role": dict(Counter(r["cohort_role"] for r in out_rows)),
            "eligible_by_role": dict(Counter(r["cohort_role"] for r in out_rows if r["eligible"])),
            "excluded_by_reason": dict(Counter(r["exclusion_reason"] for r in out_rows if not r["eligible"]))}
    frozen = {"frozen_utc": datetime.now(timezone.utc).isoformat(), "manifest_sha256": sha(out / "manifest.csv"),
              "qc_run": str(qcdir.relative_to(ROOT)), "qc_run_sha256": sha(qcdir / "run_manifest.json"),
              "rules": __doc__.split("Stage `manifest`")[1].split("Nothing about")[0].strip(), "ct_hash_checked": not a.skip_hash,
              "inputs": {str(p.relative_to(ROOT)): sha(p) for p in [EM16, EM3 / "development_set.csv", EM3 / "cohort_manifest_NOT_FOR_READERS.csv",
                                                                     EM3 / "reserve_model_error_enrichment.csv", EM13, FLAGS, *real(QC_RUNS)]},
              "summary": summ}
    (out / "frozen.json").write_text(json.dumps(frozen, indent=1), encoding="utf-8")
    (out / "run_manifest.json").write_text(json.dumps({"run_id": out.name, "test": "EM21 eligible-scan manifest for the coverage audit of the 298 unknown-coverage scans",
                                                       "script": "scripts/emphysema_coverage_unknown.py manifest", "summary": summ}, indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    print(f"-> {out.relative_to(ROOT)}  qc run {qcdir.relative_to(ROOT)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["manifest"])
    ap.add_argument("--skip-hash", action="store_true", help="do not re-hash the CT files (faster; recorded in frozen.json)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return {"manifest": cmd_manifest}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main())
