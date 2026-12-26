"""Run the earlier viewer suites (controls, main, display, ROI, regions, projections; not edited) on a v1.17 page, all at the same time.

Two passes: "page" = the real v1.17 page; "copy" = a local test copy of it with the version label "v1.15" and the v1.15 default counting rule,
so that suites that only know these can run to the end. Every failing check must be listed in EXPECTED with its reason (an intended difference);
any other failure, a missing expected failure or a suite that stops early makes this script fail. A listed failure is still reported as a failure.

Usage: .venv/Scripts/python.exe scripts/run_parenchyma_v117_suites.py --page runs/PV17_.../PQ-05_clinical.html --out runs/PV17_.../test_logs"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = json.loads((ROOT / "configs/viewer_v1_17_expected_differences.json").read_text(encoding="utf-8")) if (ROOT / "configs/viewer_v1_17_expected_differences.json").exists() else {}


def suites(p: str, out: str) -> dict:
    s = "scripts/test_parenchyma_"
    return {"controls_functional": [s + "v115.py", "--page", p, "--part", "functional", "--out", out], "controls_responsive": [s + "v115.py", "--page", p, "--part", "responsive", "--out", out],
            "main": [s + "viewer.py", "--page", p], "display": [s + "viewer_display.py", "--page", p], "roi": [s + "roi.py", "--pages", p],
            "regions": [s + "regions.py", "--pages", p], "projection": [s + "projection.py", "--pages", p]}


def compat(page: Path, folder: Path) -> Path:
    t = page.read_text(encoding="utf-8")
    for old, new in (("version:'v1.17'", "version:'v1.15'"), ("S.rule = CR.voxel_rule;", "S.rule = '<';")):
        if t.count(old) != 1:
            raise RuntimeError(f"copy: {old} found {t.count(old)} times")
        t = t.replace(old, new)
    q = folder / "compat" / page.name
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_text(t, encoding="utf-8")
    shutil.copyfile(page.parent / "build_manifest.json", q.parent / "build_manifest.json")      # the main suite reads it
    return q


def one(job) -> dict:
    tag, cmd, port, delay = job
    time.sleep(delay)                                    # the suites name their output folder by the second
    if port:
        cmd = [*cmd, "--port", str(port)]
    t0 = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = r.stdout.splitlines()
    fails = [re.sub(r"\s+\[.*|\s{2,}.*", "", x[5:]).strip() for x in lines if x.startswith("FAIL ")]
    stopped = "Traceback" in r.stderr
    exp = EXPECTED.get(tag, {})
    known = lambda f: any(f.startswith(k) for k in exp if k != "stops")  # noqa: E731
    return {"suite": tag, "passed": sum(x.startswith("PASS ") for x in lines), "failed": fails, "stopped": stopped, "exit": r.returncode, "seconds": round(time.time() - t0),
            "unexpected": [f for f in fails if not known(f)] + (["stopped early: " + r.stderr.strip().splitlines()[-1][:200]] if stopped and "stops" not in exp else [])
            + [f"expected failure did not happen: {k}" for k in exp if k != "stops" and not any(f.startswith(k) for f in fails)], "tail": lines[-3:]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--port", type=int, default=10100)
    a = ap.parse_args()
    out, page = a.out.resolve(), a.page.resolve()
    jobs = []
    for kind, p in (("page", page), ("copy", compat(page, out))):
        for n, cmd in suites(str(p), str(out)).items():
            jobs.append((f"{kind}:{n}", cmd, None if n == "regions" else a.port + 20 * len(jobs), 2.5 * (len(jobs) % a.workers)))
    with ThreadPoolExecutor(a.workers) as ex:
        res = []
        for r in ex.map(one, jobs):
            res.append(r)
            print(f"{r['suite']}: {r['passed']} passed, {len(r['failed'])} failed{', stopped early' if r['stopped'] else ''}, {r['seconds']} s; unexpected: {r['unexpected'] or 'none'}", flush=True)
    (out / f"older_suites_{page.stem}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return int(any(r["unexpected"] for r in res))


if __name__ == "__main__":
    sys.exit(main())
