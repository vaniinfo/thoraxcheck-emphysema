"""Run a script of this repository and then prove where its code came from.

Usage: python tools/migration/run_guarded.py <report.json> <script.py> [script args...]
The script runs as __main__ (runpy). Afterwards every loaded module is classified (tools/migration/isolation.py) and the
report is written. Exit code 3 if any module was loaded from the original repository or a path entry points there.
"""
from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolation as I  # noqa: E402


def main() -> int:
    report, script, args = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    sys.argv = [script] + args
    sys.path.insert(0, str(Path(script).resolve().parent))
    code = 0
    try:
        runpy.run_path(script, run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    mods = I.loaded_modules()
    probs = I.path_problems()
    rep = {"script": script, "args": args, "exit_code": code, "counts": {k: len(v) for k, v in mods.items()},
           "violations": mods.get("VIOLATION", []), "path_problems": probs, "project_modules": sorted(mods.get("project", [])),
           "other": mods.get("other", []), "interim_site_packages": str(I.INTERIM) if I.INTERIM else None}
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(f"[run_guarded] exit {code}; modules {rep['counts']}; violations {len(rep['violations'])}; path problems {len(probs)}", file=sys.stderr)
    if rep["violations"] or probs:
        return 3
    return code


if __name__ == "__main__":
    raise SystemExit(main())
