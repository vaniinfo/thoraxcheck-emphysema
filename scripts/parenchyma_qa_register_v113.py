"""Add a QC page-path column (default qc_page_v113; --column qc_page_v114 etc.) and two recording columns to the existing visual QA register (START_HERE, docs/parenchyma/33).

Adds: qc_page_v113, reviewer_role, physician_review_needed. Never fills a review field; refuses to run if any row is not
'PENDING - not inspected'. Keeps an exact copy of the register before the change. Idempotent.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "runs/PQ2_parenchyma_existing_masks_20261225_074000/qa/visual_qa_register.csv"
NEW = ["qc_page_v113", "reviewer_role", "physician_review_needed"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pages", type=Path, required=True, help="run folder with qc/ and qc_addendum/")
    ap.add_argument("--column", default="qc_page_v113", help="page column to add / fill (e.g. qc_page_v114 for later page versions)")
    a = ap.parse_args()
    pages = a.pages if a.pages.is_absolute() else ROOT / a.pages
    rows = list(csv.DictReader(open(REG, encoding="utf-8", newline="")))
    fields = list(rows[0].keys())
    if any(r["visual_qa_status"] != "PENDING - not inspected" for r in rows):
        sys.exit("a row is no longer PENDING: the register is in use; not changed")
    col = a.column
    backup = REG.with_name(f"visual_qa_register_before_{col.replace('qc_page_', '')}.csv")
    if not backup.exists():
        shutil.copy2(REG, backup)
    if col not in fields:
        prev = [f for f in fields if f.startswith("qc_page_v")][-1]
        fields.insert(fields.index(prev) + 1, col)
    for f in NEW[1:]:
        if f not in fields:
            fields.insert(fields.index("reviewer_initials"), f)
    missing = []
    for r in rows:
        sub = "qc_addendum" if "addendum" in r["qa_level"] else "qc"
        p = pages / sub / f"{r['code']}_qc.html"
        if not p.exists():
            missing.append(r["code"])
        r[col] = str(p.relative_to(ROOT))
        r.setdefault("reviewer_role", "")
        r.setdefault("physician_review_needed", "")
    if missing:
        sys.exit(f"pages missing for {missing}; not changed")
    with open(REG, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    rec = {"written_utc": datetime.now(timezone.utc).isoformat(), "page_column": col, "added_columns": [col] + NEW[1:], "pages": str(pages.relative_to(ROOT)), "rows": len(rows),
           "all_pending": all(r["visual_qa_status"] == "PENDING - not inspected" for r in rows),
           "register_sha256": hashlib.sha256(REG.read_bytes()).hexdigest(), "backup": backup.name,
           "recording_codes": "PASS / CONCERN / FAIL / CANNOT_ASSESS per item and overall (docs/parenchyma/33 section 6)"}
    REG.with_name(f"visual_qa_register_{col.replace('qc_page_', '')}_update.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
