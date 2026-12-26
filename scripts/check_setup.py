"""What can run on this machine? Reports packages, tools, local maps and external data, and which work needs what is missing.

Standard library only; reads nothing but the presence of files. Creates the empty output folder runs/test_logs, which the
frozen viewer tests expect. Exit 1 only if the core environment is incomplete.
Usage: python scripts/check_setup.py
"""
from __future__ import annotations

import importlib.metadata as md
import shutil
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _case_ids import map_file  # noqa: E402
from _paths import CONFIG, CTRATE_DATASETS, REPO  # noqa: E402

RUNS = {"33-scan measurement run (PQ2)": "PQ2_parenchyma_existing_masks_*", "5-scan addendum (PQ3A)": "PQ3A_addendum_*",
        "v1.15 pages and freeze record (PV9)": "PV9_*", "development cohort (EM3)": "EM3_cohort_*", "Cohort B runs (EM11, EM12)": "EM1[12]_*"}
BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]


def main() -> int:
    have: dict[str, bool] = {}
    (REPO / "runs" / "test_logs").mkdir(parents=True, exist_ok=True)

    def row(name, ok, hint=""):
        have[name] = bool(ok)
        print(f"{'ok     ' if ok else 'MISSING'}  {name}{'' if ok or not hint else '  -> ' + hint}")

    print("Core environment")
    proj = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    core = sys.version_info >= (3, 11)
    row(f"Python >= 3.11 (this is {sys.version.split()[0]})", core)
    for r in proj["dependencies"] + proj["optional-dependencies"]["test"]:
        n, v = r.split("==")
        try:
            got = md.version(n)
        except md.PackageNotFoundError:
            got = None
        core &= got == v
        row(f"{n} {v}", got == v, f"found {got}; pip install -e .[test]")
    print("\nLocal tools (browser and viewer tests)")
    row("Edge or Chrome", any(Path(b).exists() for b in BROWSERS), "needed by the scripts/test_*viewer* and page tests only")
    row("Node.js", shutil.which("node"), "without it the ROI core tests are skipped")
    print("\nLocal configuration (git-ignored)")
    row("config/paths.local.toml", CONFIG.exists(), "copy config/paths.example.toml and edit")
    row("case-id map", map_file().exists(), "restricted; from the project lead (format: config/case_ids.example.json)")
    row("reader names for package checks", (REPO / "config/reader_names.local.txt").exists(), "restricted; only for building review packages")
    print("\nExternal data (authorised users; linked by scripts/link_external_data.py)")
    row("segmentation masks (data/derived)", (REPO / "data/derived").is_dir())
    row("CT-RATE volumes and tables (data/raw/ct_rate)", (REPO / "data/raw/ct_rate").is_dir(), "gated dataset: accept the CT-RATE terms")
    row("further CT-RATE downloads", CTRATE_DATASETS.is_dir())
    runs = REPO / "runs"
    for n, pat in RUNS.items():
        row(n, runs.is_dir() and any(runs.glob(pat)))
    d, c = have["segmentation masks (data/derived)"] and have["CT-RATE volumes and tables (data/raw/ct_rate)"], have["case-id map"]
    print("\nWork that can run now")
    for n, ok in (("unit, synthetic DICOM and engine tests (pytest)", core), ("viewer page from synthetic data (scripts/test_parenchyma_roi.py)", core and have["Edge or Chrome"]),
                  ("33-scan engine regression; v1.15 page rebuilds", core and d and have["33-scan measurement run (PQ2)"]),
                  ("scripts that exclude flagged scans (phase 2, addendum, D3, coverage)", core and d and c),
                  ("cohort, pilot-pack and demonstration builders", core and d and c and have["development cohort (EM3)"])):
        print(f"{'yes' if ok else 'no '}  {n}")
    print("\nModel runs (CT-CLIP, COLIPRI, NV-Reason-CT, MedGemma, TotalSegmentator, NV-Segment-CT) need their own environments and weights:"
          "\nsee docs/SETUP_AND_DATA_REQUIREMENTS.md.")
    return 0 if core else 1


if __name__ == "__main__":
    raise SystemExit(main())
