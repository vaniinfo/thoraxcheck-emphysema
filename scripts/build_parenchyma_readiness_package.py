"""Text-only review package for the parenchyma final clinical readiness checkpoint (docs/CHECKPOINT_REPORT_STANDARD.md layout).

review_packages/parenchyma_final_readiness/ : 01-05, docs/ (32-40 plus the updated 04, 22, 29, 30 and emphysema 52), results/
(technical test summaries only), local_only/ (NOT zipped). ZIP review_packages/parenchyma_final_readiness_shareable_<date>.zip
= everything except local_only/. No CT image, page, screenshot, scan id, reader name or credential is copied. The builder
stops if the identifier scan finds anything.
Usage: .venv/Scripts/python.exe scripts/build_parenchyma_readiness_package.py --json-results <file> [...] --local <file> [...]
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
PKG = ROOT / "review_packages" / "parenchyma_final_readiness"
D = ROOT / "docs" / "parenchyma"
DOCS = ["00_README.md", "04_pacs_data_requirements.md", "22_image_noise_methodology.md", "29_institutional_research_readiness.md",
        "30_phase3_open_questions.md", "32_phase3_decisions_record.md", "33_START_HERE_visual_qa.md", "34_demo_usability_checklist.md",
        "35_viewer_v113_checkpoint.md", "36_public_dicom_validation_proposal.md", "37_segmentation_reference_inventory.md",
        "38_acquisition_requirements_update.md", "39_physician_readme_draft.md", "40_final_readiness_checkpoint.md",
        "41_control_parity_audit.md", "42_viewer_v114_projections.md", "43_viewer_v115_final_controls.md"]
EXTRA = [ROOT / "docs" / "emphysema" / "52_institutional_data_requirements.md"]
SCI = ["35_viewer_v113_checkpoint.md", "36_public_dicom_validation_proposal.md", "37_segmentation_reference_inventory.md",
       "38_acquisition_requirements_update.md", "33_START_HERE_visual_qa.md", "34_demo_usability_checklist.md", "39_physician_readme_draft.md",
       "41_control_parity_audit.md", "42_viewer_v114_projections.md", "43_viewer_v115_final_controls.md"]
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
    for f in EXTRA:
        shutil.copy2(f, PKG / "docs" / f"emphysema_{f.name}")
    shutil.copy2(D / "40_final_readiness_checkpoint.md", PKG / "01_EXECUTIVE_CHECKPOINT.md")
    shutil.copy2(D / "32_phase3_decisions_record.md", PKG / "03_DECISIONS_RECORDED_AND_REMAINING.md")
    sci = ["# Parenchyma final clinical readiness: scientific and technical content (docs 33-39 concatenated)\n"]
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
    z = ROOT / "review_packages" / f"parenchyma_final_readiness_shareable_{date.today():%Y%m%d}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(PKG.rglob("*")):
            if p.is_file() and "local_only" not in p.parts:
                zf.write(p, f"parenchyma_final_readiness/{p.relative_to(PKG).as_posix()}")
    n = len(zipfile.ZipFile(z).namelist())
    print(f"package {PKG.relative_to(ROOT)}; ZIP {z.relative_to(ROOT)} {z.stat().st_size:,} B, {n} files, sha256 {sha(z)}")
    return 0


DICT = """# Data dictionary (shareable results/)

No per-scan clinical values, ids or images. Research codes (PQ-xx) appear only with technical facts (page tests, build checks).

| File | Content |
|---|---|
| `pv7_version_manifest.json`, `pv8_version_manifest.json`, `pv9_version_manifest.json` | page type versions (v1.10-v1.13; v1.10-v1.14; v1.10-v1.15), asset hashes, page counts, untouched frozen viewers and historical pages |
| `projection_tests_*.json` | v1.14 MIP / MinIP / average display planes vs numpy, badges, return to native, integrity (pass / fail per check) |
| `pv7_build_summary.json` | v1.13 pages: count by folder, lossless round trip and numbers-equal-run flags, sizes |
| `roi_tests_*.json` | ROI tool tests: synthetic geometry / statistics / padding checks and real-page interaction and integrity checks (pass / fail per check) |
| `regression_tests.json` | 38-check viewer regression suite on v1.13 and v1.14 pages: pass / fail counts per page |
| `display_tests.json` (v1.13 and v1.14) | display checks per page and window size: pass / fail counts |
| `visual_qa_status.json` | register status counts (all pending), Level 2 codes, recording codes |
| `v115_test_summary.json` | v1.15: region cross-check (43 pages x 640 values, differences), v1.15 suite pass / fail per run, other suites, pytest |

Measurement names (v1.13): A Whole lung; B Edge-trimmed lung (frozen: 1-voxel boundary erosion, minus the airway lumen dilated 1 voxel);
C Lung minus segmented vessels and airways; D Edge-trimmed lung minus segmented vessels and airways. Only SEGMENTED vessels and airways
are removed. LAA-950 = % of measured voxels with HU < -950 (strict).
"""

if __name__ == "__main__":
    raise SystemExit(main())
