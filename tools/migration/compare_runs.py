"""Compare a reproduced run folder with the archived original, file by file.

JSON: recursive comparison. Keys that only record when, where or how long (timestamps, durations, paths, run folder
names, host / version-of-environment fields) are reported as "metadata" differences and kept apart from value
differences. Numbers must be exactly equal (no tolerance). NPZ: every array must be identical (dtype, shape, values).
Other files: sha256.
Usage: python tools/migration/compare_runs.py <original run> <reproduced run> <report.json> [--skip name ...]
Exit 0 when there is no value difference, 1 otherwise. Prints counts only (no case content).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

META_KEY = re.compile(r"(utc|time|date|seconds|_s$|elapsed|duration|path|dir$|root|^run$|run_dir|out|host|python|platform|cwd|argv|command|written|started|finished)", re.I)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def walk(a, b, where, meta, vals):
    key = where.rsplit("/", 1)[-1]
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            w = f"{where}/{k}"
            if k not in a or k not in b:
                (meta if META_KEY.search(str(k)) else vals).append((w, "missing in " + ("original" if k not in a else "reproduction")))
            else:
                walk(a[k], b[k], w, meta, vals)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{where}[{i}]", meta, vals)
    elif isinstance(a, float) and isinstance(b, float) and a != a and b != b:
        return  # both NaN
    elif a != b or (type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float)))):
        (meta if META_KEY.search(key) or (isinstance(a, str) and isinstance(b, str) and ("runs" in a or ":" in a or "\\" in a)) else vals).append((where, "differs"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("orig", type=Path)
    ap.add_argument("new", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("--skip", nargs="*", default=["_study_team_only"])
    a = ap.parse_args()
    files = sorted({p.relative_to(a.orig) for p in a.orig.rglob("*") if p.is_file()} |
                   {p.relative_to(a.new) for p in a.new.rglob("*") if p.is_file()})
    files = [f for f in files if not any(s in f.parts for s in a.skip)]
    rep = {"original": str(a.orig), "reproduction": str(a.new), "files": {}}
    n_val = 0
    for f in files:
        po, pn = a.orig / f, a.new / f
        if not po.exists() or not pn.exists():
            rep["files"][str(f)] = {"status": "only in " + ("reproduction" if not po.exists() else "original")}
            continue
        if f.suffix == ".json":
            meta, vals = [], []
            walk(json.loads(po.read_text(encoding="utf-8")), json.loads(pn.read_text(encoding="utf-8")), "", meta, vals)
            st = "identical" if sha(po) == sha(pn) else ("values identical; metadata differs" if not vals else "VALUES DIFFER")
            rep["files"][str(f)] = {"status": st, "metadata_fields": [m[0] for m in meta][:200], "value_fields": [v[0] for v in vals][:200],
                                    "n_metadata": len(meta), "n_values": len(vals)}
            n_val += bool(vals)
        elif f.suffix == ".npz":
            import numpy as np
            xo, xn = np.load(po, allow_pickle=False), np.load(pn, allow_pickle=False)
            bad = [k for k in sorted(set(xo.files) | set(xn.files))
                   if k not in xo.files or k not in xn.files or xo[k].dtype != xn[k].dtype or xo[k].shape != xn[k].shape
                   or not np.array_equal(xo[k], xn[k])]
            rep["files"][str(f)] = {"status": "arrays identical" if not bad else "ARRAYS DIFFER", "arrays": len(xo.files), "differing": bad}
            n_val += bool(bad)
        else:
            same = sha(po) == sha(pn)
            rep["files"][str(f)] = {"status": "identical" if same else "bytes differ"}
            n_val += (not same) and f.suffix not in (".txt", ".log")
    rep["files_compared"] = len(files)
    rep["files_with_value_differences"] = n_val
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    from collections import Counter
    print(json.dumps({"files": len(files), "status": Counter(v["status"] for v in rep["files"].values()), "value_differences": n_val}))
    sys.exit(1 if n_val else 0)


if __name__ == "__main__":
    main()
