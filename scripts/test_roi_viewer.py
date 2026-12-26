"""Technical checks of viewer v8 (the "Measure HU" bar: circle region and lobe values), run against the UNMODIFIED html
from file:// (core env).

Technical checks only. They show that the numbers on the page equal the numbers computed here from the ORIGINAL files
(CT read by SimpleITK, TotalSegmentator masks), and that the page still opens as v7 did. They say nothing about whether
the lobe outlines are anatomically right, and nothing about usefulness for reading.

Checks:
  * opens as v7: Axial 2.5 mm, no outline, circle off, lobe box closed, no error.
  * circle on native slices and on the Axial 2.5 mm view: pixel count, mean, SD (population), min, max equal numpy on
    the same pixels of the original file (pixel centre inside the circle, distances in mm).
  * the share of the circle inside each lobe outline equals the TotalSegmentator masks on the same pixels.
  * a circle drawn with real mouse events gives the same result as the same circle set directly; the MIP refuses.
  * META.lobehu equals the E20 table (lobe_hu_long.csv) for this scan; the lobe box shows those numbers.
  * the "Below -950 HU (inner lung)" outline equals core & HU < -950 recomputed here, on several native slices.
  * v7 behaviour kept: segmentation bar on native slices, outlines switch off in Axial 2.5 mm.

Usage: python scripts/test_roi_viewer.py --page runs/E21_.../viewer_valid_90001_E21_v8.html --e20 runs/E20_lobe_hu_... --browser edge
Writes runs/V13_roi_test_<page>_<time>/{result.json,result.md,*.png}.
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import viewer_v8 as v8  # noqa: E402
from test_canvas_viewer import GPU_FLAGS, Browser, arr8, grid_from_sitk, wait_ready  # noqa: E402
from test_viewer_page import BROWSERS  # noqa: E402

LOBE_FILES = {"RUL": "lung_upper_lobe_right", "RML": "lung_middle_lobe_right", "RLL": "lung_lower_lobe_right",
              "LUL": "lung_upper_lobe_left", "LLL": "lung_lower_lobe_left"}
STATE = ("(() => { const v = window.__viewer, d = id => { const e = document.getElementById(id); return e ? getComputedStyle(e).display : 'absent'; };"
         " return {proto: location.protocol, build: v.build, slab: v.slab().mode, active: v.state().active, segbar: d('segbar'), roibar: d('roibar'),"
         " circle: v.roiCircle(), lobebox_hidden: document.getElementById('lobebox').hidden, roi_on: document.getElementById('roion').classList.contains('on'),"
         " errors: window.__viewerErrors}; })()")


def circle_mask(w, h, pw, ph, c0, r0, rmm):
    cc, rr = np.meshgrid(np.arange(w), np.arange(h))
    return ((cc + 0.5 - c0) * pw) ** 2 + ((rr + 0.5 - r0) * ph) ** 2 <= rmm * rmm


def stats(v):
    v = v.astype(np.float64)
    return {"n": int(v.size), "mean": float(v.mean()), "sd": float(v.std()), "min": float(v.min()), "max": float(v.max())}


def same(page, ref, tol=1e-6):
    return page.get("n") == ref["n"] and all(abs(page[k] - ref[k]) <= tol * max(1.0, abs(ref[k])) for k in ("mean", "sd", "min", "max"))


def run_page(args, out: Path, R: dict, ok) -> None:
    import SimpleITK as sitk
    from scipy import ndimage
    page = (args.page if args.page.is_absolute() else ROOT / args.page).resolve()
    R["page"], R["file_mb"] = str(page.relative_to(ROOT)).replace("\\", "/"), round(page.stat().st_size / 1e6, 1)
    b = Browser(args.browser, args.gpu_mode, page.as_uri(), args.port, args.headed)
    R["browser_version"] = b.version
    c = b.c

    def shot(name):
        (out / name).write_bytes(base64.b64decode(c.call("Page.captureScreenshot", format="png")["data"]))
    try:
        peak, st = wait_ready(b)
        R["memory"]["peak_while_loading"] = peak
        if not st["ready"]:
            ok("scan loaded", False, st["err"])
            return
        time.sleep(2)
        s0 = c.js(STATE)
        ok("opened from file://; opens as v7 (Axial 2.5 mm, no outline, segmentation bar hidden); Measure HU bar visible, circle off, no circle, lobe box closed; no error",
           s0["proto"] == "file:" and s0["build"] == v8.VIEWER_BUILD and s0["slab"] == "mean" and s0["active"] is None and s0["segbar"] == "none"
           and s0["roibar"] != "none" and s0["circle"] is None and s0["lobebox_hidden"] and not s0["roi_on"] and not s0["errors"], s0)
        shot("open.png")
        meta = c.js("({case_id: META.case_id, dims: META.ct.dims, lobehu: META.lobehu, ov: META.overlays.map(o => o.key)})")
        case, dims = meta["case_id"], meta["dims"]
        R["case_id"] = case
        ct = sitk.ReadImage(str(ROOT / "data" / "raw" / "ct_rate" / "volumes" / f"{case}.nii.gz"))
        hu = sitk.GetArrayFromImage(ct)                                       # [z, y, x]; this dataset stores HU directly (checked by QC)
        seg = ROOT / "data" / "derived" / case / "segmentation"

        def read(p):
            img = sitk.ReadImage(str(p))
            if img.GetSize() != ct.GetSize():
                raise RuntimeError(f"{p}: size differs from the scan")
            return sitk.GetArrayFromImage(img) > 0
        lob = {k: read(seg / "total" / f"{f}.nii.gz") for k, f in LOBE_FILES.items()}
        grids = {}

        def disp(vol, view, s):
            if (view, s) not in grids:
                L = c.js(f"window.__viewer.layout('{view}')")
                grids[(view, s)] = grid_from_sitk(ct, b, view, s, L["cols"], L["rows"])
            gi = grids[(view, s)]
            return vol[gi[..., 2], gi[..., 1], gi[..., 0]]
        # ---- 1. lobe values = E20 table ----
        rows = [r for r in csv.DictReader(open(args.e20 / "lobe_hu_long.csv", encoding="utf-8")) if r["case"] == case]
        lh, bad = meta["lobehu"], []
        for r in rows:
            src = lh["lung"] if r["lobe"] in ("lung", "whole lung") else lh["lobes"].get(r["lobe"])
            d = (src or {}).get(r["region"]) or {}
            for k in ("voxels", "mean_hu", "median_hu", "sd_hu", "perc15_hu", "laa950_pct"):
                if r.get(k) not in (None, ""):
                    want, have = float(r[k]), d.get(k)
                    if have is None or abs(round(have, 1) - want) > 0.051:
                        bad.append(f"{r['lobe']}/{r['region']}/{k}: page {have}, E20 {want}")
        ok("lobe values on the page equal the E20 table for this scan (every lobe and the whole lung, whole and inner region, all columns)",
           len(rows) == 12 and not bad and not lh.get("missing_lobes"), f"{len(rows)} rows compared; " + ("; ".join(bad[:5]) or "all equal"))
        box = c.js("(async () => { document.getElementById('lobebtn').click(); await new Promise(r => setTimeout(r, 150)); const b = document.getElementById('lobebox'); return {hidden: b.hidden, text: b.textContent}; })()")
        r0 = lambda x: int(np.sign(x) * np.floor(abs(x) + 0.5))                # halves away from zero, as the E20 table and the PDF
        want_txt = [str(r0(lh['lobes'][k]['whole']['mean_hu'])).replace("-", "\u2212") for k in LOBE_FILES] + [str(r0(lh['lung']['whole']['mean_hu'])).replace("-", "\u2212")]
        ok("'Lobe values' opens a box with the whole-lobe mean of each lobe and of the whole lung", not box["hidden"] and all(t in box["text"] for t in want_txt), want_txt)
        shot("lobe_box.png")
        c.js("(async () => { document.getElementById('lobeclose').click(); })()")
        em = c.js("(() => { const L = META.lobehu.lobes, keep = L.RML, nul = {voxels: 0, volume_ml: null, mean_hu: null, median_hu: null, sd_hu: null, perc15_hu: null, laa950_pct: null};"
                  " L.RML = {whole: nul, core: nul}; let txt = null, err = null; try { txt = window.__viewer.lobeBoxText(); } catch (e) { err = String(e); } L.RML = keep;"
                  " document.getElementById('lobebox').hidden = true; window.__viewer.lobeBoxText(); document.getElementById('lobebox').hidden = true; return {txt, err}; })()")
        ok("a lobe with no voxels is shown as dashes and named under the table ('No outline for: RML'), not dropped and no error (simulated in the page, then restored)",
           em["err"] is None and "No outline for: RML" in (em["txt"] or "") and "Right middle" in (em["txt"] or ""), em["err"] or (em["txt"] or "")[-160:])
        # ---- 2. circle on the Axial 2.5 mm view (the opening view) ----
        L = c.js("window.__viewer.layout('axial')")
        w, h, pw, ph = L["cols"], L["rows"], L["pw"], L["ph"]
        ks = [int(x) for x in args.axial_k.split(",")]
        res = []
        for k in ks:
            lab = np.zeros((h, w), np.uint8)
            for x, key in ((30, "RUL"), (31, "RML"), (32, "RLL"), (28, "LUL"), (29, "LLL")):
                m = disp(lob[key], "axial", k)
                lab[m & (lab == 0)] = x
            ys, xs = np.nonzero(lab)
            if not len(xs):
                continue
            tgt = 30 if (lab == 30).any() else int(np.bincount(lab[lab > 0]).argmax())
            yy, xx = np.nonzero(ndimage.binary_erosion(lab == tgt, iterations=12) if (ndimage.binary_erosion(lab == tgt, iterations=12)).any() else lab == tgt)
            c0, r0 = float(xx.mean()) + 0.3, float(yy.mean()) + 0.2                # off pixel centre on purpose
            for kind in ("mean", "native"):
                rmm = 8.0 if kind == "mean" else 11.5
                c.js(f"(async () => {{ window.__viewer.setSlab('{'mean' if kind == 'mean' else 'native'}'); await window.__viewer.idle(); }})()")
                pg = c.js(f"(async () => {{ const v = window.__viewer; await v.roiSet('axial', {k}, {c0}, {r0}, {rmm}); await v.idle(); return v.roiStats(); }})()")
                m = circle_mask(w, h, pw, ph, c0, r0, rmm)
                if kind == "native":
                    img = disp(hu, "axial", k).astype(np.int64)
                else:
                    pl = c.js(f"(() => {{ const v = window.__viewer; const d = v.slabHU('mean', {k}); return {{k0: d.k0, k1: d.k1}}; }})()")
                    acc = sum(disp(hu, "axial", z).astype(np.int64) for z in range(pl["k0"], pl["k1"] + 1))
                    n = pl["k1"] - pl["k0"] + 1
                    img = acc if n == 1 else np.floor(acc / n + 0.5).astype(np.int64)
                ref = stats(np.clip(img[m], -1024, 3071))             # the page holds the CT clipped to -1024..3071 (CLIP_NOTE, since v4)
                raw = stats(img[m])
                share = {str(x): int((lab[m] == x).sum()) for x in np.unique(lab[m]) if x}
                res.append({"k": k, "c0": c0, "r0": r0, "image_no": pg.get("image_no"), "kind": kind, "radius_mm": rmm, "page": {q: pg.get(q) for q in ("n", "mean", "sd", "min", "max", "lobes", "kind")},
                            "file": ref, "file_unclipped": raw, "clip_mean_shift_hu": ref["mean"] - raw["mean"], "lobe_pixels_file": share, "stats_equal": same(pg, ref), "lobes_equal": pg.get("lobes") == share and pg.get("lobe_labels") is True,
                            "kind_ok": pg.get("kind") == kind})
        R["circles"] = res
        ok("circle statistics (pixel count, mean, SD, min, max) equal numpy on the same pixels of the ORIGINAL file, on native slices and on the Axial 2.5 mm view (mean of the slices it averages, rounded as drawn)",
           len(res) == 2 * len(ks) and all(x["stats_equal"] and x["kind_ok"] for x in res),
           "; ".join(f"image {x['image_no']} {x['kind']}: n {x['page']['n']}/{x['file']['n']}, mean {x['page']['mean']:.2f}/{x['file']['mean']:.2f}, SD {x['page']['sd']:.2f}/{x['file']['sd']:.2f}" for x in res))
        R["clip_effect"] = {"max_abs_mean_shift_hu": max(abs(x["clip_mean_shift_hu"]) for x in res), "circles_with_values_below_minus_1024": sum(x["file_unclipped"]["min"] < -1024 for x in res)}
        print("clip effect (reported, not a check):", R["clip_effect"], flush=True)
        ok("the share of the circle inside each lobe outline equals the TotalSegmentator masks on the same pixels", all(x["lobes_equal"] for x in res),
           "; ".join(f"image {x['image_no']} {x['kind']}: {x['page']['lobes']} vs {x['lobe_pixels_file']}" for x in res))
        # ---- 3. real mouse: draw a circle on the Axial 2.5 mm view, compare with the same circle set directly ----
        k = ks[0]
        c.js(f"(async () => {{ const v = window.__viewer; v.roiClear(); v.setSlab('mean'); v.setCur([v.state().cur[0], v.state().cur[1], {k}]); await v.idle(); }})()")
        x0 = [x for x in res if x["k"] == k and x["kind"] == "mean"][0]
        cc0, rr0 = x0["c0"], x0["r0"]
        c.js("(async () => { document.getElementById('roion').click(); await new Promise(r => setTimeout(r, 100)); })()")
        L = c.js("window.__viewer.layout('axial')")
        rect0 = c.js("window.__viewer.canvasRect()")
        sx, sy = L["w"] / L["cols"], L["h"] / L["rows"]
        X, Y = L["x"] + cc0 * sx, L["y"] + rr0 * sy
        c.call("Input.dispatchMouseEvent", type="mouseMoved", x=X, y=Y)
        c.call("Input.dispatchMouseEvent", type="mousePressed", x=X, y=Y, button="left", buttons=1, clickCount=1)
        for f in (0.3, 0.6, 1.0):
            c.call("Input.dispatchMouseEvent", type="mouseMoved", x=X + f * 8.0 / pw * sx, y=Y, button="left", buttons=1)
            time.sleep(0.05)
        c.call("Input.dispatchMouseEvent", type="mouseReleased", x=X + 8.0 / pw * sx, y=Y, button="left", buttons=1, clickCount=1)
        time.sleep(0.6)
        mo = c.js("(async () => { const v = window.__viewer; await v.idle(); return {c: v.roiCircle(), st: v.roiStats(), txt: v.roiText(), cur: v.state().cur}; })()")
        rect1 = c.js("window.__viewer.canvasRect()")
        ok("the image does not move when the circle result appears (result line has a fixed height)", rect0 == rect1, [rect0, rect1])
        R["mouse_debug"] = {"X": X, "Y": Y, "layout": L, "want_c0r0": [cc0, rr0], "got": mo["c"], "inner": c.js("[innerWidth, innerHeight, scrollY, devicePixelRatio, window.__viewer.canvasRect()]")}
        print("mouse:", R["mouse_debug"], flush=True)
        ref = c.js(f"(async () => {{ const v = window.__viewer, c = v.roiCircle(); await v.roiSet('axial', c.s, c.c0, c.r0, c.rmm); return v.roiStats(); }})()")
        ok("a circle drawn with the mouse (press, drag, let go) on the Axial 2.5 mm view: radius as dragged, same numbers as the same circle set directly, the image did not move; the text names image, view, mean, SD and lobe",
           mo["c"] is not None and abs(mo["c"]["rmm"] - 8.0) < 0.6 and mo["c"]["kind"] == "mean" and mo["cur"][2] == k and mo["st"]["n"] == ref["n"] and abs(mo["st"]["mean"] - ref["mean"]) < 1e-9
           and "Axial image" in mo["txt"] and "2.5 mm" in mo["txt"] and "SD" in mo["txt"] and "Lobe: RUL" in mo["txt"], mo["txt"])
        shot("circle_axial25.png")
        # ---- 4. MIP refuses ----
        c.js("(async () => { const v = window.__viewer; v.setSlab('mip'); await v.idle(); })()")
        before = c.js("window.__viewer.roiCircle()")
        c.call("Input.dispatchMouseEvent", type="mousePressed", x=X, y=Y, button="left", buttons=1, clickCount=1)
        c.call("Input.dispatchMouseEvent", type="mouseMoved", x=X + 30, y=Y, button="left", buttons=1)
        c.call("Input.dispatchMouseEvent", type="mouseReleased", x=X + 30, y=Y, button="left", buttons=1, clickCount=1)
        time.sleep(0.3)
        mp = c.js("({txt: window.__viewer.roiText(), c: window.__viewer.roiCircle(), err: window.__viewerErrors})")
        ok("on the MIP 10 mm view a circle is refused with a message; the earlier circle is kept", "Not on the MIP" in mp["txt"] and mp["c"] == before and not mp["err"], mp["txt"][:120])
        c.js("(async () => { const v = window.__viewer; document.getElementById('roion').click(); v.setSlab('mean'); await v.idle(); })()")
        # ---- 5. the 'Below -950 HU (inner lung)' outline ----
        lung = np.any(list(lob.values()), axis=0)
        core = ndimage.binary_erosion(lung, iterations=1)
        awp = seg / "lung_vessels" / "lung_airways.nii.gz"
        if awp.exists():
            core &= ~ndimage.binary_dilation(read(awp), iterations=1)
        low = core & (hu < -950)
        c.js("(async () => { document.getElementById('sldetbtn').click(); document.getElementById('slnat').click(); await new Promise(r => setTimeout(r, 150)); await window.__viewer.setOverlay('laa950'); await window.__viewer.idle(); })()")
        nz = dims[2]
        tot = mism = 0
        for k2 in sorted({nz // 4, ks[0], nz // 2, ks[-1], (3 * nz) // 4}):
            pm = arr8(c.js(f"window.__viewer.sliceMask('axial', {k2})")).astype(bool)
            fm = disp(low, "axial", k2)
            tot += int(fm.sum())
            mism += int((pm != fm).sum())
        ok("'Below -950 HU (inner lung)' outline equals (lung eroded 1 voxel, minus airways dilated 1 voxel) & HU < -950 from the original files, pixel by pixel on 5 native axial slices",
           "laa950" in meta["ov"] and tot > 0 and mism == 0, f"{tot} outlined pixels in the file; {mism} differ")
        shot("laa950_native.png")
        # ---- 6. v7 behaviour kept ----
        sb = c.js("(async () => { const v = window.__viewer, w = () => new Promise(r => setTimeout(r, 150)); await v.setOverlay(null); const s = getComputedStyle(document.getElementById('segbar')).display;"
                  " await v.setOverlay('ts_lobes'); await v.idle(); const a = v.state().active; document.getElementById('sl25').click(); await w(); await v.idle();"
                  " return {segbar_native: s, active_native: a, after25: v.state().active, segbar25: getComputedStyle(document.getElementById('segbar')).display, err: window.__viewerErrors}; })()")
        ok("v7 behaviour kept: on native slices the segmentation bar shows and 'Lung lobes' switches on; Axial 2.5 mm switches it off and hides the bar",
           sb["segbar_native"] != "none" and sb["active_native"] == "ts_lobes" and sb["after25"] is None and sb["segbar25"] == "none" and not sb["err"], sb)
    finally:
        b.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", type=Path, required=True)
    ap.add_argument("--e20", type=Path, required=True, help="E20 run folder holding lobe_hu_long.csv")
    ap.add_argument("--axial-k", default="245,134", help="canonical axial indices (larger = more superior) to place circles on")
    ap.add_argument("--browser", choices=list(BROWSERS), default="edge")
    ap.add_argument("--gpu-mode", choices=list(GPU_FLAGS), default="igpu")
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--port", type=int, default=9663)
    args = ap.parse_args()
    args.e20 = args.e20 if args.e20.is_absolute() else ROOT / args.e20
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = ROOT / "runs" / f"V13_roi_test_{args.page.stem}_{args.browser}_{args.gpu_mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    R = {"kind": "technical checks only; not clinician usability feedback and not a check of anatomical correctness", "browser": args.browser,
         "gpu_mode": args.gpu_mode, "viewer_build": v8.VIEWER_BUILD, "checks": [], "memory": {}}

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
    md = [f"# Viewer v8 (Measure HU: circle and lobe values) technical checks: {args.page.name} in {R.get('browser_version', args.browser)} - {'PASSED' if R['passed'] else 'FAILED'}", "",
          "Technical checks only. Not clinician usability feedback, and not a check that the lobe outlines are anatomically right.", "", "| check | result | detail |", "|---|---|---|"]
    md += [f"| {x['name']} | {'pass' if x['pass'] else 'FAIL'} | {str(x['detail'] or '')[:400].replace('|', '/')} |" for x in R["checks"]]
    if "error" in R:
        md += ["", "ERROR: " + R["error"]]
    (out / "result.md").write_text("\n".join(md), encoding="utf-8")
    print(f"-> {out}   {'PASSED' if R['passed'] else 'FAILED'}  ({sum(x['pass'] for x in R['checks'])} of {len(R['checks'])} checks)")
    return 0 if R["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
