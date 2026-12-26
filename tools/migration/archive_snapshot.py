"""Snapshot (path, size, mtime_ns) of every file under the read-only archive targets named in config/paths.local.toml,
to show that work in this repository wrote nothing into the archive. Usage: archive_snapshot.py <out.json> [--compare <old.json>]"""
import json, os, re, sys, tomllib
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
cfg = tomllib.load(open(REPO / "config/paths.local.toml", "rb"))
arc = cfg["archive"]; pats = [re.compile(p) for p in cfg["links"]["run_patterns"]]
roots = [Path(arc["derived"]), Path(arc["ctrate_raw"])] + [d for d in Path(arc["runs"]).iterdir() if d.is_dir() and any(p.search(d.name) for p in pats)]
snap = {}
for r in roots:
    for dp, _, fs in os.walk(r):
        for f in fs:
            p = os.path.join(dp, f); s = os.stat(p); snap[p] = [s.st_size, s.st_mtime_ns]
out = Path(sys.argv[1]); out.write_text(json.dumps(snap))
print(len(snap), "files")
if "--compare" in sys.argv:
    old = json.loads(Path(sys.argv[sys.argv.index("--compare") + 1]).read_text())
    added = sorted(set(snap) - set(old)); removed = sorted(set(old) - set(snap)); changed = sorted(k for k in set(snap) & set(old) if snap[k] != old[k])
    print(json.dumps({"added": len(added), "removed": len(removed), "changed": len(changed), "examples": (added + removed + changed)[:10]}))
