"""Browser checks of a quantitative parenchyma viewer page (page type v1.10), from file://, headless (core env).
Technical display checks only; not validation of the measurements. No screenshot is taken (pages contain CT images).

Per screen size (default 1366x768, 1536x864, 1920x1080, 2560x1440):
  layout      CT viewer 70-80 % of the window width with the measurement panel shown; ~100 % with the panel hidden; the
              zoom, fit, full-screen and hide-panel controls are visible and at least 30 px high
  fullscreen  'Full screen' makes the viewer cover the window and shows 'Exit full screen'; 'Exit' restores the layout
Once (largest size):
  decode      the CT and label checksums computed in the browser equal the builder's (lossless decode)
  navigation  mouse wheel changes the image by one; Ctrl+wheel zooms; zoom buttons; Fit; views axial / coronal / sagittal / 3 views
  methods     for A-D the banner names the method and every table row (whole lung + 5 lobes: volume, LAA-950) equals the run JSON
  histogram   share of histogram voxels below -950 HU = the run's LAA-950 for every method and region
  overlays    on the start images of all three views, the voxel counts of 'below -950', 'parenchyma', 'vessels', 'airways',
              'removed950' for methods B and D equal counts computed in Python from the ORIGINAL NIfTI files
              (nib.as_closest_canonical, an independent reorientation path)
  speed       mean redraw time over 20 image changes (1 view and 3 views); decode times; memory (private / working set)
  offline     no resource request, no http(s) reference outside the image payload, no scan id in the page
Usage: .venv/Scripts/python.exe scripts/test_parenchyma_viewer.py --page runs/PV1_.../PQ-21_clinical.html [--browser edge|chrome]
"""
from __future__ import annotations

import argparse
import csv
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
sys.path.insert(0, str(ROOT / "src"))
from test_canvas_viewer import Browser  # noqa: E402
from lung_ct.parenchyma import methods as M  # noqa: E402

SIZES = [(1366, 768), (1536, 864), (1920, 1080), (2560, 1440)]


def expected_counts(case: str, box, starts, cfg1) -> dict:
    """Counts per overlay on the start slices, from the original files, independent of the page builder."""
    seg = ROOT / "data/derived" / case / "segmentation"
    man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
    ctp = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
    ct = nib.as_closest_canonical(nib.load(str(ctp)))
    hu = np.asanyarray(ct.dataobj)

    def L(rel):
        return np.asanyarray(nib.as_closest_canonical(nib.load(str(seg / f"{rel}.nii.gz"))).dataobj) > 0
    lobes = {k: L(r) for k, r in cfg1["lobes"].items()}
    s = {k: L(r) for k, r in cfg1["structures"].items()}
    idx, _ = M.lobe_index(lobes, hu.shape)
    mm = M.method_masks(idx, s)
    lung = idx > 0
    sub = tuple(slice(a, b) for a, b in box)
    hu, lung = hu[sub], lung[sub]
    masks = {m: v[sub] for m, v in mm["masks"].items()}
    ves = (s["pulmonary_arteries"] | s["pulmonary_veins"])[sub]
    air = (s["airway_lumen"] | s["airway_wall"])[sub]
    out = {}
    for view, ax in (("ax", 2), ("co", 1), ("sa", 0)):
        k = starts[ax]
        cut = lambda a: np.take(a, k, axis=ax)
        for m in ("B", "D"):
            out[f"{view}/below950/{m}"] = int((cut(masks[m]) & (cut(hu) < -950)).sum())
            out[f"{view}/parenchyma/{m}"] = int(cut(masks[m]).sum())
            out[f"{view}/removed950/{m}"] = int((cut(lung) & ~cut(masks[m]) & (cut(hu) < -950)).sum())
        out[f"{view}/vessels/B"] = int(cut(ves).sum())
        out[f"{view}/airways/B"] = int(cut(air).sum())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", type=Path, required=True)
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--port", type=int, default=9871)
    ap.add_argument("--gpu-mode", default="sw", choices=["sw", "igpu", "gpu"])
    ap.add_argument("--ids-csv", type=Path)
    ap.add_argument("--sizes", default=",".join(f"{w}x{h}" for w, h in SIZES))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    page = a.page if a.page.is_absolute() else ROOT / a.page
    bman = json.loads((page.parent / "build_manifest.json").read_text(encoding="utf-8"))
    info = next(p for p in bman["pages"] if Path(p["file"]).name == page.name)
    run = ROOT / bman["run"]
    rec = json.loads((run / "cases" / f"{info['code']}.json").read_text(encoding="utf-8"))
    ids_csv = a.ids_csv or run / "_study_team_only/reconciliation_with_ids.csv"
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(ids_csv if ids_csv.is_absolute() else ROOT / ids_csv, encoding="utf-8"))}
    case = ids[info["code"]]
    cfg1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
    out = ROOT / "runs" / f"PV1_test_{page.stem}_{a.browser}_{datetime.now():%Y%m%d_%H%M%S}"
    out.mkdir(parents=True)
    R = {"kind": "technical display checks; not validation", "page": str(page.relative_to(ROOT)), "browser": a.browser, "checks": [], "metrics": {}}

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:400]}"), flush=True)

    text = page.read_text(encoding="utf-8")
    rest = re.sub(r'<script type="application/octet-stream"[^>]*>[^<]*</script>\n', "", text)
    ok("offline: no http(s) reference outside the image payload", not re.search(r"https?://", rest), re.findall(r"https?://\S{0,40}", rest)[:3])
    ok("privacy: no scan id in the page", case not in text and not re.search(r"valid_\d+", rest))
    ok("separation: not a reading page (no reading id, form or export)", not any(w in rest for w in ("Save &amp; Export", "Who is reading", "emphysema_fleischner", "EMR0")))
    data = json.loads(re.search(r'<script type="application/json" id="pvdata">(.*?)</script>', text, re.S).group(1))
    box = data["crop"]["box_ras_index"]
    starts = info["start_ijk"]
    sizes = [tuple(int(x) for x in s.split("x")) for s in a.sizes.split(",")]
    b = Browser(a.browser, a.gpu_mode, page.as_uri(), a.port)
    try:
        c = b.c
        R["browser_version"] = b.version
        t = time.time()
        while time.time() - t < 600:
            st = c.js("(() => window.__pv ? {ready: window.__pv.ready, err: window.__pv.err} : null)()")
            if st and (st["ready"] or st["err"]):
                break
            time.sleep(0.3)
        R["metrics"]["load_s_from_browser_start"] = round(time.time() - b.t0, 1)
        ok("page opens and decodes without error", st and st["ready"] and not st["err"], st)
        if not (st and st["ready"]):
            raise SystemExit
        R["metrics"]["decode"] = c.js("window.__pv.timings")
        R["metrics"]["memory_after_load"] = b.gc_mem()
        ok("decode: CT and label checksums equal the builder's (lossless)", c.js("window.__pv.checksum()") == info["checksum"], [c.js("window.__pv.checksum()"), info["checksum"]])
        ok("offline: no resource requested", c.js("performance.getEntriesByType('resource').length") == 0)
        ver = c.js("window.__pv.version") or "v1.10"

        # ---- layout per screen size
        lay = []
        for w, h in sizes:
            c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
            time.sleep(0.6)
            g = c.js("""(() => { const r = e => { const b = document.getElementById(e).getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; };
              const vis = id => { const e = document.getElementById(id); const b = e.getBoundingClientRect(); return e.offsetParent !== null && b.width > 0 ? b.height : 0; };
              return {W: innerWidth, H: innerHeight, vwrap: r('vwrap'), panel: r('panel'), views: r('views'),
                      btn: {zin: vis('bZin'), zout: vis('bZout'), fit: vis('bFit'), full: vis('bFull'), panel: vis('bPanel'), ax: vis('bv_ax')}}; })()""")
            frac = g["vwrap"][2] / g["W"]
            c.js("window.__pv.togglePanel()")
            time.sleep(0.4)
            g2 = c.js("(() => [document.getElementById('vwrap').getBoundingClientRect().width / innerWidth, document.getElementById('views').getBoundingClientRect().height / innerHeight])()")
            c.js("window.__pv.togglePanel()")
            time.sleep(0.3)
            c.js("document.getElementById('bFull').click()")
            time.sleep(0.8)
            fs = c.js("""(() => { const v = document.getElementById('vwrap').getBoundingClientRect(); const x = document.getElementById('bExit');
              return {fullscreen: !!document.fullscreenElement, maxed: document.getElementById('vwrap').classList.contains('maxed'),
                      w: v.width / innerWidth, h: v.height / innerHeight, exit_visible: x.offsetParent !== null && x.getBoundingClientRect().height >= 30}; })()""")
            c.js("document.getElementById('bExit').click()")
            time.sleep(0.8)
            back = c.js("(() => ({w: document.getElementById('vwrap').getBoundingClientRect().width / innerWidth, fs: !!document.fullscreenElement, maxed: document.getElementById('vwrap').classList.contains('maxed')}))()")
            row = {"size": f"{w}x{h}", "viewer_width_frac": round(frac, 3), "views_height_frac": round(g["views"][3] / g["H"], 3),
                   "panel_hidden_viewer_width_frac": round(g2[0], 3), "buttons_px": g["btn"], "fullscreen": fs, "restored": back}
            lay.append(row)
            lo_, hi_ = (0.65 - 1e-3, 0.70 + 1e-3) if ver >= "v1.15" else (0.70, 0.80)     # v1.15: 67 % image by default (lead, layout corrections)
            ok(f"layout {w}x{h}: CT viewer {100 * frac:.0f} % of width ({100 * lo_:.0f}-{100 * hi_:.0f} %)", lo_ <= frac <= hi_, row)
            ok(f"layout {w}x{h}: panel hidden -> viewer {100 * g2[0]:.0f} % of width", g2[0] >= 0.98, g2)
            ok(f"layout {w}x{h}: zoom / fit / full screen / hide-panel controls visible, >= 30 px", all(v >= 30 for v in g["btn"].values()), g["btn"])
            ok(f"layout {w}x{h}: full screen covers the window and shows Exit", fs["w"] >= 0.98 and fs["h"] >= 0.98 and fs["exit_visible"], fs)
            ok(f"layout {w}x{h}: Exit restores the layout", (not back["fs"]) and (not back["maxed"]) and abs(back["w"] - frac) < 0.02, back)
        R["metrics"]["layout"] = lay
        W, Hh = sizes[-1] if (1920, 1080) not in sizes else (1920, 1080)
        c.call("Emulation.setDeviceMetricsOverride", width=W, height=Hh, deviceScaleFactor=1, mobile=False)
        time.sleep(0.5)

        # ---- navigation
        c.js("window.__pv.setView('ax')")
        time.sleep(0.3)
        cv = c.js("(() => { const b = document.querySelector('.vp canvas').getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; })()")
        s0 = c.js("window.__pv.S.cur[2]")
        c.call("Input.dispatchMouseEvent", type="mouseWheel", x=cv[0], y=cv[1], deltaX=0, deltaY=120)
        time.sleep(0.3)
        s1 = c.js("window.__pv.S.cur[2]")
        ok("navigation: mouse wheel moves one image", s1 == s0 + 1, [s0, s1])
        z0 = c.js("window.__pv.S.zoom.ax")
        c.call("Input.dispatchMouseEvent", type="mouseWheel", x=cv[0], y=cv[1], deltaX=0, deltaY=-120, modifiers=2)
        time.sleep(0.3)
        ok("navigation: Ctrl+wheel zooms in", c.js("window.__pv.S.zoom.ax") > z0)
        c.js("document.getElementById('bZin').click()")
        z2 = c.js("window.__pv.S.zoom.ax")
        c.js("document.getElementById('bZout').click()")
        z3 = c.js("window.__pv.S.zoom.ax")
        c.js("document.getElementById('bFit').click()")
        ok("navigation: + / − / Fit buttons", z2 > z3 and c.js("window.__pv.S.zoom.ax") == 1, [z2, z3])
        c.js(f"window.__pv.S.cur = {json.dumps(starts)}; window.__pv.drawAll()")
        for v, n in (("co", 1), ("sa", 1)):
            c.js(f"document.getElementById('bv_{v}').click()")
            time.sleep(0.2)
            ok(f"navigation: {v} view button shows one {v} view", c.js("[...document.querySelectorAll('.vp')].map(e => e.dataset.view)") == [v])
        c.js("document.getElementById('bv_3').click()")
        time.sleep(0.3)
        ok("navigation: 3 views shows axial, coronal, sagittal", c.js("[...document.querySelectorAll('.vp')].map(e => e.dataset.view)") == ["ax", "co", "sa"])
        nonblack = c.js("""(() => [...document.querySelectorAll('.vp canvas')].map(cv => { const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
            let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] + d[i+1] + d[i+2] > 30) n++; return n; }))()""")
        ok("render: all three views draw the CT (non-background pixels)", all(n > 1000 for n in nonblack), nonblack)

        # ---- methods, table, histogram
        bad = []
        for m in M.METHODS:
            if ver >= "v1.15":   # one method selector in the panel
                c.js(f"(() => {{ const s = document.getElementById('msel'); s.value = '{m}'; s.dispatchEvent(new Event('change')); }})()")
            else:
                c.js(f"document.getElementById('bm_{m}').click()")
            time.sleep(0.2)
            banner = c.js("document.querySelector('.vp .mth').textContent")
            if not (banner.startswith(f"Method {m}:") or banner.endswith(f"(method {m})")):   # v1.10-v1.12 / v1.13 wording
                bad.append(("banner", m, banner))
            rows = c.js("[...document.querySelectorAll('#mtab tr[data-r]')].map(tr => [tr.dataset.r, ...[...tr.children].slice(1).map(td => td.textContent)])")
            if ver >= "v1.15" and [r[0] for r in rows] != ["lung", "right", "left", "upper", "lower"] + list(M.LOBES):
                bad.append(("rows", m, [r[0] for r in rows]))
            for r in rows:
                if r[0] in rec["methods"][m]:     # whole lung and lobes: the run
                    v = rec["methods"][m][r[0]]
                    vv = {"volume_ml": v["volume_ml"], "laa950": v["laa_pct"]["-950"], "lav950_ml": v["lav_ml"]["-950"], "perc15_hu": v["perc15_hu"], "mean_hu": v["mean_hu"], "median_hu": v["median_hu"]}
                else:                              # v1.15 combined regions: the page data (cross-checked independently by test_parenchyma_regions.py)
                    vv = data["measurements"][m][r[0]]
                exp = [(vv["volume_ml"], 0), (vv["laa950"], 2), (vv["lav950_ml"], 0), (vv["perc15_hu"], 0), (vv["median_hu" if ver >= "v1.15" else "mean_hu"], 0)]
                # numeric comparison within display rounding (JavaScript rounds halves away from zero, Python to even)
                if any(abs(float(shown) - val) > 0.5 * 10 ** -nd + 1e-9 for shown, (val, nd) in zip(r[1:], exp)):
                    bad.append((m, r, exp))
            head = c.js("(() => { const h = document.getElementById('headline'); return h ? [h.querySelector('.big').textContent, ...[...h.querySelectorAll('.kv b')].map(b => b.textContent)] : null; })()")
            if head is not None:   # v1.13 headline: whole-lung LAA-950, measured volume, LAV-950, segmented volume equal the run (display rounding)
                L = rec["methods"][m]["lung"]
                got = [float(x.replace(",", "").replace("%", "").replace("mL", "").strip()) for x in head]
                exp_h = [(L["laa_pct"]["-950"], 2), (L["volume_ml"], 0), (L["lav_ml"]["-950"], 0), (L["segmented_volume_ml"], 0)]
                if len(got) != 4 or any(abs(g - val) > 0.5 * 10 ** -nd + 1e-9 for g, (val, nd) in zip(got, exp_h)):
                    bad.append(("headline", m, head))
            for reg in (["lung", "right", "left", "upper", "lower"] if ver >= "v1.15" else ["lung"]) + list(M.LOBES):
                sh = c.js(f"window.__pv.histShareBelow950('{m}', '{reg}')")
                want = rec["methods"][m][reg]["laa_pct"]["-950"] if reg in rec["methods"][m] else data["measurements"][m][reg]["laa950"]
                if abs(sh - want) > 0.0006:
                    bad.append(("hist", m, reg, sh))
        ok("methods: banner, table (whole lung + 5 lobes" + (" + 4 combined regions" if ver >= "v1.15" else "") + ") and histogram agree with the run for A-D", not bad, bad[:6])

        # ---- overlays vs independent Python counts
        exp = expected_counts(case, box, starts, cfg1)
        start_local = [s for s in starts]
        got = {}
        for key in exp:
            v, ov, m = key.split("/")
            ax = {"ax": 2, "co": 1, "sa": 0}[v]
            got[key] = c.js(f"window.__pv.countSlice('{v}', {start_local[ax]}, '{ov}', '{m}')")
        diff = {k: (got[k], exp[k]) for k in exp if got[k] != exp[k]}
        ok(f"overlays: {len(exp)} slice counts equal the original files (independent reorientation)", not diff, diff)
        R["metrics"]["overlay_counts"] = exp
        # ---- speed
        c.js("window.__pv.setOverlay('below950', true); window.__pv.setOverlay('vessels', true); window.__pv.setOverlay('lung', true)")
        for lay_n in (1, 3):
            c.js(f"window.__pv.setLayout({lay_n})")
            time.sleep(0.3)
            ms = c.js("""(() => { const t = performance.now(); for (let i = 0; i < 20; i++){ window.__pv.S.cur[2] = Math.max(0, window.__pv.S.cur[2] + (i % 2 ? -1 : 1)); window.__pv.drawAll(); } return (performance.now() - t) / 20; })()""")
            R["metrics"][f"redraw_ms_{lay_n}view"] = round(ms, 1)
            ok(f"speed: redraw with 3 overlays, {lay_n} view(s): {ms:.0f} ms (< 250 ms)", ms < 250, ms)
        R["metrics"]["memory_after_interaction"] = b.gc_mem()
        ok("no page error", c.js("window.__pv.err") is None)
    finally:
        b.close()
    R["passed"] = sum(x["pass"] for x in R["checks"])
    R["failed"] = sum(not x["pass"] for x in R["checks"])
    (out / "result.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
    print(f"{R['passed']} passed, {R['failed']} failed -> {out.relative_to(ROOT)}")
    return 0 if R["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
