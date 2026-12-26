"""Browser checks of the v1.12 display behaviour of a quantitative parenchyma viewer page (core env; headless Edge/Chrome, CDP).

Technical display checks, not validation and not a usability test (a person's checks are in docs/parenchyma/23).
  defaults      page mode -> default thickness (clinical 2.5 mm slab, qc native), smoothing on, lung window; a page that opens on
                a slab draws no overlay; the badge names the active thickness
  slab rule     for every view and 2.5 / 3 / 5 mm, at the first, middle and last image: the page's plan equals the rule computed
                here from the PHYSICAL spacing (n = max(1, floor(T / spacing + 0.5)), centred, shortened at the scan edge); the
                drawn values equal the rounded mean of the native HU decoded independently in Python
  transitions   overlay on while a slab is shown -> native + message; slab chosen while overlays are on -> overlays off + message;
                zoom kept across thickness changes; Fit; smoothing toggle; Reset display -> mode defaults
  layout        panel hidden / shown, full screen (in-page fallback in headless runs) and exit, coronal / sagittal / 3 views:
                canvas buffer = box x pixel ratio (1 px tolerance), image centred, Fit fills width or height, orientation
                letters inside the drawn image
  numbers       the measurement tables are identical before and after every display change
Usage: python scripts/test_parenchyma_viewer_display.py --page <page.html> [--browser edge|chrome] [--port 9930]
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
sys.path.insert(0, str(ROOT / "src"))


def plan(n_sl: int, s: int, mm: float, d: float) -> dict:
    if not mm:
        return {"n": 1, "k0": s, "k1": s, "used": 1}
    n = max(1, int(np.floor(mm / d + 0.5)))
    k0 = s - (n - 1) // 2
    k1 = k0 + n - 1
    return {"n": n, "k0": max(0, k0), "k1": min(n_sl - 1, k1), "used": min(n_sl - 1, k1) - max(0, k0) + 1}


def view_plane(vol: np.ndarray, v: str, k: int) -> np.ndarray:
    """RAS+ (x, y, z) -> the page's view image [row, col] at slice index k (radiological, head up)."""
    if v == "ax":
        return vol[::-1, ::-1, k].T
    if v == "co":
        return vol[::-1, k, ::-1].T
    return vol[k, ::-1, ::-1].T


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", required=True, type=Path)
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--port", type=int, default=9930)
    ap.add_argument("--size", default="1920x1080@1", help="window WxH@pixel-ratio, e.g. 1366x768@1 or 1536x864@1.25")
    a = ap.parse_args()
    wh, _, dpr = a.size.partition("@")
    W, H = (int(x) for x in wh.split("x"))
    DPR = float(dpr or 1)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from parenchyma_viewer_quality import decode_page, open_page, wait, PV_READY, BBOX_JS
    from test_canvas_viewer import Browser
    page = a.page if a.page.is_absolute() else ROOT / a.page
    data, hu, _, _ = decode_page(page)
    sp = data["spacing_mm"]
    nsl = {"ax": hu.shape[2], "co": hu.shape[1], "sa": hu.shape[0]}
    dsp = {"ax": sp[2], "co": sp[1], "sa": sp[0]}
    out = ROOT / "runs" / f"PV4_test_display_{page.stem}_{a.browser}_{W}x{H}at{DPR:g}_{datetime.now():%Y%m%d_%H%M%S}"
    out.mkdir(parents=True)
    R = {"kind": "technical display checks (v1.12); not validation, not a usability test", "page": str(page.relative_to(ROOT)),
         "window": {"width": W, "height": H, "device_pixel_ratio": DPR}, "checks": []}

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:300]}"), flush=True)

    b = Browser(a.browser, "sw", page.as_uri(), a.port)
    try:
        c = b.c
        c.call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=DPR, mobile=False)
        c.call("Page.reload", ignoreCache=False)
        time.sleep(1.0)
        st = wait(c, PV_READY)
        ok("page opens", st.get("ready"), st)
        R["browser"] = b.version
        mode = data["mode"]
        d = c.js("window.__pv.defaults()")
        S = c.js("(() => { const S = window.__pv.S; return {slab: S.slab, smooth: S.smooth, wl: S.wl, ov: S.ov}; })()")
        want = 2.5 if mode == "clinical" else 0
        ok(f"default thickness for a {mode} page = {want or 'native'}", d["slab"] == want and S["slab"] == want, [d, S["slab"]])
        ok("smoothing on by default; lung window", S["smooth"] is True and S["wl"] == [-600, 1500], S)
        if want:
            ok("a page opening on a slab draws no overlay", not any(S["ov"].values()), S["ov"])
        badge = c.js("window.__pv.displayBadge('ax')")
        p0 = plan(nsl["ax"], data["start_ijk"][2], want, dsp["ax"])
        exp_word = "native" if (not want or p0["n"] == 1) else f"{want:g} mm mean slab"
        exp_v114 = "native" if (not want or p0["n"] == 1) else f"Average {want:g} mm"      # v1.14 wording
        ok("badge names the active thickness", exp_word in badge or exp_v114 in badge, badge)
        tables0 = c.js("document.getElementById('mtab').innerText + '|' + document.getElementById('cmp').innerText")

        # ---- slab rule from physical spacing, first / middle / last image, every view; exact values
        bad, exact = [], []
        for v in ("ax", "co", "sa"):
            for s in (0, nsl[v] // 2, nsl[v] - 1):
                c.js(f"window.__pv.setSlice('{v}', {s})")
                for mm in (2.5, 3.0, 5.0):
                    got = c.js(f"window.__pv.slabPlan('{v}', {mm})")
                    w = plan(nsl[v], s, mm, dsp[v])
                    if (got["n"], got["k0"], got["k1"], got["used"]) != (w["n"], w["k0"], w["k1"], w["used"]) or abs(got["spacing"] - dsp[v]) > 1e-9:
                        bad.append([v, s, mm, got, w])
                    if (v == "ax" and mm in (2.5, 5.0)) or (s == nsl[v] // 2 and mm == 2.5):
                        c.js(f"window.__pv.setSlab({mm}, true)")
                        vals = np.frombuffer(base64.b64decode(c.js(f"window.__pv.planeB64('{v}')", 120)), np.int16)
                        ref = np.floor(np.sum([view_plane(hu, v, k).astype(np.int64) for k in range(w["k0"], w["k1"] + 1)], axis=0) / w["used"] + 0.5)
                        exact.append([v, s, mm, w["used"], bool(np.array_equal(vals.reshape(ref.shape), ref.astype(np.int16)))])
        c.js(f"window.__pv.setSlice('ax', {data['start_ijk'][2]})")
        ok("slab plan = physical-spacing rule (3 views x first / middle / last image x 2.5 / 3 / 5 mm)", not bad, bad[:3])
        ok("drawn slab values = rounded mean of independently decoded native HU (incl. shortened edge slabs)", all(e[-1] for e in exact), exact)
        R["slab_cases"] = exact
        edge = [e for e in exact if e[1] in (0,) and e[2] == 5.0]
        R["edge_example"] = edge

        # ---- transitions
        c.js("window.__pv.setView('ax'); window.__pv.setSlab(5)")
        nmsg = len(c.js("window.__pv.messages"))
        c.js("window.__pv.setOverlay('below950', true)")
        time.sleep(0.3)
        S1 = c.js("(() => ({slab: window.__pv.S.slab, ov: window.__pv.S.ov.below950, msgs: window.__pv.messages.slice(-1)}))()")
        slab5_real = plan(nsl["ax"], data["start_ijk"][2], 5.0, dsp["ax"])["n"] > 1
        if slab5_real:
            ok("overlay ticked on a slab -> native images + message", S1["slab"] == 0 and S1["ov"] and len(c.js("window.__pv.messages")) == nmsg + 1, S1)
            ok("badge then says native", "native" in c.js("window.__pv.displayBadge('ax')"))
            c.js("window.__pv.setSlab(5)")
            S2 = c.js("(() => ({slab: window.__pv.S.slab, any: Object.values(window.__pv.S.ov).some(x => x), msg: window.__pv.messages.slice(-1)[0]}))()")
            ok("slab chosen with overlays on -> overlays off + message", S2["slab"] == 5 and not S2["any"] and "hidden" in S2["msg"], S2)
        c.js("window.__pv.setSlab(0); window.__pv.fit(); window.__pv.zoomBtn(1.25); window.__pv.zoomBtn(1.25)")
        z0 = c.js("window.__pv.S.zoom.ax")
        c.js("window.__pv.setSlab(2.5)")
        z1 = c.js("window.__pv.S.zoom.ax")
        ok("zoom kept across a thickness change", abs(z0 - z1) < 1e-9 and abs(z0 - 1.5625) < 1e-6, [z0, z1])
        c.js("window.__pv.fit()")
        ok("Fit returns to 100 %", c.js("window.__pv.S.zoom.ax") == 1)
        c.js("window.__pv.setSmooth(false)")
        s_off = c.js("window.__pv.S.smooth")
        c.js("window.__pv.setSmooth(true)")
        ok("smoothing toggle off / on", s_off is False and c.js("window.__pv.S.smooth") is True)
        c.js("window.__pv.setWL(-500, 1000)")
        c.js("window.__pv.resetDisplay()")
        S3 = c.js("(() => ({slab: window.__pv.S.slab, smooth: window.__pv.S.smooth, wl: window.__pv.S.wl, z: window.__pv.S.zoom.ax}))()")
        ok("Reset display -> the page mode's defaults", S3["slab"] == want and S3["smooth"] and S3["wl"] == [-600, 1500] and S3["z"] == 1, S3)

        # ---- layout in every state
        def layout_ok(tag):
            time.sleep(0.7)
            res = c.js(BBOX_JS, 120)
            probs = []
            for x in res:
                bw, bh = x["buf"]
                ew, eh = x["css"][0] * x["dpr"], x["css"][1] * x["dpr"]
                x0, y0, x1, y1 = x["bbox"]
                if abs(bw - ew) > 1 or abs(bh - eh) > 1:
                    probs.append([x["view"], "buffer", [bw, bh], [ew, eh]])
                if max(abs((x0 + x1 + 1) / 2 - bw / 2), abs((y0 + y1 + 1) / 2 - bh / 2)) > 1.5:
                    probs.append([x["view"], "off-centre", x["bbox"], [bw, bh]])
                if (x1 - x0 + 1) < bw - 2 and (y1 - y0 + 1) < bh - 2:
                    probs.append([x["view"], "fit not full", x["bbox"]])
                ob = c.js(f"window.__pv.oriBoxes('{x['view']}')")
                T = c.js(f"window.__pv.xform('{x['view']}')")
                dp = x["dpr"]
                L, Tp, Rr, Bt = T["x0"] / dp, T["y0"] / dp, (T["x0"] + T["w"]) / dp, (T["y0"] + T["h"]) / dp
                if not all(L - 1 <= q[0] and q[0] + q[2] <= Rr + 1 and Tp - 1 <= q[1] and q[1] + q[3] <= Bt + 1 for q in ob.values()):
                    probs.append([x["view"], "letters", ob, [L, Tp, Rr, Bt]])
            ok(f"layout {tag}: buffer = box, centred, Fit fills, letters on the image", not probs, probs)
        layout_ok("axial")
        w_before = c.js("document.getElementById('vwrap').getBoundingClientRect().width")
        c.js("window.__pv.togglePanel()")
        layout_ok("panel hidden")
        c.js("window.__pv.togglePanel()")
        layout_ok("panel shown again")
        c.js("document.getElementById('bFull').click()")
        layout_ok("full screen (in-page fallback in headless runs)")
        c.js("document.getElementById('bExit').click()")
        time.sleep(0.5)
        ok("exit full screen restores the viewer width", abs(c.js("document.getElementById('vwrap').getBoundingClientRect().width") - w_before) < 2)
        layout_ok("after full screen")
        for v in ("co", "sa"):
            c.js(f"window.__pv.setView('{v}')")
            layout_ok(f"view {v}")
        c.js("window.__pv.setLayout(3)")
        layout_ok("3 views")
        c.js("window.__pv.setSlab(2.5)")
        layout_ok("3 views, 2.5 mm slab")
        c.js("window.__pv.setView('ax')")
        for m in ("A", "C", "D", "B"):
            c.js(f"window.__pv.setMethod('{m}')")
        tables1 = c.js("document.getElementById('mtab').innerText + '|' + document.getElementById('cmp').innerText")
        ok("measurement tables identical after all display changes", tables0 == tables1)
        ok("no page error", not c.js("window.__pv.err"))
    finally:
        b.close()
    n_ok = sum(x["pass"] for x in R["checks"])
    R["summary"] = {"passed": n_ok, "failed": len(R["checks"]) - n_ok}
    (out / "result.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    print(f"{n_ok} passed, {len(R['checks']) - n_ok} failed -> {out.relative_to(ROOT)}")
    return 0 if n_ok == len(R["checks"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
