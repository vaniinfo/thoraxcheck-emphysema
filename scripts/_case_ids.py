"""Case labels for thoraxcheck-emphysema. The repository names dataset scans only by neutral labels; the real ids are local.

Labels (config/case_ids.local.json, git-ignored, maps "case012" -> the dataset's patient id):
  case012        the patient id                 case012_a_2   a scan of that patient
  case012a2      compact form (run folders)     caseN012      the bare patient number (run folders)

real(x) replaces labels by the real ids in a string, Path, list, tuple, set or dict (keys and values). Text without a label is
returned unchanged and needs no local file. A label that cannot be resolved raises CaseIdsMissing: a missing map must never
make an exclusion list silently match nothing.

The map is a restricted local file: it is handed over separately from Git, to people authorised to use the dataset.
Location override: environment variable THORAXCHECK_CASE_IDS. Example file: config/case_ids.example.json.
Standard library only (some scripts run in the model environments).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LABEL = re.compile(r"case(N?)(\d{3})(?!\d)(?:([a-z]\d+)(?![A-Za-z0-9]))?")


class CaseIdsMissing(RuntimeError):
    pass


def map_file() -> Path:
    return Path(os.environ.get("THORAXCHECK_CASE_IDS") or REPO / "config" / "case_ids.local.json")


def _load() -> dict:
    p = map_file()
    if not p.exists():
        raise CaseIdsMissing(f"{p} not found. This step uses specific dataset scans; their ids are not in the repository. "
                             "Obtain the case-id map from the project lead (format: config/case_ids.example.json).")
    return json.loads(p.read_text(encoding="utf-8"))


def _text(s: str) -> str:
    if not LABEL.search(s):
        return s
    cases = _load()["cases"]

    def sub(m: re.Match) -> str:
        key = f"case{m[2]}"
        if key not in cases:
            raise CaseIdsMissing(f"{key} is not in {map_file()}")
        pid = cases[key]
        if m[1]:
            return pid.split("_")[1] + (m[3] or "")
        return pid.replace("_", "") + m[3] if m[3] else pid
    return LABEL.sub(sub, s)


def real(x):
    if isinstance(x, str):
        return _text(x)
    if isinstance(x, Path):
        return Path(_text(str(x)))
    if isinstance(x, dict):
        return {real(k): real(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return type(x)(real(v) for v in x)
    return x


def local_section(name: str) -> dict:
    """A restricted table kept in the map file (e.g. reader_reference), with its labels resolved."""
    d = _load()
    if name not in d:
        raise CaseIdsMissing(f"section '{name}' is not in {map_file()}")
    return real(d[name])


def reader_name_regex() -> re.Pattern:
    """Reader names that must not appear in a package: config/reader_names.local.txt (git-ignored), one per line."""
    p = REPO / "config" / "reader_names.local.txt"
    names = [x.strip() for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []
    if not names:
        raise CaseIdsMissing(f"{p} not found or empty. The reader-name check cannot run, so no package is built.")
    return re.compile("|".join(re.escape(n) for n in names), re.I)
