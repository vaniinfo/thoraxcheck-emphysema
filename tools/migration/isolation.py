"""Source-isolation rules for thoraxcheck-emphysema (shared by tests/isolation and tools/migration/run_guarded.py).

Every loaded module is classified by its REAL path (junctions resolved):
  project          inside this repository's src/, scripts/, tests/ or tools/
  python           the base interpreter's standard library, or this repository's .venv
  borrowed         the interim third-party site-packages named in THORAXCHECK_INTERIM_SITE_PACKAGES (declared, temporary)
  VIOLATION        anything else under the original lung_ct repository (its code must never be imported)
  other            anything else (reported)

The original repository root is taken from THORAXCHECK_ORIGINAL_ROOT (default: the sibling folder ../lung_ct).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ORIGINAL = Path(os.environ.get("THORAXCHECK_ORIGINAL_ROOT", REPO.parent / "lung_ct")).resolve()
INTERIM = os.environ.get("THORAXCHECK_INTERIM_SITE_PACKAGES")
INTERIM = Path(INTERIM).resolve() if INTERIM else None
PROJECT_DIRS = [REPO / d for d in ("src", "scripts", "tests", "tools")]


def _under(p: Path, root: Path) -> bool:
    try:
        p.relative_to(root)
        return True
    except ValueError:
        return False


def classify(path: str) -> str:
    p = Path(os.path.realpath(path))
    if any(_under(p, d) for d in PROJECT_DIRS):
        return "project"
    if _under(p, Path(sys.base_prefix).resolve()) or _under(p, (REPO / ".venv").resolve()):
        return "python"
    if INTERIM and _under(p, INTERIM):
        return "borrowed"
    if _under(p, ORIGINAL):
        return "VIOLATION"
    return "other"


def loaded_modules() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for name, m in list(sys.modules.items()):
        f = getattr(m, "__file__", None)
        if f:
            out.setdefault(classify(f), []).append(f"{name} -> {os.path.realpath(f)}")
    return out


def path_problems() -> list[str]:
    """sys.path / PYTHONPATH entries and .pth files that introduce the original source tree."""
    bad = []
    for e in [x for x in os.environ.get("PYTHONPATH", "").split(os.pathsep) if x] + [x for x in sys.path if x]:
        p = Path(os.path.realpath(e))
        if _under(p, ORIGINAL) and not (INTERIM and p == INTERIM):
            bad.append(f"path entry inside the original repository: {e}")
    site = Path(sys.prefix) / "Lib" / "site-packages"
    for pth in list(site.glob("*.pth")) + list(site.glob("*.dist-info/direct_url.json")) + list(site.glob("__editable__*")):
        try:
            t = pth.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if str(ORIGINAL).lower() in t.lower().replace("/", "\\") or "lung_ct-research" in pth.name or "lung_ct_research" in pth.name:
            bad.append(f"install record points to the original repository: {pth.name}")
    if INTERIM and (INTERIM / "lung_ct").exists():
        bad.append("the interim site-packages contains a lung_ct package")
    return sorted(set(bad))
