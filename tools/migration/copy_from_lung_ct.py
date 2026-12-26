"""Copy the approved files from the lung_ct WORKING TREE into this repository (one-off migration step).

Reads the Phase 0 migration manifest (01_MIGRATION_MANIFEST.csv, kept in the lung_ct review package), copies every
code / config / doc row whose decision is a copy, verifies the copied bytes against the manifest sha256, and records the
outcome per row. The source tree is only read. Existing destination files are never overwritten (the run stops instead).

Usage: python tools/migration/copy_from_lung_ct.py --source <lung_ct root> --manifest <path to 01_MIGRATION_MANIFEST.csv>
Output: local/migration/copy_outcomes.csv (git-ignored: the manifest lists file names that contain scan identifiers)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
# shared docs: destination and handling decided in the approved plan (adapted files are written separately, not copied here)
SHARED = {
    "docs/REVIEW_PAGE_FORMAT.md": "docs/REVIEW_PAGE_FORMAT.md",
    "docs/CHECKPOINT_REPORT_STANDARD.md": "docs/CHECKPOINT_REPORT_STANDARD.md",
    "docs/RESEARCH_SUPERVISOR_REPORTING.md": "docs/RESEARCH_SUPERVISOR_REPORTING.md",
    "docs/DATA_SHARING_PERMISSIONS.md": "docs/DATA_SHARING_PERMISSIONS.md",
    "docs/PROMPT_TEST_TEMPLATE.md": "docs/PROMPT_TEST_TEMPLATE.md",
    "docs/DATA_ACCESS.md": "docs/history/lung_ct_DATA_ACCESS.md",
    "docs/PENDING_EXPERIMENTS.md": "docs/history/lung_ct_PENDING_EXPERIMENTS.md",
    "PROJECT_GUIDELINES.md": "docs/history/lung_ct_PROJECT_GUIDELINES.md",
    "CLAUDE.md": "docs/history/lung_ct_CLAUDE.md",
}
NOT_COPIED_SHARED = {"docs/STATUS.md": "extracted into docs/history/lung_ct_STATUS_extract.md (adaptation)",
                     "pyproject.toml": "new pyproject.toml written (adaptation)",
                     "docs/RELATED_WORK.md": "referenced externally (lung_ct framework page)",
                     "docs/SETUP_AND_RUNNING.md": "referenced externally; new setup text in README"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    a = ap.parse_args()
    src_root = a.source.resolve()
    rows = list(csv.DictReader(open(a.manifest, encoding="utf-8")))
    out = []
    for r in rows:
        kind, s = r["kind"], r["source"]
        rec = {"kind": kind, "source": s, "destination": "", "phase0_sha256": r["sha256"], "source_sha256_now": "", "copied_sha256": "",
               "outcome": "", "note": ""}
        if kind in ("code", "config", "doc"):
            if not r["decision"].startswith(("copy", "preserve as historical research record")):
                rec["outcome"] = "not copied: " + r["decision"]
                out.append(rec)
                continue
            dest = r["destination"]
        elif kind == "doc (shared)":
            if s in NOT_COPIED_SHARED:
                rec["outcome"] = "not copied: " + NOT_COPIED_SHARED[s]
                out.append(rec)
                continue
            dest = SHARED[s]
        else:
            rec["outcome"] = "not copied: " + r["decision"]
            out.append(rec)
            continue
        sp, dp = src_root / s, REPO / dest
        rec["destination"] = dest
        if dp.exists():
            raise SystemExit(f"destination exists, refusing to overwrite: {dest}")
        now = sha(sp)
        rec["source_sha256_now"] = now
        dp.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sp, dp)
        rec["copied_sha256"] = sha(dp)
        if rec["copied_sha256"] != now:
            raise SystemExit(f"copy verification failed: {s}")
        rec["outcome"] = "copied, identical to Phase 0 manifest" if now == r["sha256"] else "copied; SOURCE CHANGED after Phase 0 manifest"
        out.append(rec)
    lm = REPO / "local" / "migration"
    lm.mkdir(parents=True, exist_ok=True)
    with open(lm / "copy_outcomes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    from collections import Counter
    c = Counter(x["outcome"].split(":")[0] if x["outcome"].startswith("not copied") else x["outcome"] for x in out)
    print(datetime.now(timezone.utc).isoformat(), dict(c))
    print("changed after Phase 0:", [x["source"] for x in out if "CHANGED" in x["outcome"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
