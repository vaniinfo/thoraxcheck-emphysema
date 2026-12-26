"""Physician pilot response intake: archive reader CSV exports as immutable research records.

Phase 6 brief section 5: "Preserve original CSV exports as immutable research records. Any later changes must create a
new version with an explanation. Do not rely exclusively on browser-based answer locking."

What it does (no network, no model, no image access):
- ``intake``: validates each received CSV against the frozen pilot manifest (reading id, stage, form id, page hash),
  copies the exact bytes into ``<archive>/raw/<reader>/<reading_id>/`` (or ``<archive>/rejected/<reader>/`` when a check
  fails), makes the copy read-only, and appends one row to the append-only ``ledger.csv``. An existing archived file is
  never overwritten; a byte-identical file already in the ledger is reported as a duplicate and not stored twice.
- ``status``: per reader, which stage A readings are archived, the latest save number, and whether the stage C gate
  condition (every stage A reading archived for that reader) is met. Releasing stage C stays the lead's decision.
- ``verify``: re-hashes every archived file against the ledger (detects any later modification or loss).

Reader codes (R1, R2, ...) are assigned by the study team at intake; reader names are never written by this tool.
The archive contains physician responses: it stays local (runs/ is git-ignored) and is never shared without permission.

Usage:
  python scripts/pilot_response_intake.py intake --pack runs/EM19_pilot_pack_v3_20261222_001025 \
      --archive runs/EM26_pilot_responses --reader R1 --batch B0_usability FILE.csv [FILE.csv ...]
  python scripts/pilot_response_intake.py status --pack ... --archive ...
  python scripts/pilot_response_intake.py verify --archive ...
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import stat
import sys
from pathlib import Path

EXPECTED_HEADER = ["reading_id", "reader_role", "form_id", "stage", "field", "value", "saved_utc", "page_sha256", "viewer_build"]
LEDGER_COLUMNS = ["received_utc", "reader", "batch", "status", "reason", "reading_id", "stage", "form_id", "save_no",
                  "saved_utc", "changed_after_save_utc", "missing_required", "consistency_warnings", "n_rows",
                  "file_sha256", "original_name", "archived_path"]
READER_RE = re.compile(r"^R\d{1,2}$")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_manifest(pack: Path) -> dict:
    m = json.loads((pack / "run_manifest.json").read_text(encoding="utf-8"))
    return {p["reading_id"]: p for p in m["pages"]}


def parse_export(raw: bytes) -> tuple[list[str], list[dict]]:
    text = raw.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return [], []
    header, body = rows[0], rows[1:]
    return header, [dict(zip(header, r)) for r in body if r]


def check_export(raw: bytes, pages: dict) -> tuple[dict, list[str]]:
    """Return (summary, problems). An empty problem list means the file is accepted."""
    problems: list[str] = []
    header, rows = parse_export(raw)
    summary = {"reading_id": "", "stage": "", "form_id": "", "save_no": "", "saved_utc": "", "changed_after_save_utc": "",
               "missing_required": "", "consistency_warnings": "", "n_rows": str(len(rows))}
    if header != EXPECTED_HEADER:
        problems.append("unexpected header")
        return summary, problems
    if not rows:
        problems.append("no data rows")
        return summary, problems
    single = {}
    for col in ("reading_id", "form_id", "stage", "saved_utc", "page_sha256"):
        vals = {r[col] for r in rows}
        if len(vals) != 1:
            problems.append(f"{col} not unique in file")
        single[col] = sorted(vals)[0] if vals else ""
    fields = {r["field"]: r["value"] for r in rows}
    summary.update(reading_id=single["reading_id"], stage=single["stage"], form_id=single["form_id"],
                   saved_utc=single["saved_utc"], save_no=fields.get("__save_no", ""),
                   changed_after_save_utc=fields.get("__changed_after_save_utc", ""),
                   missing_required=fields.get("__missing_required", ""),
                   consistency_warnings=fields.get("__consistency_warnings", ""))
    page = pages.get(single["reading_id"])
    if page is None:
        problems.append("reading id not in the pilot manifest")
    else:
        if single["stage"] != page["stage"]:
            problems.append("stage differs from the manifest")
        if single["form_id"] != page["form_id"]:
            problems.append("form id differs from the manifest (incompatible form version)")
        if single["page_sha256"] != page["page_sha256_before_stamp"]:
            problems.append("page hash differs from the manifest (answers not from the frozen page)")
    if not summary["save_no"].isdigit():
        problems.append("missing save number")
    return summary, problems


def read_ledger(archive: Path) -> list[dict]:
    p = archive / "ledger.csv"
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def append_ledger(archive: Path, row: dict) -> None:
    p = archive / "ledger.csv"
    new = not p.exists()
    if p.exists():
        os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
    with p.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_COLUMNS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in LEDGER_COLUMNS})
    os.chmod(p, stat.S_IREAD)  # read-only between intakes; only this tool appends


def store_readonly(raw: bytes, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise FileExistsError(f"refusing to overwrite archived file {dest}")
    dest.write_bytes(raw)
    os.chmod(dest, stat.S_IREAD)


def cmd_intake(a) -> int:
    if not READER_RE.match(a.reader):
        sys.exit("--reader must be a study code like R1 or R2 (never a name or initials)")
    pages = load_manifest(Path(a.pack))
    archive = Path(a.archive)
    archive.mkdir(parents=True, exist_ok=True)
    known = {r["file_sha256"] for r in read_ledger(archive)}
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    n_bad = 0
    for fn in a.files:
        src = Path(fn)
        raw = src.read_bytes()
        h = sha256_bytes(raw)
        if h in known:
            print(f"DUPLICATE (already archived, not stored again): {src.name}")
            continue
        summary, problems = check_export(raw, pages)
        status = "accepted" if not problems else "rejected"
        sub = Path("raw", a.reader, summary["reading_id"] or "unknown") if status == "accepted" else Path("rejected", a.reader)
        dest = archive / sub / src.name
        if dest.exists():
            dest = dest.with_name(f"{dest.stem}__{h[:12]}{dest.suffix}")
        store_readonly(raw, dest)
        append_ledger(archive, dict(summary, received_utc=now, reader=a.reader, batch=a.batch, status=status,
                                    reason="; ".join(problems), file_sha256=h, original_name=src.name,
                                    archived_path=str(dest.relative_to(archive)).replace("\\", "/")))
        known.add(h)
        n_bad += status != "accepted"
        print(f"{status.upper()}: {src.name} -> {dest.relative_to(archive)}" + (f"  [{'; '.join(problems)}]" if problems else ""))
    return 1 if n_bad else 0


def reader_status(ledger: list[dict], pages: dict) -> dict:
    stage_a = sorted(r for r, p in pages.items() if p["stage"] == "A")
    stage_c = sorted(r for r, p in pages.items() if p["stage"] == "C")
    out = {}
    for reader in sorted({r["reader"] for r in ledger}):
        acc = [r for r in ledger if r["reader"] == reader and r["status"] == "accepted"]
        latest = {}
        for r in acc:
            if r["reading_id"] not in latest or int(r["save_no"]) > int(latest[r["reading_id"]]["save_no"]):
                latest[r["reading_id"]] = r
        missing_a = [rid for rid in stage_a if rid not in latest]
        out[reader] = {
            "stage_A_archived": len([rid for rid in stage_a if rid in latest]), "stage_A_total": len(stage_a),
            "stage_A_missing": missing_a,
            "stage_C_archived": [rid for rid in stage_c if rid in latest],
            "readings_with_more_than_one_save": sorted(rid for rid, r in latest.items() if int(r["save_no"]) > 1),
            "rejected_files": len([r for r in ledger if r["reader"] == reader and r["status"] == "rejected"]),
            "stage_C_gate_condition_met": not missing_a,
        }
    return out


def cmd_status(a) -> int:
    pages = load_manifest(Path(a.pack))
    st = reader_status(read_ledger(Path(a.archive)), pages)
    print(json.dumps(st, indent=1))
    print("Note: the gate condition only says every stage A reading is archived for that reader;"
          " releasing stage C is the lead's decision.")
    return 0


def cmd_verify(a) -> int:
    archive = Path(a.archive)
    bad = 0
    for r in read_ledger(archive):
        p = archive / r["archived_path"]
        if not p.exists():
            print(f"MISSING: {r['archived_path']}"); bad += 1
        elif sha256_bytes(p.read_bytes()) != r["file_sha256"]:
            print(f"MODIFIED: {r['archived_path']}"); bad += 1
    print(f"verified {len(read_ledger(archive))} ledger rows, {bad} problem(s)")
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("intake"); i.add_argument("--pack", required=True); i.add_argument("--archive", required=True)
    i.add_argument("--reader", required=True); i.add_argument("--batch", required=True); i.add_argument("files", nargs="+")
    s = sp.add_parser("status"); s.add_argument("--pack", required=True); s.add_argument("--archive", required=True)
    v = sp.add_parser("verify"); v.add_argument("--archive", required=True)
    a = ap.parse_args(argv)
    return {"intake": cmd_intake, "status": cmd_status, "verify": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
