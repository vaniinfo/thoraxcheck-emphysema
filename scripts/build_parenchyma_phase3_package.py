"""Text-only review package for the parenchyma Phase 3 checkpoint (docs/CHECKPOINT_REPORT_STANDARD.md layout).

review_packages/parenchyma_phase3/ : 01-05, docs/ (19-31 plus corrected 10, 11, 18), results/ (aggregates and technical test
summaries only), local_only/ (per-scan values by research code; NOT zipped). ZIP review_packages/parenchyma_phase3_shareable_<date>.zip
= everything except local_only/. No CT image, page, screenshot, scan id, reader name or credential is copied. The builder
stops if the identifier scan finds anything.
Usage: .venv/Scripts/python.exe scripts/build_parenchyma_phase3_package.py --json-results <file> [...] --local <file> [...]
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import zipfile
from datetime import date
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import reader_name_regex  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "review_packages" / "parenchyma_phase3"
D = ROOT / "docs" / "parenchyma"
DOCS = ["00_README.md", "10_phase2_existing_mask_evaluation.md", "11_component_operations.md", "18_phase2_executive_checkpoint.md",
        "19_viewer_quality_checkpoint.md", "20_viewer_v112_checkpoint.md", "21_phase2_interpretation_corrections.md",
        "22_image_noise_methodology.md", "23_qct_engine.md", "24_dicom_readiness.md", "25_exclusion_review_addendum.md",
        "26_visual_qa_plan.md", "27_manual_usability_checklist.md", "28_offline_delivery_and_demo.md",
        "29_institutional_research_readiness.md", "30_phase3_open_questions.md", "31_phase3_executive_checkpoint.md"]
SCI = DOCS[5:15]
BAD = [re.compile(r"valid_\d+"), re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"), re.compile(r"hf_[A-Za-z0-9]{20,}"),
       re.compile(r"data:image/"), re.compile(r"base64,")]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, nargs="*", default=[], help="shareable aggregate / technical files -> results/")
    ap.add_argument("--local", type=Path, nargs="*", default=[], help="per-scan files -> local_only/ (not zipped)")
    a = ap.parse_args()
    R = lambda p: p if p.is_absolute() else ROOT / p
    if PKG.exists():
        shutil.rmtree(PKG)
    for sub in ("docs", "results", "local_only"):
        (PKG / sub).mkdir(parents=True)
    for f in DOCS:
        shutil.copy2(D / f, PKG / "docs" / f)
    shutil.copy2(D / "31_phase3_executive_checkpoint.md", PKG / "01_EXECUTIVE_CHECKPOINT.md")
    shutil.copy2(D / "30_phase3_open_questions.md", PKG / "03_DECISIONS_REQUIRED.md")
    sci = ["# Parenchyma Phase 3: scientific checkpoint (docs 20-29 concatenated)\n"]
    for f in SCI:
        sci.append(f"\n\n---\n\n<!-- {f} -->\n\n" + (D / f).read_text(encoding="utf-8"))
    (PKG / "02_SCIENTIFIC_CHECKPOINT.md").write_text("".join(sci), encoding="utf-8")
    for p in a.results:
        shutil.copy2(R(p), PKG / "results" / R(p).name)
    for p in a.local:
        shutil.copy2(R(p), PKG / "local_only" / R(p).name)
    (PKG / "local_only" / "README.txt").write_text(
        "Per-scan values by research code (PQ-xx). NOT in the shareable ZIP. Patient ids only in the runs' _study_team_only/ folders. "
        "CT pages stay in runs/ (local; they contain CT images).\n", encoding="utf-8")
    (PKG / "04_DATA_DICTIONARY.md").write_text(DICT, encoding="utf-8")
    share = [p for p in sorted(PKG.rglob("*")) if p.is_file() and "local_only" not in p.parts]
    hits = []
    for p in share:
        t = p.read_text(encoding="utf-8", errors="ignore")
        for rx in BAD + [reader_name_regex()]:
            if rx.search(t):
                hits.append((str(p.relative_to(PKG)), rx.pattern))
    if hits:
        raise SystemExit(f"identifier scan found: {hits}")
    rows = ["| File | Bytes | sha256 (first 12) | In ZIP |", "|---|---:|---|---|"]
    for p in [p for p in sorted(PKG.rglob("*")) if p.is_file()]:
        rows.append(f"| `{p.relative_to(PKG).as_posix()}` | {p.stat().st_size:,} | `{sha(p)[:12]}` | {'no' if 'local_only' in p.parts else 'yes'} |")
    (PKG / "05_PACKAGE_MANIFEST.md").write_text(
        f"# Package manifest\n\nBuilt {date.today().isoformat()}. `local_only/` holds per-scan values (research codes) and is NOT in the ZIP. "
        "No CT image, page or screenshot is in the package. Identifier scan of shareable files (scan ids, e-mail addresses, tokens, "
        "embedded images, reader names): clean.\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    z = ROOT / "review_packages" / f"parenchyma_phase3_shareable_{date.today():%Y%m%d}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(PKG.rglob("*")):
            if p.is_file() and "local_only" not in p.parts:
                zf.write(p, f"parenchyma_phase3/{p.relative_to(PKG).as_posix()}")
    n = len(zipfile.ZipFile(z).namelist())
    print(f"package {PKG.relative_to(ROOT)}; ZIP {z.relative_to(ROOT)} {z.stat().st_size:,} B, {n} files, sha256 {sha(z)}")
    return 0


DICT = """# Data dictionary (shareable results/)

No per-scan clinical values, ids or images. Research codes (PQ-xx) appear only with technical facts (page tests, build checks, exclusion categories).

| File | Content |
|---|---|
| `qct_engine_v1.json` | frozen engine configuration (version 1.0.0) |
| `qe1_regression_summary.json` | engine vs the 33 Phase 2 scans: scans identical apart from the documented +200 HU histogram edge, fields compared, determinism, environment |
| `pv4_display_tests.json` | v1.12 display checks per page and window size: pass / fail counts and failed check names |
| `pv4_regression_tests.json` | 38-check viewer regression suite on v1.12 pages: pass / fail counts, load, decode, memory, redraw |
| `pv4_version_manifest_summary.json` | page type versions, asset hashes, page counts, untouched frozen viewers |
| `pv5_offline_delivery_summary.json` | standalone vs folder packages: bytes, time to ready, decode, memory, checksum and overlay equality |
| `pq3_exclusion_categories.json` | the 7 reviewed exclusions: category, evidence summary, decision under the frozen addendum rules (no LAA values) |
| `parenchyma_phase3_addendum_v1.json` | frozen revised eligibility rules for the addendum |
| `pq3a_addendum_summary.json` | addendum counts (eligible, measured, failed) and aggregate values only if n allows; no per-scan values |
| `parenchyma_visual_qa_v1.json`, `parenchyma_demo_selection_v1.json` | frozen selection rules (QA subset; demonstration) |
| `visual_qa_status.json` | register status counts (all pending) and the Level 2 codes with reasons |

Methods: A whole lung; B frozen (lung eroded 1 voxel, minus the airway lumen dilated 1 voxel); C lung minus segmented airway lumen, wall, arteries, veins, trachea, aorta, heart; D = B minus the same. LAA-950 = % of measured voxels with HU < -950 (strict).
"""

if __name__ == "__main__":
    raise SystemExit(main())
