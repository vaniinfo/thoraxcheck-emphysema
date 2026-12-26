"""Build the Phase 5 research-supervisor review package (docs/RESEARCH_SUPERVISOR_REPORTING.md §4, revised policy). Core env.

Policy applied (Phase 5 brief §11):
- original dataset case ids are replaced by randomly assigned research codes; the mapping is written only to local_only/;
- no CT images, overlays, NIfTI/DICOM, clinical reports or clinical screenshots; synthetic-image interface screenshots only;
- results are aggregates; patient-level lists in the source statistics are replaced by counts (details stay local);
- the ZIP is scanned for original ids, reader names, image/volume files and token-like strings before it is written.

The hand-written package documents (01-05) are kept in review_packages/emphysema_phase5/ and are NOT overwritten.
Copied documents and results are rebuilt on every run. Computes no new result.

Usage: .venv/Scripts/python.exe scripts/build_review_package_phase5.py [--zip]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import secrets
import shutil
import time
import zipfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import reader_name_regex  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "review_packages" / "emphysema_phase5"
LOCAL = PKG / "local_only"
MAP = LOCAL / "research_code_map.csv"
LOCAL_BLOCK = re.compile(r"<!-- LOCAL ONLY START -->.*?<!-- LOCAL ONLY END -->", re.S)
ID_RE = re.compile(r"\b(valid|train)_(\d+)(?:_([a-z])_(\d+))?\b")

DOCS = {  # source -> package path
    "docs/emphysema/35_D3_preprocessing_protocol.md": "docs/35_D3_preprocessing_protocol_FROZEN.md",
    "docs/emphysema/36_external_datasets_COPDGene_MESA.md": "docs/36_external_datasets_COPDGene_MESA.md",
    "docs/emphysema/37_cohortC_governance.md": "docs/37_cohortC_governance.md",
    "docs/emphysema/39_coverage_audit_D2.md": "docs/39_coverage_audit_D2.md",
    "docs/emphysema/40_D3_preprocessing_RESULT.md": "docs/40_D3_preprocessing_RESULT.md",
    "docs/DATA_SHARING_PERMISSIONS.md": "docs/DATA_SHARING_PERMISSIONS.md",
    "docs/emphysema/23_reader_instructions.md": "physician_review/23_reader_instructions.md",
    "docs/emphysema/38_pilot_readiness_checklist.md": "physician_review/38_pilot_readiness_checklist.md",
}
SCREENS = ROOT / "runs/EM22_synthetic_screens_20261222_000941"
RESULTS = {  # package name -> (source json, keys holding patient-level lists)
    "D2_coverage_audit_EM21_summary.json": ("runs/EM21_coverage_audit_20261222_021611/summary.json", ("unreliable_masks", "misleading_whole_lung")),
    "D2_coverage_audit_EM16_historical_summary.json": ("runs/EM16_coverage_audit_20261221_220452/summary.json", ("unreliable_masks", "misleading_whole_lung")),
    "D3_stats.json": ("runs/EM24_D3_20261222_022621/stats.json", ("partially_covered_under_A", "changed", "failures")),
    "cohortB_posthoc_by_report_label.json": ("runs/EM12_cohortB_20261221_220345/stats_posthoc_by_label.json", ()),
}
TOKEN_RE = re.compile(r"hf_[A-Za-z0-9]{20,}")
FORBIDDEN_EXT = {".nii", ".gz", ".dcm", ".nrrd", ".mha", ".npy", ".npz", ".pt", ".jpg", ".jpeg"}


def load_map() -> dict:
    if MAP.exists():
        with open(MAP, encoding="utf-8", newline="") as f:
            return {r["original_patient"]: r["research_patient"] for r in csv.DictReader(f)}
    return {}


def save_map(m: dict) -> None:
    LOCAL.mkdir(parents=True, exist_ok=True)
    with open(MAP, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["original_patient", "research_patient"])
        for k, v in sorted(m.items()):
            w.writerow([k, v])
    (LOCAL / "README_LOCAL_ONLY.txt").write_text(
        "Local only. Never share. Maps original CT-RATE patient ids to the random research codes used in this package.\n"
        "Scan codes are <research patient>-<reconstruction letter><number>, e.g. RP-4821-a2 = original <patient>_a_2.\n",
        encoding="utf-8")


def coder(m: dict):
    used = set(m.values())

    def patient(pid: str) -> str:
        if pid not in m:
            while True:
                c = f"RP-{secrets.randbelow(9000) + 1000}"
                if c not in used:
                    break
            used.add(c)
            m[pid] = c
        return m[pid]

    def sub(text: str) -> str:
        def rep(mo):
            p = patient(f"{mo.group(1)}_{mo.group(2)}")
            return p if mo.group(3) is None else f"{p}-{mo.group(3)}{mo.group(4)}"
        return ID_RE.sub(rep, text)
    return sub


def strip_lists(o, keys):
    """Replace patient-level lists by their count (details stay local)."""
    if isinstance(o, dict):
        return {k: ({"count": len(v), "detail": "patient-level list kept locally (sharing policy)"} if k in keys and isinstance(v, list)
                    else strip_lists(v, keys)) for k, v in o.items()}
    if isinstance(o, list):
        return [strip_lists(x, keys) for x in o]
    return o


def audit(files: list[Path]) -> list[str]:
    bad = []
    for p in files:
        rel = p.relative_to(PKG).as_posix()
        if "local_only" in rel:
            bad.append(f"{rel}: local_only file in shareable set")
        if p.suffix.lower() in FORBIDDEN_EXT:
            bad.append(f"{rel}: forbidden file type")
        if p.suffix.lower() == ".png" and not rel.startswith("figures/synthetic_"):
            bad.append(f"{rel}: image that is not a synthetic interface screenshot")
        if ID_RE.search(rel):
            bad.append(f"{rel}: original id in file name")
        if p.suffix.lower() in {".md", ".csv", ".json", ".txt"}:
            t = p.read_text(encoding="utf-8")
            for rx, what in ((ID_RE, "original id"), (reader_name_regex(), "reader name"), (TOKEN_RE, "token-like string")):
                if rx.search(t):
                    bad.append(f"{rel}: {what} in text ({rx.search(t).group(0)[:12]}…)")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", action="store_true")
    a = ap.parse_args()
    m = load_map()
    sub = coder(m)
    for d in ("docs", "physician_review", "results", "figures"):
        shutil.rmtree(PKG / d, ignore_errors=True)
        (PKG / d).mkdir(parents=True)
    for src, dst in DOCS.items():
        s = ROOT / src
        if not s.exists():
            print(f"MISSING {src}")
            continue
        t = LOCAL_BLOCK.sub("*[Patient-level case table kept locally under the sharing policy; counts are given in the text.]*",
                            s.read_text(encoding="utf-8"))
        (PKG / dst).write_text(sub(t), encoding="utf-8")
    for name, (src, keys) in RESULTS.items():
        o = strip_lists(json.loads((ROOT / src).read_text(encoding="utf-8")), set(keys))
        o = {"source_run": str(Path(src).parent.as_posix()), **o} if isinstance(o, dict) else o
        (PKG / "results" / name).write_text(sub(json.dumps(o, indent=1)), encoding="utf-8")
    for p in sorted(SCREENS.glob("*.png")):
        shutil.copy2(p, PKG / "figures" / f"synthetic_{p.name}")
    save_map(m)
    share = sorted(p for p in PKG.rglob("*") if p.is_file() and "local_only" not in p.relative_to(PKG).parts)
    bad = audit(share)
    rep = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "files": len(share), "findings": bad,
           "sha256": {p.relative_to(PKG).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in share}}
    (LOCAL / "disclosure_audit.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(f"shareable files {len(share)}; audit findings {len(bad)}")
    for b in bad:
        print("  ", b)
    if a.zip:
        if bad:
            print("ZIP NOT WRITTEN: audit findings")
            return 1
        z = ROOT / "review_packages" / f"emphysema_phase5_shareable_{time.strftime('%Y%m%d')}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in share:
                zf.write(p, "emphysema_phase5/" + p.relative_to(PKG).as_posix())
        with zipfile.ZipFile(z) as zf:   # re-scan what was actually written
            names = zf.namelist()
            leaks = [n for n in names if "local_only" in n or ID_RE.search(n)]
            leaks += [n for n in names if n.endswith((".md", ".csv", ".json", ".txt"))
                      and (ID_RE.search(t := zf.read(n).decode("utf-8")) or reader_name_regex().search(t) or TOKEN_RE.search(t))]
        print(f"ZIP {z.relative_to(ROOT)}: {len(names)} files, re-scan findings {len(leaks)}")
        if leaks:
            z.unlink()
            print("ZIP DELETED:", leaks)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
