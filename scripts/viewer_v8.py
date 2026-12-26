"""Checklist viewer v8: viewer v7 plus a "Measure HU" bar - a circle region tool (as on a PACS workstation) and the
average HU of each lung lobe. Display and measurement only: no checklist answer, grade or stored result changes.

v7 stays as it is (scripts/viewer_v7.py). This module takes the v7 page script and adds the tool by exact, asserted text
insertions, as v6 and v7 do.

What is new
  * Bar "Measure HU" (always visible, under the outline bars):
      Circle        on: press and drag on the image to draw a circle (centre where you press, edge where you let go).
                    Off: the mouse moves the cross-hair and the image as before. Right-drag / Shift+drag still set the window.
      Clear         removes the circle.
      Lobe values   a box with the average HU of each lobe (whole 3D lobe; computed when the page was built).
    Result line: mean, SD, min, max HU, area in cm2 and number of pixels inside the circle, the image it was drawn on, and
    how much of the circle lies inside each lobe outline (TotalSegmentator, the outlines the tool uses).
  * Which values are measured: exactly the values the reader sees in that view -
      native slices (Details) and coronal / sagittal: the stored CT value of each pixel;
      Axial 2.5 mm: the slab values shown, i.e. the rounded mean of the native slices in the slab (viewer v6 rule);
      MIP 10 mm: refused - a maximum through 10 mm is not a density, so a mean of it would mislead.
    A pixel counts when its centre lies inside the circle; the circle is round in millimetres (pixel spacing applied), so
    it is an ellipse in pixel units when the spacing differs between rows and columns. SD is the population SD (n).
  * The circle belongs to one image: it is drawn only on that view, slice and display mode, and the result line says
    where it is when the reader scrolls away. One circle at a time.
  * Lobe outlines: the "Lung lobes" button of the segmentation bar (v7). The lobe share of a circle uses the label of the
    centre slice of a slab.
  * New outline button "Below -950 HU (inner lung)": voxels below -950 HU in the lung without its outer layer and without
    the airways (the emphysema measure E31 / E32). Off to start; native slices only, as every outline.

META.lobehu (built by lung_ct.agent.lobe_density.lobe_hu_stats on the original grid, before cropping):
  {"lobes": {"RUL": {"whole": {...}, "core": {...}}, ...}, "lung": {...}, "definitions": {...}}
"""
from __future__ import annotations

import json

import numpy as np

import viewer_v6 as v6
import viewer_v7 as v7
from viewer_v7 import canonical_transform, label_payload, seg_bundle, to_canonical  # noqa: F401

VIEWER_BUILD = "checklist_viewer_v8_canvas2d_axial25_mip10_two_segmentations_roi"
_once = v6._once
LOBE_CLASS = {"RUL": 30, "RML": 31, "RLL": 32, "LUL": 28, "LLL": 29}      # tsseg class numbers (viewer v7 / NV-Segment-CT numbering)
LOBE_LONG = {"RUL": "Right upper", "RML": "Right middle", "RLL": "Right lower", "LUL": "Left upper", "LLL": "Left lower"}
ROI_COLOUR = "#00e5ff"

CSS = v7.CSS + """
/* viewer v8: Measure HU bar (circle region, lobe values) */
#roibar{position:relative;row-gap:4px}
#roibar button.on{background:#0e7490;border-color:#22d3ee}
#roiout{flex:1 1 0;min-width:0;color:#e6edf7;font-size:14px;margin-left:8px;line-height:1.3em;height:3.9em;overflow-y:auto}   /* fixed three lines: the image below never moves when a result appears */
#roiout>div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#lobebox td:first-child{white-space:nowrap}
#roiout .v{color:#a5f3fc;font-weight:600}
#lobebox{position:absolute;left:10px;top:100%;z-index:31;width:min(720px,96%);max-height:70vh;overflow:auto;background:#1b2433;color:#e6edf7;
 border:1px solid #35507f;border-radius:10px;padding:10px 14px;font-size:14px;line-height:1.45;box-shadow:0 8px 24px rgba(0,0,0,.5)}
#lobebox[hidden]{display:none}
#lobebox table{border-collapse:collapse;margin:6px 0 8px}
#lobebox th,#lobebox td{padding:3px 9px;border-bottom:1px solid #2c3a52;text-align:right}
#lobebox th:first-child,#lobebox td:first-child{text-align:left}
#lobebox th{color:#ffd9a8;font-weight:600}
#lobebox p{margin:0 0 6px}
"""

_ROI_BAR = (' <div class="bar" id="roibar"><b title="Measure CT density (HU) in a region you draw, as with the region tool of a PACS workstation">Measure HU</b>'
            '<button id="roion" title="On: press and drag on the image to draw a circle. Off: the mouse moves the cross-hair and the image as before">Circle</button>'
            '<button id="roiclr" title="remove the circle">Clear</button>'
            '<button id="lobebtn" title="average HU of each lung lobe, whole 3D lobe">Lobe values</button>'
            '<span id="roiout">Circle off. Press &ldquo;Circle&rdquo;, then drag on the image.</span>'
            '<div id="lobebox" hidden></div></div>\n')
VIEWER_HTML = _once(v7.VIEWER_HTML, ' <div id="vbanner"></div>', _ROI_BAR.rstrip("\n") + '\n <div id="vbanner"></div>')
EARLY_JS = v7.EARLY_JS

_JS_ROI = r"""
 // ---------- Measure HU (viewer v8): one circle region; values = what this view shows (native, or the 2.5 mm mean slab) ----------
 const LOBEHU = META.lobehu || null, LOBE_CLASS = __LOBE_CLASS__, LOBE_LONG = __LOBE_LONG__, ROI_COL = '__ROI_COLOUR__';
 const ROI = {on: false, d: null, c: null, last: null, lab: null, labBusy: null};
 function roiKind(view) { return slabKind(view) || 'native'; }
 function roiImageText(c) {
   const nm = c.view[0].toUpperCase() + c.view.slice(1);
   if (c.kind === 'mean') { const pl = slabPlan(c.s, SL_MM.mean); return nm + ' image ' + imageNo(c.view, c.s) + ' (Axial 2.5 mm view: mean of ' + pl.images + ' native slice' + (pl.images === 1 ? '' : 's') + ')'; }
   return nm + ' image ' + imageNo(c.view, c.s) + (c.view === 'axial' ? ' (native slice)' : '');
 }
 function roiValueAt(c, col, row) {                 // the value shown at one pixel of the circle's image
   const g = G[c.view];
   if (c.kind === 'mean') { const pl = slabPlan(c.s, SL_MM.mean); return slabData('mean', pl.k0, pl.k1)[col + g.w * row]; }
   return ct[g.base(c.s) + row * g.rs + col * g.cs];
 }
 async function roiLabels() {                       // TotalSegmentator lobe label map, decoded once for the lobe share (own copy)
   if (ROI.lab || !META.vols.tsseg) return ROI.lab;
   if (!ROI.labBusy) ROI.labBusy = decodeOverlay('tsseg').then(d => { ROI.lab = {data: d, o: META.vols.tsseg.offset, d: META.vols.tsseg.dims}; return ROI.lab; });
   return ROI.labBusy;
 }
 function roiLabelAt(v) {
   const L = ROI.lab; if (!L) return 0;
   const a = v[0] - L.o[0], b = v[1] - L.o[1], e = v[2] - L.o[2];
   if (a < 0 || b < 0 || e < 0 || a >= L.d[0] || b >= L.d[1] || e >= L.d[2]) return 0;
   return L.data[a + L.d[0] * b + L.d[0] * L.d[1] * e];
 }
 function roiStats(c) {                             // c: {view, s, kind, c0, r0 (image pixels, continuous), rmm}
   const g = G[c.view], pw = g.pw, ph = g.ph, R2 = c.rmm * c.rmm;
   const ca = Math.max(0, Math.floor(c.c0 - c.rmm / pw - 1)), cb = Math.min(g.w - 1, Math.ceil(c.c0 + c.rmm / pw + 1));
   const ra = Math.max(0, Math.floor(c.r0 - c.rmm / ph - 1)), rb = Math.min(g.h - 1, Math.ceil(c.r0 + c.rmm / ph + 1));
   let n = 0, sum = 0, sum2 = 0, mn = Infinity, mx = -Infinity; const lobes = {};
   for (let r = ra; r <= rb; r++) for (let col = ca; col <= cb; col++) {
     const dx = (col + 0.5 - c.c0) * pw, dy = (r + 0.5 - c.r0) * ph;
     if (dx * dx + dy * dy > R2) continue;
     const v = roiValueAt(c, col, r); n++; sum += v; sum2 += v * v; if (v < mn) mn = v; if (v > mx) mx = v;
     const L = roiLabelAt(g.vox(c.s, col, r)); if (L) lobes[L] = (lobes[L] || 0) + 1;
   }
   if (!n) return {n: 0};
   const mean = sum / n, sd = Math.sqrt(Math.max(0, sum2 / n - mean * mean));
   return {n: n, mean: mean, sd: sd, min: mn, max: mx, area_mm2: n * pw * ph, lobes: lobes, lobe_labels: !!ROI.lab, view: c.view, s: c.s, kind: c.kind,
           image_no: imageNo(c.view, c.s), centre_vox: g.vox(c.s, Math.min(g.w - 1, Math.max(0, Math.floor(c.c0))), Math.min(g.h - 1, Math.max(0, Math.floor(c.r0)))), radius_mm: c.rmm};
 }
 const f0 = x => (Math.sign(x) * Math.round(Math.abs(x))).toString().replace('-', '\u2212');   // halves away from zero, as the E20 table and the PDF
 function roiShow() {
   const out = $('#roiout'); if (!out) return;
   const c = ROI.c, st = ROI.last;
   if (!c || !st) { out.textContent = ROI.on ? 'Circle on: press and drag on the image to draw a circle.' : 'Circle off. Press \u201cCircle\u201d, then drag on the image.'; return; }
   if (!st.n) { out.textContent = 'The circle holds no pixel centre; draw a larger one.'; return; }
   const here = AV() === c.view && S.cur[G[c.view].ax] === c.s && roiKind(c.view) === c.kind;
   const lob = Object.keys(st.lobes).map(Number).filter(L => Object.values(LOBE_CLASS).includes(L)).sort((a, b) => st.lobes[b] - st.lobes[a]);
   const inLobe = Object.values(st.lobes).reduce((a, b) => a + b, 0);
   const nm = L => Object.keys(LOBE_CLASS).find(q => LOBE_CLASS[q] === L);
   let ltxt = !st.lobe_labels ? 'Lobe: label map not loaded yet' : lob.length ? 'Lobe: ' + lob.map(L => nm(L) + ' ' + Math.round(100 * st.lobes[L] / st.n) + ' %').join(', ') +
     (inLobe < st.n ? ', outside the lungs ' + Math.round(100 * (st.n - inLobe) / st.n) + ' %' : '') : 'Lobe: none (circle not inside any lobe outline)';
   if (lob.length && LOBEHU) { const k = nm(lob[0]), w = LOBEHU.lobes[k] && LOBEHU.lobes[k].whole;
     if (w) ltxt += '  \u00b7  whole ' + k + ': mean ' + f0(w.mean_hu) + ', median ' + f0(w.median_hu) + ' HU'; }
   out.innerHTML = '';
   const line = (txt, cls) => { const d = document.createElement('div'); if (cls) d.className = cls; d.textContent = txt; out.appendChild(d); };
   line('Mean ' + f0(st.mean) + ' HU  \u00b7  SD ' + f0(st.sd) + '  \u00b7  min ' + f0(st.min) + '  \u00b7  max ' + f0(st.max) + '  \u00b7  area ' + (st.area_mm2 / 100).toFixed(2) + ' cm\u00b2 (' + st.n.toLocaleString('en') + ' pixels)', 'v');
   line(ltxt);
   line(roiImageText(c) + (here ? '' : ' \u2014 go back to that image to see the circle'));
   out.title = Array.from(out.children).map(d => d.textContent).join('\n');      // full text when a line is cut on a narrow screen
 }
 async function roiFinish(c) {
   ROI.c = c; ROI.last = roiStats(c); roiShow(); draw();
   if (!ROI.lab && META.vols.tsseg) { try { await roiLabels(); if (ROI.c === c) { ROI.last = roiStats(c); roiShow(); } } catch (e) { V.log.push('lobe labels: ' + (e && e.message || e)); } }
   return ROI.last;
 }
 function roiAt(ev) {                               // pointer -> {view, R, L, fc, fr} in continuous image pixels of that pane
   const xy = canvasXY(ev), R = paneAt(xy[0], xy[1]); if (!R) return null;
   const L = layout(R.view, R); return {view: R.view, L: L, fc: (xy[0] - L.x) / L.sx, fr: (xy[1] - L.y) / L.sy};
 }
 function roiDown(e) {
   if (!ROI.on || e.button !== 0 || e.shiftKey) return false;
   const p = roiAt(e); if (!p) return false;
   const g = G[p.view];
   if (p.fc < 0 || p.fr < 0 || p.fc >= g.w || p.fr >= g.h) return false;
   if (slabKind(p.view) === 'mip') { $('#roiout').textContent = 'Not on the MIP: a maximum through 10 mm is not a density. Choose Axial 2.5 mm or the native slices (Details).'; return true; }
   if (S.mode === 'three') S.focus = p.view;
   ROI.d = {view: p.view, s: S.cur[g.ax], kind: roiKind(p.view), c0: p.fc, r0: p.fr, rmm: 0};
   ROI.c = ROI.d; ROI.last = null; draw(); return true;
 }
 function roiMove(e) {
   if (!ROI.d) return false;
   const p = roiAt(e); if (!p || p.view !== ROI.d.view) return true;
   const g = G[p.view]; ROI.d.rmm = Math.hypot((p.fc - ROI.d.c0) * g.pw, (p.fr - ROI.d.r0) * g.ph);
   $('#roiout').textContent = 'Radius ' + ROI.d.rmm.toFixed(1) + ' mm \u2014 let go to measure'; draw(); return true;
 }
 function roiUp(e) {
   if (!ROI.d) return false;
   const c = ROI.d; ROI.d = null;
   if (c.rmm < 0.5) { ROI.c = null; ROI.last = null; roiShow(); draw(); return true; }
   roiFinish(c); return true;
 }
 function roiPaint(view, s, L, dpr) {
   const c = ROI.c; if (!c || c.view !== view || c.s !== s || roiKind(view) !== c.kind) return;
   const g = G[view], rx = c.rmm / g.pw * L.sx, ry = c.rmm / g.ph * L.sy, x = L.x + c.c0 * L.sx, y = L.y + c.r0 * L.sy;
   ctx.strokeStyle = ROI_COL; ctx.lineWidth = 1.6 * dpr; ctx.beginPath(); ctx.ellipse(x, y, Math.max(rx, 0.5), Math.max(ry, 0.5), 0, 0, 2 * Math.PI); ctx.stroke();
   ctx.beginPath(); ctx.moveTo(x - 4 * dpr, y); ctx.lineTo(x + 4 * dpr, y); ctx.moveTo(x, y - 4 * dpr); ctx.lineTo(x, y + 4 * dpr); ctx.stroke();
 }
 function lobeBox() {
   const box = $('#lobebox');
   if (!LOBEHU) { box.innerHTML = '<p>Lobe values were not computed for this page.</p><button id="lobeclose">Close</button>'; }
   else {
     const D = '\u2014', fx = v => v == null ? D : f0(v), w0 = x => (x && x.whole) || {}, c0 = x => (x && x.core) || {};   // an empty lobe has no values: shown as a dash
     const row = (name, x) => '<tr><td>' + name + '</td><td>' + (w0(x).volume_ml == null ? D : Math.round(w0(x).volume_ml).toLocaleString('en')) + '</td><td>' + fx(w0(x).mean_hu) + '</td><td>' + fx(w0(x).median_hu) + '</td><td>' + fx(w0(x).sd_hu) +
       '</td><td>' + fx(c0(x).mean_hu) + '</td><td>' + (c0(x).laa950_pct == null ? D : c0(x).laa950_pct.toFixed(1) + ' %') + '</td><td>' + fx(c0(x).perc15_hu) + '</td></tr>';
     const miss = (LOBEHU.missing_lobes || []).concat(Object.keys(LOBE_LONG).filter(k => !LOBEHU.lobes[k] || !w0(LOBEHU.lobes[k]).voxels));
     box.innerHTML = '<p><b style="color:#ffd9a8">Average CT density of each lung lobe (whole 3D lobe, all slices)</b></p>' +
       '<table><tr><th>Lobe</th><th>Volume mL</th><th>Mean HU</th><th>Median HU</th><th>SD</th><th>Inner part: mean HU</th><th>Below \u2212950 HU</th><th>15th pct HU</th></tr>' +
       Object.keys(LOBE_LONG).map(k => row(LOBE_LONG[k], LOBEHU.lobes[k])).join('') + row('<b>Whole lung</b>', LOBEHU.lung) + '</table>' +
       (miss.length ? '<p><b>No outline for: ' + Array.from(new Set(miss)).join(', ') + '</b> (the segmentation found no voxels; reported, not dropped).</p>' : '') +
       '<p>Mean, median and SD: every voxel inside the lobe outline, vessels included, so a circle placed between vessels reads lower (more negative). ' +
       'Inner part: the lobe without its outer layer of voxels and without the air in the airways (the emphysema measure). ' +
       'Lobe outlines: TotalSegmentator, not checked by a reader (button &ldquo;Lung lobes&rdquo; shows them). Research measurement; no threshold or normal range.</p>' +
       '<button id="lobeclose">Close</button>';
   }
   $('#lobeclose').onclick = () => { box.hidden = true; };
 }
"""

_JS_HOOKS = r"""
   roiBuild: true, roiOn: on => { ROI.on = !!on; $('#roion').classList.toggle('on', ROI.on); roiShow(); return ROI.on; },
   roiSet: (view, s, c0, r0, rmm) => { const g = G[view]; S.view = view; S.mode = 'single'; S.cur[g.ax] = s; return roiFinish({view: view, s: s, kind: roiKind(view), c0: c0, r0: r0, rmm: rmm}); },
   roiStats: () => ROI.last, roiText: () => ($('#roiout') || {}).textContent, roiCircle: () => ROI.c ? Object.assign({}, ROI.c) : null,
   roiClear: () => { ROI.c = null; ROI.last = null; roiShow(); draw(); }, lobeHU: () => LOBEHU, lobeBoxText: () => { lobeBox(); return $('#lobebox').textContent; },
   layoutOf: view => { const L = layout(view); return {x: L.x, y: L.y, sx: L.sx, sy: L.sy, w: L.w, h: L.h}; }, canvasScale: () => canvas.width / Math.max(1, canvas.getBoundingClientRect().width),
"""

_JS_WIRING = r"""
   $('#roion').onclick = () => { ROI.on = !ROI.on; $('#roion').classList.toggle('on', ROI.on); canvas.style.cursor = ROI.on ? 'crosshair' : ''; roiShow(); };
   $('#roiclr').onclick = () => { ROI.c = null; ROI.last = null; ROI.d = null; roiShow(); draw(); };
   $('#lobebtn').onclick = () => { const b = $('#lobebox'); if (b.hidden) lobeBox(); b.hidden = !b.hidden; };
   roiShow();
"""


def _build_js() -> str:
    js = v7.JS
    js = _once(js, " function pick(ev) {", _JS_ROI.replace("__LOBE_CLASS__", json.dumps(LOBE_CLASS)).replace("__LOBE_LONG__", json.dumps(LOBE_LONG))
               .replace("__ROI_COLOUR__", ROI_COLOUR).lstrip("\n") + " function pick(ev) {")
    # pointer: with the circle tool on, a left press draws instead of moving the image / cross-hair (window drag unchanged)
    js = _once(js, "   canvas.addEventListener('pointerdown', e => {\n     canvas.setPointerCapture(e.pointerId);\n",
               "   canvas.addEventListener('pointerdown', e => {\n     canvas.setPointerCapture(e.pointerId);\n     if (roiDown(e)) return;\n")
    js = _once(js, "   canvas.addEventListener('pointermove', e => {\n     if (!drag) return;\n",
               "   canvas.addEventListener('pointermove', e => {\n     if (roiMove(e)) return;\n     if (!drag) return;\n")
    js = _once(js, "   const end = e => {\n     if (!drag) return;\n", "   const end = e => {\n     if (roiUp(e)) return;\n     if (!drag) return;\n")
    # the circle is drawn on its own image only, inside the pane's clip
    js = _once(js, "     ctx.restore();\n   }\n   const av = AV()", "     roiPaint(view, s, L, dpr);\n     ctx.restore();\n   }\n   const av = AV()")
    # the result line follows the reader (says where the circle is when they scroll away)
    js = _once(js, "   syncSlabUi();\n }\n", "   syncSlabUi();\n   if (ROI.c && !ROI.d) roiShow();\n }\n")
    js = _once(js, " Object.assign(V, {\n", " Object.assign(V, {\n" + _JS_HOOKS.lstrip("\n"))
    js = _once(js, "   $('#z11').onclick = () => oneToOne();\n", "   $('#z11').onclick = () => oneToOne();\n" + _JS_WIRING.lstrip("\n"))
    return js


JS = _build_js()


def viewer_html(agentonly: bool) -> str:
    return VIEWER_HTML.replace("__AO__", " agentonly" if agentonly else "")


def viewer_script(meta: dict) -> str:
    return "<script>\n" + JS.replace("__META__", json.dumps(meta)) + "\n</script>"


def lobehu_meta(stats: dict, short: dict) -> dict:
    """lobe_hu_stats() output (keys = TotalSegmentator lobe names and '_lung') -> META.lobehu."""
    return {"lobes": {short[n]: stats[n] for n in stats if n != "_lung"}, "lung": stats["_lung"],
            "definitions": {"whole": "all voxels of the TotalSegmentator lobe mask", "core": "lung eroded 1 voxel minus airways dilated 1 voxel, split by lobe",
                            "method": "lung_ct.agent.lobe_density.lobe_hu_stats on the original CT grid"}}


def standalone_page(title: str, arr: np.ndarray, affine: np.ndarray, overlays: dict | None = None, targets: dict | None = None,
                    slab: dict | None = None, label_maps: dict | None = None, nv_groups: list | None = None, names: dict | None = None,
                    lobehu: dict | None = None) -> str:
    """A minimal page with ONLY the v8 viewer: used for the tests on synthetic volumes."""
    page = v7.standalone_page(title, arr, affine, overlays, targets, slab, label_maps, nv_groups, names)
    page = _once(page, v7.viewer_html(False).rstrip("\n"), viewer_html(False).rstrip("\n"))
    page = _once(page, v7.CSS + "</style>", CSS + "</style>")
    a = page.rindex("<script>")
    m0 = page.index("const META = ", a) + len("const META = ")
    meta = json.loads(page[m0:page.index("\n", m0)].rstrip().rstrip(";"))
    meta["build"] = VIEWER_BUILD
    if lobehu:
        meta["lobehu"] = lobehu
    return page[:a] + viewer_script(meta) + "\n</body></html>"
