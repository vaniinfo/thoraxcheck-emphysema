"""Run the earlier viewer suites (not edited) on a v1.18 page. Same method as scripts/run_parenchyma_v117_suites.py: once on the page and once
on a local test copy with the label "v1.15" and the old default counting rule. Accepted failures: configs/viewer_v1_18_expected_differences.json.

Usage: .venv/Scripts/python.exe scripts/run_parenchyma_v118_suites.py --page runs/PV18_.../PQ-05_clinical.html --out runs/PV18_.../test_logs"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_parenchyma_v117_suites as S17  # noqa: E402

S17.EXPECTED = json.loads((ROOT / "configs/viewer_v1_18_expected_differences.json").read_text(encoding="utf-8"))


def compat(page: Path, folder: Path) -> Path:
    t = page.read_text(encoding="utf-8")
    for old, new in (("version:'v1.18'", "version:'v1.15'"), ("S.rule = CR.voxel_rule;", "S.rule = '<';")):
        if t.count(old) != 1:
            raise RuntimeError(f"copy: {old} found {t.count(old)} times")
        t = t.replace(old, new)
    q = folder / "compat" / page.name
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_text(t, encoding="utf-8")
    shutil.copyfile(page.parent / "build_manifest.json", q.parent / "build_manifest.json")
    return q


S17.compat = compat
if __name__ == "__main__":
    sys.exit(S17.main())
