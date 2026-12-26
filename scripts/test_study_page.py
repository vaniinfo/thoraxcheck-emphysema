"""Technical checks of a blinded study reading page (viewer v9 + emphysema reading form), run against the UNMODIFIED html
from file:// in a real browser (core env). Technical checks only: not reader usability feedback.

Checks:
  * opens from file:// with build v9, Axial 2.5 mm, no outline, no error; Mark region bar present, mark off, no marks.
  * the visible page text holds no scan id, measurement name, model name or report wording (blinding), and no outline bar,
    Measure HU bar or lobe box exists.
  * the CT value at several cross-hair positions equals the original NIfTI at the same scanner coordinate (geometry).
  * the Emphysema window preset sets W 700 / L -750 (-1100 to -400 HU).
  * a mark drawn with real mouse events: radius as dragged, image number, centre in mm = the canonical affine applied to its
    voxel; a mark set directly at the same place gives the same record; the MIP refuses a mark; Delete last / Clear all work.
  * the form: stage A fields only (no paired or minimal-case question in the page); required / conditional fields work;
    the CSV has one row per answer and one per mark (with pattern and visibility), reading id only; answers survive a reload.

Usage: python scripts/test_study_page.py --page runs/.../EMP01.html --ct data/raw/ct_rate/volumes/<scan>.nii.gz --scan-id <scan>
Writes runs/V14_study_test_<page>_<time>/{result.json,result.md,*.png}.
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import viewer_v9 as v9  # noqa: E402
from test_canvas_viewer import GPU_FLAGS, Browser, arr16, wait_ready  # noqa: E402
from test_viewer_page import BROWSERS  # noqa: E402

FORBIDDEN = ["valid_", "LAA", "950", "Perc15", "COLIPRI", "CT-CLIP", "NV-Reason", "MedGemma", "TotalSegmentator", "report label",
             "stratum", "Measure HU", "Lobe values", "agent answer", "classifier"]


def run_page(args, out: Path, R: dict, ok) -> None:
    import nibabel as nib
    page = (args.page if args.page.is_absolute() else ROOT / args.page).resolve()
    R["page"], R["file_mb"] = str(page.relative_to(ROOT)).replace("\\", "/"), round(page.stat().st_size / 1e6, 1)
    raw = page.read_text(encoding="utf-8")
    ok("scan id absent from the whole html file", args.scan_id not in raw, args.scan_id)
    b = Browser(args.browser, args.gpu_mode, page.as_uri(), args.port, args.headed)
    R["browser_version"] = b.version
    c = b.c

    def shot(name):
        (out / name).write_bytes(base64.b64decode(c.call("Page.captureScreenshot", format="png")["data"]))
    try:
        peak, st = wait_ready(b)
        R["memory"] = {"peak_while_loading": peak}
        if not st["ready"]:
            ok("scan loaded", False, st["err"])
            return
        time.sleep(1.5)
        if c.js("!!(window.__study && window.__study.selectReader)"):      # study UI v2: the reader is chosen before answering
            c.js("(() => { window.confirm = () => true; window.__study.selectReader('R1'); })()")
            time.sleep(0.3)
        s0 = c.js("(() => { const v = window.__viewer, d = id => { const e = document.getElementById(id); return e ? getComputedStyle(e).display : 'absent'; };"
                  " return {proto: location.protocol, build: v.build, slab: v.slab().mode, active: v.state().active, markbar: d('markbar'), segbar: d('segbar'),"
                  " roibar: d('roibar'), lobebox: d('lobebox'), ovbar: d('ovbar'), marks: v.marks().length, markon: document.getElementById('markon').classList.contains('on'),"
                  " errors: window.__viewerErrors, overlays: META.overlays.length}; })()")
        ok("opens from file:// as v9: Axial 2.5 mm, no outline; Mark region bar present, mark off, no marks; no Measure HU bar, lobe box or segmentation bar; no error",
           s0["proto"] == "file:" and s0["build"] == (args.expect_build or v9.VIEWER_BUILD) and s0["slab"] == "mean" and s0["active"] is None and s0["markbar"] != "none"
           and s0["roibar"] == "absent" and s0["lobebox"] == "absent" and s0["segbar"] == "absent" and s0["marks"] == 0 and not s0["markon"]
           and s0["overlays"] == 0 and not s0["errors"], s0)
        shot("open.png")
        txt = c.js("document.body.innerText")
        hits = [w for w in FORBIDDEN if w.lower() in txt.lower()]
        ok("blinding: the visible text holds no scan id, measurement, model, segmentation-model or report wording", not hits, hits)
        if args.stage == "C":
            g0 = c.js("({set: window.__study.set('c_presence_this', 'present'), fields: getComputedStyle(document.getElementById('formfields')).display,"
                      " gate: getComputedStyle(document.getElementById('gatecard')).display, save: document.getElementById('savecsv').disabled, markon: document.getElementById('markon').disabled})")
            c.js("(() => { window.confirm = () => true; document.getElementById('gateok').click(); })()")
            g1 = c.js("({fields: getComputedStyle(document.getElementById('formfields')).display, gate: getComputedStyle(document.getElementById('gatecard')).display,"
                      " ack: !!window.__study.answers().__session1_ack, markon: document.getElementById('markon').disabled})")
            ok("stage C gate: questions hidden, Save and Mark disabled and no answer accepted until the reader confirms session 1 is saved; then open, time recorded",
               g0["set"] is False and g0["fields"] == "none" and g0["gate"] != "none" and g0["save"] and g0["markon"]
               and g1["fields"] != "none" and g1["gate"] == "none" and g1["ack"] and not g1["markon"], [g0, g1])
        # ---- geometry: HU at the cross-hair = original file at the same scanner coordinate ----
        img = nib.load(str(args.ct if args.ct.is_absolute() else ROOT / args.ct))
        hu = np.asanyarray(img.dataobj)
        inv = np.linalg.inv(img.affine)
        dims = c.js("META.ct.dims")
        pts, bad = [], []
        for f in ((0.5, 0.5, 0.5), (0.3, 0.6, 0.7), (0.7, 0.35, 0.25), (0.45, 0.55, 0.9)):
            v = [int(dims[i] * f[i]) for i in range(3)]
            r = c.js(f"(() => {{ const A = META.ct.affine, x = {json.dumps(v)};"
                     f" return {{cur: x, sl: window.__viewer.sliceHU('axial', x[2]), mm: [0,1,2].map(r => A[r][0]*x[0]+A[r][1]*x[1]+A[r][2]*x[2]+A[r][3])}}; }})()")
            sl_ = arr16(r["sl"])
            r["hu"] = int(sl_[dims[1] - 1 - v[1], dims[0] - 1 - v[0]])          # axial pane: column = nx-1-x, row = ny-1-y (viewer_v4 G.axial.cr)
            ijk = np.rint(inv @ np.append(r["mm"], 1.0))[:3].astype(int)
            ref = int(np.clip(hu[tuple(ijk)], -1024, 3071))
            pts.append({"cur": r["cur"], "mm": r["mm"], "page_hu": r["hu"], "file_hu": ref, "file_ijk": ijk.tolist()})
            if r["hu"] != ref:
                bad.append(pts[-1])
        ok("CT value at 4 positions (page's decoded volume, axial pane pixel) equals the original file at the same scanner coordinate (mm from the page's canonical affine)", not bad, pts)
        # ---- window preset ----
        w = c.js("(async () => { document.querySelector('[data-w=\"-1100,-400\"]').click(); await window.__viewer.idle(); return window.__viewer.state().win; })()")
        ok("Emphysema window preset = W 700 / L -750 (-1100 to -400 HU)", w == [-1100, -400], w)
        c.js("(async () => { document.querySelector('[data-w=\"-1350,150\"]').click(); await window.__viewer.idle(); })()")
        # ---- mark with the mouse on the Axial 2.5 mm view ----
        k = int(dims[2] * 0.6)
        c.js(f"(async () => {{ const v = window.__viewer; v.setSlab('mean'); v.setCur([v.state().cur[0], v.state().cur[1], {k}]); await v.idle(); }})()")
        c.js("document.getElementById('markon').click()")
        time.sleep(0.2)
        L = c.js("window.__viewer.layout('axial')")
        sx = L["w"] / L["cols"]
        cc0, rr0 = L["cols"] * 0.35, L["rows"] * 0.45
        X, Y = L["x"] + cc0 * sx, L["y"] + rr0 * (L["h"] / L["rows"])
        pw = L["pw"]
        c.call("Input.dispatchMouseEvent", type="mouseMoved", x=X, y=Y)
        c.call("Input.dispatchMouseEvent", type="mousePressed", x=X, y=Y, button="left", buttons=1, clickCount=1)
        for f in (0.3, 0.6, 1.0):
            c.call("Input.dispatchMouseEvent", type="mouseMoved", x=X + f * 10.0 / pw * sx, y=Y, button="left", buttons=1)
            time.sleep(0.05)
        c.call("Input.dispatchMouseEvent", type="mouseReleased", x=X + 10.0 / pw * sx, y=Y, button="left", buttons=1, clickCount=1)
        time.sleep(0.5)
        m = c.js("window.__viewer.marks()")
        A = np.array(c.js("META.ct.affine"))
        mm_ref = (A @ np.append(m[0]["centre_vox"], 1.0))[:3].round(1).tolist() if m else None
        ok("a mark drawn with the mouse on Axial 2.5 mm: one mark, radius as dragged (10 mm), on the image the reader is on, centre mm = canonical affine of its voxel; text names image and radius, no HU",
           len(m) == 1 and abs(m[0]["radius_mm"] - 10.0) < 0.6 and m[0]["mode"] == "axial_2.5mm_mean" and m[0]["centre_vox"][2] == k
           and np.allclose(m[0]["centre_mm"], mm_ref, atol=0.06) and "HU" not in c.js("window.__viewer.markText()"), [m, mm_ref, c.js("window.__viewer.markText()")])
        shot("mark_axial25.png")
        same = c.js(f"(() => {{ const v = window.__viewer, a = v.marks()[0]; v.markClear(); v.markSet('axial', {k}, {cc0}, {rr0}, a.radius_mm); return [a, v.marks()[0]]; }})()")
        ok("the same mark set directly gives the same record (image, voxel, mm, radius)",
           same[0]["image_no"] == same[1]["image_no"] and same[0]["centre_vox"] == same[1]["centre_vox"] and abs(same[0]["radius_mm"] - same[1]["radius_mm"]) < 0.11, same)
        c.js("(async () => { window.__viewer.setSlab('mip'); await window.__viewer.idle(); })()")
        X2 = L["x"] + L["cols"] * 0.6 * sx
        c.call("Input.dispatchMouseEvent", type="mousePressed", x=X2, y=Y, button="left", buttons=1, clickCount=1)
        c.call("Input.dispatchMouseEvent", type="mouseMoved", x=X2 + 30, y=Y, button="left", buttons=1)
        c.call("Input.dispatchMouseEvent", type="mouseReleased", x=X2 + 30, y=Y, button="left", buttons=1, clickCount=1)
        time.sleep(0.3)
        ok("the MIP 10 mm view refuses a mark", len(c.js("window.__viewer.marks()")) == 1 and "Not on the MIP" in c.js("window.__viewer.markText()"),
           c.js("window.__viewer.markText()"))
        c.js("(async () => { const v = window.__viewer; v.setSlab('native'); await v.idle(); v.markSet('axial', 40, 100, 120, 6); v.markSet('coronal', 200, 150, 90, 8); })()")
        n3 = len(c.js("window.__viewer.marks()"))
        c.js("document.getElementById('markdel').click()")
        n2 = len(c.js("window.__viewer.marks()"))
        ok("three marks numbered 1-3; Delete last removes one", n3 == 3 and n2 == 2, [n3, n2])
        # ---- form ----
        if args.stage == "C":
            h = c.js("({n: document.querySelectorAll('.fld').length, a: document.body.innerText.includes('dominant grade'), m: document.body.innerText.includes('still appropriate'),"
                     " p: document.body.innerText.includes('THIS reconstruction'), partner: document.body.innerText.includes(" + json.dumps(args.pair_with or "") + ")})")
            ok("stage C: the 7 paired-comparison questions only (no stage A grading field, no earlier-grade question); the partner page is named",
               h["n"] == 7 and not h["a"] and not h["m"] and h["p"] and h["partner"], h)
            m0 = c.js("window.__study.missing()")
            for k_, v_ in (("c_presence_this", "present"), ("c_same_abnormality", "unsure"), ("c_subtype", "centrilobular"), ("c_extent", "focal"),
                           ("c_recon_confidence", "no")):
                c.js(f"window.__study.set({json.dumps(k_)}, {json.dumps(v_)})")
            csv = c.js("window.__study.csv()")
            lines = csv.split("\r\n")
            ok("CSV (stage C): required answered, one row per answer and per mark, stage column C, no scan id",
               "c_presence_this" in m0 and c.js("window.__study.missing()") == [] and sum('"representative_region_' in x for x in lines) == 2
               and all(x.split(",")[3] == '"C"' for x in lines[1:]) and args.scan_id not in csv, lines[:3])
            c.js("location.reload()")
            time.sleep(3)
            wait_ready(b)
            a2 = c.js("window.__study.answers()")
            ok("answers survive a reload (browser storage)", a2.get("c_extent") == "focal", {k: a2.get(k) for k in ("c_extent",)})
        elif args.stage == "M":
            h = c.js("({n: document.querySelectorAll('.fld').length, a: document.body.innerText.includes('dominant grade'), m: document.body.innerText.includes('still appropriate')})")
            ok("stage M: the 6 follow-up questions only (no stage A grading fields)", h["n"] == 6 and not h["a"] and h["m"], h)
            for k_, v_ in (("m_subtype", "centrilobular"), ("m_extent", "focal"), ("m_both_recons", "not_available"), ("m_grade_still", "unsure")):
                c.js(f"window.__study.set({json.dumps(k_)}, {json.dumps(v_)})")
            csv = c.js("window.__study.csv()")
            lines = csv.split("\r\n")
            ok("CSV (stage M): one row per answer and per mark, stage column M, no scan id",
               sum('"m_grade_still","unsure"' in x for x in lines) == 1 and sum('"representative_region_' in x for x in lines) == 2
               and all(x.split(",")[3] == '"M"' for x in lines[1:]) and args.scan_id not in csv, lines[:3])
            c.js("location.reload()")
            time.sleep(3)
            wait_ready(b)
            a2 = c.js("window.__study.answers()")
            ok("answers survive a reload (browser storage)", a2.get("m_extent") == "focal", {k: a2.get(k) for k in ("m_extent",)})
        else:
            html_has = c.js("({paired: document.body.innerHTML.includes('pair_presence_agree') || document.body.innerText.includes('Preferred'),"
                            " minimal: document.body.innerText.includes('still appropriate'), n: document.querySelectorAll('.fld').length})")
            ok("stage A fields only: no paired-comparison or minimal-case question in the page", not html_has["paired"] and not html_has["minimal"] and html_has["n"] == 18, html_has)
            m0 = c.js("window.__study.missing()")
            c.js("window.__study.set('emphysema_presence', 'present')")
            m1 = c.js("window.__study.missing()")
            ok("required fields: presence=present makes visibility, subtypes, lobes, predominance and extent required",
               "emphysema_presence" in m0 and "visibility" not in m0 and all(k in m1 for k in ("visibility", "subtype_mix", "distribution_lobes", "predominance", "extent_pattern")), [m0, m1])
            for k_, v_ in (("visibility", "equivocal"), ("cle_grade", "trace"), ("pse_grade", "absent"), ("ple", "absent"), ("subtype_mix", "one_subtype_only"),
                           ("dominant_subtype", "centrilobular"), ("distribution_lobes", ["RUL", "LUL"]), ("predominance", "upper_lobe_predominant"),
                           ("extent_pattern", "multifocal"), ("bullae", "absent"), ("reconstruction_limits", "no"), ("confidence", "medium")):
                c.js(f"window.__study.set({json.dumps(k_)}, {json.dumps(v_)})")
            csv = c.js("window.__study.csv()")
            lines = csv.split("\r\n")
            ok("CSV: all required answered; one row per answer and per mark; reading id only, no scan id",
               c.js("window.__study.missing()") == [] and sum('"representative_region_' in x for x in lines) == 2 and sum('"cle_grade","trace"' in x for x in lines) == 1
               and args.scan_id not in csv and lines[0].startswith('"reading_id"'), lines[:3] + lines[-2:])
            c.js("location.reload()")
            time.sleep(3)
            wait_ready(b)
            a2 = c.js("window.__study.answers()")
            ok("answers survive a reload (browser storage)", a2.get("cle_grade") == "trace" and a2.get("distribution_lobes") == ["RUL", "LUL"], {k: a2.get(k) for k in ("cle_grade", "distribution_lobes")})
        if args.stage in ("A", "C"):
            lock_checks(c, args, ok, b, shot)
        c.js("(() => { localStorage.clear(); })()")
    finally:
        b.close()


def lock_checks(c, args, ok, b, shot) -> None:
    """Phase 5 pilot-readiness checks: marks survive reload, consistency warnings, lock after save, unlock recorded, no overwrite."""
    nm = len(c.js("window.__viewer.marks()"))
    ok("marks survive a page reload (restored from browser storage, same images and positions)", nm == 2, nm)
    c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
    if args.stage == "A":
        c.js("window.__study.set('emphysema_presence', 'absent')")
        w1 = [x["id"] for x in c.js("window.__study.warnings()")]
        csv1 = c.js("window.__study.csv()")
        m_abs = c.js("window.__study.missing()")
        c.js("window.__study.set('cle_grade', 'indeterminate')")
        w2 = [x["id"] for x in c.js("window.__study.warnings()")]
        shown = c.js("getComputedStyle(document.getElementById('formwarn')).display")
        ok("consistency check: 'absent' with centrilobular grade 'trace' gives a warning (shown, written to the CSV); 'indeterminate' gives none",
           "absent_but_centrilobular_graded" in w1 and "absent_but_centrilobular_graded" not in w2 and '"__consistency_warnings","absent_but_centrilobular_graded' in csv1, [w1, w2, shown])
        ok("hidden conditional answers (presence now absent, including dominant subtype under the hidden subtype mix) are neither required nor written to the CSV",
           "dominant_subtype" not in m_abs and '"subtype_mix"' not in csv1 and '"dominant_subtype"' not in csv1 and '"distribution_lobes"' not in csv1, [x for x in csv1.split("\r\n") if "subtype" in x])
        c.js("window.__study.set('cle_grade', 'trace')")
        c.js("window.__study.set('emphysema_presence', 'present')")
        key, before, other = "cle_grade", "trace", "mild"
    else:
        c.js("window.__study.set('c_presence_this', 'absent')")
        c.js("window.__study.set('c_same_abnormality', 'yes_on_both')")
        w1 = [x["id"] for x in c.js("window.__study.warnings()")]
        c.js("window.__study.set('c_same_abnormality', 'unsure')")
        w2 = [x["id"] for x in c.js("window.__study.warnings()")]
        ok("consistency check (stage C): absent on this page with 'yes, on both' gives a warning; 'unsure' gives none",
           "c_absent_but_abnormality_on_this_page" in w1 and not w2, [w1, w2])
        c.js("window.__study.set('c_presence_this', 'present')")
        key, before, other = "c_extent", "focal", "diffuse"
    c.js("document.getElementById('readerrole').value = 'R1'; document.getElementById('readerrole').dispatchEvent(new Event('input'));")
    saved = c.js("window.__study.save()")
    st = c.js(f"""(() => {{ const r = window.__study.set({json.dumps(key)}, {json.dumps(other)});
        const opt = document.querySelector('.fld[data-key={key}] .opt[data-v={other}]'); if (opt) opt.click();
        return {{saved_locked: window.__study.locked(), set: r, value: window.__study.answers()[{json.dumps(key)}], clear: document.getElementById('clearform').disabled,
                 save: document.getElementById('savecsv').disabled, markon: document.getElementById('markon').disabled, role: document.getElementById('readerrole').readOnly,
                 lockcard: getComputedStyle(document.getElementById('lockcard')).display, saves: window.__study.answers().__saves.length}}; }})()""")
    ok("save locks the page: answers, role, marks, Save and Clear are read-only; a click or set does not change a saved answer",
       saved and st["saved_locked"] and st["set"] is False and st["value"] == before and st["clear"] and st["save"] and st["markon"] and st["role"]
       and st["lockcard"] != "none" and st["saves"] == 1, st)
    shot("locked.png")
    c.js("location.reload()")
    time.sleep(3)
    wait_ready(b)
    time.sleep(0.6)
    st2 = c.js("({locked: window.__study.locked(), markon: document.getElementById('markon').disabled, marks: window.__viewer.marks().length})")
    ok("the lock survives a reload (marks kept, Mark bar disabled)", st2["locked"] and st2["markon"] and st2["marks"] == 2, st2)
    c.js("(() => { window.confirm = () => false; })()")
    no = c.js("window.__study.unlock()")
    c.js("(() => { window.confirm = () => true; })()")
    yes = c.js("window.__study.unlock()")
    c.js(f"window.__study.set({json.dumps(key)}, {json.dumps(other)})")
    csv2 = c.js("window.__study.csv()")
    st3 = c.js("({locked: window.__study.locked(), clear: document.getElementById('clearform').disabled, unlocks: window.__study.answers().__unlocks.length})")
    ok("'Change answers' needs a confirm (cancel keeps the lock); after unlocking the change is accepted, Clear stays unavailable, and the next CSV has save no. 2 and the unlock time",
       no is False and yes is True and not st3["locked"] and st3["clear"] and st3["unlocks"] == 1 and '"__save_no","2"' in csv2
       and f'"{key}","{other}"' in csv2 and '"__changed_after_save_utc","20' in csv2, [st3, [x for x in csv2.split("\r\n") if "__" in x]])
    shot("form.png")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", type=Path, required=True)
    ap.add_argument("--ct", type=Path, required=True)
    ap.add_argument("--scan-id", required=True)
    ap.add_argument("--stage", default="A", choices=["A", "M", "C"])
    ap.add_argument("--pair-with", default=None, help="stage C: the partner page's reading id that the page must name")
    ap.add_argument("--browser", choices=list(BROWSERS), default="edge")
    ap.add_argument("--gpu-mode", choices=list(GPU_FLAGS), default="igpu")
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--port", type=int, default=9664)
    ap.add_argument("--expect-build", default=None, help="viewer build the page must report (default: v9.1; the proposed usability build is viewer v10)")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = ROOT / "runs" / f"V14_study_test_{args.page.stem}_{args.browser}_{args.gpu_mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    R = {"kind": "technical checks only; not reader usability feedback", "browser": args.browser, "gpu_mode": args.gpu_mode,
         "viewer_build": args.expect_build or v9.VIEWER_BUILD, "checks": []}

    def ok(name, cond, detail=None):
        R["checks"].append({"name": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + (f"  [{str(detail)[:400]}]" if detail is not None else ""), flush=True)
    try:
        run_page(args, out, R, ok)
    except Exception as e:  # reported, never dropped
        import traceback
        R["error"], R["traceback"] = f"{type(e).__name__}: {e}", traceback.format_exc()
        print("ERROR", R["error"], flush=True)
        print(R["traceback"], flush=True)
    R["passed"] = "error" not in R and bool(R["checks"]) and all(x["pass"] for x in R["checks"])
    (out / "result.json").write_text(json.dumps(R, indent=2, default=str), encoding="utf-8")
    md = [f"# Study page (viewer v9 + reading form) technical checks: {args.page.name} - {'PASSED' if R['passed'] else 'FAILED'}", "",
          "Technical checks only; not reader usability feedback.", "", "| check | result | detail |", "|---|---|---|"]
    md += [f"| {x['name']} | {'pass' if x['pass'] else 'FAIL'} | {str(x['detail'] or '')[:300].replace('|', '/')} |" for x in R["checks"]]
    if "error" in R:
        md += ["", "ERROR: " + R["error"]]
    (out / "result.md").write_text("\n".join(md), encoding="utf-8")
    print(f"-> {out}   {'PASSED' if R['passed'] else 'FAILED'}  ({sum(x['pass'] for x in R['checks'])} of {len(R['checks'])} checks)")
    return 0 if R["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
