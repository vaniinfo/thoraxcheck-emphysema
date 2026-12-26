"""End-to-end physician workflow on the ACTUAL delivery ZIP (lead's final interface approval, 2026-12-24, section 5), with real
input events (mouse clicks, wheel, drag, typed text, keys) in a fresh browser profile, from file://. Synthetic test answers only.

  1 extract the ZIP (Python zipfile, as Windows 'Extract All' would) into a new folder; only the 3 expected files
  2 open Case_01.html; 'Who is reading?' -> type R1 -> Start
  3 scroll the images (wheel), press T (thin slices) and T again, switch to Coronal and back to Axial
  4 answer by clicking the answer buttons (conditional questions appear as answers are given)
  5 Mark region -> drag a box on the image -> choose its pattern with the keyboard -> Esc
  6 Save & Export Assessment (real confirm dialogs accepted) -> one CSV in Downloads; page locked
  7 repeat for Case_02.html in the same browser tab
  8 both CSVs -> pilot_response_intake.py against the pack (must be ACCEPTED), then the frozen analysis script on that scratch
    archive (must run); scratch folders and CSVs are deleted afterwards, only result.json + screenshots are kept.
Usage: .venv/Scripts/python.exe scripts/test_b0_workflow.py --zip <ZIP> --pack <pack v4> [--browser edge|chrome]
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from test_canvas_viewer import Browser, wait_ready  # noqa: E402
from test_viewer_page import CDP  # noqa: E402
import pilot_response_intake as I  # noqa: E402

ANSWERS = [("emphysema_presence", "present"), ("visibility", "clearly_visible"), ("subtype_mix", "one_subtype_only"), ("dominant_subtype", "centrilobular"),
           ("bullae", "absent"), ("cle_grade", "mild"), ("pse_grade", "absent"), ("ple", "absent"), ("distribution_lobes", "RUL"), ("distribution_lobes", "LUL"),
           ("predominance", "upper_lobe_predominant"), ("extent_pattern", "multifocal"), ("reconstruction_limits", "no"), ("image_quality", "none"),
           ("confidence", "medium")]
DIALOGS: list = []


def patch_cdp(c: CDP):
    """Accept JavaScript dialogs (confirm / alert) as the browser raises them - the way a reader clicks OK - and log their text."""
    orig = c._recv

    def recv():
        while True:
            m = orig()
            if m.get("method") == "Page.javascriptDialogOpening":
                DIALOGS.append(m["params"].get("message", "")[:160])
                c.n += 1
                raw = json.dumps({"id": 10_000_000 + c.n, "method": "Page.handleJavaScriptDialog", "params": {"accept": True}}).encode()
                import os, struct
                mask = os.urandom(4)
                hdr = bytes([0x81]) + (bytes([0x80 | len(raw)]) if len(raw) < 126 else bytes([0x80 | 126]) + struct.pack(">H", len(raw)))
                c.s.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(raw)))
                continue
            return m
    c._recv = recv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, required=True)
    ap.add_argument("--pack", type=Path, required=True)
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--port", type=int, default=9811)
    a = ap.parse_args(argv)
    out = ROOT / "runs" / f"V18_b0_workflow_{a.browser}_{datetime.now():%Y%m%d_%H%M%S}"
    ext, dl = out / "extracted", out / "Downloads"
    ext.mkdir(parents=True); dl.mkdir()
    R = {"kind": "technical end-to-end check with synthetic answers; not physician usability evidence", "zip": str(a.zip), "browser": a.browser, "checks": []}

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:600]}"), flush=True)

    with zipfile.ZipFile(a.zip) as zf:
        names = zf.namelist()
        zf.extractall(ext)
    ok("zip: exactly START_HERE.pdf, Case_01.html, Case_02.html", names == ["START_HERE.pdf", "Case_01.html", "Case_02.html"], names)
    b = Browser(a.browser, "sw", "about:blank", a.port)
    c = b.c
    patch_cdp(c)
    c.call("Emulation.setDeviceMetricsOverride", width=1366, height=768, deviceScaleFactor=1, mobile=False)
    c.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(dl), eventsEnabled=True)

    def shot(name):
        (out / f"{name}.png").write_bytes(base64.b64decode(c.call("Page.captureScreenshot", format="png")["data"]))

    def centre(sel):
        r = c.js(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null; e.scrollIntoView({{block: 'center'}});"
                 " const r = e.getBoundingClientRect(); return r.width ? [r.left + r.width / 2, r.top + r.height / 2] : null; })()")
        time.sleep(0.15)
        return r

    def click(sel):
        p = centre(sel)
        if not p:
            return False
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            c.call("Input.dispatchMouseEvent", type=t, x=p[0], y=p[1], button="left" if t != "mouseMoved" else "none", clickCount=1)
        time.sleep(0.25)
        return True

    def key(k, code, vk, text=None):
        c.call("Input.dispatchKeyEvent", type="keyDown", key=k, code=code, windowsVirtualKeyCode=vk, **({"text": text} if text else {}))
        c.call("Input.dispatchKeyEvent", type="keyUp", key=k, code=code, windowsVirtualKeyCode=vk)
        time.sleep(0.25)

    try:
        files = []
        for case in ("Case_01", "Case_02"):
            t0 = time.time()
            c.call("Page.navigate", url=(ext / f"{case}.html").resolve().as_uri())
            time.sleep(0.5)
            wait_ready(b)
            time.sleep(0.8)
            load_s = round(time.time() - t0, 1)
            st = c.js("({reader: window.__study.reader(), card: getComputedStyle(document.getElementById('readercard')).display})")
            shot(f"{case}_1_open")
            ok(f"{case}: opens from the extracted folder in {load_s} s and asks 'Who is reading?'", st["reader"] is None and st["card"] != "none", [load_s, st])
            click("#readernew")
            c.call("Input.insertText", text="R1")
            click("#readerstart")
            ok(f"{case}: typing R1 + Start chooses the reader", c.js("window.__study.reader()") == "R1")
            # images: wheel, T, coronal, axial
            cv = centre("#gl")
            s0 = c.js("window.__viewer.state().cur[2]")
            for _ in range(5):
                c.call("Input.dispatchMouseEvent", type="mouseWheel", x=cv[0], y=cv[1], deltaX=0, deltaY=120)
                time.sleep(0.08)
            time.sleep(0.3)
            s1 = c.js("window.__viewer.state().cur[2]")
            c.call("Input.dispatchMouseEvent", type="mousePressed", x=cv[0], y=cv[1], button="middle", clickCount=1)
            c.call("Input.dispatchMouseEvent", type="mouseReleased", x=cv[0], y=cv[1], button="middle", clickCount=1)
            c.js("document.activeElement && document.activeElement.blur()")
            key("t", "KeyT", 84, "t"); b1 = c.js("[window.__viewer.slab().mode, window.__viewer.badge]")
            key("t", "KeyT", 84, "t"); b2 = c.js("[window.__viewer.slab().mode, window.__viewer.badge]")
            click('[data-v="coronal"]'); v1 = c.js("window.__viewer.state().view")
            click('[data-v="axial"]'); v2 = c.js("window.__viewer.state().view")
            ok(f"{case}: wheel scrolls the images, T shows thin slices (badge says so) and returns to the slab, Coronal / Axial buttons work",
               s1 != s0 and b1[0] == "native" and "THIN SLICE" in b1[1] and b2[0] == "mean" and "SLAB" in b2[1] and v1 == "coronal" and v2 == "axial", [s0, s1, b1, b2, v1, v2])
            # answers by clicking
            miss_clicks = [f"{k}={v}" for k, v in ANSWERS if not click(f'.fld[data-key="{k}"] .opt[data-v="{v}"]')]
            ans = c.js("window.__study.answers()")
            # mark: button, drag, pattern via keyboard, Esc
            click("#markon")
            cv = centre("#gl")
            x0, y0 = cv[0] - 120, cv[1] - 60
            c.call("Input.dispatchMouseEvent", type="mouseMoved", x=x0, y=y0)
            c.call("Input.dispatchMouseEvent", type="mousePressed", x=x0, y=y0, button="left", clickCount=1)
            for i in range(1, 9):
                c.call("Input.dispatchMouseEvent", type="mouseMoved", x=x0 + 6 * i, y=y0 + 5 * i, button="left", buttons=1)
                time.sleep(0.03)
            c.call("Input.dispatchMouseEvent", type="mouseReleased", x=x0 + 48, y=y0 + 40, button="left", clickCount=1)
            time.sleep(0.4)
            px = c.js("window.__viewer.markPixels()")
            nm = c.js("window.__viewer.marks().length")
            p = centre('.markrow[data-n="1"] select[data-nm="pattern"]')
            c.js("document.querySelector('.markrow[data-n=\"1\"] select[data-nm=\"pattern\"]').focus()")
            key("ArrowDown", "ArrowDown", 40)
            pat = c.js("document.querySelector('.markrow[data-n=\"1\"] select[data-nm=\"pattern\"]').value")
            c.js("document.activeElement && document.activeElement.blur()")
            key("Escape", "Escape", 27)
            shot(f"{case}_2_answered_marked")
            miss = c.js("window.__study.missing()")
            ok(f"{case}: all questions answered by clicking (conditional ones appeared); a dragged mark is drawn and given a pattern with the keyboard; Esc ends marking",
               not miss_clicks and not miss and nm == 1 and px > 100 and pat and not c.js("window.__viewer.markMode()"),
               {"not_clickable": miss_clicks, "missing": miss, "marks": nm, "mark_px": px, "pattern": pat, "answers": {k: v for k, v in ans.items() if not k.startswith("__")}})
            n_before = len(list(dl.glob("*.csv")))
            d0 = len(DIALOGS)
            click("#savecsv")
            f = None
            for _ in range(60):
                new = sorted(set(dl.glob("*.csv")) - set(files))
                if new and not any(x.suffix == ".crdownload" for x in dl.iterdir()):
                    f = new[0]; break
                time.sleep(0.5)
            time.sleep(0.8)
            lock = c.js("({locked: window.__study.locked(), text: document.getElementById('locktext').textContent})")
            shot(f"{case}_3_exported")
            ok(f"{case}: Save & Export -> one CSV in Downloads, page locked, the confirmation names the file and says to email it",
               f is not None and len(list(dl.glob("*.csv"))) == n_before + 1 and lock["locked"] and f.name in lock["text"], [f and f.name, lock, DIALOGS[d0:]])
            if f:
                files.append(f)
        R["dialogs"] = DIALOGS
        # the physician returns 2 CSVs; intake + analysis compatibility
        if len(files) == 2:
            hdrs = [next(csv.reader(io.StringIO(x.read_text(encoding="utf-8-sig")))) for x in files]
            ok("return: 2 CSV files, frozen header", all(h == I.EXPECTED_HEADER for h in hdrs), hdrs)
            arch = out / "scratch_archive"
            rc = I.main(["intake", "--pack", str(a.pack), "--archive", str(arch), "--reader", "R9", "--batch", "B0_workflow_test", *map(str, files)])
            ok("intake: both CSVs ACCEPTED by pilot_response_intake.py against pack v4", rc == 0 and len(list((arch / "raw").rglob("*.csv"))) == 2)
            an = subprocess.run([sys.executable, str(ROOT / "scripts/emphysema_pilot_analysis.py"), "--archive", str(arch), "--pack", str(a.pack), "--out", str(out / "scratch_analysis")],
                                cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            prod = sorted(p.name for p in (out / "scratch_analysis").rglob("*") if p.is_file()) if (out / "scratch_analysis").exists() else []
            ok("analysis: the frozen analysis script runs on the new pack and the returned CSVs (no code change)", an.returncode == 0 and prod, [an.returncode, prod[:8], an.stderr[-400:]])
            R["analysis_stdout_tail"] = an.stdout[-600:]
            shutil.rmtree(arch, ignore_errors=True); shutil.rmtree(out / "scratch_analysis", ignore_errors=True)
        reqs = c.js("performance.getEntriesByType('resource').map(e => e.name).filter(n => !n.startsWith('file:') && !n.startsWith('data:') && !n.startsWith('blob:'))")
        ok("offline: no network request during the workflow", not reqs, reqs)
    finally:
        b.close()
    for p in dl.glob("*"):
        p.unlink()
    shutil.rmtree(ext, ignore_errors=True)
    R["passed"] = sum(x["pass"] for x in R["checks"]); R["total"] = len(R["checks"])
    (out / "result.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    print(f"{R['passed']} / {R['total']} checks passed -> {out}")
    return 0 if R["passed"] == R["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
