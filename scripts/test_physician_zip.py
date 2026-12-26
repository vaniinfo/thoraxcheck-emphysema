"""Verify the physician ZIP after extraction (core env; local browser; no network). Technical checks only.

1. Extract the ZIP into a fresh folder; exactly START_HERE.pdf, Case_01.html, Case_02.html; pages byte-identical to the frozen
   EM19 pages; the PDF has one page.
2. For each extracted page, in a real browser from file:// with downloads ALLOWED into a test folder:
   the page loads; no scan id / model / measurement / label wording is visible; required answers are given through the
   page's own form API; the reader role is typed; "Save answers (CSV)" is pressed; a CSV file actually arrives on disk;
   the page is locked; the CSV has the reading id, the frozen page hash, save number 1 and no scan id; the CSV is ACCEPTED
   by scripts/pilot_response_intake.py (scratch archive, deleted afterwards).
The full viewer/form checks (geometry, marks, reload, unlock) are run separately with scripts/test_study_page.py on the
extracted pages.
Usage: .venv/Scripts/python.exe scripts/test_physician_zip.py --zip <zip> [--browser edge|chrome]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from test_canvas_viewer import Browser, wait_ready  # noqa: E402
import pilot_response_intake as I  # noqa: E402

PACK = ROOT / "runs" / "EM19_pilot_pack_v3_20261222_001025"
CASES = {"Case_01.html": "EMR01", "Case_02.html": "EMR03"}
VISIBLE_FORBIDDEN = ["valid_", "LAA", "950", "Perc15", "COLIPRI", "CT-CLIP", "NV-Reason", "MedGemma", "TotalSegmentator",
                     "report label", "stratum", "classifier", "Session 2", "session 2"]
ANSWERS = {"emphysema_presence": "present", "visibility": "clearly_visible", "cle_grade": "mild", "pse_grade": "absent",
           "ple": "absent", "subtype_mix": "one_subtype_only", "dominant_subtype": "centrilobular", "distribution_lobes": ["RUL", "LUL"],
           "predominance": "upper_lobe_predominant", "extent_pattern": "multifocal", "bullae": "absent",
           "reconstruction_limits": "no", "image_quality": ["none"], "confidence": "medium"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, required=True)
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--gpu-mode", default="sw")
    ap.add_argument("--port", type=int, default=9671)
    a = ap.parse_args(argv)
    out = ROOT / "runs" / f"V15_physician_zip_test_{a.browser}_{datetime.now():%Y%m%d_%H%M%S}"
    ext, dl, scratch = out / "extracted", out / "downloads", out / "scratch_archive"
    ext.mkdir(parents=True); dl.mkdir()
    R = {"zip": str(a.zip), "browser": a.browser, "checks": []}

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {detail}"))

    with zipfile.ZipFile(a.zip) as zf:
        zf.extractall(ext)
    files = sorted(p.name for p in ext.iterdir())
    ok("ZIP extracts to exactly START_HERE.pdf, Case_01.html, Case_02.html (no folders)", files == ["Case_01.html", "Case_02.html", "START_HERE.pdf"], files)
    pages = {p["reading_id"]: p for p in json.loads((PACK / "run_manifest.json").read_text(encoding="utf-8"))["pages"]}
    for name, rid in CASES.items():
        ok(f"{name} is byte-identical to the frozen {rid} page", I.sha256_bytes((ext / name).read_bytes()) == pages[rid]["file_sha256"])
    pdf = (ext / "START_HERE.pdf").read_bytes()
    ok("START_HERE.pdf has one page", len(re.findall(rb"/Type\s*/Page[^s]", pdf)) == 1)

    for name, rid in CASES.items():
        b = Browser(a.browser, a.gpu_mode, (ext / name).as_uri(), a.port)
        try:
            c = b.c
            c.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(dl), eventsEnabled=True)
            wait_ready(b)
            text = c.js("document.body.innerText")
            ok(f"{name}: loads; no scan id, model, measurement or label wording visible",
               not [w for w in VISIBLE_FORBIDDEN if w in text], [w for w in VISIBLE_FORBIDDEN if w in text])
            ok(f"{name}: shows reading id {rid}", rid in text)
            c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
            for k, v in ANSWERS.items():
                c.js(f"window.__study.set({json.dumps(k)}, {json.dumps(v)})")
            miss = c.js("window.__study.missing()")
            ok(f"{name}: all required answers given through the form", miss == [], miss)
            c.js("document.getElementById('readerrole').value = 'TEST'; document.getElementById('readerrole').dispatchEvent(new Event('input'));")
            before = set(dl.glob("*.csv"))
            c.js("document.getElementById('savecsv').click()")
            f = None
            for _ in range(60):
                new = [p for p in dl.glob("*.csv") if p not in before]
                if new:
                    f = new[0]; break
                time.sleep(0.5)
            ok(f"{name}: pressing Save writes a CSV file to disk", f is not None, [p.name for p in dl.iterdir()])
            ok(f"{name}: page is locked after saving", c.js("window.__study.locked()"))
            if f:
                time.sleep(1)
                ok(f"{name}: CSV file name starts with the reading id and save1", f.name.startswith(f"{rid}_emphysema_fleischner_v1_1_TEST_save1_"), f.name)
                rows = list(csv.DictReader(io.StringIO(f.read_bytes().decode("utf-8-sig"))))
                vals = {r["field"]: r["value"] for r in rows}
                ok(f"{name}: CSV holds reading id, frozen page hash, answers, save number 1, no scan id",
                   {r["reading_id"] for r in rows} == {rid} and {r["page_sha256"] for r in rows} == {pages[rid]["page_sha256_before_stamp"]}
                   and vals.get("cle_grade") == "mild" and vals.get("distribution_lobes") == "RUL|LUL" and vals.get("__save_no") == "1"
                   and "valid_" not in f.read_text(encoding="utf-8-sig"), {k: vals.get(k) for k in ("cle_grade", "__save_no")})
                rc = I.main(["intake", "--pack", str(PACK), "--archive", str(scratch), "--reader", "R9", "--batch", "zip_test", str(f)])
                ok(f"{name}: exported CSV is ACCEPTED by the response intake tool", rc == 0)
            c.js("localStorage.clear()")
        finally:
            b.close()
    R["passed"] = sum(x["pass"] for x in R["checks"]); R["total"] = len(R["checks"])
    shutil.rmtree(scratch, ignore_errors=True)
    for p in dl.glob("*.csv"):
        p.unlink()
    shutil.rmtree(ext, ignore_errors=True)   # extracted CT pages are not kept in the test folder
    (out / "result.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
    print(f"{R['passed']} / {R['total']} checks passed -> {out / 'result.json'}")
    return 0 if R["passed"] == R["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
