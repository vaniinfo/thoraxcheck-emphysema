"""Viewer quality checkpoint (2026-12-25): grainy image and layout of the quantitative parenchyma viewer (core env).

Same local CT volume, same axial image, same window (lung: level -600, width 1500), same screen size, for:
  ref     trusted local reference: nibabel reads the ORIGINAL NIfTI, native HU -> grey in numpy (same window formula),
          enlarged with PIL Lanczos (antialiased) to the size each viewer draws (the "ideal" display of that image);
  v8      the previous demonstration viewer code (scripts/viewer_v8.py, QD1 page build) on the same cropped volume; it opens
          on its 2.5 mm mean slab with browser smoothing on;
  v110    page type v1.10 (cropped and full field): native thin image, nearest-neighbour scaling (imageSmoothingEnabled=false);
  v111    page type v1.11: native + smoothing (default), native without smoothing, 2.5 / 3 / 5 mm mean slabs, 1:1, full field.
For each captured canvas: the decoded / drawn grey values are compared with the reference exactly; the drawn image is compared
with a nearest-neighbour simulation (does the browser do exactly what we think) and with the Lanczos ideal; regular pixel
duplication (identical neighbouring rows / columns: the "patterned texture" of non-integer nearest-neighbour scaling) and
fine-texture strength (SD of the image minus its Gaussian blur, inside the lung) are measured.
Source noise: SD of native HU in the eroded aorta (blood, should be uniform) for native images and 2.5 / 3 / 5 mm means.
Layout: for v1.10 and v1.11 pages at several screen sizes and device pixel ratios (page loaded at that size): canvas
buffer vs its box, centring of the image, Fit using the full width or height, panel hidden / shown, full screen, all views,
orientation letters on the image.

CT images are written ONLY to <out>/_local_screens/ (local, for human review; never sent anywhere). Numbers go to
<out>/quality.json and <out>/layout.json. Measurements are not computed here; page data identity is checked.
Usage: python scripts/parenchyma_viewer_quality.py --out runs/PV3_viewer_quality_<ts> --v110 runs/PV1_parenchyma_viewer_20261225_084500
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import re
import sys
import time
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lung_ct.parenchyma import hu as HU  # noqa: E402

WL = (-600.0, 1500.0)
SLABS = (2.5, 3.0, 5.0)


def jdump(o) -> str:
    return json.dumps(o, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))


def gray(vals: np.ndarray, wl=WL) -> np.ndarray:
    """Exactly the page formula: g = (v - (L - W/2)) * 255 / W, clamped, stored in a Uint8ClampedArray (round half to even)."""
    lo, sc = wl[0] - wl[1] / 2, 255.0 / wl[1]
    return np.rint(np.clip((vals.astype(np.float64) - lo) * sc, 0, 255)).astype(np.uint8)


def ax_plane(vol: np.ndarray, k: int) -> np.ndarray:
    """RAS+ volume (x, y, z) -> axial display image [row, col] as the page draws it (radiological: patient right on the left)."""
    return vol[::-1, ::-1, k].T


def slab_plan(n_slices: int, s: int, mm: float, d: float) -> tuple[int, int, int]:
    n = max(1, int(np.floor(mm / d + 0.5)))
    k0 = s - (n - 1) // 2
    k1 = k0 + n - 1
    return n, max(0, k0), min(n_slices - 1, k1)


def slab_mean(vol: np.ndarray, k0: int, k1: int) -> np.ndarray:
    s = vol[:, :, k0:k1 + 1].astype(np.int64).sum(axis=2)
    return np.floor(s / float(k1 - k0 + 1) + 0.5).astype(np.int16)


def page_parts(page: Path) -> tuple[dict, dict]:
    txt = page.read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script type="application/json" id="pvdata">(.*?)</script>', txt, re.S).group(1))
    blobs = {}
    for key in ("ct", "lab"):
        m = re.search(r"<script type=\"application/octet-stream\" id=\"%s\" data-meta='(.*?)'>(.*?)</script>" % key, txt, re.S)
        blobs[key] = (json.loads(m.group(1)), m.group(2))
    return data, blobs


def decode_page(page: Path) -> tuple[dict, np.ndarray, np.ndarray, dict]:
    from build_parenchyma_viewer import decode
    data, blobs = page_parts(page)
    shp = tuple(reversed(data["dims"]))  # zyx
    out = []
    for key in ("ct", "lab"):
        meta, b64 = blobs[key]
        out.append(decode(base64.b64decode(b64), meta, shp).transpose(2, 1, 0))
    return data, out[0], out[1], blobs


def png_to_array(data_url: str) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))).convert("RGB"))


def lanczos(src: np.ndarray, x0: float, y0: float, w: float, h: float, cw: int, ch: int) -> np.ndarray:
    """Ideal antialiased display of a grey image placed at (x0, y0) with size (w, h) on a black cw x ch canvas."""
    W, Hh = max(1, int(round(w))), max(1, int(round(h)))
    im = np.asarray(Image.fromarray(src).resize((W, Hh), Image.LANCZOS))
    out = np.zeros((ch, cw), np.uint8)
    X0, Y0 = int(round(x0)), int(round(y0))
    xs, ys = max(0, X0), max(0, Y0)
    xe, ye = min(cw, X0 + W), min(ch, Y0 + Hh)
    if xe > xs and ye > ys:
        out[ys:ye, xs:xe] = im[ys - Y0:ye - Y0, xs - X0:xe - X0]
    return out


def nearest(src: np.ndarray, x0: float, y0: float, w: float, h: float, cw: int, ch: int) -> tuple[np.ndarray, np.ndarray]:
    """Nearest-neighbour display (pixel centre sampling) and the mask of covered canvas pixels."""
    rows, cols = src.shape
    xs = (np.arange(cw) + 0.5 - x0) * cols / w
    ys = (np.arange(ch) + 0.5 - y0) * rows / h
    cx, cy = np.floor(xs).astype(int), np.floor(ys).astype(int)
    okx, oky = (cx >= 0) & (cx < cols), (cy >= 0) & (cy < rows)
    out = np.zeros((ch, cw), np.uint8)
    m = oky[:, None] & okx[None, :]
    out[m] = src[np.clip(cy, 0, rows - 1)[:, None], np.clip(cx, 0, cols - 1)[None, :]][m]
    return out, m


def map_mask(mask: np.ndarray, x0, y0, w, h, cw, ch) -> np.ndarray:
    m, cov = nearest(mask.astype(np.uint8), x0, y0, w, h, cw, ch)
    return (m > 0) & cov


def metrics(cap: np.ndarray, ideal: np.ndarray, lung: np.ndarray, rect) -> dict:
    """cap, ideal: grey canvas images; lung: canvas mask of lung pixels; rect: (x0, y0, w, h)."""
    x0, y0, w, h = rect
    X0, Y0, X1, Y1 = int(np.ceil(x0)) + 2, int(np.ceil(y0)) + 2, int(np.floor(x0 + w)) - 2, int(np.floor(y0 + h)) - 2
    X0, Y0 = max(X0, 0), max(Y0, 0)
    X1, Y1 = min(X1, cap.shape[1]), min(Y1, cap.shape[0])
    a = cap[Y0:Y1, X0:X1].astype(np.float64)
    b = ideal[Y0:Y1, X0:X1].astype(np.float64)
    lm = lung[Y0:Y1, X0:X1]
    d = (a - b)[lm]
    rmse = float(np.sqrt(np.mean(d ** 2))) if d.size else None
    # duplicated lines: neighbouring columns / rows that are pixel-identical over the central half of the image
    cy0, cy1 = a.shape[0] // 4, 3 * a.shape[0] // 4
    cx0, cx1 = a.shape[1] // 4, 3 * a.shape[1] // 4
    c = a[cy0:cy1, cx0:cx1]
    dup_cols = float(np.mean(np.all(c[:, 1:] == c[:, :-1], axis=0)))
    dup_rows = float(np.mean(np.all(c[1:, :] == c[:-1, :], axis=1)))
    hp_a = a - ndimage.gaussian_filter(a, 1.0)
    hp_b = b - ndimage.gaussian_filter(b, 1.0)
    return {"rmse_vs_lanczos_in_lung": None if rmse is None else round(rmse, 2),
            "duplicated_columns_pct": round(100 * dup_cols, 1), "duplicated_rows_pct": round(100 * dup_rows, 1),
            "fine_texture_sd_in_lung": round(float(hp_a[lm].std()), 2) if lm.any() else None,
            "fine_texture_sd_lanczos_ideal": round(float(hp_b[lm].std()), 2) if lm.any() else None,
            "lung_pixels": int(lm.sum())}


# ------------------------------------------------------------------ browser helpers
def open_page(page: Path, port: int, w: int, h: int, dpr: float):
    from test_canvas_viewer import Browser
    b = Browser("edge", "sw", page.resolve().as_uri(), port)
    b.c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=dpr, mobile=False)
    b.c.call("Page.reload", ignoreCache=False)
    time.sleep(1.0)
    return b


def wait(c, expr: str, timeout=900):
    t = time.time()
    while time.time() - t < timeout:
        try:
            st = c.js(expr)
        except Exception:
            st = None
        if st and (st.get("ready") or st.get("err")):
            return st
        time.sleep(0.3)
    return {"ready": False, "err": "timeout"}


PV_READY = "(() => window.__pv ? {ready: window.__pv.ready, err: window.__pv.err} : null)()"
V8_READY = "(() => window.__viewer ? {ready: window.__viewer.ready, err: null} : null)()"


def shot(c, path: Path):
    r = c.call("Page.captureScreenshot", format="png")
    path.write_bytes(base64.b64decode(r["data"]))


def pv_canvas(c) -> dict:
    """The (single) view canvas of a v1.10 / v1.11 page as an image plus its size."""
    url = c.js("document.querySelector('.vp canvas').toDataURL('image/png')", 120)
    return png_to_array(url)


BBOX_JS = """(() => { const out = [];
 for (const d of document.querySelectorAll('.vp')) { const c = d.querySelector('canvas'), r = c.getBoundingClientRect();
  const im = c.getContext('2d').getImageData(0,0,c.width,c.height).data; let x0=1e9,x1=-1,y0=1e9,y1=-1;
  for (let y=0;y<c.height;y++) for (let x=0;x<c.width;x++){ const p=(y*c.width+x)*4; if (im[p]|im[p+1]|im[p+2]){ if(x<x0)x0=x; if(x>x1)x1=x; if(y<y0)y0=y; if(y>y1)y1=y; } }
  out.push({view: d.dataset.view, dpr: devicePixelRatio, buf: [c.width, c.height], css: [r.width, r.height], bbox: [x0, y0, x1, y1]}); }
 return out; })()"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--v110", required=True, type=Path)
    ap.add_argument("--run", default=Path("runs/PQ2_parenchyma_existing_masks_20261225_074000"), type=Path)
    ap.add_argument("--codes", nargs="+", default=["PQ-21", "PQ-71", "PQ-05"])
    ap.add_argument("--port", type=int, default=9901)
    ap.add_argument("--skip-layout", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from emphysema_quant import ctrate_tables
    from parenchyma_phase2 import low_priority
    import viewer_v8
    low_priority()
    out = a.out if a.out.is_absolute() else ROOT / a.out
    loc = out / "_local_screens"
    loc.mkdir(parents=True, exist_ok=True)
    (out / "pages_old_viewer").mkdir(exist_ok=True)
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(ROOT / a.run / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    meta, _ = ctrate_tables()
    Q = {"window": {"level": WL[0], "width": WL[1]}, "screen": "1920x1080, device pixel ratio 1, panel shown, axial, Fit, overlays off",
         "scans": {}}
    port = a.port
    for code in a.codes:
        t0 = time.time()
        case = ids[code]
        R = Q["scans"][code] = {}
        p111 = out / "pages" / f"{code}_clinical.html"
        p110 = (a.v110 if a.v110.is_absolute() else ROOT / a.v110) / f"{code}_clinical.html"
        data, hu_c, lab_c, blobs111 = decode_page(p111)
        d110, b110 = page_parts(p110)
        same_data = {k: v for k, v in d110.items()} == {k: v for k, v in data.items()}
        R["page_data_identical_v110_v111"] = {"pvdata_json": same_data, "ct_payload": b110["ct"] == blobs111["ct"], "label_payload": b110["lab"] == blobs111["lab"]}
        # ---- source
        m = meta.get(case, {})
        R["source"] = {k: m.get(k) for k in ("Manufacturer", "ManufacturerModelName", "ConvolutionKernel", "XYSpacing", "ZSpacing", "Rows", "Columns",
                                              "ReconstructionDiameter", "CTDIvol", "XRayTubeCurrent")}
        R["source"]["slice_thickness"] = "not in the CT-RATE metadata (only the spacing ZSpacing)"
        seg = ROOT / "data/derived" / case / "segmentation"
        man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
        ct_path = Path(man["ct_file"]) if Path(man["ct_file"]).is_absolute() else ROOT / man["ct_file"]
        can = nib.as_closest_canonical(nib.load(str(ct_path)))
        ref = HU.nifti_native_hu(can)
        box = tuple(slice(s0, s1) for s0, s1 in data["crop"]["box_ras_index"])
        ref_c = ref[box]
        R["decoded_page_hu_equals_original_native_hu"] = bool(ref_c.shape == hu_c.shape and np.array_equal(ref_c, hu_c))
        sp = np.array(data["spacing_mm"])
        # noise in the eroded aorta (uniform blood): native vs mean slabs
        ao = nib.as_closest_canonical(nib.load(str(seg / "total/aorta.nii.gz")))
        aor = (np.asanyarray(ao.dataobj) > 0)[box]
        core = ndimage.binary_erosion(aor, iterations=2)
        nz = hu_c.shape[2]
        noise = {"native": round(float(hu_c[core].std()), 1)}
        for T in SLABS:
            n = max(1, int(np.floor(T / sp[2] + 0.5)))
            vals = []
            for k in range(nz):
                if not core[:, :, k].any():
                    continue
                _, k0, k1 = slab_plan(nz, k, T, sp[2])
                if k1 - k0 + 1 != n:
                    continue
                vals.append(slab_mean(hu_c, k0, k1)[core[:, :, k]])
            noise[f"{T:g}mm_mean_slab"] = round(float(np.concatenate(vals).std()), 1) if vals and n > 1 else "n = 1: nothing averaged"
        noise["voxels"] = int(core.sum())
        noise["note"] = "SD of HU inside the aorta eroded by 2 voxels (blood); includes real tissue variation, so it is an upper bound on noise"
        R["noise_sd_hu_aorta"] = noise
        R["grey_levels_per_noise_sd_in_lung_window"] = round(noise["native"] * 255 / WL[1], 1)
        k = data["start_ijk"][2]
        plane = ax_plane(hu_c, k)
        lungp = ax_plane((lab_c >> 7) > 0, k)
        g_native = gray(plane)
        Image.fromarray(g_native).save(loc / f"{code}_ref_native_1to1.png")
        slab_g, slab_v = {}, {}
        for T in SLABS:
            n, k0, k1 = slab_plan(nz, k, T, sp[2])
            slab_v[T] = slab_mean(hu_c, k0, k1)[::-1, ::-1].T if n > 1 else plane
            slab_g[T] = gray(slab_v[T])
        R["image"] = {"axial_image_index": k, "rows_cols": list(plane.shape), "pixel_mm": [float(sp[0]), float(sp[1])], "spacing_z_mm": float(sp[2])}

        # ---- old viewer page (v8) on the same cropped volume, RAS+ affine
        aff_c = np.array(data["affine_ras"])
        old = out / "pages_old_viewer" / f"{code}_v8.html"
        if not old.exists():
            old.write_text(viewer_v8.standalone_page(f"{code} previous viewer (v8) comparison", hu_c.astype(np.int16), aff_c), encoding="utf-8")
        R["captures"] = {}

        def record(name, cap_rgb, src_gray, rect, cw, ch, smooth, note="", lung_plane=None):
            cap = cap_rgb[:, :, 0]
            Image.fromarray(cap_rgb).save(loc / f"{code}_{name}.png")
            lung = map_mask(lungp if lung_plane is None else lung_plane, *rect, cw, ch)
            ideal = lanczos(src_gray, *rect, cw, ch)
            mm = metrics(cap, ideal, lung, rect)
            sim, cov = nearest(src_gray, *rect, cw, ch)
            inner = np.zeros_like(cov)
            x0, y0, w, h = rect
            inner[int(np.ceil(y0)) + 1:int(np.floor(y0 + h)) - 1, int(np.ceil(x0)) + 1:int(np.floor(x0 + w)) - 1] = True
            inner &= cov
            mm["equal_to_nearest_simulation_pct"] = round(100 * float(np.mean(cap[inner] == sim[inner])), 2)
            mm["screen_px_per_image_px"] = round(w / src_gray.shape[1], 3)
            mm["image_rect_px"] = [round(v, 1) for v in rect]
            mm["canvas_px"] = [cw, ch]
            mm["smoothing"] = smooth
            if note:
                mm["note"] = note
            R["captures"][name] = mm
            print(f"  {code} {name}: {mm['screen_px_per_image_px']} px/px dup {mm['duplicated_columns_pct']}/{mm['duplicated_rows_pct']} % "
                  f"rmse {mm['rmse_vs_lanczos_in_lung']} tex {mm['fine_texture_sd_in_lung']} (ideal {mm['fine_texture_sd_lanczos_ideal']}) "
                  f"nearest-equal {mm['equal_to_nearest_simulation_pct']} %", flush=True)

        def capture_pv(page: Path, tag: str, variants: list[tuple[str, str, bool, str]]):
            nonlocal port
            port += 1
            b = open_page(page, port, 1920, 1080, 1)
            try:
                c = b.c
                st = wait(c, PV_READY)
                if not st.get("ready"):
                    R["captures"][tag] = {"error": str(st)}
                    return
                c.js("(() => { for (const cb of document.querySelectorAll('input[data-k]')) window.__pv.setOverlay(cb.dataset.k, false); window.__pv.setView('ax'); window.__pv.fit(); })()")
                time.sleep(0.5)
                for name, js, smooth, srckey in variants:
                    if js:
                        c.js(js)
                        time.sleep(0.6)
                    cw, ch = c.js("(() => { const c = document.querySelector('.vp canvas'); return [c.width, c.height]; })()")
                    if c.js("window.__pv.version || null"):
                        T = c.js("window.__pv.xform('ax')")
                        rect = (T["x0"], T["y0"], T["w"], T["h"])
                    else:   # v1.10: the same formula, unrounded origin
                        cols, rows = data["dims"][0], data["dims"][1]
                        fit_ = min(cw / (cols * sp[0]), ch / (rows * sp[1]))
                        z = c.js("window.__pv.S.zoom.ax")
                        s_ = fit_ * z
                        w_, h_ = cols * sp[0] * s_, rows * sp[1] * s_
                        rect = ((cw - w_) / 2, (ch - h_) / 2, w_, h_)
                    src = g_native if srckey == "native" else slab_g[float(srckey)]
                    if c.js("window.__pv.version || null"):   # exact: drawn values and unscaled grey layer vs the Python reference
                        pb = c.js("window.__pv.planeB64('ax')", 120)
                        vals = np.frombuffer(base64.b64decode(pb), np.int16).reshape(plane.shape)
                        want = plane if srckey == "native" else slab_v[float(srckey)]
                        lay = png_to_array(c.js("window.__pv.layerPNG('ax')", 120))[:, :, 0]
                        R.setdefault("exact_checks", {})[f"{tag}_{name}"] = {"drawn_values_equal_reference": bool(np.array_equal(vals, want)),
                                                                             "grey_layer_equals_reference": bool(np.array_equal(lay, src))}
                    record(f"{tag}_{name}", pv_canvas(c), src, rect, cw, ch, smooth)
                    shot(c, loc / f"{code}_{tag}_{name}_window.png")
            finally:
                b.close()

        capture_pv(p110, "v110", [("native_nearest", "", False, "native")])
        capture_pv(p111, "v111", [("native_smooth", "", True, "native"),
                                  ("native_nearest", "window.__pv.setSmooth(false)", False, "native"),
                                  ("slab2.5_smooth", "(window.__pv.setSmooth(true), window.__pv.setSlab(2.5))", True, "2.5"),
                                  ("slab3_smooth", "window.__pv.setSlab(3)", True, "3"),
                                  ("slab5_smooth", "window.__pv.setSlab(5)", True, "5"),
                                  ("native_1to1", "(window.__pv.setSlab(0), window.__pv.oneToOne())", True, "native")])
        # v8 previous viewer
        port += 1
        b = open_page(old, port, 1920, 1080, 1)
        try:
            c = b.c
            st = wait(c, V8_READY)
            if st.get("ready"):
                mm_ras = (aff_c @ np.array(data["start_ijk"] + [1]))[:3].tolist()
                # the v8 page works in its own canonical grid: find the image whose stored HU equal our reference axial image
                state = c.js("window.__viewer.state()")
                nzv = state["dims"][2]
                found = None
                order = [k, nzv - 1 - k] + [x for x in range(nzv) if x not in (k, nzv - 1 - k)]
                for kk in order:
                    sh = c.js(f"window.__viewer.sliceHU('axial', {kk})", 120)
                    arr = np.frombuffer(base64.b64decode(sh["b64"]), np.int16).reshape(sh["h"], sh["w"])
                    for fl, f in (("same", lambda x: x), ("lr", lambda x: x[:, ::-1]), ("ud", lambda x: x[::-1, :]), ("both", lambda x: x[::-1, ::-1])):
                        if f(arr).shape == plane.shape and np.array_equal(f(arr), plane):
                            found = (kk, fl)
                            break
                    if found:
                        break
                R["v8_same_image"] = {"found": found is not None, "image": None if not found else found[0], "flip_vs_page": None if not found else found[1],
                                      "ras_mm_of_start": mm_ras}
                if found:
                    cur = state["cur"]
                    cur[2] = found[0]
                    c.js(f"window.__viewer.setCur({json.dumps(cur)})")
                    time.sleep(0.8)
                    st2 = c.js("window.__viewer.state()")
                    sg = c.js("window.__viewer.shownGray('axial')", 120)
                    shown = np.frombuffer(base64.b64decode(sg["b64"]), np.uint8).reshape(sg["h"], sg["w"])
                    fl = found[1]
                    f = {"same": lambda x: x, "lr": lambda x: x[:, ::-1], "ud": lambda x: x[::-1, :], "both": lambda x: x[::-1, ::-1]}[fl]
                    R["v8_same_image"]["shown_mode"] = sg.get("slab")
                    R["v8_same_image"]["shown_grey_equals_python_2.5mm_slab_grey"] = bool(np.array_equal(f(shown), slab_g[2.5]))
                    R["v8_same_image"]["state"] = {k: st2[k] for k in ("win", "zoom", "smooth", "pxScale", "dims", "spacing")}
                    canv = c.js("(() => { let best = null; for (const x of document.querySelectorAll('canvas')) if (!best || x.width*x.height > best.width*best.height) best = x; return [best.toDataURL('image/png'), best.width, best.height, best.getBoundingClientRect().width]; })()", 120)
                    cap = png_to_array(canv[0])
                    k_ = canv[1] / canv[3]
                    pane = st2["panes"][0]
                    rect0 = c.js("window.__viewer.canvasRect()")
                    # image rect inside the pane: the drawn grey block (non-black bbox inside the pane)
                    px0, py0 = (pane["x"] - rect0[0]) * k_, (pane["y"] - rect0[1]) * k_
                    pw, ph = pane["w"] * k_, pane["h"] * k_
                    sub = cap[int(py0):int(py0 + ph), int(px0):int(px0 + pw), 0]
                    ys_, xs_ = np.nonzero(sub)
                    sx, sy = st2["pxScale"]
                    w_, h_ = sg["w"] * sx, sg["h"] * sy
                    cx_, cy_ = px0 + (xs_.min() + xs_.max() + 1) / 2, py0 + (ys_.min() + ys_.max() + 1) / 2
                    rect = (cx_ - w_ / 2, cy_ - h_ / 2, w_, h_)
                    # v8 draws in its own orientation: compare the capture with v8's own grey image, lung mask flipped to match
                    record("v8_default_slab2.5_smooth", cap, np.ascontiguousarray(shown), rect, cap.shape[1], cap.shape[0], True,
                           note="previous viewer, opening view (2.5 mm mean slab, smoothing on); its image vs this page: " + fl, lung_plane=f(lungp))
                    shot(c, loc / f"{code}_v8_default_window.png")
            else:
                R["v8_same_image"] = {"error": str(st)}
        finally:
            b.close()
        # full-field page (v1.11) for the first code only, and the earlier full-field page if it exists
        ff111 = out / "pages" / f"{code}_clinical_full_gzip.html"
        ff110 = (a.v110 if a.v110.is_absolute() else ROOT / a.v110) / "fullfield_comparison" / f"{code}_clinical_full_gzip.html"
        for tag, pg in (("v111full", ff111), ("v110full", ff110)):
            if pg.exists():
                dff, _ = page_parts(pg)
                kk = dff["start_ijk"][2]
                full_plane = ax_plane(ref[tuple(slice(s0, s1) for s0, s1 in dff["crop"]["box_ras_index"])], kk)
                g_full = gray(full_plane)
                port += 1
                b = open_page(pg, port, 1920, 1080, 1)
                try:
                    c = b.c
                    st = wait(c, PV_READY)
                    c.js("(() => { for (const cb of document.querySelectorAll('input[data-k]')) window.__pv.setOverlay(cb.dataset.k, false); window.__pv.setView('ax'); window.__pv.fit(); })()")
                    time.sleep(0.6)
                    cw, ch = c.js("(() => { const c = document.querySelector('.vp canvas'); return [c.width, c.height]; })()")
                    if tag == "v111full":
                        T = c.js("window.__pv.xform('ax')")
                        rect = (T["x0"], T["y0"], T["w"], T["h"])
                    else:
                        cols, rows = dff["dims"][0], dff["dims"][1]
                        fit_ = min(cw / (cols * sp[0]), ch / (rows * sp[1]))
                        w_, h_ = cols * sp[0] * fit_, rows * sp[1] * fit_
                        rect = ((cw - w_) / 2, (ch - h_) / 2, w_, h_)
                    cap = pv_canvas(c)
                    Image.fromarray(cap).save(loc / f"{code}_{tag}.png")
                    shot(c, loc / f"{code}_{tag}_window.png")
                    capg = cap[:, :, 0]
                    sim, cov = nearest(g_full, *rect, cw, ch)
                    ideal = lanczos(g_full, *rect, cw, ch)
                    allm = np.ones_like(cov) & cov
                    mm = metrics(capg, ideal, allm, rect)
                    mm["equal_to_nearest_simulation_pct"] = round(100 * float(np.mean(capg[cov] == sim[cov])), 2)
                    mm["screen_px_per_image_px"] = round(rect[2] / g_full.shape[1], 3)
                    mm["note"] = "full field; texture and RMSE over the whole image (not lung only)"
                    R["captures"][tag] = mm
                    print(f"  {code} {tag}: {mm}", flush=True)
                finally:
                    b.close()
        # ---- local side-by-side sheet: the same 60 x 60 mm region (centred on the right lung) from every capture
        R["seconds"] = round(time.time() - t0, 1)
        (out / "quality.json").write_text(jdump(Q), encoding="utf-8")
    sheets(out, Q)
    (out / "quality.json").write_text(jdump(Q), encoding="utf-8")
    if not a.skip_layout:
        layout(out, a, port + 1)
    print(f"-> {out}")
    return 0


def sheets(out: Path, Q: dict):
    """Side-by-side sheet per scan for human review (local only): each capture's image area scaled to a common height with
    Lanczos (so the sheet itself adds no nearest-neighbour pattern) plus a 3x enlarged central detail taken with nearest
    neighbour from the CAPTURED pixels (so the detail shows exactly what each viewer put on the screen)."""
    loc = out / "_local_screens"
    for code, R in Q["scans"].items():
        tiles = []
        names = [n for n in ("v8_default_slab2.5_smooth", "v110_native_nearest", "v111_native_smooth", "v111_native_nearest", "v111_slab2.5_smooth",
                             "v111_slab5_smooth") if n in R.get("captures", {})]
        ref = loc / f"{code}_ref_native_1to1.png"
        for n in ["REF"] + names:
            if n == "REF":
                im = Image.open(ref).convert("RGB")
                full = im.resize((int(im.width * 700 / im.height), 700), Image.LANCZOS)
                cx, cy = im.width // 2, im.height // 2
                det = im.crop((cx - 100, cy - 100, cx + 100, cy + 100)).resize((300, 300), Image.NEAREST)
                label = "reference: native image, numpy grey, Lanczos (top) / pixels x1.5 (detail)"
            else:
                im = Image.open(loc / f"{code}_{n}.png").convert("RGB")
                x0, y0, w, h = R["captures"][n]["image_rect_px"]
                x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
                crop = im.crop((x0, y0, min(im.width, x0 + int(round(w))), min(im.height, y0 + int(round(h)))))
                full = crop.resize((int(crop.width * 700 / crop.height), 700), Image.LANCZOS)
                cx, cy = crop.width // 2, crop.height // 2
                det = crop.crop((cx - 100, cy - 100, cx + 100, cy + 100)).resize((300, 300), Image.NEAREST)
                label = n + f" ({R['captures'][n]['screen_px_per_image_px']} screen px per CT px)"
            tiles.append((label, full, det))
        W_ = sum(max(t[1].width, 300) for t in tiles) + 10 * (len(tiles) + 1)
        sheet = Image.new("RGB", (W_, 1060), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        x = 10
        for label, full, det in tiles:
            sheet.paste(full, (x, 30))
            sheet.paste(det, (x, 740))
            d.text((x, 8), label[:90], fill=(255, 220, 120))
            x += max(full.width, 300) + 10
        sheet.save(loc / f"{code}_side_by_side.png")


def layout(out: Path, a, port: int):
    """Layout of v1.10 and v1.11 pages loaded at each size: buffer vs box, centring, Fit, panel, full screen, views, letters."""
    res = {}
    sizes = [(1920, 1080, 1), (1536, 864, 1.25), (1280, 720, 1.5), (2560, 1440, 1), (3440, 1440, 1), (1366, 768, 1)]
    pages = {"v1.10": (a.v110 if a.v110.is_absolute() else ROOT / a.v110) / "PQ-21_clinical.html", "v1.11": out / "pages" / "PQ-21_clinical.html"}
    for ver, pg in pages.items():
        res[ver] = []
        for (w, h, dpr) in sizes:
            port += 1
            b = open_page(pg, port, w, h, dpr)
            try:
                c = b.c
                wait(c, PV_READY)
                time.sleep(0.8)
                row = {"size": f"{w}x{h}@{dpr}"}

                def probe(tag):
                    time.sleep(0.7)
                    r = c.js(BBOX_JS, 120)
                    out_ = []
                    for x in r:
                        bw, bh = x["buf"]
                        exp = [round(x["css"][0] * x["dpr"]), round(x["css"][1] * x["dpr"])]
                        x0, y0, x1, y1 = x["bbox"]
                        cxo = (x0 + x1 + 1) / 2 - bw / 2
                        cyo = (y0 + y1 + 1) / 2 - bh / 2
                        e = {"view": x["view"], "buffer_matches_box": [bw, bh] == exp, "buffer": [bw, bh], "box_x_dpr": exp,
                             "centre_offset_px": [round(cxo, 1), round(cyo, 1)],
                             "image_fills": "width" if (x1 - x0 + 1) >= bw - 2 else ("height" if (y1 - y0 + 1) >= bh - 2 else "neither"),
                             "image_frac": [round((x1 - x0 + 1) / bw, 3), round((y1 - y0 + 1) / bh, 3)]}
                        if ver == "v1.11":
                            ob = c.js(f"window.__pv.oriBoxes('{x['view']}')")
                            T = c.js(f"window.__pv.xform('{x['view']}')")
                            d_ = x["dpr"]
                            L, Tp, Rr, Bt = T["x0"] / d_, T["y0"] / d_, (T["x0"] + T["w"]) / d_, (T["y0"] + T["h"]) / d_
                            inside = all(L - 1 <= bx[0] and bx[0] + bx[2] <= Rr + 1 and Tp - 1 <= bx[1] and bx[1] + bx[3] <= Bt + 1 for bx in ob.values())
                            e["orientation_letters_inside_image"] = inside
                        out_.append(e)
                    row[tag] = out_
                probe("initial_axial")
                vh = c.js("document.getElementById('views').getBoundingClientRect().height / innerHeight")
                row["views_height_frac"] = round(vh, 3)
                c.js("window.__pv.togglePanel()")
                probe("panel_hidden")
                c.js("window.__pv.togglePanel()")
                probe("panel_shown_again")
                c.js("document.getElementById('bFull').click()")
                probe("full_screen")
                c.js("document.getElementById('bExit').click()")
                probe("full_screen_exited")
                for v in ("co", "sa"):
                    c.js(f"window.__pv.setView('{v}')")
                    probe(f"view_{v}")
                c.js("window.__pv.setLayout(3)")
                probe("three_views")
                c.js("window.__pv.setView('ax')")
                res[ver].append(row)
                bad = [(k, e) for k, v in row.items() if isinstance(v, list) for e in v
                       if not e["buffer_matches_box"] or max(abs(e["centre_offset_px"][0]), abs(e["centre_offset_px"][1])) > 1.5 or e["image_fills"] == "neither"
                       or e.get("orientation_letters_inside_image") is False]
                print(f"layout {ver} {row['size']}: views {row['views_height_frac']}, problems {len(bad)}" + (f" e.g. {bad[0]}" if bad else ""), flush=True)
            finally:
                b.close()
    (out / "layout.json").write_text(jdump(res), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
