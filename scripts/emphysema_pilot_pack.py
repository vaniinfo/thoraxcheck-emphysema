"""Initial physician pilot package (Phase 3 brief section 9): 12 blinded stage-A reading pages drawn from Cohort A (EM3), plus a
blinded follow-up page for the minimal-emphysema case (stage M). Development pages: NOT sent without the lead's approval.

Selection (fixed before drawing, seed 20261221; reads only the cohort manifest, never a model output):
  report-positive / proxy high : 2 soft + 1 sharp      report-positive / proxy low (suspected subtle) : 3
  report-negative / proxy high : 1 soft + 1 sharp      (quantitative and report-label disagreement)
  report-negative / proxy low  : 2                     random stratum : 2
Reading ids EMP01..EMP12 in a seeded random order. Readers never see the category, the scan id or any value.

Every page: scripts/build_viewer_page.py --study-form (viewer v9 + configs/emphysema_review_form_v1_draft.json), then
scripts/test_study_page.py in Edge. Writes runs/EM8_pilot_pack_<time>/ with the pages, index.html (reading ids only),
pilot_manifest_NOT_FOR_READERS.csv (kept outside the folder that would be sent: subfolder _study_team_only/), tests, manifest.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
COHORT = ROOT / "runs/EM3_cohort_20261221_130429/cohort_manifest_NOT_FOR_READERS.csv"
FORM = "configs/emphysema_review_form_v1_draft.json"
SEED = 20261221
PLAN = [("report-positive / proxy high", "soft", 2), ("report-positive / proxy high", "sharp", 1),
        ("report-positive / proxy low", "soft", 3),
        ("report-negative / proxy high", "soft", 1), ("report-negative / proxy high", "sharp", 1),
        ("report-negative / proxy low", "soft", 2), ("random", "soft", 2)]
MINIMAL = {"scan_id": "case900_a_2", "reading_id": "EMM01", "ct": "data/raw/ct_rate/volumes/case900_a_2.nii.gz"}


def ct_path(scan: str) -> Path:
    for p in ((CTRATE_DATASETS / "calib400/volumes") / f"{scan}.nii.gz", ROOT / "data/raw/ct_rate/volumes" / f"{scan}.nii.gz"):
        if p.exists():
            return p
    raise SystemExit(f"{scan}: CT not on disk")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = list(csv.DictReader(open(COHORT, encoding="utf-8")))
    rng = random.Random(SEED)
    picked = []
    for stratum, kclass, n in PLAN:
        pool = sorted([r for r in rows if r["stratum"].startswith(stratum) and r["kernel_class"] == kclass and r not in picked], key=lambda r: r["scan_id"])
        if len(pool) < n:
            raise SystemExit(f"{stratum} / {kclass}: {len(pool)} available, need {n}")
        for r in rng.sample(pool, n):
            picked.append(dict(r, pilot_category=f"{stratum} / {kclass}"))
    rng.shuffle(picked)
    out = ROOT / "runs" / f"EM8_pilot_pack_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    team = out / "_study_team_only"
    team.mkdir(parents=True)
    pages, tests = [], []
    jobs = [(f"EMP{i + 1:02d}", r["scan_id"], ct_path(r["scan_id"]), "A", r) for i, r in enumerate(picked)]
    jobs.append((real(MINIMAL)["reading_id"], real(MINIMAL)["scan_id"], ROOT / real(MINIMAL)["ct"], "M", None))
    for rid, scan, ct, stage, r in jobs:
        page = out / f"{rid}.html"
        cmd = [sys.executable, str(ROOT / "scripts/build_viewer_page.py"), "--study-form", FORM, "--reading-id", rid, "--ct-file", str(ct),
               "--stage", stage, "--forbid", scan, "_".join(scan.split("_")[:2]) + "_", "--out", str(page)]
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if res.returncode:
            raise SystemExit(f"{rid}: page build failed\n{res.stdout}\n{res.stderr}")
        info = json.loads(res.stdout.strip().splitlines()[-1])
        t = subprocess.run([sys.executable, str(ROOT / "scripts/test_study_page.py"), "--page", str(page), "--ct", str(ct), "--scan-id", scan]
                           + (["--stage", "M"] if stage == "M" else []), cwd=ROOT, capture_output=True, text=True)
        last = (t.stdout.strip().splitlines() or ["?"])[-1]
        tests.append({"reading_id": rid, "passed": t.returncode == 0, "summary": last})
        print(f"{rid}: built {info['bytes'] / 1e6:.0f} MB; test {'PASSED' if t.returncode == 0 else 'FAILED'}: {last}", flush=True)
        pages.append({"reading_id": rid, "stage": stage, "file": page.name, "file_sha256": sha(page), "ct_sha256": sha(ct), **info})
        if r is not None:
            r.update(pilot_reading_id=rid, ct_file=str(ct))
    with open(team / "pilot_manifest_NOT_FOR_READERS.csv", "w", newline="", encoding="utf-8") as f:
        cols = ["pilot_reading_id", "scan_id", "deid_patient_id", "pilot_category", "reading_id", "stratum", "report_label_emphysema_ctrate",
                "proxy_laa950_pct", "kernel", "kernel_class", "thickness_mm_inferred", "z_spacing_mm", "manufacturer", "poor_inflation_flag",
                "prior_experiment_exposure", "ct_file"]
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(picked, key=lambda r: r["pilot_reading_id"]))
        w.writerow({"pilot_reading_id": real(MINIMAL)["reading_id"], "scan_id": real(MINIMAL)["scan_id"], "deid_patient_id": real("case900"),
                    "pilot_category": "minimal-case follow-up (stage M); reader 1 graded it 'present, minimal' in RS01",
                    "ct_file": real(MINIMAL)["ct"]})
    idx = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>ThoraxCheck emphysema reading pilot</title></head><body style='font:15px Segoe UI,Arial'>",
           "<h2>ThoraxCheck emphysema reading &mdash; pilot</h2><p>Open each page, read the whole scan, answer the form and press <b>Save answers (CSV)</b>. "
           "Pages EMP01 to EMP12 are independent readings. EMM01 is a follow-up of a case you read before.</p><ul>"]
    idx += [f"<li><a href='{Path(p['file']).name}'>{p['reading_id']}</a></li>" for p in pages]
    idx += ["</ul><p style='color:#666'>Research use only. Nothing is sent anywhere; answers stay in your browser until you save them.</p></body></html>"]
    (out / "index.html").write_text("\n".join(idx), encoding="utf-8")
    man = {"run_id": out.name, "test": "EM8 pilot pack", "status": "DEVELOPMENT PAGES - NOT SENT (needs the project lead's approval)",
           "created_utc": datetime.now(timezone.utc).isoformat(), "seed": SEED, "plan": PLAN, "cohort_manifest": str(COHORT.relative_to(ROOT)),
           "cohort_manifest_sha256": sha(COHORT), "form": FORM, "form_sha256": sha(ROOT / FORM), "pages": pages, "tests": tests,
           "selection_inputs": "cohort manifest only (stratum, kernel class); no model output, no measurement beyond the EM3 sampling strata",
           "study_team_only": "_study_team_only/ holds the manifest with scan ids, labels and categories; do not send that folder"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)}  pages {len(pages)}, tests passed {sum(t['passed'] for t in tests)} of {len(tests)}")
    return 0 if all(t["passed"] for t in tests) else 1


if __name__ == "__main__":
    sys.exit(main())
