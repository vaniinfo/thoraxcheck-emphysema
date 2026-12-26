"""Numerical and interaction tests of the circular ROI tool (v1.13; v1.15 adds the location shares) (scripts/parenchyma_viewer_assets.py), in a headless browser.

Part 1 - synthetic page (no patient data): an anisotropic volume (0.7 x 0.9 x 2.5 mm) with padding voxels and label bits is
written as a v1.13 page with page_html(). ROIs are set in all three views and the in-page statistics are compared with an
INDEPENDENT reference: voxel centres in RAS mm from the page affine, distance to the ROI centre in the image plane, numpy statistics.
Also: roiCore on fractional HU values vs numpy, padding exclusion, method-mask column, empty / one-voxel ROIs.
Part 2 - real pages (optional, --pages): ROI drawn with real mouse events (draw, move, resize, clear, exit), the yellow outline is
found on the canvas after zoom, pan, panel collapse and full-screen / restore, native switch on entering ROI mode, and the panel
numbers (headline, lobar table, comparison, histogram note and the embedded data) are byte-identical before and after.
Writes runs/test_logs/parenchyma_roi_<time>.json. Exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import build_parenchyma_viewer as BV  # noqa: E402
from test_canvas_viewer import Browser  # noqa: E402

LOBES = ["RUL", "RML", "RLL", "LUL", "LLL"]
BIT = {"E": 1, "L": 2, "R": 4, "W": 8, "Ar": 16, "V": 32, "M": 64}
METHOD_BITS = {"A": 0, "B": 1 | 2 | 4, "C": 2 | 8 | 16 | 32 | 64, "D": 127}


def synthetic():
    nx, ny, nz = 48, 40, 24
    sp = (0.7, 0.9, 2.5)
    i, j, k = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing="ij")
    hu = (-1000 + (i * 37 + j * 53 + k * 71) % 1300).astype(np.int16)           # -1000..+299, all values used
    hu[(i < 6) & (j < 8)] = -2048                                               # padding block (one corner, every image)
    hu[(i > 40) & (j > 34)] = -1600                                             # a second padding code
    lobe = np.zeros_like(hu, dtype=np.uint16)
    inside = ((i - 24) / 18.0) ** 2 + ((j - 20) / 15.0) ** 2 + ((k - 12) / 11.0) ** 2 < 1
    lobe[inside] = 1 + ((i[inside] // 10) % 5)
    code = np.zeros_like(lobe)
    code[inside & ((i + j) % 7 == 0)] |= BIT["Ar"]
    code[inside & ((j + k) % 9 == 0)] |= BIT["V"]
    code[inside & ((i * k) % 11 == 0)] |= BIT["L"]
    code[inside & ((i + 2 * j + k) % 13 == 0)] |= BIT["E"]
    lab = (lobe << 7) | code
    aff = np.diag([sp[0], sp[1], sp[2], 1.0])
    aff[:3, 3] = [-12.0, 30.5, -77.25]
    return hu, lab, aff, sp


def fake_data(hu, lab, aff, sp) -> dict:
    meas = {m: {r: {"volume_ml": 1.0, "laa950": 1.0, "lav950_ml": 1.0, "perc15_hu": -900, "mean_hu": -800, "median_hu": -820, "segmented_volume_ml": 2.0,
                    "removed_ml": 1.0, "erosion_ml": 0.25, "airway_ml": 0.25, "vessel_ml": 0.25, "mediastinal_ml": 0.25} for r in ["lung"] + LOBES} for m in "ABCD"}
    edges = list(range(-1100, 201, 10))
    hist = {m: {r: {"counts": [1] * (len(edges) - 1), "below_first_edge": 0, "above_last_edge": 0} for r in ["lung"] + LOBES} for m in "ABCD"}
    return {"code": "SYN-1", "mode": "qc", "dims": list(hu.shape), "spacing_mm": list(sp), "affine_ras": aff.tolist(), "start_ijk": [24, 20, 12],
            "lobes": LOBES, "default_method": "B", "method_short": BV.METHOD_SHORT, "method_definition": BV.METHOD_DEF_V113, "measurements": meas,
            "histograms": hist, "hist_edges": edges, "criterion": {"value_pct": 15.0},
            "overlays": [[k, l_, c, g, q] for k, l_, c, g, _, q in BV.OVERLAYS], "removed_rows": BV.REMOVED_ROWS, "run_id": "synthetic", "build": "synthetic",
            "crop": {"mode": "full"}, "method_name": BV.METHOD_NAME, "roi": BV.ROI_SPEC}


def fake_data_v115(hu, lab, aff, sp) -> dict:
    """v1.15 adds the ten regions, the export fields and the scan information (placeholder values; the ROI does not use them)."""
    d = fake_data(hu, lab, aff, sp)
    row = {k: 1.0 for k, *_ in BV.EXPORT_FIELDS}
    d["measurements"] = {m: {r: dict(row) for r in BV.REGIONS} for m in "ABCD"}
    d["histograms"] = {m: {r: d["histograms"]["A"]["lung"] for r in BV.REGIONS} for m in "ABCD"}
    d["regions"] = {"order": BV.REGIONS, "short": BV.REGION_SHORT, "name": BV.REGION_NAME, "lobes": {r: list(v) for r, v in BV.REGION_LOBES.items()},
                    "note": BV.REGION_NOTE, "highlight_colour": BV.HIGHLIGHT_COLOUR}
    d["export_fields"] = BV.EXPORT_FIELDS
    d["scan_info"] = [["Scanner manufacturer", None, "synthetic page"]]
    d["criterion"] = {"value_pct": 15.0, "operator": ">"}
    return d


def plane_axes(view):
    # (column axis, row axis, slice axis, column flipped?, row flipped?) - written from the RAS display convention, not from the JS
    return {"ax": (0, 1, 2), "co": (0, 2, 1), "sa": (1, 2, 0)}[view]


def reference(hu, lab, aff, view, s, fc, fr, rmm, method, pad_below):
    """Independent reference: ROI centre -> continuous voxel coordinates -> RAS mm; voxel centres -> RAS mm; in-plane distance."""
    shape = hu.shape
    ca, ra, sa = plane_axes(view)
    # display: radiological, image column c increases towards patient LEFT (RAS index decreasing) for ax/co, towards POSTERIOR for sa;
    # rows increase towards posterior (ax) / inferior (co, sa). Pixel c spans [c, c+1]; its centre c + 0.5 is voxel index n-1-c.
    cont = np.zeros(3)
    cont[ca] = shape[ca] - 0.5 - fc
    cont[ra] = shape[ra] - 0.5 - fr
    cont[sa] = s
    centre = aff[:3, :3] @ cont + aff[:3, 3]
    sl = [slice(None)] * 3
    sl[sa] = s
    sub_hu, sub_lab = hu[tuple(sl)], lab[tuple(sl)]
    idx = np.indices(shape)[(slice(None),) + tuple(sl)].reshape(3, -1).astype(float)
    ras = (aff[:3, :3] @ idx).T + aff[:3, 3]
    d = ras - centre
    d[:, sa] = 0.0                                        # in-plane distance (the image's own slice)
    sel = (d ** 2).sum(1) <= rmm * rmm
    v, lb = sub_hu.reshape(-1)[sel].astype(float), sub_lab.reshape(-1)[sel]
    pad = v < pad_below
    va, la = v[~pad], lb[~pad]
    inm = ((la >> 7) > 0) & ((la & METHOD_BITS[method]) == 0)
    pix = abs(aff[ca, ca]) * abs(aff[ra, ra])
    lob = la >> 7
    return {"inside": int(sel.sum()), "padding": int(pad.sum()), "all": stats(va, pix), "meth": stats(va[inm], pix),
            "outside": int((lob == 0).sum()), "lobes": {LOBES[q - 1]: int((lob == q).sum()) for q in range(1, 6) if (lob == q).any()}}


def stats(v, pix):
    if v.size == 0:
        return {"n": 0}
    return {"n": int(v.size), "mean": float(v.mean()), "median": float(np.median(v)), "min": float(v.min()), "max": float(v.max()),
            "sd": float(v.std(ddof=1)) if v.size > 1 else None, "perc15": float(np.percentile(v, 15)), "pct_below950": float(100 * (v < -950).mean()),
            "area_mm2": float(v.size * pix)}


def close(a, b, tol=1e-6):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol * max(1.0, abs(b))


def same(js, ref):
    if js.get("n", 0) != ref["n"]:
        return False
    if ref["n"] == 0:
        return True
    return all(close(js[k], ref[k]) for k in ("mean", "median", "min", "max", "sd", "perc15", "pct_below950", "area_mm2"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--pages", nargs="*", default=[], help="real v1.13 pages for the interaction / integrity part")
    ap.add_argument("--port", type=int, default=9341)
    ap.add_argument("--page-version", default="v1.15", choices=["v1.13", "v1.14", "v1.15"], help="page code of the synthetic page")
    a = ap.parse_args()
    out = ROOT / "runs" / "test_logs" / f"parenchyma_roi_{datetime.now():%Y%m%d_%H%M%S}.json"
    R = {"checks": [], "browser": a.browser}
    fails = []

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)
        if not cond:
            fails.append(name)

    # ---------------- part 1: synthetic page
    hu, lab, aff, sp = synthetic()
    hz, lz = hu.transpose(2, 1, 0), lab.transpose(2, 1, 0)
    cb, cm = BV.encode(hz, zdelta=False, shuffle=True)
    lb, lm = BV.encode(lz, zdelta=False, shuffle=True)
    import base64
    data = fake_data_v115(hu, lab, aff, sp) if a.page_version == "v1.15" else fake_data(hu, lab, aff, sp)
    page = BV.page_html("SYN-1", "qc", data, base64.b64encode(cb).decode(), cm, base64.b64encode(lb).decode(), lm, a.page_version)
    syn = ROOT / "runs" / "test_logs" / f"synthetic_roi_page_{a.page_version.replace('.', '')}.html"
    syn.write_text(page, encoding="utf-8")
    b = Browser(a.browser, "sw", syn.as_uri(), a.port)
    try:
        c = b.c
        for _ in range(120):
            if c.js("window.__pv && (window.__pv.ready || !!window.__pv.err)"):
                break
            time.sleep(0.25)
        ok(f"synthetic page loads ({a.page_version})", c.js("window.__pv.ready") is True and c.js("window.__pv.version") == a.page_version, c.js("window.__pv.err"))
        R["browser_version"] = b.version
        rng = np.random.default_rng(20261225)
        pad_below = BV.ROI_SPEC["padding_below_hu"]
        cases = [("ax", 12, 24.0, 20.0, 3.3, "A"), ("ax", 0, 3.0, 4.0, 4.0, "B"), ("co", 20, 24.5, 12.25, 9.0, "C"), ("sa", 24, 20.0, 12.0, 6.5, "D"),
                 ("ax", 5, 47.9, 39.9, 2.0, "A"), ("co", 0, 0.1, 23.9, 7.5, "B"), ("sa", 47, 39.0, 0.5, 10.0, "C"), ("ax", 12, 10.5, 10.5, 0.3, "A")]
        for v in ("ax", "co", "sa"):
            for _ in range(6):
                ca, ra, sa = plane_axes(v)
                cases.append((v, int(rng.integers(0, hu.shape[sa])), float(rng.uniform(0, hu.shape[ca])), float(rng.uniform(0, hu.shape[ra])),
                              float(rng.uniform(0.4, 14)), "ABCD"[int(rng.integers(0, 4))]))
        bad = []
        for v, s, fc, fr, rmm, m in cases:
            c.js(f"window.__pv.setMethod('{m}')")
            z = c.js(f"window.__pv.roiSet('{v}', {s}, {fc}, {fr}, {rmm})")
            ref = reference(hu, lab, aff, v, s, fc, fr, rmm, m, pad_below)
            good = (z["voxels_inside"] == ref["inside"] and z["padding_excluded"] == ref["padding"] and same(z["all_valid"], ref["all"]) and same(z["in_method"], ref["meth"]))
            if a.page_version == "v1.15":   # location shares (v1.15): lobes, outside the segmented lung, padding
                L = z["location"]
                good = good and L["lobes"] == ref["lobes"] and L["outside_lung"] == ref["outside"] and L["padding"] == ref["padding"] and L["voxels"] == ref["inside"]
            if not good:
                bad.append({"case": [v, s, fc, fr, rmm, m], "page": {k: z[k] for k in ("voxels_inside", "padding_excluded")}, "ref": {"inside": ref["inside"], "padding": ref["padding"]},
                            "page_all": z["all_valid"], "ref_all": ref["all"]})
        ok(f"ROI statistics equal the independent RAS-mm reference ({len(cases)} ROIs, all 3 views, anisotropic 0.7 x 0.9 x 2.5 mm, both columns)", not bad, json.dumps(bad[:2]) if bad else None)
        z = c.js("window.__pv.roiSet('ax', 3, 45.0, 36.0, 1.5)")   # voxel i 2.5, j 3.5: inside the -2048 block after the radiological flip
        ok("padding excluded and counted (ROI fully on padding: 0 valid voxels)", z["all_valid"]["n"] == 0 and z["padding_excluded"] == z["voxels_inside"] > 0, f"{z['padding_excluded']} of {z['voxels_inside']}")
        z = c.js("window.__pv.roiSet('ax', 12, 24.5, 20.5, 0.3)")
        ok("one-voxel ROI: SD shown as not defined", z["all_valid"]["n"] == 1 and z["all_valid"]["sd"] is None, json.dumps(z["all_valid"]))
        z = c.js("window.__pv.roiSet('co', 10, 24.0, 12.0, 5.0)")
        ok("physical area = voxels x pixel area (0.7 x 2.5 mm in coronal)", close(z["all_valid"]["area_mm2"], z["all_valid"]["n"] * 0.7 * 2.5) and close(z["pixel_mm"][0], 0.7) and close(z["pixel_mm"][1], 2.5),
           f"{z['all_valid']['n']} voxels, {z['all_valid']['area_mm2']:.3f} mm2")
        # fractional HU values: the core statistic on real numbers
        fr_bad = []
        for n in (1, 2, 3, 4, 7, 10, 101, 1000):
            vals = np.round(rng.normal(-900, 60, n), 3)
            vals[: max(1, n // 5)] = -950.0                  # exactly -950: not below
            if n > 3:
                vals[1] = -950.0005                            # just below
            js = c.js("window.__pv.roiCore(" + json.dumps(vals.tolist()) + ")")
            ref = stats(vals, 1.0)
            ref.pop("area_mm2")
            if not all(close(js[k], ref[k], 1e-9) for k in ("mean", "median", "min", "max", "sd", "perc15", "pct_below950")) or js["n"] != n:
                fr_bad.append({"n": n, "js": js, "ref": ref})
        ok("fractional HU: mean, median, min, max, SD, Perc15, % strictly below -950 equal numpy (n = 1 to 1000)", not fr_bad, json.dumps(fr_bad[:1]) if fr_bad else None)
        ok("empty ROI statistics are empty", c.js("window.__pv.roiCore([]).n") == 0)
        c.js("window.__pv.roiClear()")
        ok("Clear ROI removes the ROI", c.js("window.__pv.roiCircle()") is None)
    finally:
        b.close()

    # ---------------- part 2: real pages, interaction and integrity
    for i, pg in enumerate(a.pages):
        p = Path(pg) if Path(pg).is_absolute() else ROOT / pg
        b = Browser(a.browser, "sw", p.as_uri(), a.port + 1 + i)
        tag = p.stem
        try:
            c = b.c
            for _ in range(600):
                if c.js("window.__pv && (window.__pv.ready || !!window.__pv.err)"):
                    break
                time.sleep(0.5)
            ok(f"{tag}: page ready", c.js("window.__pv.ready") is True, c.js("window.__pv.err"))
            snap_js = ("(() => ({head: document.getElementById('headline').innerHTML, mtab: document.getElementById('mtab').innerHTML, cmp: document.getElementById('cmp').innerHTML,"
                       " removed: document.getElementById('removed').innerHTML, crit: document.getElementById('crit').innerHTML, data: document.getElementById('pvdata').textContent,"
                       " hist: ['A','B','C','D'].map(m => window.__pv.histShareBelow950(m, 'lung'))}))()")
            before = c.js(snap_js)
            mode = c.js("window.__pv.defaults().mode")
            c.js("window.__pv.setView('ax')")
            time.sleep(0.3)
            slab0 = c.js("window.__pv.S.slab")
            c.js("document.getElementById('bRoi').click()")
            time.sleep(0.3)
            ok(f"{tag}: Measure ROI switches to native images" + (" (clinical page opened on 2.5 mm)" if mode == "clinical" else ""), c.js("window.__pv.S.slab") == 0
               and (slab0 == 0 or any("native" in m for m in c.js("window.__pv.messages"))), f"slab {slab0} -> {c.js('window.__pv.S.slab')}")
            rect = c.js("(() => { const r = document.querySelector('.vp canvas').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
            cx, cy = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2

            def drag(x0, y0, x1, y1, mod=0, button="left"):
                bits = {"left": 1, "middle": 4}[button]
                c.call("Input.dispatchMouseEvent", type="mousePressed", x=x0, y=y0, button=button, buttons=bits, clickCount=1, modifiers=mod)
                for t in range(1, 9):
                    c.call("Input.dispatchMouseEvent", type="mouseMoved", x=x0 + (x1 - x0) * t / 8, y=y0 + (y1 - y0) * t / 8, button=button, buttons=bits, modifiers=mod)
                c.call("Input.dispatchMouseEvent", type="mouseReleased", x=x1, y=y1, button=button, buttons=0, clickCount=1, modifiers=mod)
                time.sleep(0.25)
            drag(cx - 60, cy, cx - 20, cy)                     # draw: centre (cx-60, cy), radius 40 CSS px
            z1 = c.js("window.__pv.roiStats()")
            sc1 = c.js("window.__pv.roiScreen('ax')")
            ok(f"{tag}: drawing with the mouse creates a circle and statistics", z1 is not None and z1["all_valid"]["n"] > 0 and abs(sc1["r"] - 40) < 1.5, f"r {sc1 and round(sc1['r'], 1)} px, {z1 and z1['all_valid']['n']} voxels")
            drag(cx - 60, cy, cx - 30, cy + 20)                 # move from inside
            sc2 = c.js("window.__pv.roiScreen('ax')")
            ok(f"{tag}: dragging inside moves the circle (radius kept)", abs(sc2["x"] - sc1["x"] - 30) < 1.5 and abs(sc2["y"] - sc1["y"] - 20) < 1.5 and abs(sc2["r"] - sc1["r"]) < 0.01,
               f"moved {sc2['x'] - sc1['x']:.1f}, {sc2['y'] - sc1['y']:.1f} px")
            drag(sc2["x"] + sc2["r"], sc2["y"], sc2["x"] + sc2["r"] + 25, sc2["y"])    # resize at the right handle
            sc3 = c.js("window.__pv.roiScreen('ax')")
            ok(f"{tag}: dragging the edge handle resizes (centre kept)", abs(sc3["r"] - sc2["r"] - 25) < 1.5 and abs(sc3["x"] - sc2["x"]) < 0.01, f"r {sc2['r']:.1f} -> {sc3['r']:.1f} px")
            z3 = c.js("window.__pv.roiStats()")
            circ = c.js("window.__pv.roiCircle()")
            ref_set = c.js(f"window.__pv.roiSet('ax', {circ['s']}, {circ['fc']}, {circ['fr']}, {circ['rmm']})")
            ok(f"{tag}: mouse-drawn statistics equal the programmatic ROI with the same circle", json.dumps(ref_set["all_valid"]) == json.dumps(z3["all_valid"]))

            def yellow_on_rim():
                return c.js("""(() => { const sc = window.__pv.roiScreen('ax'), cv = document.querySelector('.vp canvas'), r = cv.getBoundingClientRect(), d = window.devicePixelRatio||1;
                  const ctx = cv.getContext('2d'); let hit = 0;
                  for (let t=0; t<16; t++){ const a = t*Math.PI/8, x = Math.round((sc.x + sc.r*Math.cos(a) - r.left)*d), y = Math.round((sc.y + sc.r*Math.sin(a) - r.top)*d);
                    let f = false; for (let dx=-2; dx<=2 && !f; dx++) for (let dy=-2; dy<=2 && !f; dy++){ const p = ctx.getImageData(x+dx, y+dy, 1, 1).data; if (p[0] > 230 && p[1] > 230 && p[2] < 60) f = true; }
                    if (f) hit++; }
                  return hit; })()""")
            res = {}
            res["after drawing"] = yellow_on_rim()
            c.js("window.__pv.zoomBtn(1.25)"); c.js("window.__pv.zoomBtn(1.25)"); time.sleep(0.3)
            res["zoom in x2"] = yellow_on_rim()
            if c.js("window.__pv.version") >= "v1.15":    # v1.15: middle-drag pans in every mode (Shift + drag = window, as in the demonstration viewer)
                p0 = c.js("window.__pv.S.pan.ax")
                drag(rect[0] + 40, rect[1] + 40, rect[0] + 110, rect[1] + 70, button="middle")
                res["middle-drag pan"] = yellow_on_rim() if c.js("window.__pv.S.pan.ax") != p0 else 0
            else:
                drag(rect[0] + 40, rect[1] + 40, rect[0] + 110, rect[1] + 70, mod=8)       # Shift + drag = pan in measurement mode (v1.13 / v1.14)
                res["shift-drag pan"] = yellow_on_rim()
            c.js("window.__pv.togglePanel()"); time.sleep(0.6)
            res["panel hidden"] = yellow_on_rim()
            c.js("window.__pv.togglePanel()"); time.sleep(0.6)
            c.js("window.__pv.full()"); time.sleep(0.8)
            res["full screen"] = yellow_on_rim()
            c.js("window.__pv.restore()"); time.sleep(0.8)
            res["restored"] = yellow_on_rim()
            c.js("window.__pv.fit()"); time.sleep(0.3)
            res["fit"] = yellow_on_rim()
            ok(f"{tag}: the yellow outline sits on the computed circle after zoom, pan, panel, full screen, restore, fit (16 rim points each)", all(v >= 15 for v in res.values()), json.dumps(res))
            z4 = c.js("window.__pv.roiStats()")
            ok(f"{tag}: ROI statistics unchanged by zoom / pan / layout", json.dumps(z4["all_valid"]) == json.dumps(z3["all_valid"]))
            for m in "ABCD":
                c.js(f"window.__pv.setMethod('{m}')")
            ok(f"{tag}: changing the measurement recomputes only the measured-lung column", c.js("window.__pv.roiStats().method") == "D"
               and json.dumps(c.js("window.__pv.roiStats().all_valid")) == json.dumps(z3["all_valid"]))
            c.js("window.__pv.setMethod('B')")
            txt = c.js("window.__pv.roiBoxText()")
            ok(f"{tag}: ROI box says local 2D, criterion not applicable", "local 2D" in txt and "research criterion does not apply to an ROI" in txt)
            c.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            c.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            time.sleep(0.2)
            ok(f"{tag}: Esc / Exit measurement mode leaves the mode, the ROI stays", c.js("window.__pv.roiCircle()") is not None and not c.js("document.getElementById('bRoi').classList.contains('on')"))
            for v in ("co", "sa"):
                c.js(f"window.__pv.setView('{v}')")
                d = c.js("window.__pv.xform('%s')" % v)
                zz = c.js(f"window.__pv.roiSet('{v}', 10, {d['cols'] / 2}, {d['rows'] / 2}, 15)")
                time.sleep(0.2)
                ok(f"{tag}: ROI in the {'coronal' if v == 'co' else 'sagittal'} view", zz["view"] == v and zz["voxels_inside"] > 0, f"{zz['voxels_inside']} voxels, pixel {zz['pixel_mm']}")
            c.js("window.__pv.setView('ax')")
            c.js("window.__pv.setSlab(2.5)")
            ok(f"{tag}: choosing a slab closes the ROI with a message", c.js("window.__pv.roiCircle()") is None and any("ROI closed" in m for m in c.js("window.__pv.messages")))
            c.js("window.__pv.setSlab(0)")
            after = c.js(snap_js)
            ok(f"{tag}: whole-lung and lobar numbers, comparison, histogram and embedded data unchanged by all ROI actions", json.dumps(before, sort_keys=True) == json.dumps(after, sort_keys=True))
        finally:
            b.close()
    R["n_pass"] = sum(x["pass"] for x in R["checks"])
    R["n_checks"] = len(R["checks"])
    out.write_text(json.dumps(R, indent=1), encoding="utf-8")
    print(f"{R['n_pass']}/{R['n_checks']} passed -> {out}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
