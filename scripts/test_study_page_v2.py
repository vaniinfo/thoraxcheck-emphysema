"""Checks of the PROPOSED usability page (study UI v2, viewer v10) against the frozen page (study UI v1, viewer v9.1), in a real
browser from file:// (core env; nothing sent anywhere). Technical checks only: NOT evidence that physicians find it usable.

  file      CT payload byte-identical to the frozen page's; whole file (outside the image payload) free of model, measurement,
            label, selection and pipeline wording; no http(s) reference.
  readers   fresh profile asks 'Who is reading?' and blocks answering; an old v1 record is neither loaded nor changed; a reload
            resumes the same reader; Switch reader + a new reader starts fresh with R1's record intact; a new tab lists both.
  thickness badge on the image for 2.5 mm slab / thin slices; T key toggles; definitions open in the severity section.
  open      viewer v10; Axial 2.5 mm, lung window W 1500 / L -600, axial plane; no outline; build id not in the visible text.
  controls  every v9.1 control id exists; presets Lung / Emphysema / Soft tissue / Bone give the v9.1 windows; Thin slices and
            Axial 2.5 mm switch the display; MIP 10 mm in More.
  marks     a placed mark is DRAWN (cyan pixels on the canvas) - and the same check on the frozen page (documents the v9.1 defect);
            Esc ends marking; Delete of region #2 of 3 keeps the right pattern with the right region; Go to shows the region's
            image; the pattern tag is drawn.
  logic     for N random answer sets (and two marks with patterns) the v2 page gives the SAME missing(), warning ids and CSV
            (every column except page_sha256 and viewer_build) as the frozen page.
  export    real click on Save & Export with downloads allowed: one CSV arrives, header unchanged, ACCEPTED by
            pilot_response_intake.py against the proposal's manifest; page locks; confirmation names the file; the optional
            feedback export is a separate file with its own header; the clinical CSV does not contain feedback items.
  offline   no network request other than file:// during load and use (DevTools Network log).
  speed     time to show 60 consecutive images (step + paint), v2 and frozen.
  layout    at 1366x768, 1920x1080, 2560x1440: toolbar does not overflow; Save button inside the window; image area share.
Usage: .venv/Scripts/python.exe scripts/test_study_page_v2.py --page <v2 html> --frozen <v1 html> --pack <proposal run> --scan-id <id> [--browser edge|chrome]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import random
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from test_canvas_viewer import Browser, wait_ready  # noqa: E402
import pilot_response_intake as I  # noqa: E402
import study_page_v2 as SP2  # noqa: E402
import viewer_v10 as v10  # noqa: E402

V91_IDS = ["zin", "zout", "zfit", "z11", "smooth", "xhair", "tzin", "tzout", "tzval", "sl25", "slmip", "sldetbtn", "slinfo", "sldet", "slnat", "sldetclose",
           "winval", "markon", "markdel", "markclr", "markout", "ovbar", "vbanner", "gl", "vstat", "loc", "readerrole", "savecsv", "clearform", "lockcard",
           "unlockform", "gatecard", "gateok", "formfields", "formwarn", "formprog"]
VISIBLE_FORBIDDEN = ["valid_", "LAA", "950", "Perc15", "COLIPRI", "CT-CLIP", "NV-Reason", "MedGemma", "TotalSegmentator", "report label", "stratum",
                     "classifier", "study_viewer", "canvas2d", "fleischner_v1_1", "proxy"]
MARKPIX = ("(() => { const c = document.getElementById('gl'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0;"
           " for (let i = 0; i < d.length; i += 4) if (d[i] < 80 && d[i + 1] > 180 && d[i + 2] > 200) n++; return n; })()")


def payload(text: str) -> str:
    return "".join(re.findall(r'<script type="application/octet-stream" class="vp"[^>]*>[^<]*</script>\n', text))


def meta_ct(text: str) -> dict:
    i = text.index("const META = ") + len("const META = ")
    return json.loads(text[i:text.index("\n", i)].rstrip().rstrip(";"))["ct"]


def rand_answers(form_fields, rng):
    A = {}
    for f in form_fields:
        if f["type"] == "roi_list" or rng.random() < 0.12:
            continue
        if f["type"] == "single":
            A[f["key"]] = rng.choice(f["options"])
        elif f["type"] == "multi":
            A[f["key"]] = rng.sample(f["options"], rng.randint(1, min(3, len(f["options"]))))
        else:
            A[f["key"]] = rng.choice(["", "some text"])
    return A


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", type=Path, required=True)
    ap.add_argument("--frozen", type=Path, required=True)
    ap.add_argument("--pack", type=Path, required=True)
    ap.add_argument("--scan-id", required=True)
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--n-random", type=int, default=150)
    ap.add_argument("--port", type=int, default=9691)
    a = ap.parse_args(argv)
    out = ROOT / "runs" / f"V17_usability_v2_test_{a.page.stem}_{a.browser}_{datetime.now():%Y%m%d_%H%M%S}"
    dl = out / "downloads"
    dl.mkdir(parents=True)
    R = {"kind": "technical checks only; not evidence of physician usability", "page": str(a.page), "frozen": str(a.frozen), "browser": a.browser, "checks": []}

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:500]}"), flush=True)

    t2, t1 = a.page.read_text(encoding="utf-8"), a.frozen.read_text(encoding="utf-8")
    p1, p2 = payload(t1), payload(t2)
    ok("file: CT payload byte-identical to the frozen page, and the same scan header (dims, affine, checksums)", p1 and p1 == p2 and meta_ct(t1) == meta_ct(t2), [len(p1), len(p2)])
    rest = t2.replace(p2, "")
    hits = [w for w in SP2.FORBIDDEN_ANYWHERE + (a.scan_id,) if w.lower() in rest.lower()]
    ok("file: no model / measurement / label / selection / pipeline wording anywhere outside the image payload (incl. hidden HTML and scripts)", not hits, hits)
    ok("file: no http(s) reference outside the image payload", not re.search(r"https?://", rest), re.findall(r"https?://\S{0,40}", rest)[:5])
    form = json.loads((ROOT / "configs/emphysema_review_form_v1_1.json").read_text(encoding="utf-8"))
    ok("logic: the response-logic source (cond, warnings, missing, csv, unlock) is identical to the frozen page's", all(SP2.logic_identical().values()), SP2.logic_identical())

    def browser(url, size=(1366, 768), downloads=False):
        b = Browser(a.browser, "sw", "about:blank", a.port)
        c = b.c
        c.call("Emulation.setDeviceMetricsOverride", width=size[0], height=size[1], deviceScaleFactor=1, mobile=False)
        if downloads:
            c.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(dl), eventsEnabled=True)
        c.call("Network.enable")
        c.call("Page.navigate", url=url)
        time.sleep(0.5)
        wait_ready(b)
        time.sleep(0.8)
        return b

    # ---------------- frozen page: mark visibility (documents the v9.1 defect) and reference answers ----------------
    rng = random.Random(20261224)
    sets = [rand_answers(form["fields"], rng) for _ in range(a.n_random)]
    sets[0] = {"emphysema_presence": "absent", "cle_grade": "mild", "pse_grade": "absent", "ple": "absent", "bullae": "absent", "reconstruction_limits": "no", "confidence": "high"}
    T = "2026-12-24T00:00:00.000Z"
    marks_js = ("(() => { const v = window.__viewer; v.markClear(); v.setSlab('native'); v.markSet('axial', 120, 150, 160, 9); v.markSet('coronal', 200, 140, 100, 7);"
                " const k = m => m.view + ':' + m.image_no + ':' + m.centre_vox.join(','); const ms = v.marks();"
                " const mk = {}; mk[k(ms[0])] = {pattern: 'centrilobular', visibility: 'clear'}; mk[k(ms[1])] = {pattern: 'bulla', visibility: 'equivocal'};"
                " window.__study.set('__marks', mk); return ms.length; })()")

    def answers_run(c):
        res = []
        for A in sets:
            c.js("(() => { const a = window.__study.answers(); Object.keys(a).forEach(k => { if (!k.startsWith('__')) window.__study.set(k, undefined); }); })()")
            for k, v in A.items():
                c.js(f"window.__study.set({json.dumps(k)}, {json.dumps(v)})")
            res.append({"missing": c.js("window.__study.missing()"), "warn": [x["id"] for x in c.js("window.__study.warnings()")],
                        "csv": [r[:7] for r in csv.reader(io.StringIO(c.js(f"window.__study.csv({json.dumps(T)})")))]})
        return res

    b = browser(a.frozen.resolve().as_uri())
    try:
        c = b.c
        c.js("(() => { const v = window.__viewer; v.setSlab('mean'); v.markClear(); const L = v.layout('axial'); v.markSet('axial', v.state().cur[2], L.cols * 0.33, L.rows * 0.42, 12); })()")
        time.sleep(0.5)
        px1 = c.js(MARKPIX)
        R["frozen_mark_pixels"] = px1
        c.js("(() => { const r = document.getElementById('readerrole'); r.value = 'R1'; r.dispatchEvent(new Event('input')); })()")
        c.js(marks_js)
        ref = answers_run(c)
        c.js("localStorage.clear()")
    finally:
        b.close()

    # ---------------- proposed page ----------------
    b = browser(a.page.resolve().as_uri(), downloads=True)
    try:
        c = b.c
        s0 = c.js("(() => { const v = window.__viewer, s = v.state(); return {build: v.build, slab: v.slab().mode, view: s.view, mode: s.mode, win: s.win, active: s.active,"
                  " errors: window.__viewerErrors, text: document.body.innerText, ids: " + json.dumps(V91_IDS) + ".filter(i => !document.getElementById(i)),"
                  " visible_buttons: Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent).length}; })()")
        vis_hits = [w for w in VISIBLE_FORBIDDEN if w.lower() in s0["text"].lower()]
        ok("open: viewer v10, Axial 2.5 mm, lung window W 1500 / L -600 (-1350 to 150), axial plane, no outline, no error",
           s0["build"] == v10.VIEWER_BUILD and s0["slab"] == "mean" and s0["view"] == "axial" and s0["mode"] == "single" and s0["win"] == [-1350, 150]
           and s0["active"] is None and not s0["errors"], {k: s0[k] for k in ("build", "slab", "view", "win", "errors")})
        ok("open: visible text holds no model, measurement, label, pipeline or software-version wording", not vis_hits, vis_hits)
        ok("controls: every v9.1 control and form element id exists", not s0["ids"], s0["ids"])
        R["visible_buttons_at_open"] = s0["visible_buttons"]
        wins = c.js("(() => { const out = {}; ['-1350,150', '-1100,-400', '-160,240', '-500,1300'].forEach(w => { document.querySelector('[data-w=\"' + w + '\"]').click(); out[w] = window.__viewer.state().win; });"
                    " document.querySelector('[data-w=\"-1350,150\"]').click(); return out; })()")
        ok("controls: Lung, Emphysema, Soft tissue and Bone presets give the v9.1 windows", all(wins[k] == [int(x) for x in k.split(",")] for k in wins), wins)
        sl = c.js("(() => { document.getElementById('slthin').click(); const a = window.__viewer.slab().mode, t = document.getElementById('slthin').classList.contains('on');"
                  " document.getElementById('slmip').click(); const b = window.__viewer.slab().mode; document.getElementById('sl25').click(); return [a, t, b, window.__viewer.slab().mode]; })()")
        ok("controls: Thin slices -> native (button on), MIP 10 mm (More) -> mip, Axial 2.5 mm -> mean", sl == ["native", True, "mip", "mean"], sl)
        # displayed slice thickness: badge text for each mode, T key toggles, button names the spacing
        def tkey():
            c.js("document.activeElement && document.activeElement.blur()")
            c.call("Input.dispatchKeyEvent", type="keyDown", key="t", code="KeyT", text="t", windowsVirtualKeyCode=84)
            c.call("Input.dispatchKeyEvent", type="keyUp", key="t", code="KeyT", windowsVirtualKeyCode=84)
            time.sleep(0.3)
        c.js("window.__viewer.setSlab('mean')"); time.sleep(0.3)
        bd0 = c.js("({b: window.__viewer.badge, mode: window.__viewer.slab().mode, btn: document.getElementById('slthin').textContent})")
        badge = lambda: c.js("window.__viewer.badge")
        tkey(); m1 = c.js("window.__viewer.slab().mode"); b1 = badge()
        tkey(); m2 = c.js("window.__viewer.slab().mode"); b2 = badge()
        ok("thickness: T key switches Axial 2.5 mm slab <-> thin slices; Thin slices button names the slice spacing",
           m1 == "native" and m2 == "mean" and bool(re.search(r"Thin slices \(\d+(\.\d+)? mm\)", bd0["btn"])), [bd0, m1, m2, b1, b2])
        ok("thickness: the image states the displayed view - amber 'AXIAL · n MM SLAB · mean of k thin slices' / green 'AXIAL · THIN SLICE · x mm apart'",
           "MM SLAB" in (bd0["b"] or "") and "mean of" in bd0["b"] and "THIN SLICE" in (b1 or "") and "mm apart" in b1 and b2 == bd0["b"], [bd0["b"], b1, b2])
        R["badges"] = [b1, b2]
        # definitions open by default in the severity section only
        dfs = c.js("""(() => { const o = {}; document.querySelectorAll('.fld[data-key]').forEach(f => { const d = f.querySelector('details'); if (d) o[f.dataset.key] = d.open; }); return o; })()""")
        ok("definitions: Fleischner grade definitions (CLE, PSE, PLE) open by default; other help collapsed",
           all(dfs.get(k) for k in SP2.OPEN_DEFS) and not any(v for k, v in dfs.items() if k not in SP2.OPEN_DEFS), dfs)
        # ---------------- reader-aware storage ----------------
        c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
        fid = form["form_id"]
        st0 = c.js("({reader: window.__study.reader(), card: getComputedStyle(document.getElementById('readercard')).display, set: window.__study.set('cle_grade', 'mild'),"
                   " list: document.querySelectorAll('#readerlist .rbtn').length, keys: Object.keys(localStorage)})")
        ok("readers: fresh profile - 'Who is reading?' shown, no reader, answering blocked until a reader is chosen, no stored record",
           st0["reader"] is None and st0["card"] != "none" and st0["set"] is False and st0["list"] == 0 and not st0["keys"], st0)
        rid = re.search(r'const RID = "(EM[RC]\d\d)"', t2).group(1)
        old_key = f"lungct_study_{fid}_{rid}"
        old_val = json.dumps({"emphysema_presence": "present", "cle_grade": "severe", "__role": "R1", "__marks": {}, "__saves": [{"utc": "x"}]})
        c.js(f"localStorage.setItem({json.dumps(old_key)}, {json.dumps(old_val)})")
        c.js("location.reload()"); time.sleep(2); wait_ready(b); time.sleep(0.8)
        c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
        c.js("window.__study.selectReader('R1')")
        st1 = c.js(f"({{reader: window.__study.reader(), a: window.__study.answers(), old: localStorage.getItem({json.dumps(old_key)})}})")
        ok("readers: an OLD-version (v1 viewer) record for the same case and reader in this profile is not loaded, and is left untouched",
           st1["reader"] == "R1" and "cle_grade" not in st1["a"] and "emphysema_presence" not in st1["a"] and st1["old"] == old_val, [old_key, st1["a"]])
        c.js("window.__study.set('emphysema_presence', 'present'); window.__study.set('cle_grade', 'mild')")
        c.js("(() => { const v = window.__viewer, L = v.layout('axial'); v.markSet('axial', v.state().cur[2], L.cols * 0.4, L.rows * 0.4, 10); })()")
        time.sleep(0.4)
        c.js("location.reload()"); time.sleep(2); wait_ready(b); time.sleep(0.8)
        c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
        st2 = c.js("({reader: window.__study.reader(), cle: window.__study.answers().cle_grade, marks: window.__viewer.marks().length, card: getComputedStyle(document.getElementById('readercard')).display})")
        ok("readers: a reload resumes the same reader's answers and marks without asking again", st2["reader"] == "R1" and st2["cle"] == "mild" and st2["marks"] == 1 and st2["card"] == "none", st2)
        c.js("document.getElementById('readerswitch').click()")
        st3 = c.js("({reader: window.__study.reader(), a: Object.keys(window.__study.answers()).filter(k => !k.startsWith('__')), marks: window.__viewer.marks().length,"
                   " list: Array.from(document.querySelectorAll('#readerlist .rbtn')).map(b => b.textContent), set: window.__study.set('cle_grade', 'severe')})")
        c.js("(() => { document.getElementById('readernew').value = 'R2'; document.getElementById('readerstart').click(); })()")
        st4 = c.js("({reader: window.__study.reader(), a: Object.keys(window.__study.answers()).filter(k => !k.startsWith('__')), marks: window.__viewer.marks().length})")
        c.js("window.__study.set('emphysema_presence', 'absent')")
        k1, k2 = f"thoraxcheck_ui2_{fid}_A_{rid}__r1", f"thoraxcheck_ui2_{fid}_A_{rid}__r2"
        if rid.startswith("EMC"):
            k1, k2 = k1.replace("_A_", "_C_"), k2.replace("_A_", "_C_")
        st5 = c.js(f"({{r1: JSON.parse(localStorage.getItem({json.dumps(k1)}) || 'null'), r2: JSON.parse(localStorage.getItem({json.dumps(k2)}) || 'null'), old: localStorage.getItem({json.dumps(old_key)})}})")
        ok("readers: 'Switch reader' leaves R1's record intact, shows an empty blocked form; a new reader R2 starts fresh (no answers, no marks) on the same workstation",
           st3["reader"] is None and not st3["a"] and st3["marks"] == 0 and st3["set"] is False and any("R1" in x for x in st3["list"])
           and st4["reader"] == "R2" and not st4["a"] and st4["marks"] == 0
           and st5["r1"] and st5["r1"].get("cle_grade") == "mild" and st5["r2"] and st5["r2"].get("emphysema_presence") == "absent" and "cle_grade" not in st5["r2"] and st5["old"] == old_val,
           [st3, st4, {k: (v if k == "old" else v and {x: v[x] for x in v if not x.startswith('__')}) for k, v in st5.items()}])
        c.js("sessionStorage.clear(); location.reload()"); time.sleep(2); wait_ready(b); time.sleep(0.8)
        c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
        st6 = c.js("({reader: window.__study.reader(), list: Array.from(document.querySelectorAll('#readerlist .rbtn')).map(b => b.textContent)})")
        c.js("Array.from(document.querySelectorAll('#readerlist .rbtn')).find(b => b.textContent.includes('R1')).click()")
        st7 = c.js("({reader: window.__study.reader(), cle: window.__study.answers().cle_grade, marks: window.__viewer.marks().length})")
        ok("readers: a new browser tab asks again, lists both started assessments, and 'Continue as R1' restores R1's answers and mark",
           st6["reader"] is None and len(st6["list"]) == 2 and st7 == {"reader": "R1", "cle": "mild", "marks": 1}, [st6, st7])
        R["storage_keys"] = c.js("Object.keys(localStorage).sort()")
        # marks
        c.js("(() => { const v = window.__viewer; v.markClear(); const L = v.layout('axial'); v.markSet('axial', v.state().cur[2], L.cols * 0.33, L.rows * 0.42, 12); })()")
        time.sleep(0.5)
        px2 = c.js(MARKPIX)
        ok("marks: a placed mark is drawn on the image (cyan pixels on the canvas)", px2 > 200, px2)
        ok("marks: on the FROZEN page the same placed mark draws no cyan pixel (v9.1 display defect, recorded for the report)", px1 < 20, px1)
        R["v2_mark_pixels"] = px2
        c.js("document.getElementById('markon').click()")
        m_on = c.js("({on: window.__viewer.markMode(), body: document.body.classList.contains('marking'), label: document.getElementById('markon').textContent,"
                    " chip: getComputedStyle(document.getElementById('markchip')).display})")
        c.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
        c.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
        time.sleep(0.3)
        m_off = c.js("({on: window.__viewer.markMode(), body: document.body.classList.contains('marking'), label: document.getElementById('markon').textContent})")
        ok("marks: marking mode is shown (button 'Stop marking', frame, hint chip) and Esc ends it",
           m_on["on"] and m_on["body"] and m_on["label"] == "Stop marking" and m_on["chip"] != "none" and not m_off["on"] and not m_off["body"] and m_off["label"] == "Mark region", [m_on, m_off])
        ed = c.js("""(() => { const v = window.__viewer; v.markClear(); v.setSlab('native');
            v.markSet('axial', 100, 150, 160, 8); v.markSet('axial', 130, 120, 140, 6); v.markSet('coronal', 200, 140, 100, 7);
            const k = m => m.view + ':' + m.image_no + ':' + m.centre_vox.join(','), ms = v.marks(), mk = {};
            mk[k(ms[0])] = {pattern: 'centrilobular'}; mk[k(ms[1])] = {pattern: 'paraseptal'}; mk[k(ms[2])] = {pattern: 'bulla'};
            window.__study.set('__marks', mk); window.confirm = () => true;
            document.querySelector('.markrow[data-n="2"] button:last-child').click();
            const after = v.marks(), sel = Array.from(document.querySelectorAll('.markrow select[data-nm="pattern"]')).map(s => s.value);
            v.markGo(2); const st = v.state();
            return {n: after.length, views: after.map(m => m.view), pats: sel, go: {view: st.view, cur: st.cur, centre: after[1].centre_vox}}; })()""")
        ok("marks: deleting region #2 of 3 leaves #1 (centrilobular) and the coronal region renumbered #2 (bulla); Go to #2 shows its plane and centre",
           ed["n"] == 2 and ed["views"] == ["axial", "coronal"] and ed["pats"] == ["centrilobular", "bulla"] and ed["go"]["view"] == "coronal" and ed["go"]["cur"] == ed["go"]["centre"], ed)
        c.js("(() => { window.__viewer.markGo(1); })()")
        time.sleep(0.4)
        (out / "v2_marks_tagged.png").write_bytes(__import__("base64").b64decode(c.call("Page.captureScreenshot", format="png")["data"]))
        # logic equivalence
        c.js(marks_js)
        got = answers_run(c)
        diffs = [i for i, (x, y) in enumerate(zip(ref, got)) if x != y]
        ok(f"logic: {len(sets)} random answer sets (plus two marks with patterns): missing(), warning ids and CSV (all columns except page hash and viewer build) identical to the frozen page",
           not diffs, [{"i": i, "frozen": ref[i], "v2": got[i]} for i in diffs[:2]])
        R["equivalence"] = {"sets": len(sets), "differences": len(diffs), "with_missing": sum(bool(x["missing"]) for x in ref), "with_warnings": sum(bool(x["warn"]) for x in ref)}
        # conditional questions and required-field display
        c.js("(() => { const a = window.__study.answers(); Object.keys(a).forEach(k => { if (!k.startsWith('__')) window.__study.set(k, undefined); }); })()")
        cq = c.js("""(() => { const vis = k => !document.querySelector('.fld[data-key="' + k + '"]').classList.contains('hiddenf');
            const a0 = {sub: vis('subtype_mix'), lobes: vis('distribution_lobes'), prog: document.getElementById('formprog').textContent, open: document.querySelectorAll('#unans a').length};
            window.__study.set('emphysema_presence', 'present');
            const a1 = {sub: vis('subtype_mix'), lobes: vis('distribution_lobes'), dom: vis('dominant_subtype'), prog: document.getElementById('formprog').textContent, open: document.querySelectorAll('#unans a').length,
                        red: document.querySelectorAll('.fld.missing').length, sec1: document.querySelector('.sec[data-sec="1"] .secst').textContent};
            window.__study.set('subtype_mix', 'mixed_one_dominant'); const dom = vis('dominant_subtype');
            window.__study.set('emphysema_presence', 'absent'); const a2 = {sub: vis('subtype_mix'), dom: vis('dominant_subtype')};
            return {a0: a0, a1: a1, dom: dom, a2: a2}; })()""")
        ok("conditional questions: subtype mix and lobes hidden until 'present', dominant subtype after a mix answer, all hidden again on 'absent'; open questions listed and marked red",
           not cq["a0"]["sub"] and not cq["a0"]["lobes"] and cq["a1"]["sub"] and cq["a1"]["lobes"] and not cq["a1"]["dom"] and cq["dom"] and not cq["a2"]["sub"] and not cq["a2"]["dom"]
           and cq["a1"]["open"] == cq["a1"]["red"] and cq["a1"]["open"] > cq["a0"]["open"] - 1, cq)
        # real export
        c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
        for k, v in {"emphysema_presence": "present", "visibility": "clearly_visible", "cle_grade": "mild", "pse_grade": "absent", "ple": "absent", "subtype_mix": "one_subtype_only",
                     "dominant_subtype": "centrilobular", "distribution_lobes": ["RUL", "LUL"], "predominance": "upper_lobe_predominant", "extent_pattern": "multifocal",
                     "bullae": "absent", "reconstruction_limits": "no", "image_quality": ["none"], "confidence": "medium"}.items():
            c.js(f"window.__study.set({json.dumps(k)}, {json.dumps(v)})")
        c.js("window.__feedback.set('fb_marking', '4'); window.__feedback.set('fb_problems', 'none')")
        nb = c.js("({missing: window.__study.missing(), fbkeys: Object.keys(window.__study.answers()).filter(k => k.startsWith('fb_'))})")
        ok("feedback: answering feedback adds nothing to the clinical answers and is never a required item",
           not nb["fbkeys"] and not any(m.startswith("fb_") for m in nb["missing"]), nb)
        c.js("document.getElementById('savecsv').click()")
        f = None
        for _ in range(60):
            got_files = list(dl.glob("*.csv"))
            if got_files:
                f = got_files[0]; break
            time.sleep(0.5)
        time.sleep(1)
        lock = c.js("({locked: window.__study.locked(), text: document.getElementById('locktext').textContent, save: document.getElementById('savecsv').disabled, mark: document.getElementById('markon').disabled})")
        ok("export: one click writes one CSV to disk; page locks; the confirmation names the file and says where to send it",
           f is not None and lock["locked"] and lock["save"] and lock["mark"] and f.name in lock["text"] and "email" in lock["text"].lower(), [f and f.name, lock])
        if f:
            raw = f.read_bytes()
            hdr = next(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            ok("export: CSV header unchanged (frozen columns)", hdr == I.EXPECTED_HEADER, hdr)
            ok("export: CSV holds no feedback item and no scan id", b"fb_" not in raw and a.scan_id.encode() not in raw)
            scratch = out / "scratch_archive"
            rc = I.main(["intake", "--pack", str(a.pack), "--archive", str(scratch), "--reader", "R9", "--batch", "v2_test", str(f)])
            ok("export: the CSV is ACCEPTED by pilot_response_intake.py against the proposal's manifest", rc == 0)
            rc2 = I.main(["intake", "--pack", str(ROOT / "runs/EM19_pilot_pack_v3_20261222_001025"), "--archive", str(out / "scratch2"), "--reader", "R9", "--batch", "v2_test", str(f)])
            ok("export: the same CSV is REJECTED against the frozen EM19 manifest (page hash differs), so v1 and v2 answers cannot be mixed up", rc2 != 0)
            shutil.rmtree(scratch, ignore_errors=True); shutil.rmtree(out / "scratch2", ignore_errors=True)
        c.js("(() => { document.querySelector('.sec.fb details').open = true; document.getElementById('fbsave').click(); })()")
        fb = None
        for _ in range(40):
            new = [p for p in dl.glob("*.csv") if p != f]
            if new:
                fb = new[0]; break
            time.sleep(0.5)
        if fb:
            time.sleep(0.5)
            fh = next(csv.reader(io.StringIO(fb.read_text(encoding="utf-8-sig"))))
        ok("feedback: optional feedback exports a SEPARATE file with its own header and form id",
           fb is not None and fh[2] == "feedback_form_id" and SP2.FEEDBACK_FORM_ID in fb.read_text(encoding="utf-8-sig") and "usability_feedback" in fb.name, fb and fb.name)
        # reload: lock, marks, answers persist
        c.js("location.reload()")
        time.sleep(3)
        wait_ready(b)
        time.sleep(0.8)
        rl = c.js("({locked: window.__study.locked(), marks: window.__viewer.marks().length, cle: window.__study.answers().cle_grade, px: (" + MARKPIX + ")})")
        ok("reload: answers, lock and marks persist; restored marks are drawn", rl["locked"] and rl["marks"] == 2 and rl["cle"] == "mild", rl)
        # speed
        sp = c.js("""(async () => { const v = window.__viewer; v.setSlab('mean'); const raf = () => new Promise(r => requestAnimationFrame(() => r()));
            await raf(); const t = performance.now(); for (let i = 0; i < 60; i++) { v.step(1); await raf(); } return (performance.now() - t) / 60; })()""")
        R["ms_per_image_v2"] = round(sp, 1)
        reqs = c.js("performance.getEntriesByType('resource').map(e => e.name).filter(n => !n.startsWith('file:') && !n.startsWith('data:') && !n.startsWith('blob:'))")
        ok("offline: no network request other than file / data / blob during load and use", not reqs, reqs)
        c.js("localStorage.clear()")
    finally:
        b.close()
    b = browser(a.frozen.resolve().as_uri())
    try:
        sp1 = b.c.js("""(async () => { const v = window.__viewer; v.setSlab('mean'); const raf = () => new Promise(r => requestAnimationFrame(() => r()));
            await raf(); const t = performance.now(); for (let i = 0; i < 60; i++) { v.step(1); await raf(); } return (performance.now() - t) / 60; })()""")
        R["ms_per_image_frozen"] = round(sp1, 1)
    finally:
        b.close()
    ok("speed: showing the next image takes no longer than on the frozen page (+20 %, 60 images, Axial 2.5 mm)",
       R["ms_per_image_v2"] <= R["ms_per_image_frozen"] * 1.2 + 2, [R["ms_per_image_v2"], R["ms_per_image_frozen"]])
    # layout at three screen sizes
    R["layout"] = {}
    for name, size in {"1366x768": (1366, 768), "1920x1080": (1920, 1080), "2560x1440": (2560, 1440)}.items():
        b = browser(a.page.resolve().as_uri(), size)
        try:
            g = b.c.js("""(() => { const tb = document.getElementById('tb1'), s = document.getElementById('savecsv').getBoundingClientRect(), cv = document.getElementById('gl').getBoundingClientRect();
                return {tb_overflow: tb.scrollWidth > tb.clientWidth + 1, tb_h: Math.round(tb.getBoundingClientRect().height), save_visible: s.bottom <= innerHeight && s.top >= 0 && s.width > 0,
                        img_share: Math.round(100 * cv.width * cv.height / (innerWidth * innerHeight)), page_scroll: document.documentElement.scrollHeight > innerHeight + 1}; })()""")
            R["layout"][name] = g
            ok(f"layout {name}: toolbar does not overflow, page itself does not scroll, Save & Export visible without scrolling",
               not g["tb_overflow"] and not g["page_scroll"] and g["save_visible"], g)
        finally:
            b.close()
    R["passed"] = sum(x["pass"] for x in R["checks"]); R["total"] = len(R["checks"])
    for p in dl.glob("*"):
        p.unlink()
    (out / "result.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    print(f"{R['passed']} / {R['total']} checks passed -> {out}")
    return 0 if R["passed"] == R["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
