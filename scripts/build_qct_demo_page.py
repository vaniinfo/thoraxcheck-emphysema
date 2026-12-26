"""Clinical demonstration page (NOT a blinded reading page): CT viewer v8 (unchanged: lobe outlines, "Below -950 HU" outline,
Measure HU, slab / thin slices, windows) next to a results panel with
  * Measurements  whole-lung, side, zone and lobar values from the SAVED quantitative CT run (EM1 engine, configs/emphysema_quant_v1.json):
                  measured volume, LAA-950 (primary, strict <), LAV-950, Perc15, mean / median HU; LAA-950 with <= and without exclusions
                  beside it. Nothing is re-measured: values are copied from runs/EM1_quant_*/scans/<case>.json.
  * HU histogram  interactive, 10 HU bins: whole lung from the saved run; each lobe recounted from the saved measured-lung mask
                  (runs/EM1_quant_*/overlays, 1 = measured lung, 2 = below -950 HU) and the saved lobe masks. The build stops unless the
                  lobe counts add up to the saved whole-lung histogram bin by bin and each lobe's LAA-950 equals the saved value.
  * 3D lungs      WebGL surfaces of the five TotalSegmentator lobe masks (marching cubes on the saved masks, display only) and the
                  measured voxels below -950 HU as points (every k-th voxel, k stated on the page), with the current axial image shown
                  as a plane. Rotate, zoom, view presets, lobes on / off, colour by lobe, orientation letters computed from the affine.
  * Method and quality  kernel, slice thickness, noise, suitability, exclusions, what is and is not removed (vessels are NOT removed:
                  the primary method is unchanged; vessel handling needs the lead's approval).
No model is run. Masks, QCT values and overlays are saved development outputs. Demonstration cases must be outside the physician pilot
and every reserved cohort (checked by the caller, scripts/build_qct_demo.py). Research measurements only; not a diagnosis; not
clinically validated. One self-contained HTML file; works offline; sends nothing.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import html as H
import json
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage
from skimage.measure import marching_cubes

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import viewer_v7 as v7  # noqa: E402
import viewer_v8 as v8  # noqa: E402
from lung_ct.emphysema import densitometry as D  # noqa: E402

DEMO_BUILD = "qct_demo_v1_viewer_v8_mesh3d_hist"
TS = {"RUL": ("lung_upper_lobe_right", 30), "RML": ("lung_middle_lobe_right", 31), "RLL": ("lung_lower_lobe_right", 32),
      "LUL": ("lung_upper_lobe_left", 28), "LLL": ("lung_lower_lobe_left", 29)}
LONG = {"lung": "Whole lung", "right": "Right lung", "left": "Left lung", "upper": "Upper lobes (RUL + LUL)", "lower": "Lower lobes (RLL + LLL)",
        "RUL": "Right upper lobe", "RML": "Right middle lobe", "RLL": "Right lower lobe", "LUL": "Left upper lobe", "LLL": "Left lower lobe"}
ROWS = ["lung", "right", "left", "upper", "lower", "RUL", "RML", "RLL", "LUL", "LLL"]
LAA_COLOUR = "#f2a600"
Q = 0.1          # mm per quantisation step of mesh and point coordinates
MAX_POINTS = 50_000


def _mesh(mask: np.ndarray, affine: np.ndarray, step: int) -> tuple[np.ndarray, np.ndarray]:
    idx = np.argwhere(mask)
    lo = np.maximum(idx.min(0) - 2, 0)
    hi = np.minimum(idx.max(0) + 3, mask.shape)
    sub = ndimage.gaussian_filter(mask[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]].astype(np.float32), 1.0)
    v, f, _, _ = marching_cubes(sub, 0.5, step_size=step, allow_degenerate=False)
    v = v + lo
    return v @ affine[:3, :3].T + affine[:3, 3], f.astype(np.uint32)


def _crop(hu: np.ndarray, affine: np.ndarray):
    """The crop of the study pages: body bounding box + 8 voxels (same rule as study_page.build)."""
    body = ndimage.binary_opening(hu > -500, iterations=2)
    idx = np.argwhere(body)
    lo = np.maximum(idx.min(0) - 8, 0)
    hi = np.minimum(idx.max(0) + 9, hu.shape)
    sl = tuple(slice(a, b) for a, b in zip(lo, hi))
    aff = affine.copy()
    aff[:3, 3] = (affine @ np.append(lo, 1.0))[:3]
    return sl, aff


def build(ct_file: Path, seg_dir: Path, qct_json: Path, overlay_file: Path, demo_id: str, source_note: str, out: Path, step: int = 2,
          role: str = "", case_note: str = "") -> dict:
    img = nib.load(str(ct_file))
    hu = np.asanyarray(img.dataobj).astype(np.float32)
    affine = img.affine.astype(float)
    q = json.loads(qct_json.read_text(encoding="utf-8"))
    den = q["densitometry"]
    ovi = nib.load(str(overlay_file))
    if tuple(ovi.shape[:3]) != hu.shape or np.abs(ovi.affine - affine).max() > 1e-3:
        raise SystemExit("saved overlay is not on the grid of the scan")
    ov = np.asanyarray(ovi.dataobj).astype(np.uint8)
    valid, low = ov >= 1, ov == 2
    checks = {}
    checks["valid_voxels_equal_saved"] = int(valid.sum()) == den["exclusions"]["valid_voxels"]
    checks["low_voxels_match_saved_laa950"] = abs(100.0 * low.sum() / valid.sum() - den["regions"]["lung"]["laa_pct"]["-950"]) < 0.001
    checks["low_is_below_minus950"] = bool((hu[low] < -950).all()) and not bool(((hu < -950) & valid & ~low).any())
    lobes = {}
    for n, (fname, _) in TS.items():
        p = seg_dir / "total" / f"{fname}.nii.gz"
        m = nib.load(str(p))
        if tuple(m.shape[:3]) != hu.shape or np.abs(m.affine - affine).max() > 1e-3:
            raise SystemExit(f"{p}: not on the grid of the scan")
        lobes[n] = np.asanyarray(m.dataobj) > 0
    # lobe index exactly as densitometry assigns it (first lobe in D.LOBES order keeps an overlapping voxel)
    lobe_idx = np.zeros(hu.shape, np.uint8)
    for i, n in enumerate(D.LOBES, start=1):
        lobe_idx[lobes[n] & (lobe_idx == 0)] = i
    # histograms: whole lung saved; lobes recounted and checked
    edges = np.asarray(den["histogram"]["edges_hu"], float)
    hist = {"edges": [int(e) for e in edges], "regions": {}}
    saved = np.asarray(den["histogram"]["counts"], np.int64)
    hist["regions"]["lung"] = {"counts": saved.tolist(), "below": den["histogram"]["below_first_edge"], "above": den["histogram"]["above_last_edge"], "source": "saved"}
    tot = np.zeros_like(saved)
    i950 = int(np.where(edges == -950)[0][0])
    for i, n in enumerate(D.LOBES, start=1):
        vals = hu[valid & (lobe_idx == i)]
        c, _ = np.histogram(vals, bins=edges)
        below, above = int((vals < edges[0]).sum()), int((vals >= edges[-1]).sum())
        tot += c
        laa = 100.0 * (c[:i950].sum() + below) / vals.size
        checks[f"laa950_{n}_from_recount_equals_saved"] = abs(laa - den["regions"][n]["laa_pct"]["-950"]) < 0.001
        hist["regions"][n] = {"counts": c.tolist(), "below": below, "above": above, "source": "recounted from saved mask"}
    checks["lobe_histograms_add_up_to_saved_whole_lung"] = bool(np.array_equal(tot, saved))
    for g, members in den["definitions"]["groups"].items():
        if g in ("middle", "lung") or not all(m in D.LOBES for m in members):
            continue
        hist["regions"][g] = {"counts": np.sum([hist["regions"][m]["counts"] for m in members], axis=0).tolist(),
                              "below": sum(hist["regions"][m]["below"] for m in members), "above": sum(hist["regions"][m]["above"] for m in members),
                              "source": "sum of lobes"}
    checks = {k2: bool(v) for k2, v in checks.items()}
    if not all(checks.values()):
        raise SystemExit(f"consistency checks failed: {[k for k, v in checks.items() if not v]}")
    # 3D: lobe surfaces + low-attenuation points
    meshes, pts, pl = {}, [], []
    for n in D.LOBES:
        meshes[n] = _mesh(lobes[n], affine, step)
    lidx = np.argwhere(low)
    k = max(1, int(np.ceil(len(lidx) / MAX_POINTS)))
    lidx = lidx[::k]
    plobe = lobe_idx[tuple(lidx.T)]
    order = np.argsort(plobe, kind="stable")
    lidx, plobe = lidx[order], plobe[order]
    pworld = lidx @ affine[:3, :3].T + affine[:3, 3]
    allv = np.vstack([m[0] for m in meshes.values()] + [pworld])
    origin = allv.min(0) - 1.0
    blob, parts = bytearray(), {}

    def add(name, arr):
        while len(blob) % 4:
            blob.append(0)
        parts[name] = [len(blob), int(arr.size), str(arr.dtype)]
        blob.extend(np.ascontiguousarray(arr).tobytes())
    for n, (vv, ff) in meshes.items():
        add(f"{n}_v", np.round((vv - origin) / Q).astype("<u2"))
        add(f"{n}_f", ff.astype("<u4"))
    add("pts", np.round((pworld - origin) / Q).astype("<u2"))
    ranges = {n: [int(np.searchsorted(plobe, i)), int(np.searchsorted(plobe, i, side="right"))] for i, n in enumerate(D.LOBES, start=1)}
    mesh_meta = {"origin": [float(x) for x in origin], "q_mm": Q, "parts": parts, "lobes": list(D.LOBES), "point_lobe_ranges": ranges,
                 "points_shown": int(len(lidx)), "points_total": int(low.sum()), "point_stride": k, "triangles": {n: int(len(m[1])) for n, m in meshes.items()},
                 "step": step, "colours": {n: v7.label_colour(TS[n][1]) for n in D.LOBES}, "laa_colour": LAA_COLOUR,
                 "lung_box_mm": [[float(x) for x in np.vstack([m[0] for m in meshes.values()]).min(0)], [float(x) for x in np.vstack([m[0] for m in meshes.values()]).max(0)]]}
    gz = gzip.compress(bytes(blob), 6)
    b64 = base64.b64encode(gz).decode()
    mesh_html = "".join(f'<script type="application/octet-stream" class="m3" data-part="{i}">{b64[j:j + 4_000_000]}</script>\n'
                        for i, j in enumerate(range(0, len(b64), 4_000_000)))
    # 2D viewer page (v8, unchanged) on the study-page crop
    sl, caff = _crop(hu, affine)
    ct_arr = np.clip(hu[sl], -1024, 3071).astype(np.int16)
    ts_lab = np.zeros(hu.shape, np.uint8)
    for n in D.LOBES:
        ts_lab[lobes[n] & (ts_lab == 0)] = TS[n][1]
    tr = seg_dir / "total" / "trachea.nii.gz"
    if tr.exists():
        ts_lab[(np.asanyarray(nib.load(str(tr)).dataobj) > 0) & (ts_lab == 0)] = 57
    maps = {"tsseg": ts_lab[sl]}
    aw = seg_dir / "lung_vessels" / "lung_airways.nii.gz"
    if aw.exists():
        maps["tsaw"] = (np.asanyarray(nib.load(str(aw)).dataobj) > 0).astype(np.uint8)[sl] * 132
    names = json.loads((ROOT / "configs" / "nvsegment_ct_v1.json").read_text(encoding="utf-8"))["class_names"]
    page = v8.standalone_page(demo_id, ct_arr, caff, overlays={"laa950": ("Below -950 HU (measured lung)", LAA_COLOUR, low[sl].astype(np.uint8))},
                              label_maps=maps, names=names)
    checks["overlay_inside_viewer_crop"] = bool(int(low[sl].sum()) == int(low.sum()))
    if not checks["overlay_inside_viewer_crop"]:
        raise SystemExit("some measured voxels below -950 HU lie outside the viewer crop")
    # wording of the reused viewer that belongs to the earlier assessment pages (asserted, exact): this is a quantitative CT demonstration
    for old, new, nmin in WORDING:
        k = page.count(old)
        if k < nmin:
            raise SystemExit(f"expected wording not found in the v8 page: {old!r}")
        page = page.replace(old, new)
    del hu, ov, lobes, lobe_idx, ts_lab
    acq = q.get("acquisition", {})
    table = {r: {k2: den["regions"][r].get(k2) for k2 in ("voxels", "volume_ml", "mean_hu", "median_hu", "sd_hu", "perc15_hu", "laa950_le_pct")}
             | {"laa950_pct": den["regions"][r]["laa_pct"]["-950"], "lav950_ml": den["regions"][r]["lav_ml"]["-950"], "laa910_pct": den["regions"][r]["laa_pct"]["-910"]}
             for r in ROWS}
    demo = {"build": DEMO_BUILD, "demo_id": demo_id, "rows": ROWS, "long": LONG, "table": table, "hist": hist, "mesh": mesh_meta,
            "quality": {"status": q["status"], "reasons": [r.get("code") + ": " + r.get("detail", "") for r in q.get("reasons", [])],
                        "kernel_class": acq.get("kernel_class"), "reconstruction": acq.get("reconstruction"), "slice_thickness_mm": acq.get("slice_thickness_mm_inferred"),
                        "z_spacing_mm": acq.get("z_spacing_mm"), "pixel_mm": acq.get("pixel_mm"), "noise_sd_hu": acq.get("noise_sd_hu"), "contrast": acq.get("contrast"),
                        "manufacturer": acq.get("manufacturer"), "model": acq.get("model")},
            "exclusions": den["exclusions"], "lung_unreduced": den["lung_unreduced"], "definitions": {k2: den["definitions"][k2] for k2 in ("laa", "laa950_le", "perc15", "valid_lung")},
            "source": source_note, "checks": checks, "role": role, "case_note": case_note}
    page = page.replace("<title>" + demo_id + "</title>", "<title>" + H.escape(demo_id) + " - ThoraxCheck QCT demonstration</title>", 1)
    page = page.replace("</style></head>", DEMO_CSS + "</style></head>", 1)
    i = page.index("<div class='page'>") + len("<div class='page'>")
    j = page.index("</div>\n<script>\n", i)
    note_html = (f'<div class="ban" style="background:#eef4ff;border-color:#9db7e8"><b>{H.escape(role)}.</b> {H.escape(case_note)}</div>' if role else '')
    page = page[:j] + PANEL_HTML.replace("__DEMO_ID__", H.escape(demo_id)).replace("__CASE_NOTE__", note_html) + page[j:]
    page = page.replace("\n</body></html>", "\n" + mesh_html + "<script>\nconst DEMO = " + json.dumps(demo) + ";\n" + DEMO_JS + "\n</script>\n</body></html>")
    import re as _re
    visible = _re.sub(r'<script type="application/octet-stream"[^>]*>[^<]*</script>\n', "", page)
    left = [w for w in FORBIDDEN_DEMO if w.lower() in visible.lower()]
    if left:
        raise SystemExit(f"assessment wording left in the demonstration page: {left}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return {"demo_id": demo_id, "file": str(out), "bytes": out.stat().st_size, "sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "checks": checks,
            "triangles": mesh_meta["triangles"], "points_shown": mesh_meta["points_shown"], "points_total": mesh_meta["points_total"], "point_stride": k,
            "mesh_gz_bytes": len(gz), "ct_shape_cropped": list(ct_arr.shape)}


WORDING = [
    ("You can already use the grading form on the right.", "The measurements on the right can be read while the scan loads.", 1),
    ("Your grades are saved in this browser and are not affected.", "The measurements on the right are not affected.", 1),
    ("TotalSegmentator (used by the tool)", "TotalSegmentator (saved masks)", 3),
    ("The second model is shown for comparison only: no answer or measurement on this page uses it.", "Only the saved TotalSegmentator masks are shown.", 1),
    ("(the emphysema measure)", "(the measured lung of the quantitative CT method)", 1),
    ("not checked by a reader", "not checked by a person", 1),
    ('"empty": ["TotalSegmentator: Heart + aorta"]', '"empty": []', 1),      # heart / aorta masks are not part of this page
]
FORBIDDEN_DEMO = ("grading form", "your grades", "used by the tool", "no answer", "the emphysema measure", "Save & Export", "Who is reading")

DEMO_CSS = """
.page{display:flex !important;height:100vh}.page>.viewer{flex:1 1 auto;min-width:0;height:100%}
#lobebtn{display:none !important}
#demo{flex:0 0 min(46vw,760px);height:100vh;display:flex;flex-direction:column;background:#f6f7f9;color:#111;border-left:1px solid #c9ced6;font:14px/1.4 'Segoe UI',Arial,sans-serif}
#demo h1{font-size:17px;margin:0}#demo .hd{padding:10px 14px 8px;background:#fff;border-bottom:1px solid #d9dde3}
#demo .ban{margin-top:6px;padding:6px 9px;background:#fff7e6;border:1px solid #f0c36d;border-radius:6px;font-size:12.5px}
#demo .tabs{display:flex;gap:2px;padding:6px 10px 0;background:#eef0f3;border-bottom:1px solid #d9dde3}
#demo .tabs button{border:1px solid #c9ced6;border-bottom:none;background:#e3e6ea;color:#222;border-radius:7px 7px 0 0;padding:6px 13px;cursor:pointer;font-size:14px}
#demo .tabs button.on{background:#fff;font-weight:600}
#demo .tab{display:none;flex:1;min-height:0;overflow:auto;padding:10px 14px;background:#fff}#demo .tab.on{display:block}
#demo table.q{border-collapse:collapse;width:100%;font-size:13.5px}#demo table.q th,#demo table.q td{padding:4px 7px;border-bottom:1px solid #e5e7eb;text-align:right;white-space:nowrap}
#demo table.q th:first-child,#demo table.q td:first-child{text-align:left}#demo table.q tr.grp td{background:#f3f4f6;font-weight:600}
#demo table.q tbody tr{cursor:pointer}#demo table.q tbody tr:hover td{background:#eef4ff}#demo table.q tbody tr.sel td{background:#dbe7ff}
#demo .laa{font-weight:700;color:#8a4b00}#demo .note{color:#555;font-size:12.5px;margin:6px 0}
#demo .sw{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:5px;vertical-align:-1px}
#histwrap{position:relative}#hist{width:100%;height:320px;display:block}
#htip{position:absolute;pointer-events:none;background:#111;color:#fff;font-size:12px;padding:4px 7px;border-radius:5px;display:none;white-space:nowrap}
#hsel{font-size:14px;padding:3px 6px}
#demo #t3d.on{display:flex;flex-direction:column;padding:0}
#g3wrap{position:relative;flex:1;min-height:280px;background:#0b0f16}
#g3,#g3o{position:absolute;left:0;top:0;width:100%;height:100%}#g3o{pointer-events:none}
#g3ctl{padding:7px 10px;background:#fff;border-top:1px solid #d9dde3;display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;font-size:13px}
#g3ctl button{padding:3px 9px;border:1px solid #c3cad3;border-radius:6px;background:#fff;color:#111;cursor:pointer}#g3ctl button.on{background:#2f6feb;color:#fff;border-color:#2f6feb}
#g3ctl label{white-space:nowrap;cursor:pointer}#g3msg{position:absolute;left:12px;top:10px;color:#e6edf7;font-size:13px}
#demo dl{display:grid;grid-template-columns:max-content 1fr;gap:3px 12px;margin:6px 0}#demo dt{color:#555}#demo dd{margin:0}
"""

PANEL_HTML = """
<div id="demo">
 <div class="hd"><h1>__DEMO_ID__ &mdash; ThoraxCheck quantitative CT demonstration</h1>
  <div class="ban"><b>Research demonstration only.</b> A development case from a public, de-identified research dataset; not part of the
  blinded physician pilot. Segmentation and quantitative values are research outputs: not a diagnosis and not clinically validated.
  Low attenuation is not the same as emphysema.</div>__CASE_NOTE__</div>
 <div class="tabs"><button data-t="tq" class="on">Measurements</button><button data-t="th">HU histogram</button><button data-t="t3d">3D lungs</button><button data-t="tm">Method &amp; quality</button></div>
 <div class="tab on" id="tq">
  <div class="note">Measured lung = the five lobes minus a one-voxel outer layer and minus the airways (dilated by one voxel); pulmonary vessels
  are inside the measured lung. LAA-950 = share of measured-lung voxels below &minus;950 HU. Click a row to show its histogram and to highlight it in 3D.<br><b>One definition throughout:</b> the amber outline on the CT, the histogram bins below &minus;950 HU, the 3D points and the LAA-950 column all count the same voxels of the same measured lung.</div>
  <table class="q" id="qtab"><thead><tr><th>Region</th><th>Volume (mL)</th><th>LAA-950 (%)</th><th>LAV-950 (mL)</th><th>Perc15 (HU)</th><th>Mean HU</th><th>Median HU</th></tr></thead><tbody></tbody></table>
  <div class="note" id="qnote"></div>
 </div>
 <div class="tab" id="th">
  <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><b>Region</b> <select id="hsel"></select> <span id="hsum"></span></div>
  <div id="histwrap"><canvas id="hist"></canvas><div id="htip"></div></div>
  <div class="note" id="hnote"></div>
 </div>
 <div class="tab" id="t3d">
  <div id="g3wrap"><canvas id="g3"></canvas><canvas id="g3o"></canvas><div id="g3msg">Loading 3D&hellip;</div></div>
  <div id="g3ctl">
   <span><b>View</b> <button data-p="front" class="on">Front</button><button data-p="back">Back</button><button data-p="right">Right</button><button data-p="left">Left</button><button data-p="feet">From feet</button></span>
   <label><input type="checkbox" id="g3laa" checked> <span class="sw" style="background:#f2a600"></span>Below &minus;950 HU</label>
   <label><input type="checkbox" id="g3col"> Colour by lobe</label>
   <label><input type="checkbox" id="g3plane" checked> Current axial image</label>
   <label>Lung opacity <input type="range" id="g3op" min="5" max="100" value="22" style="width:90px;vertical-align:middle"></label>
   <span id="g3lobes"></span>
   <div class="note" id="g3note" style="flex-basis:100%;margin:0"></div>
  </div>
 </div>
 <div class="tab" id="tm"><div id="mbody"></div></div>
</div>
"""

DEMO_JS = r"""
(() => {
 const $ = s => document.querySelector(s), E = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
 const T = DEMO.table, LOB = DEMO.mesh.lobes, COL = DEMO.mesh.colours, f1 = x => (x === null || x === undefined) ? '—' : (Math.round(x * 10) / 10).toLocaleString('en-US', {minimumFractionDigits: 1, maximumFractionDigits: 1});
 const f0 = x => (x === null || x === undefined) ? '—' : Math.round(x).toLocaleString('en-US');
 const st = window.__demo = {sel: 'lung', ready3d: false, err3d: null};
 // ---------- tabs ----------
 document.querySelectorAll('#demo .tabs button').forEach(b => b.onclick = () => {
   document.querySelectorAll('#demo .tabs button').forEach(x => x.classList.toggle('on', x === b));
   document.querySelectorAll('#demo .tab').forEach(x => x.classList.toggle('on', x.id === b.dataset.t));
   if (b.dataset.t === 'th') drawHist(); if (b.dataset.t === 't3d') start3d(); });
 // ---------- measurements ----------
 const tb = $('#qtab tbody');
 DEMO.rows.forEach(r => { const t = T[r], tr = document.createElement('tr'); tr.dataset.r = r; if (r === 'lung') tr.className = 'grp';
   const sw = COL[r] ? '<span class="sw" style="background:' + COL[r] + '"></span>' : '';
   tr.innerHTML = '<td>' + sw + E(DEMO.long[r]) + '</td><td>' + f0(t.volume_ml) + '</td><td class="laa">' + f1(t.laa950_pct) + '</td><td>' + f0(t.lav950_ml) + '</td><td>' + f0(t.perc15_hu) + '</td><td>' + f0(t.mean_hu) + '</td><td>' + f0(t.median_hu) + '</td>';
   tr.onclick = () => select(r); tb.appendChild(tr); });
 const L = T.lung, X = DEMO.exclusions;
 $('#qnote').innerHTML = 'Whole lung: LAA-950 ' + f1(L.laa950_pct) + ' % with strict &lt; (primary); ' + f1(L.laa950_le_pct) + ' % with &le; &minus;950; ' + f1(X.laa950_pct_without_exclusions) +
   ' % without removing the outer layer and airways. LAA-910 ' + f1(L.laa910_pct) + ' %. Volumes are of the measured lung (' + f0(DEMO.lung_unreduced.volume_ml) + ' mL as segmented, ' + f1(X.removed_pct_of_lung) + ' % removed). Lobar values use the lobe outlines of the segmentation model; fissure position affects them.';
 function select(r) { st.sel = r; document.querySelectorAll('#qtab tbody tr').forEach(x => x.classList.toggle('sel', x.dataset.r === r)); $('#hsel').value = r; drawHist(); draw3d(); }
 // ---------- histogram ----------
 const HS = DEMO.hist, ED = HS.edges, LO = -1100, HI = -500;
 DEMO.rows.forEach(r => { const o = document.createElement('option'); o.value = r; o.textContent = DEMO.long[r]; $('#hsel').appendChild(o); });
 $('#hsel').onchange = e => select(e.target.value);
 let hbars = [];
 function drawHist() {
   const cv = $('#hist'); if (!cv.offsetParent) return; const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, Hh = cv.clientHeight; cv.width = W * dpr; cv.height = Hh * dpr;
   const c = cv.getContext('2d'); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, Hh);
   const R = HS.regions[st.sel], n = T[st.sel].voxels, pc = R.counts.map(x => 100 * x / n);
   const i0 = ED.indexOf(LO), i1 = ED.indexOf(HI), ymax = Math.max(...pc.slice(i0, i1)) * 1.12 || 1, pl = 48, pr = 12, pt = 14, pb = 38, w = W - pl - pr, h = Hh - pt - pb;
   const xs = v => pl + (v - LO) / (HI - LO) * w, ys = p => pt + h - p / ymax * h;
   c.strokeStyle = '#e5e7eb'; c.fillStyle = '#555'; c.font = '12px Segoe UI, Arial'; c.lineWidth = 1;
   const step = ymax > 8 ? 2 : ymax > 4 ? 1 : 0.5;
   for (let y = 0; y <= ymax; y += step) { c.beginPath(); c.moveTo(pl, ys(y)); c.lineTo(pl + w, ys(y)); c.stroke(); c.textAlign = 'right'; c.fillText(y.toFixed(step < 1 ? 1 : 0), pl - 6, ys(y) + 4); }
   c.textAlign = 'center'; for (let v = LO; v <= HI; v += 100) c.fillText(v, xs(v), pt + h + 16);
   c.fillText('HU (10 HU bins)', pl + w / 2, Hh - 4); c.save(); c.translate(12, pt + h / 2); c.rotate(-Math.PI / 2); c.fillText('% of region voxels', 0, 0); c.restore();
   hbars = [];
   for (let i = i0; i < i1; i++) { const x0 = xs(ED[i]) + 1, x1 = xs(ED[i + 1]) - 1, y = ys(pc[i]);
     c.fillStyle = ED[i] < -950 ? DEMO.mesh.laa_colour : '#64748b'; const bw = Math.max(1, x1 - x0); c.fillRect(x0, y, bw, pt + h - y); hbars.push({x0: x0 - 1, x1: x1 + 1, i: i}); }
   const xl = xs(-950); c.strokeStyle = '#111'; c.setLineDash([4, 3]); c.beginPath(); c.moveTo(xl, pt); c.lineTo(xl, pt + h); c.stroke(); c.setLineDash([]);
   c.fillStyle = '#111'; c.textAlign = 'left'; c.fillText('−950 HU', xl + 4, pt + 10);
   const t = T[st.sel];
   $('#hsum').innerHTML = '<span class="sw" style="background:' + DEMO.mesh.laa_colour + '"></span>bins below −950 HU = LAA-950 <b>' + f1(t.laa950_pct) + ' %</b> of ' + f0(n) + ' voxels';
   const out = R.counts.slice(0, i0).reduce((a, b) => a + b, 0) + R.below, up = R.counts.slice(i1).reduce((a, b) => a + b, 0) + R.above;
   $('#hnote').textContent = 'Shown: −1100 to −500 HU. Outside the plot: ' + f1(100 * out / n) + ' % below −1100 HU and ' + f1(100 * up / n) + ' % above −500 HU (vessels, airway walls, dense lung). Source: ' + R.source + '.';
   st.hist = {region: st.sel, n: n, pct_below_950: 100 * (R.counts.slice(0, ED.indexOf(-950)).reduce((a, b) => a + b, 0) + R.below) / n};
 }
 $('#hist').addEventListener('mousemove', e => { const r = $('#hist').getBoundingClientRect(), x = e.clientX - r.left, b = hbars.find(q => x >= q.x0 && x < q.x1), tip = $('#htip');
   if (!b) { tip.style.display = 'none'; return; } const R = HS.regions[st.sel], n = T[st.sel].voxels;
   tip.textContent = ED[b.i] + ' to ' + ED[b.i + 1] + ' HU: ' + f0(R.counts[b.i]) + ' voxels (' + (100 * R.counts[b.i] / n).toFixed(2) + ' %)'; tip.style.display = 'block';
   tip.style.left = Math.min(x + 10, r.width - 220) + 'px'; tip.style.top = (e.clientY - r.top - 28) + 'px'; });
 $('#hist').addEventListener('mouseleave', () => { $('#htip').style.display = 'none'; });
 window.addEventListener('resize', () => { drawHist(); draw3d(); });
 // ---------- method & quality ----------
 const Qy = DEMO.quality;
 $('#mbody').innerHTML = '<h3 style="margin:4px 0">Scan</h3><dl>' +
   [['Reconstruction', Qy.reconstruction], ['Kernel class', Qy.kernel_class], ['Slice thickness', Qy.slice_thickness_mm ? Qy.slice_thickness_mm + ' mm (inferred from the series description)' : 'not recorded'],
    ['Slice spacing / pixel', Qy.z_spacing_mm + ' mm / ' + Qy.pixel_mm + ' mm'], ['Noise SD', Qy.noise_sd_hu + ' HU'], ['Contrast', Qy.contrast], ['Scanner', (Qy.manufacturer || '') + ' ' + (Qy.model || '')],
    ['Suitability', Qy.status + (Qy.reasons.length ? ' — ' + Qy.reasons.join('; ') : '')]].map(r => '<dt>' + E(r[0]) + '</dt><dd>' + E(r[1]) + '</dd>').join('') + '</dl>' +
   '<h3 style="margin:10px 0 4px">Method (unchanged primary method)</h3><dl>' +
   [['Measured lung', DEMO.definitions.valid_lung], ['LAA', DEMO.definitions.laa], ['LAA with ≤', DEMO.definitions.laa950_le], ['Perc15', DEMO.definitions.perc15],
    ['Removed', f0(X.removed_by_erosion) + ' voxels outer layer, ' + f0(X.removed_by_airway) + ' voxels airway (' + f1(X.removed_pct_of_lung) + ' % of the segmented lung)'],
    ['Not removed', 'pulmonary vessels (segmented, but vessel exclusion is not part of the current method and needs approval)'],
    ['Segmentation', 'TotalSegmentator lobe and airway masks saved earlier; no model was run for this page'],
    ['3D surfaces', 'display only: smoothed marching-cubes surfaces of the lobe masks (every ' + DEMO.mesh.step + 'nd voxel); not used for any value'],
    ['3D points', (DEMO.mesh.point_stride === 1 ? 'every' : 'every ' + DEMO.mesh.point_stride + 'th') + ' measured voxel below −950 HU (' + f0(DEMO.mesh.points_shown) + ' of ' + f0(DEMO.mesh.points_total) + ')'],
    ['Case', DEMO.role ? DEMO.role + ': ' + DEMO.case_note : '—'], ['Source', DEMO.source]].map(r => '<dt>' + E(r[0]) + '</dt><dd>' + E(r[1]) + '</dd>').join('') + '</dl>' +
   '<div class="note">Limitations: values depend on kernel (sharp kernels raise LAA-950), slice thickness, noise, inspiration and scanner calibration; lobar values depend on the segmentation. ' +
   'They are research measurements for demonstration, not validated clinical results.</div>';
 // ---------- 3D (WebGL, display only) ----------
 let gl = null, prog = null, pprog = null, bufs = {}, R3 = null, zoom = 1, started = false;
 const M = DEMO.mesh, box = M.lung_box_mm, ctr = [0, 1, 2].map(i => (box[0][i] + box[1][i]) / 2), rad = Math.hypot(...[0, 1, 2].map(i => box[1][i] - box[0][i])) / 2;
 const PRE = {front: [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], back: [[1, 0, 0], [0, 0, 1], [0, -1, 0]], right: [[0, 1, 0], [0, 0, 1], [1, 0, 0]],
              left: [[0, -1, 0], [0, 0, 1], [-1, 0, 0]], feet: [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]};   // rows: screen right, screen up, toward the viewer (world RAS+)
 R3 = PRE.front.map(r => r.slice());
 const show = {}; LOB.forEach(n => show[n] = true);
 $('#g3lobes').innerHTML = LOB.map(n => '<label><input type="checkbox" data-l="' + n + '" checked> <span class="sw" style="background:' + COL[n] + '"></span>' + n + '</label>').join(' ');
 document.querySelectorAll('#g3lobes input').forEach(i => i.onchange = () => { show[i.dataset.l] = i.checked; draw3d(); });
 ['#g3laa', '#g3col', '#g3plane', '#g3op'].forEach(s => $(s).addEventListener('input', () => draw3d()));
 document.querySelectorAll('#g3ctl [data-p]').forEach(b => b.onclick = () => { R3 = PRE[b.dataset.p].map(r => r.slice()); zoom = 1;
   document.querySelectorAll('#g3ctl [data-p]').forEach(x => x.classList.toggle('on', x === b)); draw3d(); });
 $('#g3note').textContent = 'Drag to rotate, wheel to zoom. Surfaces: ' + Object.values(M.triangles).reduce((a, b) => a + b, 0).toLocaleString('en-US') + ' triangles. Points: ' + (M.point_stride === 1 ? 'all ' + M.points_total.toLocaleString('en-US') + ' measured voxels' : M.points_shown.toLocaleString('en-US') + ' of ' + M.points_total.toLocaleString('en-US') + ' measured voxels (every ' + M.point_stride + 'th, for display speed; the table and histogram use all of them)') + ' below −950 HU, seen through the whole depth of the lung, so thicker parts look denser: use the table and histogram for amounts. Display only.';
 function sh(t, src) { const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
 function pr(vs, fs) { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
   if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return p; }
 async function load() {
   const b64 = Array.from(document.querySelectorAll('script.m3')).sort((a, b) => a.dataset.part - b.dataset.part).map(s => s.textContent).join('');
   const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
   const buf = await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
   const part = (k, Ty) => { const p = M.parts[k]; return new Ty(buf, p[0], p[1]); };
   return {part: part};
 }
 async function start3d() {
   if (started) { draw3d(); return; } started = true;
   try {
     const cv = $('#g3'); gl = cv.getContext('webgl', {antialias: true, premultipliedAlpha: false}) ;
     if (!gl) throw new Error('WebGL is not available in this browser; the 2D viewer and the tables are unaffected.');
     if (!gl.getExtension('OES_element_index_uint')) throw new Error('this browser lacks 32-bit mesh indices');
     const D = await load(), O = M.origin, q = M.q_mm;
     prog = pr('attribute vec3 p;attribute vec3 n;uniform mat3 R;uniform vec3 c;uniform vec2 s;varying float l;void main(){vec3 e=R*(p-c);vec3 nn=normalize(R*n);l=0.35+0.65*abs(nn.z);gl_Position=vec4(e.x*s.x,e.y*s.y,-e.z*s.y*0.5,1.0);}',
              'precision mediump float;uniform vec4 col;varying float l;void main(){gl_FragColor=vec4(col.rgb*l,col.a);}');
     pprog = pr('attribute vec3 p;uniform mat3 R;uniform vec3 c;uniform vec2 s;uniform float ps;void main(){vec3 e=R*(p-c);gl_Position=vec4(e.x*s.x,e.y*s.y,-e.z*s.y*0.5,1.0);gl_PointSize=ps;}',
               'precision mediump float;uniform vec4 col;void main(){gl_FragColor=col;}');
     LOB.forEach(nm => { const vq = D.part(nm + '_v', Uint16Array), f = D.part(nm + '_f', Uint32Array), nv = vq.length / 3, v = new Float32Array(vq.length), nr = new Float32Array(vq.length);
       for (let i = 0; i < vq.length; i++) v[i] = O[i % 3] + vq[i] * q;
       for (let t = 0; t < f.length; t += 3) { const a = f[t] * 3, b = f[t + 1] * 3, c2 = f[t + 2] * 3;
         const ux = v[b] - v[a], uy = v[b + 1] - v[a + 1], uz = v[b + 2] - v[a + 2], wx = v[c2] - v[a], wy = v[c2 + 1] - v[a + 1], wz = v[c2 + 2] - v[a + 2];
         const nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx; for (const k of [a, b, c2]) { nr[k] += nx; nr[k + 1] += ny; nr[k + 2] += nz; } }
       const bv = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bv); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW);
       const bn = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bn); gl.bufferData(gl.ARRAY_BUFFER, nr, gl.STATIC_DRAW);
       const bi = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bi); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, f, gl.STATIC_DRAW);
       bufs[nm] = {v: bv, n: bn, i: bi, count: f.length}; });
     const pq = D.part('pts', Uint16Array), pv = new Float32Array(pq.length); for (let i = 0; i < pq.length; i++) pv[i] = O[i % 3] + pq[i] * q;
     bufs.pts = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bufs.pts); gl.bufferData(gl.ARRAY_BUFFER, pv, gl.STATIC_DRAW);
     bufs.plane = gl.createBuffer();
     $('#g3msg').textContent = ''; st.ready3d = true; draw3d();
     const cvs = $('#g3'); let dr = null;
     cvs.addEventListener('pointerdown', e => { dr = [e.clientX, e.clientY]; cvs.setPointerCapture(e.pointerId); });
     cvs.addEventListener('pointermove', e => { if (!dr) return; const dx = (e.clientX - dr[0]) * 0.01, dy = (e.clientY - dr[1]) * 0.01; dr = [e.clientX, e.clientY];
       const cy = Math.cos(dx), sy = Math.sin(dx), cx = Math.cos(dy), sx = Math.sin(dy);
       const Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]], mul = (A, B) => A.map(r => [0, 1, 2].map(j => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j]));
       R3 = mul(Rx, mul(Ry, R3)); document.querySelectorAll('#g3ctl [data-p]').forEach(x => x.classList.remove('on')); draw3d(); });
     cvs.addEventListener('pointerup', () => { dr = null; });
     cvs.addEventListener('wheel', e => { e.preventDefault(); zoom *= Math.exp(-e.deltaY * 0.001); zoom = Math.min(8, Math.max(0.3, zoom)); draw3d(); }, {passive: false});
     let lastZ = null; setInterval(() => { const z = curZ(); if (z !== lastZ) { lastZ = z; if ($('#t3d').classList.contains('on')) draw3d(); } }, 250);
   } catch (e) { st.err3d = String(e.message || e); $('#g3msg').textContent = '3D view not available: ' + st.err3d; }
 }
 function curZ() { const v = window.__viewer; if (!v || !v.ready) return null; return v.voxToMm(v.state().cur)[2]; }
 function hex(c, a) { return [parseInt(c.slice(1, 3), 16) / 255, parseInt(c.slice(3, 5), 16) / 255, parseInt(c.slice(5, 7), 16) / 255, a]; }
 function proj(w) { const cv = $('#g3'), W = cv.clientWidth, Hh = cv.clientHeight, s = zoom * 0.92 / rad * Math.min(W, Hh) / 2, d = [0, 1, 2].map(i => w[i] - ctr[i]);
   const e = R3.map(r => r[0] * d[0] + r[1] * d[1] + r[2] * d[2]); return [W / 2 + e[0] * s, Hh / 2 - e[1] * s, e[2]]; }
 function draw3d() {
   if (!st.ready3d) return; const cv = $('#g3'), ov = $('#g3o'); if (!cv.offsetParent) return;
   const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, Hh = cv.clientHeight; cv.width = ov.width = Math.round(W * dpr); cv.height = ov.height = Math.round(Hh * dpr);
   gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0.043, 0.059, 0.086, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST);
   const k = zoom * 0.92 / rad, sx = k * Math.min(W, Hh) / W, sy = k * Math.min(W, Hh) / Hh, Rm = new Float32Array([R3[0][0], R3[1][0], R3[2][0], R3[0][1], R3[1][1], R3[2][1], R3[0][2], R3[1][2], R3[2][2]]);
   const uni = (p) => { gl.useProgram(p); gl.uniformMatrix3fv(gl.getUniformLocation(p, 'R'), false, Rm); gl.uniform3fv(gl.getUniformLocation(p, 'c'), ctr); gl.uniform2f(gl.getUniformLocation(p, 's'), sx, sy); };
   const sel = st.sel, isLobe = LOB.includes(sel), inSel = n => sel === 'lung' || sel === n || (DEMO_GROUPS[sel] || []).includes(n);
   // points first (opaque)
   if ($('#g3laa').checked) { uni(pprog); gl.uniform1f(gl.getUniformLocation(pprog, 'ps'), 1.25 * dpr); gl.uniform4fv(gl.getUniformLocation(pprog, 'col'), hex(M.laa_colour, 0.9));
     gl.bindBuffer(gl.ARRAY_BUFFER, bufs.pts); const a = gl.getAttribLocation(pprog, 'p'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 3, gl.FLOAT, false, 0, 0);
     LOB.forEach(n => { const r = M.point_lobe_ranges[n]; if (show[n] && inSel(n) && r[1] > r[0]) gl.drawArrays(gl.POINTS, r[0], r[1] - r[0]); }); }
   // translucent surfaces
   uni(prog); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
   const op = $('#g3op').value / 100, byLobe = $('#g3col').checked, ap = gl.getAttribLocation(prog, 'p'), an = gl.getAttribLocation(prog, 'n');
   LOB.forEach(n => { if (!show[n]) return; const b = bufs[n], hl = sel !== 'lung' && inSel(n);
     const c = hex(byLobe || hl ? COL[n] : '#9fb3c8', Math.min(1, hl ? Math.max(op, 0.45) : (sel !== 'lung' ? op * 0.5 : op)));
     gl.uniform4fv(gl.getUniformLocation(prog, 'col'), c);
     gl.bindBuffer(gl.ARRAY_BUFFER, b.v); gl.enableVertexAttribArray(ap); gl.vertexAttribPointer(ap, 3, gl.FLOAT, false, 0, 0);
     gl.bindBuffer(gl.ARRAY_BUFFER, b.n); gl.enableVertexAttribArray(an); gl.vertexAttribPointer(an, 3, gl.FLOAT, false, 0, 0);
     gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b.i); gl.drawElements(gl.TRIANGLES, b.count, gl.UNSIGNED_INT, 0); });
   gl.disableVertexAttribArray(an);
   // current axial image as a plane
   const z = curZ(); st.planeZ = z;
   if ($('#g3plane').checked && z !== null) { const x0 = box[0][0] - 15, x1 = box[1][0] + 15, y0 = box[0][1] - 15, y1 = box[1][1] + 15;
     gl.bindBuffer(gl.ARRAY_BUFFER, bufs.plane); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z]), gl.DYNAMIC_DRAW);
     gl.vertexAttrib3f(an, 0, 0, 1); gl.uniform4fv(gl.getUniformLocation(prog, 'col'), [0.13, 0.83, 0.93, 0.28]); gl.vertexAttribPointer(ap, 3, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLE_FAN, 0, 4);
     uni(pprog); gl.uniform1f(gl.getUniformLocation(pprog, 'ps'), 1); gl.uniform4fv(gl.getUniformLocation(pprog, 'col'), [0.13, 0.83, 0.93, 1]);
     const aq = gl.getAttribLocation(pprog, 'p'); gl.bindBuffer(gl.ARRAY_BUFFER, bufs.plane); gl.enableVertexAttribArray(aq); gl.vertexAttribPointer(aq, 3, gl.FLOAT, false, 0, 0); gl.lineWidth(2); gl.drawArrays(gl.LINE_LOOP, 0, 4); }
   gl.depthMask(true); gl.disable(gl.BLEND);
   // orientation letters (from the same rotation as the image) and a scale note
   const c2 = ov.getContext('2d'); c2.setTransform(dpr, 0, 0, dpr, 0, 0); c2.clearRect(0, 0, W, Hh); c2.font = 'bold 15px Segoe UI, Arial'; c2.textAlign = 'center'; c2.textBaseline = 'middle';
   const g0 = [46, Hh - 46], dirs = {R: [1, 0, 0], L: [-1, 0, 0], A: [0, 1, 0], P: [0, -1, 0], S: [0, 0, 1], I: [0, 0, -1]};
   st.letters = {};
   for (const [t, d] of Object.entries(dirs)) { const e = R3.map(r => r[0] * d[0] + r[1] * d[1] + r[2] * d[2]), len = Math.hypot(e[0], e[1]); st.letters[t] = [e[0], e[1]];
     if (len < 0.35) continue; c2.strokeStyle = 'rgba(230,237,247,.6)'; c2.lineWidth = 1.5; c2.beginPath(); c2.moveTo(g0[0], g0[1]); c2.lineTo(g0[0] + e[0] * 26, g0[1] - e[1] * 26); c2.stroke();
     c2.fillStyle = '#e6edf7'; c2.fillText(t, g0[0] + e[0] * 36, g0[1] - e[1] * 36);
     const edge = [W / 2 + e[0] / len * (W / 2 - 16), Hh / 2 - e[1] / len * (Hh / 2 - 16)]; if (len > 0.9) { c2.fillStyle = '#facc15'; c2.fillText(t, edge[0], edge[1]); } }
   c2.font = '12px Segoe UI, Arial'; c2.fillStyle = '#9aa4b2'; c2.textAlign = 'right'; c2.fillText(z !== null ? 'axial image at z ' + z.toFixed(1) + ' mm' : '', W - 10, Hh - 12);
   st.drawn = (st.drawn || 0) + 1;
 }
 const DEMO_GROUPS = {right: ['RUL', 'RML', 'RLL'], left: ['LUL', 'LLL'], upper: ['RUL', 'LUL'], lower: ['RLL', 'LLL']};
 st.project = proj; st.centroids = null;
 select('lung');
 // outlines are drawn on native slices only (viewer rule): the demonstration opens on thin slices
 { const iv = setInterval(() => { const v = window.__viewer; if (v && v.ready) { clearInterval(iv); v.setSlab('native'); st.opened = true; } }, 200); }
})();
"""
