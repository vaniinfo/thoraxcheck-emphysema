"""Create the read-only DATA links of this repository from config/paths.local.toml (Windows directory junctions).

  data/derived      -> [archive].derived
  data/raw/ct_rate  -> [archive].ctrate_raw
  runs/<name>       -> [archive].runs/<name> for run folders matching [links].run_patterns

Never linked (Cohort C protection): the archive's runs/test_logs and any folder whose name contains "cohortC".
Links point to data only; source code is always this repository's own (tests/isolation checks it). The links are
git-ignored (data/, runs/). Nothing is written in the target folders by this script. Existing paths are left alone.

Usage: python scripts/link_external_data.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import REPO, load_config  # noqa: E402

NEVER = re.compile(r"cohortC|^test_logs$", re.I)


def junction(link: Path, target: Path, dry: bool) -> str:
    if link.exists() or link.is_symlink():
        return "exists"
    if not target.is_dir():
        return "target missing"
    if dry:
        return "would link"
    link.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, text=True)
    return "linked" if r.returncode == 0 else f"failed: {r.stdout.strip()} {r.stderr.strip()}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    if not cfg:
        raise SystemExit("config/paths.local.toml not found (copy config/paths.example.toml)")
    arc, pats = cfg.get("archive", {}), [re.compile(p) for p in cfg.get("links", {}).get("run_patterns", [])]
    res = {}
    if arc.get("derived"):
        res["data/derived"] = junction(REPO / "data" / "derived", Path(arc["derived"]), a.dry_run)
    if arc.get("ctrate_raw"):
        res["data/raw/ct_rate"] = junction(REPO / "data" / "raw" / "ct_rate", Path(arc["ctrate_raw"]), a.dry_run)
    n = {"linked": 0, "exists": 0, "skipped_protected": 0}
    if arc.get("runs"):
        for d in sorted(Path(arc["runs"]).iterdir()):
            if not d.is_dir() or not any(p.search(d.name) for p in pats):
                continue
            if NEVER.search(d.name):
                n["skipped_protected"] += 1
                continue
            s = junction(REPO / "runs" / d.name, d, a.dry_run)
            key = "linked" if s in ("linked", "would link") else s
            n[key] = n.get(key, 0) + 1
    res["runs"] = n
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
