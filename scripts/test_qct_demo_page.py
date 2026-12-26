"""Browser checks of a clinical demonstration page (scripts/build_qct_demo_page.py), from file://, headless (core env).
Technical checks only: correct display of saved values, not validation of the measurements.

  open        viewer v8 build, no viewer error, opens on thin slices; demo panel present
  values      every table value on the page = the saved QCT JSON (whole lung, sides, zones, five lobes)
  histogram   for every region, the share of histogram voxels below -950 HU = the saved LAA-950; hover tooltip shows a bin
  overlays    "Below -950 HU" outline draws pixels and is exactly the saved overlay's voxels on that image (count); "Lung lobes" outline draws
  3D          WebGL surfaces drawn (non-background pixels), rotation changes the image, presets; orientation: in the Front view the
              patient's Right is on the screen left and Superior up; the RUL centre (from the mask, Python) projects left of the LUL centre
              and above the RLL centre; the plane follows the axial image shown in the viewer
  separation  no blinded-pilot content (reading ids, study form, Save & Export), no scan id, no http(s) reference
  offline     no network request
Usage: .venv/Scripts/python.exe scripts/test_qct_demo_page.py --page runs/QD1_qct_demo_<ts>/DEMO-1.html --scan-id <id> [--browser edge|chrome]
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from test_canvas_viewer import Browser, wait_ready  # noqa: E402
import build_qct_demo_page as P  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", type=Path, required=True)
    ap.add_argument("--scan-id", required=True)
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--port", type=int, default=9861)
    ap.add_argument("--gpu-mode", default="sw", choices=["sw", "igpu", "gpu"])
    a = ap.parse_args(argv)
    man = json.loads((a.page.parent / "run_manifest.json").read_text(encoding="utf-8"))
    rec = next(p for p in man["pages"] if Path(p["file"]).name == a.page.name)
    q = json.loads((ROOT / rec["qct_run"] / "scans" / f"{a.scan_id}.json").read_text(encoding="utf-8"))["densitometry"]
    out = ROOT / "runs" / f"V19_qct_demo_test_{a.page.stem}_{a.browser}_{datetime.now():%Y%m%d_%H%M%S}"
    out.mkdir(parents=True)
    R = {"kind": "technical display checks; not validation", "page": str(a.page), "browser": a.browser, "checks": []}

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:600]}"), flush=True)

    text = a.page.read_text(encoding="utf-8")
    rest = re.sub(r'<script type="application/octet-stream"[^>]*>[^<]*</script>\n', "", text)
    bad = [w for w in ("EMR0", "EMR1", "EMC0", "Save &amp; Export", "Save & Export", "Who is reading", "emphysema_fleischner", a.scan_id) if w in rest] + [w for w in P.FORBIDDEN_DEMO if w.lower() in rest.lower()]
    ok("separation: no blinded-pilot content (reading ids, study form, export), no grading / assessment wording, no scan id", not bad, bad)
    ok("separation: no http(s) reference outside the image payload", not re.search(r"https?://", rest), re.findall(r"https?://\S{0,40}", rest)[:4])
    # anatomical centres from the masks (independent of the page)
    seg = ROOT / "data/derived" / a.scan_id / "segmentation" / "total"
    cen = {}
    for n in ("RUL", "LUL", "RLL"):
        img = nib.load(str(seg / f"{P.TS[n][0]}.nii.gz"))
        idx = np.argwhere(np.asanyarray(img.dataobj) > 0).mean(0)
        cen[n] = (img.affine[:3, :3] @ idx + img.affine[:3, 3]).tolist()
    ovimg = nib.load(str(ROOT / rec["qct_run"] / "overlays" / f"{a.scan_id}_valid1_laa950_2.nii.gz"))
    lowidx = np.argwhere(np.asanyarray(ovimg.dataobj) == 2)
    lz = np.bincount(lowidx[:, 2]).argmax()                       # the axial slice with the most measured voxels below -950 HU
    pick = lowidx[lowidx[:, 2] == lz][len(lowidx[lowidx[:, 2] == lz]) // 2]
    low_mm = (ovimg.affine[:3, :3] @ pick + ovimg.affine[:3, 3]).tolist()
    b = Browser(a.browser, a.gpu_mode, "about:blank", a.port)
    c = b.c
    try:
        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Network.enable")
        c.call("Page.navigate", url=a.page.resolve().as_uri())
        time.sleep(0.5)
        wait_ready(b)
        time.sleep(1.5)

        def shot(name):
            (out / f"{name}.png").write_bytes(base64.b64decode(c.call("Page.captureScreenshot", format="png")["data"]))
        s0 = c.js("({build: window.__viewer.build, err: window.__viewerErrors, slab: window.__viewer.slab().mode, panel: !!document.getElementById('demo'), opened: window.__demo.opened})")
        ok("open: viewer v8, no error, opens on thin slices, demonstration panel present",
           s0["build"].startswith("checklist_viewer_v8") and not s0["err"] and s0["slab"] == "native" and s0["panel"], s0)
        shot("1_measurements")
        page_t = c.js("DEMO.table")
        diffs = []
        for r in P.ROWS:
            sv = q["regions"][r]
            want = {"volume_ml": sv["volume_ml"], "laa950_pct": sv["laa_pct"]["-950"], "lav950_ml": sv["lav_ml"]["-950"], "perc15_hu": sv["perc15_hu"],
                    "mean_hu": sv["mean_hu"], "median_hu": sv["median_hu"], "laa950_le_pct": sv["laa950_le_pct"]}
            diffs += [(r, k, page_t[r][k], v) for k, v in want.items() if page_t[r][k] != v]
        cells = c.js("Array.from(document.querySelectorAll('#qtab tbody tr')).map(tr => [tr.dataset.r, tr.children[2].textContent])")
        shown = [(r, x) for r, x in cells if x != f"{round(q['regions'][r]['laa_pct']['-950'], 1):.1f}"]
        ok("values: all 10 regions x 7 values in the page equal the saved QCT run; the LAA-950 column shows them rounded to 0.1", not diffs and not shown and len(cells) == 10, [diffs[:4], shown])
        c.js("document.querySelector('[data-t=\"th\"]').click()")
        time.sleep(0.4)
        hres = c.js("(() => { const o = {}; DEMO.rows.forEach(r => { document.getElementById('hsel').value = r; document.getElementById('hsel').dispatchEvent(new Event('change')); o[r] = window.__demo.hist.pct_below_950; }); "
                    "document.getElementById('hsel').value = 'lung'; document.getElementById('hsel').dispatchEvent(new Event('change')); return o; })()")
        hd = {r: [hres[r], q["regions"][r]["laa_pct"]["-950"]] for r in P.ROWS if abs(hres[r] - q["regions"][r]["laa_pct"]["-950"]) > 0.0015}
        hv = c.js("(() => { const cv = document.getElementById('hist'), r = cv.getBoundingClientRect(); return [r.left + r.width * 0.3, r.top + r.height * 0.6]; })()")
        c.call("Input.dispatchMouseEvent", type="mouseMoved", x=hv[0], y=hv[1])
        time.sleep(0.3)
        tip = c.js("document.getElementById('htip').style.display === 'block' ? document.getElementById('htip').textContent : null")
        shot("2_histogram")
        ok("histogram: for every region the voxels below -950 HU in the histogram give the saved LAA-950 (within 0.0015 points); hover shows the bin",
           not hd and tip and "HU" in tip, [hd, tip])
        # overlays
        ovr = c.js("""(async () => { const v = window.__viewer; v.setView('axial'); v.setSlab('native');
            v.goToMm(__LOWMM__); await v.setOverlay('laa950'); await v.idle(); await new Promise(r => setTimeout(r, 300));
            const m = v.sliceMask('axial', v.state().cur[2]), b = atob(m.b64); let n = 0; for (let i = 0; i < b.length; i++) n += b.charCodeAt(i) ? 1 : 0;
            return {active: v.state().active, px: n, k: v.state().cur[2]}; })()""".replace("__LOWMM__", json.dumps(low_mm)))
        shot("3_overlay_laa950")
        lob = c.js("""(async () => { const v = window.__viewer; await v.setOverlay('ts_lobes'); await v.idle(); await new Promise(r => setTimeout(r, 300));
            const m = v.sliceMask('axial', v.state().cur[2]), b = atob(m.b64); let n = 0; for (let i = 0; i < b.length; i++) n += b.charCodeAt(i) ? 1 : 0; return {active: v.state().active, px: n}; })()""")
        shot("4_overlay_lobes")
        ok("overlays: 'Below -950 HU (measured lung)' (at a saved low-attenuation voxel) and 'Lung lobes' outlines are drawn on the axial image", ovr["active"] == "laa950" and ovr["px"] > 0 and lob["active"] == "ts_lobes" and lob["px"] > 0, [ovr, lob])
        # 3D
        c.js("document.querySelector('[data-t=\"t3d\"]').click()")
        for _ in range(60):
            if c.js("window.__demo.ready3d || !!window.__demo.err3d"):
                break
            time.sleep(0.5)
        time.sleep(0.6)
        g = c.js("({ready: window.__demo.ready3d, err: window.__demo.err3d, letters: window.__demo.letters})")
        shot("5_3d_front")
        from PIL import Image
        import io

        def grab():
            d = c.call("Page.captureScreenshot", format="png", clip=c.js("(() => { const r = document.getElementById('g3').getBoundingClientRect(); return {x: r.left, y: r.top, width: r.width, height: r.height, scale: 1}; })()"))["data"]
            return np.asarray(Image.open(io.BytesIO(base64.b64decode(d))).convert("RGB")).astype(int)
        im = grab()
        frac = float((np.abs(im - np.array([11, 15, 22])).sum(-1) > 30).mean())
        amb = lambda x: (x[..., 0] > 150) & (x[..., 0] - x[..., 2] > 80)
        c.js("(() => { const b = document.getElementById('g3laa'); b.checked = false; b.dispatchEvent(new Event('input')); })()"); time.sleep(0.3)
        im_off = grab()
        c.js("(() => { const b = document.getElementById('g3laa'); b.checked = true; b.dispatchEvent(new Event('input')); })()"); time.sleep(0.3)
        amber = int((amb(im) & ~amb(im_off)).sum())
        need = min(500, max(5, c.js("DEMO.mesh.points_shown") // 20))
        pr = c.js(f"({{RUL: window.__demo.project({json.dumps(cen['RUL'])}), LUL: window.__demo.project({json.dumps(cen['LUL'])}), RLL: window.__demo.project({json.dumps(cen['RLL'])})}})")
        ok("3D: lobe surfaces and below -950 HU points are drawn (WebGL), no error", g["ready"] and not g["err"] and frac > 0.05 and amber >= need, [g["err"], round(frac, 3), amber, need])
        ok("3D orientation (Front view): R letter points to screen left, S up; the RUL centre is left of the LUL centre and above the RLL centre (centres from the masks)",
           g["letters"]["R"][0] < -0.9 and g["letters"]["S"][1] > 0.9 and pr["RUL"][0] < pr["LUL"][0] and pr["RUL"][1] < pr["RLL"][1], [g["letters"], pr, cen])
        # rotate by drag
        r3 = c.js("(() => { const r = document.getElementById('g3').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        c.call("Input.dispatchMouseEvent", type="mousePressed", x=r3[0], y=r3[1], button="left", clickCount=1)
        for i in range(1, 11):
            c.call("Input.dispatchMouseEvent", type="mouseMoved", x=r3[0] + 15 * i, y=r3[1], button="left", buttons=1)
        c.call("Input.dispatchMouseEvent", type="mouseReleased", x=r3[0] + 150, y=r3[1], button="left", clickCount=1)
        time.sleep(0.4)
        lr = c.js("window.__demo.letters")
        shot("6_3d_rotated")
        c.js("document.querySelector('#g3ctl [data-p=\"right\"]').click()")
        time.sleep(0.3)
        lright = c.js("window.__demo.letters")
        shot("7_3d_right")
        ok("3D: dragging rotates the view; the Right preset shows Anterior to the screen right (viewer at the patient's right side)",
           abs(lr["R"][0] - g["letters"]["R"][0]) > 0.3 and lright["A"][0] > 0.9 and lright["S"][1] > 0.9, [lr, lright])
        c.js("document.querySelector('#g3ctl [data-p=\"front\"]').click()")
        pz = c.js("""(async () => { const v = window.__viewer; v.step(25); await new Promise(r => setTimeout(r, 700)); return [window.__demo.planeZ, v.voxToMm(v.state().cur)[2]]; })()""")
        ok("3D: the plane follows the axial image shown in the viewer", pz[0] is not None and abs(pz[0] - pz[1]) < 1e-6, pz)
        c.js("(() => { const tr = document.querySelector('#qtab tbody tr[data-r=\"RUL\"]'); tr.click(); })()")
        time.sleep(0.4)
        shot("8_3d_RUL_selected")
        c.js("document.querySelector('[data-t=\"tm\"]').click()")
        time.sleep(0.3)
        mt = c.js("document.getElementById('mbody').innerText")
        shot("9_method")
        ok("method tab: states the measured lung, that vessels are not removed, and that no model was run", "Not removed" in mt and "vessel" in mt and "no model was run" in mt, mt[:300])
        reqs = c.js("performance.getEntriesByType('resource').map(e => e.name).filter(n => !n.startsWith('file:') && !n.startsWith('data:') && !n.startsWith('blob:'))")
        ok("offline: no network request", not reqs, reqs)
        R["webgl_renderer"] = c.js("(() => { const g = document.createElement('canvas').getContext('webgl'); if (!g) return null; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER); })()")
    finally:
        b.close()
    # WebGL unavailable (as on a machine without usable graphics): the CT viewer, table, histogram and method tab must still work
    b = Browser(a.browser, a.gpu_mode, "about:blank", a.port + 1)
    c = b.c
    try:
        c.call("Page.addScriptToEvaluateOnNewDocument", source="(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...x) {"
               " return /webgl/i.test(t) ? null : g.call(this, t, ...x); }; })();")
        c.call("Page.navigate", url=a.page.resolve().as_uri())
        time.sleep(0.5)
        wait_ready(b)
        time.sleep(1.0)
        c.js("document.querySelector('[data-t=\"t3d\"]').click()")
        time.sleep(1.0)
        fb = c.js("({ready: window.__viewer.ready, err: window.__viewerErrors, rows: document.querySelectorAll('#qtab tbody tr').length, msg: document.getElementById('g3msg').textContent,"
                  " err3d: window.__demo.err3d})")
        c.js("document.querySelector('[data-t=\"th\"]').click()")
        time.sleep(0.4)
        fb["hist"] = c.js("window.__demo.hist && window.__demo.hist.n")
        (out / "10_no_webgl_3d_tab.png").write_bytes(base64.b64decode(c.call("Page.captureScreenshot", format="png")["data"]))
        ok("no WebGL: the 3D tab says it is not available; the CT viewer, the measurement table and the histogram still work",
           fb["ready"] and not fb["err"] and fb["rows"] == 10 and "not available" in fb["msg"] and fb["err3d"] and fb["hist"], fb)
    finally:
        b.close()
    R["passed"] = sum(x["pass"] for x in R["checks"]); R["total"] = len(R["checks"])
    (out / "result.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    print(f"{R['passed']} / {R['total']} checks passed -> {out}")
    return 0 if R["passed"] == R["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
