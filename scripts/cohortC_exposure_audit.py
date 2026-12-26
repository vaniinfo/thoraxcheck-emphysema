"""Cohort C exposure audit (Phase 4 brief section 10). Core env, no network, reads no report text and no label value.

Inputs:
  * runs/test_logs/cohortC_pool_unimaged.json: the 726 never-imaged validation patients (file lists and VolumeName only).
  * a text-mention scan: every .csv/.json/.jsonl/.md/.txt/.log/.tsv/.py file under runs/, docs/, configs/, scripts/, tests/,
    data/raw/ct_rate/ (except the three CT-RATE source tables) and <datasets>/ct_rate, <datasets>/patchchestct, and every
    folder name there, searched for each pool patient id (runs/test_logs/cohortC_discover.py -> cohortC_mentions_v2.json).
  * image files: every *.nii / *.nii.gz / *.npz / *.png file NAME under the same roots and data/derived.
Each file that mentions a pool patient is classified by what it holds (FILE_KIND below, written after reading each file's
purpose, not its labels). Writes runs/EM13_cohortC_exposure_<time>/{patients.csv,summary.json,run_manifest.json}.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS, PATCHCHESTCT  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
POOL = ROOT / "runs/test_logs/cohortC_pool_unimaged.json"
MENTIONS = ROOT / "runs/test_logs/cohortC_mentions_v2.json"
IMAGE_ROOTS = [ROOT / "runs", ROOT / "data", CTRATE_DATASETS, PATCHCHESTCT]
FILE_KIND = {
    "runs/test_logs/cohortC_pool_unimaged.json": ("membership list", "patient id only"),
    "runs/test_logs/cohortC_mentions.json": ("this audit", "patient id only"),
    "runs/test_logs/cohortC_mentions_v2.json": ("this audit", "patient id only"),
    "runs/test_logs/cohortC_untouched_candidates.txt": ("earlier mention scan (2026-12-21 16:45)", "patient id only"),
    "runs/EM7_recon_robustness_20261221_163645/cohort_B_candidates.csv": (
        "EM7 Cohort B candidate table", "metadata (kernel, spacing, acquisition fields) and the CT-RATE emphysema report-derived LABEL per patient; "
        "aggregate counts printed (e.g. 204 eligible report-positive); not used to select or tune anything"),
    "runs/EM11_cohortB_manifest_20261221_191632/all_pairs.csv": (
        "EM11 Cohort B manifest", "metadata only (no label column for non-sample rows); listed as excluded 'Cohort C pool'"),
    "runs/PT01_colipri_prompts_20261126_073924/native_reports.json": (
        "PT01 set D", "one Findings passage of the REPORT TEXT read programmatically and embedded as a COLIPRI prompt anchor (set D, not adopted)"),
    "runs/PT01_colipri_prompts_20261126_073924/run_manifest.json": ("PT01 set D", "volume names of the passages used"),
}
SYNTHETIC = ("tests/",)                      # synthetic ids in unit tests (checked by hand: fixtures, no data)
TRUNCATED_LOG = ("runs/V3_M5_viewer_check_20261123_151805/presend_edge.log", "runs/V3_M5_viewer_check_20261123_151805/presend_chrome.log")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    pool = json.loads(POOL.read_text(encoding="utf-8"))["patients"]
    men = json.loads(MENTIONS.read_text(encoding="utf-8"))["by_patient"]
    rx = re.compile(r"(valid_\d+)_[a-z]_\d+")
    imaged = Counter()
    for r in IMAGE_ROOTS:
        for d, dirs, files in os.walk(r):
            dirs[:] = [x for x in dirs if "browser_profile" not in x]
            for f in files:
                if f.endswith((".nii", ".nii.gz", ".npz", ".png")):
                    for m in rx.finditer(f):
                        imaged[m.group(1)] += 1
    rows, unknown = [], set()
    for p in sorted(pool, key=lambda x: int(x.split("_")[1])):
        files = [f for f in men.get(p, []) if not f.startswith(SYNTHETIC)]
        kinds = {}
        for f in files:
            if f in TRUNCATED_LOG:
                kinds[f] = ("truncated id in an old browser log", "false match: the log prints a cut-off storage key of case046 (reader-seen); not this patient")
            elif f in FILE_KIND:
                kinds[f] = FILE_KIND[f]
            else:
                unknown.add(f)
                kinds[f] = ("UNCLASSIFIED", "check by hand")
        pt01 = any(k[0] == "PT01 set D" for k in kinds.values())
        em7 = any(k[0] == "EM7 Cohort B candidate table" for k in kinds.values())
        rows.append({"patient_id": p, "subset_184": not pt01,
                     "images": "none on disk" if not imaged[p] else f"{imaged[p]} image file(s) on disk",
                     "report_text": "one Findings passage read programmatically (PT01 set D anchor)" if pt01 else "none",
                     "report_derived_label": "written in the EM7 candidate table (aggregate counts seen; not used for selection)" if em7 else "not in any study file",
                     "model_predictions": "none", "quantitative_measurements": "none",
                     "patient_metadata": "CT-RATE metadata read for EM7 / EM11 tables (acquisition fields, kernel, spacing)" if (em7 or any(k[0].startswith("EM11") for k in kinds.values())) else "none beyond the source table",
                     "aggregate_influence": ("CT-RATE validation split is COLIPRI's published test set and was used by CT-CLIP authors for prompt choice "
                                             "(outside this project). In this project: EM7 aggregate label counts informed the decision to draw Cohort B from "
                                             "development patients; no threshold, prompt or parser was chosen with these patients"),
                     "files": " | ".join(f"{f} [{kinds[f][0]}]" for f in files)})
    out = ROOT / "runs" / f"EM13_cohortC_exposure_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    with open(out / "patients.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    s184 = [r for r in rows if r["subset_184"]]
    summ = {"pool": len(rows), "subset_184": len(s184),
            "imaged_any": sum(r["images"] != "none on disk" for r in rows),
            "report_text_used": sum(r["report_text"] != "none" for r in rows),
            "label_in_study_file": sum(r["report_derived_label"].startswith("written") for r in rows),
            "subset_184_label_in_study_file": sum(r["report_derived_label"].startswith("written") for r in s184),
            "subset_184_no_mention_beyond_pool_list": sum(r["report_derived_label"] == "not in any study file" for r in s184),
            "model_predictions": 0, "measurements": 0, "unclassified_files": sorted(unknown)}
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    (out / "run_manifest.json").write_text(json.dumps({"run_id": out.name, "created_utc": datetime.now(timezone.utc).isoformat(),
        "script": "scripts/cohortC_exposure_audit.py", "pool_sha256": sha(POOL), "mentions_sha256": sha(MENTIONS),
        "mention_scan_script": "runs/test_logs/cohortC_discover.py"}, indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1), "->", out.relative_to(ROOT))
    return 1 if unknown else 0


if __name__ == "__main__":
    sys.exit(main())
