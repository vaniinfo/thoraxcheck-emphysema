"""Protected-patient collection for the parenchyma workstream (configs/parenchyma_feasibility_v1.json protected_sources).

Patient ids are read from the protected sources only to EXCLUDE them. Results returned to callers that write public files
must be counts, never ids. A missing source is an error (no silent 'nothing excluded').
"""
from __future__ import annotations

import csv
import glob
import re
from pathlib import Path

ID_RE = re.compile(r"valid_(\d+)(?![\d])")
MAX_TEXT_BYTES = 30_000_000


def patient_of(scan_or_patient: str) -> str:
    m = ID_RE.search(scan_or_patient)
    if not m:
        raise ValueError("not a CT-RATE validation id")
    return f"valid_{m.group(1)}"


def ids_in_text(text: str) -> set[str]:
    return {f"valid_{x}" for x in ID_RE.findall(text)}


def _paths(root: Path, patterns) -> list[Path]:
    out = []
    for pat in patterns:
        hits = [Path(h) for h in glob.glob(str(root / pat), recursive=True)]
        if not hits:
            raise FileNotFoundError(f"protected source not found: {pat}")
        out += hits
    return sorted(set(out))


def collect(root: Path, sources: list[dict]) -> dict[str, set[str]]:
    cats: dict[str, set[str]] = {}
    for s in sources:
        got = cats.setdefault(s["category"], set())
        kind = s["kind"]
        if kind == "csv_filter":
            p = root / s["path"]
            if not p.exists():
                raise FileNotFoundError(f"protected source not found: {s['path']}")
            for r in csv.DictReader(open(p, encoding="utf-8-sig")):
                if str(r.get(s["column"], "")).lower().startswith(s["startswith"].lower()):
                    got |= ids_in_text(" ".join(str(v) for v in r.values()))
            continue
        for p in _paths(root, s["paths"]):
            if kind == "names_and_text":
                got |= ids_in_text(p.name)
            if p.is_file() and p.stat().st_size <= MAX_TEXT_BYTES and p.suffix.lower() in (".json", ".csv", ".txt", ".jsonl", ".md"):
                got |= ids_in_text(p.read_text(encoding="utf-8", errors="ignore"))
    return cats
