"""Viewer v10.1: the v9.1 study viewer with a PACS-style layout. Interface approved by the project lead on 2026-12-24
(with changes; v10.1 adds them). Build "study_viewer_v10_1_pacs_canvas2d_axial25_mip10_marks". Viewer v9 / v9.1 and the frozen pages are not changed.

What changes (presentation only; geometry, decoding, slab arithmetic, window values and the mark record are v9.1's):
  * One toolbar instead of four: Window Lung / Emphysema (+ W / L read-out), Plane Axial / Coronal / Sagittal / 3 planes,
    Axial images 2.5 mm / Thin slices, Zoom - / + / Fit, Mark region, More, Help. Less-used controls are in "More":
    Soft tissue and Bone windows, MIP 10 mm, slab Details, 1:1 pixels, Smooth, Cross-hair, Text size, Delete last mark,
    Clear all marks. Every v9.1 control is still there, with the same element id and the same behaviour.
  * PACS-style text on the image: plane and slab, image number, window, zoom, slice position (mm). Orientation letters
    stay at the image edges. The status line is shortened (zoom given as a percentage only).
  * Marking mode is obvious: the button reads "Stop marking", a cyan frame and a hint chip appear, Esc stops marking.
  * Marks are drawn visibly. DEFECT FIX: in v9 / v9.1 a placed mark was recorded correctly but not drawn after the mouse
    was released (the paint routine read `rmm`, which only the circle being dragged has; stored marks carry `radius_mm`).
    v10 draws stored marks with their recorded radius, with a dark halo and the pattern tag chosen in the form.
  * New hooks for the form (no change to the record): markDelete(n), markGo(n) (shows the mark's plane, display mode and
    image, cross-hair on its centre), markTags({n: text}), markMode().
  * The scan / panel split opens at 64 % / 36 % (v9: 50 / 50) and is remembered under a new browser key, so a reader's v9
    setting is not carried over. The panel text size opens at 100 % (v9: 120 %), also under a new key.
Default view: Axial 2.5 mm, lung window, as in v9 (docs/REVIEW_PAGE_FORMAT.md section 2: the clinician reviewer asked for
a regular ~2.5 mm axial view; native thin slices are one click away). Changing the default to thin slices is a decision
for the lead (it changes what a reader sees first).
"""
from __future__ import annotations

import json

import viewer_v4 as v4
import viewer_v6 as v6
import viewer_v9 as v9
from viewer_v6 import _once

VIEWER_BUILD = "study_viewer_v10_2_pacs_canvas2d_axial25_mip10_marks"
# v10.2 (2026-12-24, lead's go-ahead): the Axial slab button names the slab this scan gets (2 x 1.5 mm -> 'Axial 3 mm'), as the label does.
# v10.1 (lead's final interface approval 2026-12-24): the displayed view is stated in a coloured badge on the image
# ("AXIAL · 2.5 MM SLAB · mean of 2 thin slices" amber / "AXIAL · THIN SLICE · 1.25 mm apart" green; the true slab size when it
# differs from 2.5 mm), the Thin slices button names the slice spacing, and the T key switches 2.5 mm slab <-> thin slices.
MARK_COLOUR = v9.MARK_COLOUR

CSS = v9.CSS + """
/* ---- viewer v10: PACS-style layout ---- */
.viewer{position:relative;background:#0b0d11}
.tb{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;padding:6px 8px;background:#14171d;border-bottom:1px solid #262b35}
.tb .grp{display:inline-flex;gap:3px;align-items:center}
.tb .gl{color:#8b95a5;font-size:12px;margin-right:3px;white-space:nowrap}
.tb button,.pop button{font-size:13px !important;padding:4px 9px !important;border-radius:5px;background:#222834;border:1px solid #343c4b;color:#e6e9ef}
.tb button.on,.pop button.on{background:#2563eb;border-color:#2563eb;color:#fff}
.tb button:disabled{opacity:.4;cursor:not-allowed}
.tb .right{margin-left:auto}
#slthin{font-weight:600}#slthin.on{background:#15803d !important;border-color:#15803d !important}
#markon{background:#0e5f6e;border-color:#22d3ee;color:#e8fbff;font-weight:600}
#markon.on{background:#22d3ee;border-color:#22d3ee;color:#04232a}
#winval{min-width:0 !important;font-size:12px !important;color:#aab4c3 !important;margin-left:4px}
.pop{position:absolute;top:44px;right:8px;z-index:40;width:min(560px,94%);max-height:75vh;overflow:auto;background:#1a1f29;color:#e6edf7;
 border:1px solid #3a4558;border-radius:8px;padding:10px 12px;font-size:13px;line-height:1.45;box-shadow:0 10px 28px rgba(0,0,0,.55)}
.pop[hidden]{display:none}.pop h4{margin:8px 0 4px;font-size:12px;color:#8fb4ff;text-transform:uppercase;letter-spacing:.04em}.pop h4:first-child{margin-top:0}
.pop .row{display:flex;flex-wrap:wrap;gap:4px;align-items:center}.pop table{border-collapse:collapse;width:100%}.pop td{padding:2px 6px 2px 0;vertical-align:top}
.pop td:first-child{white-space:nowrap;color:#cfe0ff;width:38%}.pop .ver{margin-top:8px;color:#7d8796;font-size:11px}
.pclose{float:right}
#sldet{position:absolute !important;top:44px !important;left:auto !important;right:8px}
#ovbar,#slnote{display:none !important}
#slrow{display:none}
#loc{min-height:0 !important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12px !important;padding:4px 10px !important;color:#8b95a5;background:#14171d;border-top:1px solid #262b35}
#markchip{display:none;position:absolute;left:50%;bottom:34px;transform:translateX(-50%);z-index:15;background:rgba(4,35,42,.92);color:#e8fbff;border:1px solid #22d3ee;
 border-radius:8px;padding:6px 12px;font-size:13px;max-width:92%;text-align:center;pointer-events:none}
body.marking #markchip{display:block}
#markout{margin:3px 0 0 0 !important;max-height:4.2em !important;color:#bdf3ff !important;font-size:12px !important}
#markout>div{white-space:normal !important}
kbd{border:1px solid #556;border-radius:3px;padding:0 4px;font-size:11px;background:#222834}
"""

_DETAILS = v6._DETAILS.replace("Outlines can be shown only here.", "").replace(
    "<p><b>Outlines</b> belong to one slice and would be misleading on an average or a MIP of several. &ldquo;Show in scan&rdquo; switches to native slices first.</p>", "")

HELP = """<h4>Reading</h4><table>
<tr><td>Next / previous image</td><td>Mouse wheel, or <kbd>&uarr;</kbd> <kbd>&darr;</kbd>; <kbd>Page Up</kbd> / <kbd>Page Down</kbd> = 10 images</td></tr>
<tr><td>Window / level</td><td><b>Lung</b> (W 1500 / L &minus;600) and <b>Emphysema</b> (W 700 / L &minus;750) buttons; right-drag or <kbd>Shift</kbd>+drag: right = wider, down = darker. Soft tissue and Bone are under <b>More</b>.</td></tr>
<tr><td>Zoom / pan</td><td><kbd>Ctrl</kbd>+wheel or &minus; / +; drag to pan; <b>Fit</b> or double-click to reset</td></tr>
<tr><td>Planes</td><td>Axial, Coronal, Sagittal, or 3 planes linked by the cross-hair (click to move it)</td></tr>
<tr><td>Axial view</td><td><b>Axial 2.5 mm</b> (opening view): neighbouring thin slices averaged to about 2.5 mm; the button shows the slab this scan gets (3 mm when slices are 1.5 mm apart). <b>Thin slices</b>: the native images as stored (the button shows their spacing). <kbd>T</kbd> switches between the two. The coloured label at the top left of the image always states what is shown (amber = slab, green = thin slice). <b>MIP 10 mm</b> and the exact slab description are under <b>More</b>.</td></tr>
<tr><td>Orientation</td><td>Patient's right is on the image left. Letters at the image edges; image number and slice position at the top left / right.</td></tr>
</table>
<h4>Marking representative regions</h4><table>
<tr><td>Mark</td><td>Press <b>Mark region</b>, then press and drag on the image: the circle is centred where you press. <kbd>Esc</kbd> or <b>Stop marking</b> ends marking. Up to 5 regions; not on the MIP.</td></tr>
<tr><td>Pattern</td><td>Choose the pattern and visibility for each region in the assessment panel (section 4).</td></tr>
<tr><td>Edit</td><td><b>Go to</b> shows a region again; <b>Delete</b> removes it (then draw it again if needed).</td></tr>
</table>
<h4>Saving</h4><p>Answers are kept in this browser while you work. <b>Save &amp; Export Assessment</b> writes one CSV file to your Downloads folder
and locks the page. Nothing is sent over the internet.</p>"""

VIEWER_HTML = """<div class="viewer">
 <div class="tb" id="tb1">
  <span class="grp"><span class="gl">Window</span><button data-w="-1350,150" class="on" title="Lung window: W 1500 / L -600">Lung</button><button data-w="-1100,-400" title="Emphysema window: W 700 / L -750 (COPDGene)">Emphysema</button><span id="winval" title="window width (W) and level (L), in HU"></span></span>
  <span class="grp"><span class="gl">Plane</span><button data-v="axial" class="on">Axial</button><button data-v="coronal">Coronal</button><button data-v="sagittal">Sagittal</button><button data-v="three" title="axial, coronal and sagittal side by side, linked by the cross-hair">3 planes</button></span>
  <span class="grp" id="slbar"><span class="gl">Axial view</span><button id="sl25" class="on" title="regular axial view: neighbouring thin slices averaged to about 2.5 mm (T switches)">Axial 2.5 mm</button><button id="slthin" title="the native thin slices, as stored, one at a time (T switches)">Thin slices</button></span>
  <span class="grp"><span class="gl">Zoom</span><button id="zout" title="zoom out">&minus;</button><button id="zin" title="zoom in">+</button><button id="zfit" title="fit the image to the window">Fit</button></span>
  <span class="grp"><button id="markon" title="press, then drag on the image to mark a representative region (Esc to stop)">Mark region</button></span>
  <span class="grp right"><button id="morebtn" title="more viewing options">More &#9662;</button><button id="helpbtn" title="how to use the viewer">? Help</button></span>
 </div>
 <div class="pop" id="morepanel" hidden><button class="pclose">Close</button>
  <h4>Window</h4><div class="row"><button data-w="-160,240">Soft tissue</button><button data-w="-500,1300">Bone</button></div>
  <h4>Axial display</h4><div class="row"><button id="slmip" title="MIP = maximum intensity projection: the brightest value through about 10 mm">MIP 10 mm</button><button id="sldetbtn" title="exact slab thickness and how it is calculated">Slab details</button></div>
  <h4>Image</h4><div class="row"><button id="z11" title="one image pixel = one screen pixel">1:1 pixels</button><button id="smooth" class="on" title="on: smoothed when scaled; off: sharp pixels">Smooth</button><button id="xhair" class="on" title="show or hide the cross-hair">Cross-hair</button></div>
  <h4>Panel text size</h4><div class="row"><button id="tzout" title="smaller text in the assessment panel">A&minus;</button><span id="tzval"></span><button id="tzin" title="larger text in the assessment panel">A+</button></div>
  <h4>Marks</h4><div class="row"><button id="markdel" title="remove the last mark">Delete last mark</button><button id="markclr" title="remove all marks">Clear all marks</button></div>
 </div>
 <div class="pop" id="helppanel" hidden><button class="pclose">Close</button>""" + HELP + """<div class="ver" id="pagever"></div></div>
 <div id="sldet" class="pop" hidden>""" + _DETAILS + """<button id="sldetclose">Close</button></div>
 <div id="ovbar"></div>
 <div id="vbanner"></div>
 <div class="cwrap"><canvas id="gl"></canvas><div id="vstat">Loading the scan&hellip;<div class="pbar"><i></i></div>
  <div class="muted" style="margin-top:6px;color:#9aa4b2">You can already read the questions on the right.</div></div>
  <div id="markchip"><b>Marking on</b> &middot; press and drag on the image to draw a circle &middot; <kbd>Esc</kbd> to stop<div id="markout"></div></div></div>
 <div id="loc"></div>
 <div id="slrow"><span id="slinfo"></span><span id="slnote"></span></div>
</div>
"""

EARLY_JS = _once(_once(_once(v9.EARLY_JS, "const KEY = 'lungct_text_zoom'; let z = 1.2;", "const KEY = 'lungct_text_zoom_v10'; let z = 1.0;"),
                       "const KEY = 'lungct_split_pct'; let pct = 50;", "const KEY = 'lungct_split_pct_v10'; let pct = 64;"),
                 "bar.addEventListener('dblclick', () => { pct = 50; apply(true); });", "bar.addEventListener('dblclick', () => { pct = 64; apply(true); });")
EARLY_JS = _once(EARLY_JS, "Double-click for half and half.", "Double-click to reset.")

_JS_OVERLAY = r"""
 // ---------- viewer v10: PACS-style text on the image, marking-mode frame ----------
 function v10Overlay(dpr, three) {
   const mk = !!MK.on && !MK.locked; document.body.classList.toggle('marking', mk);
   const mb = $('#markon'); if (mb) mb.textContent = mk ? 'Stop marking' : 'Mark region';
   const W = canvas.width, H = canvas.height, pad = 10 * dpr, lh = 18 * dpr;
   ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.font = (13 * dpr) + 'px Segoe UI, Arial, sans-serif'; ctx.textBaseline = 'top';
   const sh = (t, x, y, al) => { ctx.textAlign = al || 'left'; ctx.fillStyle = 'rgba(0,0,0,.75)'; ctx.fillText(t, x + dpr, y + dpr); ctx.fillStyle = '#e8eef7'; ctx.fillText(t, x, y); };
   const wl = 'W ' + Math.round(S.win[1] - S.win[0]) + '  L ' + Math.round((S.win[0] + S.win[1]) / 2);
   if (!three) {
     const v = S.view, g = G[v], s = S.cur[g.ax], kd = slabKind(v), mm = voxToMm(S.cur);
     let mode = 'THIN SLICE', det = (v === 'axial' ? fmtMm(sp[2]) : fmtMm(v === 'coronal' ? sp[1] : sp[0])) + ' mm apart', col = '#15803d';
     if (kd) { const pl = slabPlan(s, SL_MM[kd]);
       if (pl.planned_images > 1) { mode = (kd === 'mip' ? 'MIP ' : '') + fmtMm(pl.actual_mm) + ' MM SLAB'; det = (kd === 'mip' ? 'brightest of ' : 'mean of ') + pl.images + ' thin slices'; col = kd === 'mip' ? '#7c3aed' : '#b45309'; } }
     const badge = v.toUpperCase() + '  \u00b7  ' + mode + '  \u00b7  ' + det;
     ctx.font = 'bold ' + (13 * dpr) + 'px Segoe UI, Arial, sans-serif'; const bw = ctx.measureText(badge).width + 14 * dpr;
     ctx.fillStyle = col; ctx.fillRect(pad - 4 * dpr, pad - 3 * dpr, bw, lh + 2 * dpr); ctx.fillStyle = '#fff'; ctx.textAlign = 'left'; ctx.fillText(badge, pad + 3 * dpr, pad);
     ctx.font = (13 * dpr) + 'px Segoe UI, Arial, sans-serif'; V.badge = badge;
     sh('Image ' + imageNo(v, s) + ' / ' + g.n, pad, pad + lh + 4 * dpr);
     sh({axial: 'z', coronal: 'y', sagittal: 'x'}[v] + ' ' + mm[g.ax].toFixed(1) + ' mm', W - pad, pad, 'right');
     sh(wl, pad, H - pad - lh);
     sh('Zoom ' + Math.round(S.zp[v].zoom * 100) + '%', W - pad, H - pad - lh, 'right');
   } else { sh(wl, pad, H - pad - lh); V.badge = '3 PLANES  \u00b7  THIN SLICES'; }
   if (mk) { ctx.strokeStyle = MK_COL; ctx.lineWidth = 3 * dpr; ctx.strokeRect(1.5 * dpr, 1.5 * dpr, W - 3 * dpr, H - 3 * dpr); }
   ctx.restore();
   const loc = $('#loc'); if (loc) loc.textContent = loc.textContent.replace(/zoom (\d+)% of fit \([^)]*\)/, 'zoom $1%');
 }
"""

_JS_HOOKS = r"""
   markDelete: n => { if (MK.locked) return false; const i = n - 1; if (i < 0 || i >= MK.list.length) return false; MK.list.splice(i, 1); MK.list.forEach((x, j) => x.n = j + 1); mkShow(); draw(); return true; },
   markGo: n => { const m = MK.list[n - 1]; if (!m) return false; setView(m.view); if (m.view === 'axial') setSlab(m.kind === 'mean' ? 'mean' : 'native'); S.cur = m.centre_vox.slice(); draw(); return true; },
   markTags: t => { MK.tags = t || {}; draw(); return true; },
   markMode: () => !!MK.on,
   markPixels: () => { const d = ctx.getImageData(0, 0, canvas.width, canvas.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 80 && d[i + 1] > 180 && d[i + 2] > 200) n++; return n; },
"""

_JS_WIRING = r"""
   // viewer v10 wiring (after every earlier control is wired)
   const pops = ['#morepanel', '#helppanel', '#sldet'];
   const toggle = id => { const p = $(id), was = p.hidden; pops.forEach(q => { $(q).hidden = true; }); p.hidden = !was; };
   $('#morebtn').onclick = () => toggle('#morepanel'); $('#helpbtn').onclick = () => toggle('#helppanel');
   $('#sldetbtn').onclick = () => toggle('#sldet');
   $$('.pclose').forEach(b => { b.onclick = () => { b.closest('.pop').hidden = true; }; });
   $('#slthin').onclick = () => setSlab('native');
   $('#markon').addEventListener('click', () => draw());
   document.addEventListener('keydown', e => { const tg = (e.target && e.target.tagName) || '';
     if ((e.key === 't' || e.key === 'T') && !/INPUT|TEXTAREA|SELECT/.test(tg) && !e.ctrlKey && !e.altKey && S.mode === 'single' && S.view === 'axial') { setSlab(SL.mode === 'native' ? 'mean' : 'native'); return; }
     if (e.key === 'Escape') { if (MK.on && !MK.locked) $('#markon').click(); pops.forEach(q => { $(q).hidden = true; }); } });
"""


def _build_js() -> str:
    js = v9.JS
    # defect fix: stored marks carry radius_mm (the circle being dragged carries rmm)
    js = _once(js, "const g = G[view], rx = c.rmm / g.pw * L.sx, ry = c.rmm / g.ph * L.sy,",
               "const g = G[view], rr = (c.rmm !== undefined ? c.rmm : c.radius_mm), rx = rr / g.pw * L.sx, ry = rr / g.ph * L.sy,")
    js = _once(js, "ctx.strokeStyle = MK_COL; ctx.lineWidth = 1.6 * dpr; ctx.beginPath(); ctx.ellipse(x, y, Math.max(rx, 0.5), Math.max(ry, 0.5), 0, 0, 2 * Math.PI); ctx.stroke();",
               "ctx.beginPath(); ctx.ellipse(x, y, Math.max(rx, 0.5), Math.max(ry, 0.5), 0, 0, 2 * Math.PI); ctx.strokeStyle = 'rgba(0,0,0,.8)'; ctx.lineWidth = 4.5 * dpr; ctx.stroke();"
               " ctx.strokeStyle = MK_COL; ctx.lineWidth = 2.2 * dpr; ctx.stroke();")
    js = _once(js, "if (c.n) { ctx.fillStyle = MK_COL; ctx.font = (12 * dpr) + 'px sans-serif'; ctx.fillText('#' + c.n, x + rx + 3 * dpr, y - ry); }",
               "if (c.n) { const tg = '#' + c.n + ((MK.tags || {})[c.n] ? ' ' + MK.tags[c.n] : ''); ctx.font = 'bold ' + (14 * dpr) + 'px Segoe UI, sans-serif'; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';"
               " ctx.fillStyle = 'rgba(0,0,0,.8)'; ctx.fillText(tg, x + rx + 4 * dpr, y - ry + dpr); ctx.fillStyle = MK_COL; ctx.fillText(tg, x + rx + 3 * dpr, y - ry); }")
    js = _once(js, " function pick(ev) {", _JS_OVERLAY.lstrip("\n") + " function pick(ev) {")
    js = _once(js, "   syncSlabUi();\n }\n", "   syncSlabUi();\n   v10Overlay(dpr, three);\n }\n")
    # syncSlabUi also keeps the "Thin slices" button in step
    js = _once(js, "   info.textContent = txt; info.title = txt;\n",
               "   info.textContent = txt; info.title = txt;\n   { const t = $('#slthin'); if (t) { t.classList.toggle('on', can && SL.mode === 'native'); t.disabled = !can; t.textContent = 'Thin slices (' + fmtMm(dz) + ' mm)'; } }\n"
               "   { const b = $('#sl25'), p = slabPlan(k, SL_MM.mean); if (b && p.planned_images > 1) b.textContent = 'Axial ' + fmtMm(p.planned_mm) + ' mm'; }\n")
    js = _once(js, " Object.assign(V, {\n", " Object.assign(V, {\n" + _JS_HOOKS.lstrip("\n"))
    js = _once(js, "   V.ready = true; V.timings.ready_ms", _JS_WIRING.lstrip("\n") + "   V.ready = true; V.timings.ready_ms")
    return js


JS = _build_js()


def viewer_html(agentonly: bool = False) -> str:
    return VIEWER_HTML


def viewer_script(meta: dict) -> str:
    return "<script>\n" + JS.replace("__META__", json.dumps(meta)) + "\n</script>"


assert v4 and v6  # noqa: S101  (imported for the shared geometry and the slab text)
