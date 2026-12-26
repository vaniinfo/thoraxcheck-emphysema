"""Browser tests of the v1.15 controls of a quantitative parenchyma viewer page (headless Edge, CDP, real mouse / keyboard events).

Technical checks, not validation and not a usability test. Every expected value is computed here, independently of the page code:
the page's own payload decoded in Python (lossless, scripts/parenchyma_viewer_quality.decode_page), the original NIfTI files
(nib.as_closest_canonical, a different reorientation path) and the run JSON.
  regions     10 table rows in the frozen order; every shown value = the page data (display rounding); whole lung and lobes = the run;
              a real click on each row selects it, highlights exactly the region's segmented lobes on the native image (overlay
              alpha mask = lobe mask from the decoded payload; pixel count on the start images = the ORIGINAL lobe files) and shows its
              histogram; a page opening on a slab switches to native images with a message; Clear selection
  crosshair   click on the axial view -> shared position; the cross-hair of every view (3 views) passes through the same voxel;
              the HU read under the coronal cross-hair = the decoded HU; on / off button
  window      right-drag and Shift + drag change width / level by 4 / 3 HU per screen pixel (exact); middle-drag pans and leaves the
              window; in ROI mode left-drag draws, right-drag windows, middle-drag pans; presets and L / W fields follow
  scale bar   for 3 views x fit / zoomed / 1:1 / after resize: px per mm = the screen transform recomputed here from the canvas size,
              the dims and the spacing; drawn white bar length = mm x px per mm (+-3 device px)
  ROI         location shares (lobes, outside the segmented lung, padding) = independent RAS-mm reference for a circle inside one lobe,
              one across a lobe boundary and one across the lung edge; the text lists several lobes / says "entirely" correctly
  panel       divider drag changes the split, keeps the image fitted and the panel >= 300 px; double-click = 67 %;
              text size A+ / A- (80-160 %), panel never overflows horizontally at 100 %
  loading     progress values non-decreasing, several intermediate values, ending at 100
  export      real click on "Download measurements (CSV)": a blob download, file written locally; 4 methods x 10 regions x 17 values =
              the page data; ROI rows when a circle exists; scan information; no scan id, file name, image data; no network request
  display     the Display selector sets native / averages / MIP / MinIP; MIP / MinIP planes = numpy max / min of the decoded HU
  screen      full screen covers the window and keeps the zoom; Exit restores; zoom buttons; Ctrl + minus does not zoom the image
  integrity   all panel numbers and the embedded data identical before and after every interaction
Responsive (--sizes): CSS viewport x device pixel ratio (screen resolution, operating-system scaling, browser zoom): no horizontal
page overflow, the panel inside the window, toolbar controls inside the viewer and not overlapping, no table column clipped (all
sections opened), image 65-70 % of the width (or the panel at its 300 px minimum), image fitted on load, slider and image number visible.
Usage: .venv/Scripts/python.exe scripts/test_parenchyma_v115.py --page <v1.15 page> [--run runs/PQ2_...] [--part all|functional|responsive]
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
from lung_ct.parenchyma import methods as M  # noqa: E402

LOBES = ["RUL", "RML", "RLL", "LUL", "LLL"]
GROUPS = {"lung": LOBES, "right": ["RUL", "RML", "RLL"], "left": ["LUL", "LLL"], "upper": ["RUL", "LUL"], "lower": ["RLL", "LLL"], **{k: [k] for k in LOBES}}
ORDER = ["lung", "right", "left", "upper", "lower"] + LOBES
METHOD_BITS = {"A": 0, "B": 1 | 2 | 4, "C": 2 | 8 | 16 | 32 | 64, "D": 127}
# CSS viewport, device pixel ratio, what it stands for
SIZES = [(1366, 768, 1.0, "1366x768 screen"), (1920, 1080, 1.0, "1920x1080 screen"), (2560, 1440, 1.0, "2560x1440 screen"),
         (3440, 1440, 1.0, "3440x1440 screen"), (1536, 864, 1.25, "1920x1080 at 125 % OS scaling or browser zoom"),
         (1280, 720, 1.5, "1920x1080 at 150 %"), (1707, 960, 1.5, "2560x1440 at 150 %"), (1280, 720, 2.0, "2560x1440 at 200 %"),
         (2752, 1152, 1.25, "3440x1440 at 125 %"), (1093, 614, 1.25, "1366x768 at 125 %"), (911, 512, 1.5, "1366x768 at 150 % (smallest)"),
         (2133, 1200, 0.9, "1920x1080 at 90 % browser zoom"), (1745, 982, 1.1, "1920x1080 at 110 % browser zoom")]


def view_plane(vol, v, k):
    """RAS+ (x, y, z) volume -> the page's view image [row, col] at slice index k (radiological, head up)."""
    if v == "ax":
        return vol[::-1, ::-1, k].T
    if v == "co":
        return vol[::-1, k, ::-1].T
    return vol[k, ::-1, ::-1].T


def roi_reference(hu, lab, aff, view, s, fc, fr, rmm, pad_below):
    """Voxel centres in RAS mm from the affine; in-plane distance to the circle centre; lobe / outside / padding counts."""
    shape = hu.shape
    ca, ra, sa = {"ax": (0, 1, 2), "co": (0, 2, 1), "sa": (1, 2, 0)}[view]
    cont = np.zeros(3)
    cont[ca] = shape[ca] - 0.5 - fc
    cont[ra] = shape[ra] - 0.5 - fr
    cont[sa] = s
    centre = aff[:3, :3] @ cont + aff[:3, 3]
    sl = [slice(None)] * 3
    sl[sa] = s
    sub_hu, sub_lab = hu[tuple(sl)].reshape(-1), lab[tuple(sl)].reshape(-1)
    idx = np.indices(shape)[(slice(None),) + tuple(sl)].reshape(3, -1).astype(float)
    d = (aff[:3, :3] @ idx).T + aff[:3, 3] - centre
    d[:, sa] = 0.0
    sel = (d ** 2).sum(1) <= rmm * rmm
    h, lb = sub_hu[sel], sub_lab[sel]
    pad = h < pad_below
    lob = (lb >> 7)[~pad]
    return {"voxels": int(sel.sum()), "padding": int(pad.sum()), "outside": int((lob == 0).sum()),
            "lobes": {LOBES[i - 1]: int((lob == i).sum()) for i in range(1, 6) if (lob == i).any()}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", required=True, type=Path)
    ap.add_argument("--run", default=Path("runs/PQ2_parenchyma_existing_masks_20261225_074000"), type=Path)
    ap.add_argument("--part", choices=["all", "functional", "responsive"], default="all")
    ap.add_argument("--port", type=int, default=9961)
    ap.add_argument("--out", type=Path, help="log directory (default runs/test_logs)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from parenchyma_viewer_quality import decode_page, open_page, wait, PV_READY
    page = a.page if a.page.is_absolute() else ROOT / a.page
    run = a.run if a.run.is_absolute() else ROOT / a.run
    data, hu, lab, _ = decode_page(page)
    code = data["code"]
    rec = json.loads((run / "cases" / f"{code}.json").read_text(encoding="utf-8"))
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(run / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    case = ids[code]
    aff = np.asarray(data["affine_ras"])
    NX, NY, NZ = data["dims"]
    sp = data["spacing_mm"]
    dims_of = {"ax": (NX, NY, sp[0], sp[1]), "co": (NX, NZ, sp[0], sp[2]), "sa": (NY, NZ, sp[1], sp[2])}
    logdir = a.out if a.out else ROOT / "runs" / "test_logs"
    logdir = logdir if logdir.is_absolute() else ROOT / logdir
    out = logdir / f"parenchyma_v115_{page.stem}_{datetime.now():%Y%m%d_%H%M%S}"
    out.mkdir(parents=True, exist_ok=True)
    R = {"kind": "technical browser checks of the v1.15 controls; not validation, not a usability test", "page": str(page.relative_to(ROOT)),
         "checks": [], "metrics": {}}

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:400]}"), flush=True)

    b = open_page(page, a.port, 1920, 1080, 1.0)
    c = b.c
    R["browser"] = b.version

    def mouse(t, x, y, button="none", buttons=0, mod=0, count=0):
        c.call("Input.dispatchMouseEvent", type=t, x=x, y=y, button=button, buttons=buttons, modifiers=mod, clickCount=count)

    def drag(x0, y0, x1, y1, button="left", mod=0, steps=6):
        bits = {"left": 1, "right": 2, "middle": 4}[button]
        mouse("mouseMoved", x0, y0)
        mouse("mousePressed", x0, y0, button, bits, mod, 1)
        for i in range(1, steps + 1):
            mouse("mouseMoved", x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps, button, bits, mod)
        mouse("mouseReleased", x1, y1, button, 0, mod, 1)
        time.sleep(0.15)

    def click(x, y, mod=0):
        mouse("mouseMoved", x, y)
        mouse("mousePressed", x, y, "left", 1, mod, 1)
        mouse("mouseReleased", x, y, "left", 0, mod, 1)
        time.sleep(0.15)

    def rect(sel):
        return c.js(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null; const b = e.getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; }})()")

    def centre(sel):
        r = rect(sel)
        return r[0] + r[2] / 2, r[1] + r[3] / 2

    SNAP = """(() => ['headline','mtab','cmp','removed','crit','rdtab','scaninfo'].map(id => document.getElementById(id).innerHTML).join('|') + '#' + document.getElementById('pvdata').textContent)()"""
    try:
        st = wait(c, PV_READY, 900)
        ok("page opens (v1.15)", st.get("ready") and c.js("window.__pv.version") == "v1.15", st)
        if a.part in ("all", "functional"):
            # ---------------- loading progress (recorded while the page loaded)
            pr = c.js("window.__pv.progress")
            mid = [p for p in pr if 2 < p < 97]
            ok("loading: progress non-decreasing, several intermediate values, ends at 100", pr == sorted(pr) and pr[-1] == 100 and len(set(mid)) >= 2,
               {"n": len(pr), "intermediate": len(set(mid)), "first": pr[:3], "last": pr[-3:]})
            ok("loading: progress box hidden once ready", c.js("getComputedStyle(document.getElementById('vstat')).display") == "none")
            R["metrics"]["progress_values"] = pr
            snap0 = c.js(SNAP)
            d0 = c.js("window.__pv.defaults()")
            S0 = c.js("(() => { const S = window.__pv.S; return {zoom: S.zoom, cross: S.cross, split: window.__pv.split(), tz: window.__pv.textSize(), region: S.region}; })()")
            ok("defaults: Fit on load (zoom 1 in every view), cross-hair on, image 67 %, text 100 %, whole lung selected",
               all(v == 1 for v in S0["zoom"].values()) and S0["cross"] and abs(S0["split"] - 67) < 1e-6 and S0["tz"] == 1 and S0["region"] == "lung", S0)

            # ---------------- regions: table values, clicks, highlight, histogram
            rows = c.js("[...document.querySelectorAll('#mtab tr[data-r]')].map(tr => [tr.dataset.r, ...[...tr.children].slice(1).map(td => td.textContent)])")
            ok("regions: 10 rows in the order of the original demonstration page", [r[0] for r in rows] == ORDER, [r[0] for r in rows])
            bad = []
            for m in "ABCD":
                c.js(f"window.__pv.setMethod('{m}')")
                rows = c.js("[...document.querySelectorAll('#mtab tr[data-r]')].map(tr => [tr.dataset.r, ...[...tr.children].slice(1).map(td => td.textContent)])")
                for r in rows:
                    x = data["measurements"][m][r[0]]
                    exp = [(x["volume_ml"], 0), (x["laa950"], 2), (x["lav950_ml"], 0), (x["perc15_hu"], 0), (x["median_hu"], 0)]
                    if any(abs(float(s_) - v_) > 0.5 * 10 ** -nd + 1e-9 for s_, (v_, nd) in zip(r[1:], exp)):
                        bad.append((m, r, exp))
                    if r[0] in ["lung"] + LOBES:
                        q = rec["methods"][m][r[0]]
                        run_v = [q["volume_ml"], q["laa_pct"]["-950"], q["lav_ml"]["-950"], q["perc15_hu"], q["median_hu"], q["mean_hu"], q["sd_hu"], q["laa_pct"]["-910"]]
                        page_v = [x["volume_ml"], x["laa950"], x["lav950_ml"], x["perc15_hu"], x["median_hu"], x["mean_hu"], x["sd_hu"], x["laa910"]]
                        if run_v != page_v:
                            bad.append(("run", m, r[0], run_v, page_v))
            c.js(f"window.__pv.setMethod('{data['default_method']}')")
            ok("regions: every shown value = page data (display rounding); whole lung and lobes = the run (all values), A-D", not bad, bad[:4])
            # highlight vs the original lobe files on the start images
            seg = ROOT / "data/derived" / case / "segmentation"
            cfg1 = json.loads((ROOT / "configs/parenchyma_feasibility_v1.json").read_text(encoding="utf-8"))
            lob = {k: np.asanyarray(nib.as_closest_canonical(nib.load(str(seg / f"{r_}.nii.gz"))).dataobj) > 0 for k, r_ in cfg1["lobes"].items()}
            idx0, _ = M.lobe_index(lob, next(iter(lob.values())).shape)
            box = tuple(slice(s0, s1) for s0, s1 in data["crop"]["box_ras_index"])
            idx0 = idx0[box]
            del lob
            starts = data["start_ijk"]
            c.js("window.__pv.setView('ax'); window.__pv.setLayout(1)")
            # QC pages open with outlines on; the overlay layer holds outlines + highlight, so isolate the highlight
            # (the row click below turns the highlight on again; clearing does not change the display slab)
            c.js("window.__pv.clearOverlays()")
            c.js(f"window.__pv.S.cur = {json.dumps(starts)}; window.__pv.drawAll()")
            nmsg = len(c.js("window.__pv.messages"))
            slab0 = c.js("window.__pv.S.slab")
            hl_bad, hist_bad, orig_bad = [], [], []
            for reg in ORDER:
                tr = c.js(f"(() => {{ const e = document.querySelector('#mtab tr[data-r=\"{reg}\"]'); e.scrollIntoView({{block: 'center'}}); const b = e.getBoundingClientRect(); return [b.left + 20, b.top + b.height / 2]; }})()")
                click(tr[0], tr[1])
                rg = c.js("window.__pv.region()")
                hs = c.js("window.__pv.histShown")
                if rg["region"] != reg or rg["highlight"] != (reg != "lung") or hs["region"] != reg or c.js("document.getElementById('hname').textContent") != data["regions"]["short"][reg]:
                    hist_bad.append((reg, rg, hs))
                if reg != "lung":
                    c.js("window.__pv.drawAll()")
                    am = c.js("window.__pv.ovAlphaB64('ax')")
                    plane = view_plane(lab >> 7, "ax", starts[2])
                    want = np.isin(plane, [LOBES.index(x) + 1 for x in GROUPS[reg]])
                    got = None if am is None else (np.frombuffer(base64.b64decode(am), np.uint8).reshape(plane.shape) > 0)
                    if got is None or not np.array_equal(got, want):
                        hl_bad.append((reg, None if got is None else int((got != want).sum())))
                    o_want = int(np.isin(view_plane(idx0, "ax", starts[2]), [LOBES.index(x) + 1 for x in GROUPS[reg]]).sum())
                    if got is None or int(got.sum()) != o_want:
                        orig_bad.append((reg, None if got is None else int(got.sum()), o_want))
            ok("regions: a real click on each row selects it and shows its histogram", not hist_bad, hist_bad[:3])
            ok("regions: highlight = exactly the region's segmented lobes on the native image (decoded payload)", not hl_bad, hl_bad[:3])
            ok("regions: highlighted pixels on the start image = the ORIGINAL lobe files (independent reorientation)", not orig_bad, orig_bad[:3])
            if slab0:
                ok("regions: a page opening on a slab switches to native images with a message when a region is highlighted",
                   c.js("window.__pv.S.slab") == 0 and len(c.js("window.__pv.messages")) > nmsg, c.js("window.__pv.messages.slice(-2)"))
            click(*centre("#bRegClr"))
            ok("regions: Clear selection -> whole lung, no highlight", c.js("window.__pv.region()") == {"region": "lung", "highlight": False})

            # ---------------- cross-hair alignment (3 views)
            c.js("window.__pv.setLayout(3); window.__pv.setSlab(0, true); window.__pv.clearOverlays()")
            time.sleep(0.4)
            ca = rect(".vp[data-view='ax'] canvas")
            xa = c.js("window.__pv.xform('ax')")
            dpr = c.js("devicePixelRatio")
            pc, pr_ = int(NX * 0.37), int(NY * 0.58)
            sx = ca[0] + (xa["x0"] + (pc + 0.5) * xa["dx"] * xa["s"]) / dpr
            sy = ca[1] + (xa["y0"] + (pr_ + 0.5) * xa["dy"] * xa["s"]) / dpr
            click(sx, sy)
            cur = c.js("window.__pv.S.cur")
            want_ijk = [NX - 1 - pc, NY - 1 - pr_, starts[2]]
            ok("cross-hair: a click on the axial view sets the shared position to the clicked voxel", cur == want_ijk, [cur, want_ijk])
            i, j, k = cur
            exp_pix = {"ax": (NX - 1 - i, NY - 1 - j), "co": (NX - 1 - i, NZ - 1 - k), "sa": (NY - 1 - j, NZ - 1 - k)}
            bad = []
            for v in ("ax", "co", "sa"):
                cs = c.js(f"window.__pv.crossScreen('{v}')")
                cr = rect(f".vp[data-view='{v}'] canvas")
                T = c.js(f"window.__pv.xform('{v}')")
                ex = cr[0] + (T["x0"] + (exp_pix[v][0] + 0.5) * T["dx"] * T["s"]) / dpr
                ey = cr[1] + (T["y0"] + (exp_pix[v][1] + 0.5) * T["dy"] * T["s"]) / dpr
                if cs is None or abs(cs[0] - ex) > 0.51 or abs(cs[1] - ey) > 0.51:
                    bad.append((v, cs, [ex, ey]))
            ok("cross-hair: all three views cross at the same voxel (screen position from the geometry, +-0.5 px)", not bad, bad)
            cs = c.js("window.__pv.crossScreen('co')")
            mouse("mouseMoved", cs[0], cs[1])
            time.sleep(0.1)
            stt = c.js("document.getElementById('status').textContent")
            ok("cross-hair: the HU read under the coronal cross-hair = the decoded HU of that voxel", stt.startswith(f"HU {int(hu[i, j, k])} "), [stt[:60], int(hu[i, j, k])])
            click(*centre("#bCross"))
            ok("cross-hair: button turns it off in every view", c.js("[window.__pv.S.cross, window.__pv.crossScreen('ax'), window.__pv.crossScreen('co')]") == [False, None, None])
            c.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'x'}))")
            ok("cross-hair: key X turns it on again", c.js("window.__pv.S.cross") is True)

            # ---------------- window drag
            c.js("window.__pv.setLayout(1); window.__pv.setView('ax'); window.__pv.setWL(-600, 1500)")
            time.sleep(0.3)
            cx, cy = centre(".vp canvas")
            drag(cx, cy, cx + 50, cy + 20, "right")
            wl1 = c.js("window.__pv.S.wl")
            ok("window: right-drag 50 px right, 20 px down -> width +200, level +60 (exact)", wl1 == [-540, 1700], wl1)
            ok("window: L / W fields show the values; no preset marked", c.js("[+document.getElementById('wl_l').value, +document.getElementById('wl_w').value, document.getElementById('bw_lung').classList.contains('on')]") == [-540, 1700, False])
            c.js("window.__pv.setWL(-600, 1500)")
            drag(cx, cy, cx - 30, cy - 10, "left", mod=8)
            ok("window: Shift + drag 30 px left, 10 px up -> width -120, level -30", c.js("window.__pv.S.wl") == [-630, 1380], c.js("window.__pv.S.wl"))
            c.js("window.__pv.setWL(-600, 1500)")
            p0 = c.js("window.__pv.S.pan.ax")
            drag(cx, cy, cx + 40, cy + 25, "middle")
            p1 = c.js("window.__pv.S.pan.ax")
            ok("window: middle-drag pans and leaves the window unchanged", abs(p1[0] - p0[0] - 40 * dpr) < 1e-6 and abs(p1[1] - p0[1] - 25 * dpr) < 1e-6 and c.js("window.__pv.S.wl") == [-600, 1500], [p0, p1])
            c.js("window.__pv.fit()")
            click(*centre("#bRoi"))
            drag(cx - 60, cy - 40, cx - 20, cy - 40, "left")
            roi = c.js("window.__pv.roiCircle()")
            drag(cx + 100, cy + 100, cx + 110, cy + 100, "right")
            wl2 = c.js("window.__pv.S.wl")
            p0 = c.js("window.__pv.S.pan.ax")
            drag(cx + 100, cy + 100, cx + 120, cy + 110, "middle")
            p1 = c.js("window.__pv.S.pan.ax")
            ok("window: in ROI mode left-drag draws the circle, right-drag windows, middle-drag pans (no new circle)",
               roi is not None and roi["rmm"] > 0 and wl2 == [-600, 1540] and p1 != p0 and c.js("window.__pv.roiCircle()")["fc"] == roi["fc"], [roi, wl2, p0, p1])
            c.js("window.__pv.roiClear(); window.__pv.roiMode(false); window.__pv.fit(); window.__pv.setWL(-600, 1500)")

            # ---------------- scale bar
            c.js("window.__pv.setCross(false)")
            bad, sbl = [], []
            for v in ("ax", "co", "sa"):
                c.js(f"window.__pv.setView('{v}')")
                for zs in ("fit", "zoom", "oneToOne", "panel", "split"):
                    if zs == "fit":
                        c.js("window.__pv.fit()")
                    elif zs == "zoom":
                        c.js("window.__pv.zoomBtn(1.25); window.__pv.zoomBtn(1.25); window.__pv.zoomBtn(1.25)")
                    elif zs == "oneToOne":
                        c.js("window.__pv.oneToOne()")
                    elif zs == "panel":
                        c.js("window.__pv.fit(); window.__pv.togglePanel()")
                    else:
                        c.js("window.__pv.togglePanel(); window.__pv.setSplit(52)")
                    time.sleep(0.35)
                    c.js("window.__pv.drawAll()")
                    sb = c.js(f"window.__pv.scaleBar('{v}')")
                    cvs = c.js("(() => { const c = document.querySelector('.vp canvas'); return [c.width, c.height]; })()")
                    zoom = c.js(f"window.__pv.S.zoom['{v}']")
                    cols, rws, dx, dy = dims_of[v]
                    s_ind = min(cvs[0] / (cols * dx), cvs[1] / (rws * dy)) * zoom
                    yy = int(round(sb["y"]))
                    grab = f"(() => {{ const c = document.querySelector('.vp canvas'); return Array.from(c.getContext('2d').getImageData(0, {yy}, c.width, 1).data); }})()"
                    with_bar = np.asarray(c.js(grab), np.int32).reshape(-1, 4)[:, :3]
                    c.js("window.__pv.setScaleBar(false)")
                    no_bar = np.asarray(c.js(grab), np.int32).reshape(-1, 4)[:, :3]
                    c.js("window.__pv.setScaleBar(true)")
                    chg = np.where((with_bar != no_bar).any(1))[0]          # pixels the bar changes on its own row (halo + bar + end ticks)
                    span = (chg.max() - chg.min() + 1 - 2.5) if chg.size else 0   # minus the end ticks' line width (2.5 device px)
                    sbl.append({"view": v, "state": zs, "mm": sb["mm"], "px": round(sb["px_device"], 2), "drawn_px": int(span), "px_per_mm_here": round(s_ind, 5)})
                    if abs(sb["px_per_mm_device"] - s_ind) > 1e-6 * s_ind or abs(sb["px_device"] - sb["mm"] * s_ind) > 1e-6 * s_ind or abs(span - sb["px_device"]) > 3:
                        bad.append(sbl[-1])
            c.js("window.__pv.setSplit(67); window.__pv.setView('ax'); window.__pv.fit(); window.__pv.setCross(true)")
            R["metrics"]["scale_bar"] = sbl
            ok("scale bar: 3 views x fit / zoom / 1:1 / panel hidden / divider moved: length = mm x px per mm recomputed here; drawn bar +-3 px", not bad, bad[:3])

            # ---------------- ROI location
            k = starts[2]
            pl = view_plane(lab >> 7, "ax", k)
            hp = view_plane(hu, "ax", k)
            cases_ = []
            inner = None
            for ln in ("RLL", "LLL", "RUL", "LUL"):
                msk = pl == LOBES.index(ln) + 1
                if msk.sum() > 500:
                    dt = ndimage.distance_transform_edt(msk)
                    r0, c0 = np.unravel_index(np.argmax(dt), dt.shape)
                    if dt[r0, c0] * sp[0] > 8:
                        inner = (ln, c0, r0, min(5.0, dt[r0, c0] * sp[0] * 0.6))
                        break
            if inner:
                cases_.append(("inside one lobe", inner[1], inner[2], inner[3]))
            bd = np.zeros_like(pl, bool)
            bd[:, 1:] |= (pl[:, 1:] != pl[:, :-1]) & (pl[:, 1:] > 0) & (pl[:, :-1] > 0)
            if bd.any():
                rr, cc = np.argwhere(bd)[len(np.argwhere(bd)) // 2]
                cases_.append(("across a lobe boundary", cc, rr, 8.0))
            ed = np.zeros_like(pl, bool)
            ed[:, 1:] |= (pl[:, 1:] > 0) != (pl[:, :-1] > 0)
            rr, cc = np.argwhere(ed)[len(np.argwhere(ed)) // 3]
            cases_.append(("across the lung edge", cc, rr, 6.0))
            bad = []
            for name, c0, r0, rmm in cases_:
                z = c.js(f"window.__pv.roiSet('ax', {k}, {c0 + 0.5}, {r0 + 0.5}, {rmm})")
                ref = roi_reference(hu, lab, aff, "ax", k, c0 + 0.5, r0 + 0.5, rmm, data["roi"]["padding_below_hu"])
                L = z["location"]
                txt = c.js("document.getElementById('roiloc').textContent")
                okk = L["voxels"] == ref["voxels"] and L["padding"] == ref["padding"] and L["outside_lung"] == ref["outside"] and L["lobes"] == ref["lobes"]
                okk = okk and abs(sum(L["pct_lobes"].values()) + L["pct_outside_lung"] + L["pct_padding"] - 100) < 1e-9
                if name == "inside one lobe":
                    okk = okk and len(ref["lobes"]) == 1 and ref["outside"] == 0 and "entirely inside" in txt
                if name == "across a lobe boundary":
                    okk = okk and len(ref["lobes"]) >= 2 and "several lobes" in txt and all(x in txt for x in ref["lobes"])
                if name == "across the lung edge":
                    okk = okk and ref["outside"] > 0 and "outside the segmented lung" in txt
                R["metrics"].setdefault("roi_location", []).append({"case": name, "page": L, "reference": ref, "text": txt})
                if not okk:
                    bad.append((name, L, ref, txt))
            ok(f"ROI location: lobe / outside / padding shares = independent RAS-mm reference ({len(cases_)} circles); text lists several lobes, never one unsupported lobe",
               not bad and len(cases_) == 3, bad[:2])

            # ---------------- CSV export (with the ROI present)
            c.js("document.getElementById('edet').open = true")
            dl = out / "download"
            dl.mkdir(exist_ok=True)
            got_dl = True
            try:
                c.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(dl))
            except Exception as e:
                got_dl = False
                R["metrics"]["download_behavior_error"] = str(e)
            nres0 = c.js("performance.getEntriesByType('resource').length")
            c.js("document.getElementById('bCsv').scrollIntoView()")
            click(*centre("#bCsv"))
            exp_info = c.js("window.__pv.lastExport")
            f = None
            for _ in range(40):
                fs = [p for p in dl.glob("*.csv")]
                if fs:
                    f = fs[0]
                    break
                time.sleep(0.25)
            ok("export: a real click makes a local blob download (no network request)", exp_info and exp_info["scheme"] == "blob" and c.js("performance.getEntriesByType('resource').length") == nres0 == 0, [exp_info, nres0])
            ok("export: the file is written locally with the research-code file name", f is not None and f.name == exp_info["name"], [str(f), exp_info, got_dl])
            txt = f.read_bytes().decode("utf-8-sig") if f else c.js("window.__pv.csvText()")
            rows_ = list(csv.reader(io.StringIO(txt)))
            hdr, body = rows_[0], rows_[1:]
            ok("export: header columns", hdr == ["section", "method", "method_name", "region", "measure", "value", "unit", "definition"], hdr)
            reg_rows = [r for r in body if r[0] == "region"]
            fields = data["export_fields"]
            bad = []
            lut = {(r[1], r[3], r[4]): r for r in reg_rows}
            for m in "ABCD":
                for reg in ORDER:
                    for key, labl, unit, _ in fields:
                        r = lut.get((m, data["regions"]["name"][reg], labl))
                        v = data["measurements"][m][reg][key]
                        if r is None or r[6] != unit or (float(r[5]) if r[5] != "" else None) != (float(v) if v is not None else None):
                            bad.append((m, reg, key, r, v))
            ok(f"export: {len(reg_rows)} regional values = 4 methods x 10 regions x {len(fields)} values, all equal to the page data, with units",
               not bad and len(reg_rows) == 4 * 10 * len(fields), bad[:3])
            roi_rows = [r for r in body if r[0] == "roi"]
            acq = [r for r in body if r[0] == "acquisition"]
            ok("export: ROI values and location included when a circle exists", len(roi_rows) >= 20 and any(r[4].startswith("location_share") for r in roi_rows), len(roi_rows))
            ok("export: scan information rows = the page's scan information", [r[4] for r in acq] == [x[0] for x in data["scan_info"]], [r[4] for r in acq][:5])
            ok("export: research code present; no scan id, file name, image or encoded data", (["case", "", "", "", "research_code", code, "", ] == body[0][:7])
               and case not in txt and ".nii" not in txt and "valid_" not in txt and "data:" not in txt and len(txt) < 400000 and max(len(x) for r in rows_ for x in r) < 1000,
               [body[0][:6], len(txt)])
            no_roi = c.js("(() => { window.__pv.roiClear(); return window.__pv.csvText(); })()")
            ok("export: no ROI rows when no circle is drawn", ",roi," not in no_roi and "\r\nroi," not in no_roi)
            c.js("window.__pv.roiMode(false); document.getElementById('edet').open = false")
            R["metrics"]["export"] = {"rows": len(body), "region_rows": len(reg_rows), "roi_rows": len(roi_rows), "bytes": len(txt.encode('utf-8'))}

            # ---------------- Display selector (native / averages / MIP / MinIP)
            bad = []
            for val, want in (("0:mean", (0, "mean")), ("2.5:mean", (2.5, "mean")), ("3:mean", (3, "mean")), ("5:mean", (5, "mean")), ("10:mip", (10, "mip")), ("10:minip", (10, "minip"))):
                c.js(f"(() => {{ const s = document.getElementById('dsel'); s.value = '{val}'; s.dispatchEvent(new Event('change')); }})()")
                pj = c.js("window.__pv.projection()")
                badge = c.js("window.__pv.displayBadge('ax')")
                if (pj["slab"], pj["proj"]) != want:
                    bad.append((val, pj))
                if want[1] in ("mip", "minip"):
                    P = c.js("window.__pv.slabPlan('ax')")
                    vals = np.frombuffer(base64.b64decode(c.js("window.__pv.planeB64('ax')", 120)), np.int16)
                    st_ = np.stack([view_plane(hu, "ax", kk) for kk in range(P["k0"], P["k1"] + 1)])
                    ref = st_.max(0) if want[1] == "mip" else st_.min(0)
                    if not np.array_equal(vals.reshape(ref.shape), ref) or ({"mip": "MIP 10 mm", "minip": "MinIP 10 mm"}[want[1]] not in badge):
                        bad.append((val, badge))
            ok("display: the Display selector sets Native / Average 2.5 / 3 / 5 / MIP 10 / MinIP 10; MIP and MinIP = numpy max / min of the decoded HU", not bad, bad)
            c.js("window.__pv.resetDisplay()")

            # ---------------- divider and text size
            c.js("window.__pv.setView('ax'); window.__pv.fit()")
            time.sleep(0.3)
            sr = rect("#split")
            appw = c.js("document.getElementById('app').getBoundingClientRect().width")
            s0 = c.js("window.__pv.split()")
            drag(sr[0] + 4, sr[1] + sr[3] / 2, sr[0] + 4 - 250, sr[1] + sr[3] / 2, "left")
            time.sleep(0.4)
            s1 = c.js("window.__pv.split()")
            g = c.js("""(() => { const v = document.getElementById('vwrap').getBoundingClientRect(), p = document.getElementById('panel').getBoundingClientRect(), cv = document.querySelector('.vp canvas'), r = cv.getBoundingClientRect();
              const T = window.__pv.xform(window.__pv.S.view); return {vw: v.width, pw: p.width, buf: [cv.width, cv.height], css: [r.width * devicePixelRatio, r.height * devicePixelRatio], T: [T.w, T.h, T.cw, T.ch], zoom: window.__pv.S.zoom.ax}; })()""")
            ok("panel: dragging the divider 250 px left changes the split accordingly",
               abs(s1 - (s0 - 100 * 250 / appw)) < 0.6, [s0, s1])
            ok("panel: after the drag the canvas follows its box and the image stays fitted",
               abs(g["buf"][0] - g["css"][0]) <= 1 and abs(g["buf"][1] - g["css"][1]) <= 1 and g["zoom"] == 1 and (abs(g["T"][0] - g["T"][2]) <= 1 or abs(g["T"][1] - g["T"][3]) <= 1), g)
            sr = rect("#split")
            drag(sr[0] + 4, sr[1] + sr[3] / 2, appw - 20, sr[1] + sr[3] / 2, "left")
            time.sleep(0.3)
            ok("panel: dragging to the far right stops with the panel at 300 px or more", c.js("document.getElementById('panel').getBoundingClientRect().width") >= 299.5,
               c.js("document.getElementById('panel').getBoundingClientRect().width"))
            sr = rect("#split")
            mouse("mouseMoved", sr[0] + 4, sr[1] + sr[3] / 2)
            mouse("mousePressed", sr[0] + 4, sr[1] + sr[3] / 2, "left", 1, 0, 1)
            mouse("mouseReleased", sr[0] + 4, sr[1] + sr[3] / 2, "left", 0, 0, 1)
            mouse("mousePressed", sr[0] + 4, sr[1] + sr[3] / 2, "left", 1, 0, 2)
            mouse("mouseReleased", sr[0] + 4, sr[1] + sr[3] / 2, "left", 0, 0, 2)
            time.sleep(0.4)
            ok("panel: double-click on the divider restores 67 %", abs(c.js("window.__pv.split()") - 67) < 1e-6, c.js("window.__pv.split()"))
            fs0 = c.js("parseFloat(getComputedStyle(document.querySelector('#headline .big')).fontSize)")
            c.js("document.getElementById('panel').scrollTop = 0")
            time.sleep(0.2)
            for _ in range(3):
                click(*centre("#tzUp"))
            tz = c.js("window.__pv.textSize()")
            fs1 = c.js("parseFloat(getComputedStyle(document.querySelector('#headline .big')).fontSize)")
            ok("text size: A+ three times -> 130 %, panel text scales", abs(tz - 1.3) < 1e-9 and abs(fs1 / fs0 - 1.3) < 0.02 and c.js("document.getElementById('tzVal').textContent") == "130 %", [tz, fs0, fs1])
            for _ in range(8):
                click(*centre("#tzDown"))
            ok("text size: A- stops at 80 %", abs(c.js("window.__pv.textSize()") - 0.8) < 1e-9 and c.js("document.getElementById('tzDown').disabled") is True)
            c.js("window.__pv.setTextSize(1)")
            c.js("window.__pv.setSplit(67)")

            # ---------------- full screen, zoom, keyboard
            c.js("window.__pv.setView('ax'); window.__pv.fit(); window.__pv.zoomBtn(1.25)")
            z0 = c.js("window.__pv.S.zoom.ax")
            click(*centre("#bFull"))
            time.sleep(0.8)
            fs = c.js("""(() => { const v = document.getElementById('vwrap').getBoundingClientRect(), cv = document.querySelector('.vp canvas'), r = cv.getBoundingClientRect();
              return {w: v.width / innerWidth, h: v.height / innerHeight, exit: document.getElementById('bExit').offsetParent !== null, zoom: window.__pv.S.zoom.ax, buf: [cv.width, Math.round(r.width * devicePixelRatio)]}; })()""")
            ok("screen: full screen covers the window, shows Exit, keeps the zoom, canvas follows", fs["w"] > 0.98 and fs["h"] > 0.98 and fs["exit"] and fs["zoom"] == z0 and abs(fs["buf"][0] - fs["buf"][1]) <= 1, fs)
            click(*centre("#bExit"))
            time.sleep(0.8)
            ok("screen: Exit restores the layout (67 %)", abs(c.js("document.getElementById('vwrap').getBoundingClientRect().width / document.getElementById('app').getBoundingClientRect().width") - 0.67) < 0.01)
            click(*centre("#bZin"))
            z1 = c.js("window.__pv.S.zoom.ax")
            click(*centre("#bFit"))
            ok("screen: + and Fit buttons", z1 > z0 and c.js("window.__pv.S.zoom.ax") == 1, [z0, z1])
            mouse("mouseMoved", *centre(".vp canvas"))
            c.call("Input.dispatchKeyEvent", type="keyDown", key="-", code="Minus", windowsVirtualKeyCode=189, modifiers=2)
            c.call("Input.dispatchKeyEvent", type="keyUp", key="-", code="Minus", windowsVirtualKeyCode=189, modifiers=2)
            time.sleep(0.2)
            ok("keyboard: Ctrl + minus (browser zoom) does not zoom the image", c.js("window.__pv.S.zoom.ax") == 1, c.js("window.__pv.S.zoom.ax"))
            c.call("Input.dispatchKeyEvent", type="keyDown", key="-", code="Minus", windowsVirtualKeyCode=189)
            c.call("Input.dispatchKeyEvent", type="keyUp", key="-", code="Minus", windowsVirtualKeyCode=189)
            time.sleep(0.2)
            ok("keyboard: minus alone zooms out (x 0.8)", abs(c.js("window.__pv.S.zoom.ax") - 0.8) < 1e-9, c.js("window.__pv.S.zoom.ax"))
            c.js("window.__pv.fit()")

            # ---------------- clear all overlays
            c.js("window.__pv.setSlab(0, true); window.__pv.setOverlay('below950', true); window.__pv.setOverlay('vessels', true); window.__pv.selectRegion('upper')")
            on_ = c.js("[window.__pv.ovAlphaB64('ax') !== null, document.getElementById('bClear').disabled]")
            click(*centre("#bClear"))
            ok("overlays: Clear all overlays hides every outline, the -950 overlay and the highlight in one click",
               on_ == [True, False] and c.js("window.__pv.ovAlphaB64('ax')") is None and not any(c.js("Object.values(window.__pv.S.ov)")) and c.js("window.__pv.region().highlight") is False, on_)
            click(*centre("#bOv"))
            pop = rect("#ovwrap")
            vw = rect("#vwrap")
            ok("overlays: the outline chooser opens inside the viewer", c.js("document.getElementById('ovpop').open") and pop[0] >= vw[0] - 0.5 and pop[0] + pop[2] <= vw[0] + vw[2] + 0.5, [pop, vw])
            click(10, 10)
            ok("overlays: a click elsewhere closes the chooser", c.js("document.getElementById('ovpop').open") is False)
            c.js("window.__pv.clearRegion(); window.__pv.resetDisplay()")
            if c.js("window.__pv.defaults().slab") == 0:
                for kk, on in ((o[0], o[4]) for o in data["overlays"]):
                    c.js(f"window.__pv.setOverlay('{kk}', {str(bool(on)).lower()})")
            ok("integrity: panel numbers and embedded data identical after all interactions", c.js(SNAP) == snap0)
            ok("no page error", c.js("window.__pv.err") is None)

        if a.part in ("all", "responsive"):
            c.js("localStorage.clear()")   # text size and divider are remembered by the page; start each size from the defaults
            lay = []
            for W_, H_, dpr_, what in SIZES:
                c.call("Emulation.setDeviceMetricsOverride", width=W_, height=H_, deviceScaleFactor=dpr_, mobile=False)
                c.call("Page.reload", ignoreCache=False)
                time.sleep(1.0)
                wait(c, PV_READY, 900)
                time.sleep(0.4)
                g = c.js("""(() => {
                  const R = e => { const b = e.getBoundingClientRect(); return {l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height}; };
                  const W = innerWidth, H = innerHeight, de = document.documentElement;
                  for (const d of document.querySelectorAll('#panel details')) d.open = true;
                  const vw = R(document.getElementById('vwrap')), pn = R(document.getElementById('panel')), pe = document.getElementById('panel');
                  const ctl = [...document.querySelectorAll('#tb button, #tb select, #tb input, #tb summary')].filter(e => e.offsetParent !== null && getComputedStyle(e).display !== 'none').map(e => [e.id || e.tagName, R(e)]);
                  const outside = ctl.filter(([n, b]) => b.l < vw.l - 0.5 || b.r > vw.r + 0.5 || b.t < 0 || b.b > H + 0.5).map(x => x[0]);
                  const ov = []; for (let i = 0; i < ctl.length; i++) for (let j = i + 1; j < ctl.length; j++){ const a = ctl[i][1], b = ctl[j][1];
                    const ix = Math.min(a.r, b.r) - Math.max(a.l, b.l), iy = Math.min(a.b, b.b) - Math.max(a.t, b.t); if (ix > 1 && iy > 1) ov.push([ctl[i][0], ctl[j][0]]); }
                  const clip = [...pe.querySelectorAll('.tw, table, .head, .msel, .crit, .ptools, h2')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => (e.id || e.className || e.tagName) + ':' + e.scrollWidth + '>' + e.clientWidth);
                  const T = window.__pv.xform(window.__pv.S.view);
                  const sn = R(document.getElementById('snum')), sl = R(document.getElementById('slice')), big = R(document.querySelector('#headline .big'));
                  const res = {W, H, dpr: devicePixelRatio, page_overflow_x: Math.max(de.scrollWidth, document.body.scrollWidth) - W, page_overflow_y: Math.max(de.scrollHeight, document.body.scrollHeight) - H,
                    panel_right: pn.r - W, panel_bottom: pn.b - H, panel_w: pn.w, panel_overflow_x: pe.scrollWidth - pe.clientWidth, ct_frac: vw.w / W, views_h_frac: R(document.getElementById('views')).h / H,
                    toolbar_h: R(document.getElementById('tb')).h, controls: ctl.length, outside, overlap: ov, clipped: clip, zoom: window.__pv.S.zoom[window.__pv.S.view],
                    fitted: Math.abs(T.w - T.cw) <= 1 || Math.abs(T.h - T.ch) <= 1, img_css: [T.w / devicePixelRatio, T.h / devicePixelRatio],
                    slider_ok: sl.w >= 60 && sl.b <= H + 0.5 && sl.r <= vw.r + 0.5, snum_ok: sn.w > 0 && sn.r <= vw.r + 0.5 && sn.b <= H + 0.5, snum_px: parseFloat(getComputedStyle(document.getElementById('snum')).fontSize),
                    headline_visible: big.t >= 0 && big.b <= H && big.r <= W, top_overflow: document.getElementById('top').scrollWidth - document.getElementById('top').clientWidth};
                  for (const d of document.querySelectorAll('#panel details')) d.open = ['hdet'].includes(d.id);
                  return res; })()""")
                g["size"] = what
                lay.append(g)
                tag = f"{what} (CSS {W_}x{H_} @ {dpr_:g})"
                pan_min = g["panel_w"] <= 300.5
                ok(f"layout {tag}: no horizontal page overflow; panel inside the window", g["page_overflow_x"] <= 0 and g["page_overflow_y"] <= 0 and g["panel_right"] <= 0.5 and g["panel_bottom"] <= 0.5 and g["top_overflow"] <= 0, g)
                ok(f"layout {tag}: {g['controls']} toolbar controls inside the viewer, none overlapping", not g["outside"] and not g["overlap"], [g["outside"], g["overlap"][:4]])
                ok(f"layout {tag}: no panel table or section clipped (all sections open)", not g["clipped"] and g["panel_overflow_x"] <= 1, g["clipped"][:4])
                ok(f"layout {tag}: image {100 * g['ct_frac']:.1f} % of the width (65-70 %, or panel at its 300 px minimum)", (0.65 - 1e-3 <= g["ct_frac"] <= 0.70 + 1e-3) or pan_min, [g["ct_frac"], g["panel_w"]])
                ok(f"layout {tag}: image fitted on load; slider and image number visible; headline visible", g["zoom"] == 1 and g["fitted"] and g["slider_ok"] and g["snum_ok"] and g["snum_px"] >= 16 and g["headline_visible"], g)
            R["metrics"]["layout"] = lay
    finally:
        b.close()
    R["passed"] = sum(x["pass"] for x in R["checks"])
    R["failed"] = sum(not x["pass"] for x in R["checks"])
    (out / "result.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    print(f"{R['passed']} passed, {R['failed']} failed -> {out.relative_to(ROOT)}")
    return 0 if R["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
