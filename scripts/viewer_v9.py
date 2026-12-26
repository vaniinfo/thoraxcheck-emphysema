"""Viewer v9 for blinded emphysema reading pages: viewer v6 (full CT volume, Axial 2.5 mm / MIP 10 mm / native slices,
no outlines) plus a "Mark region" bar. Build "study_viewer_v9_canvas2d_axial25_mip10_marks".

Why a new build (Phase 3 brief section 9, region marking approved by the project lead on 2026-12-21): the reader must be able
to mark representative abnormal regions, but in the blinded stage the page must show no measurement. Viewer v8's circle
tool reports mean / SD / min / max HU and lobe shares and has a lobe-values box and a below -950 HU outline; none of that
is in v9. v9 is built from v6 by the same asserted text insertions v8 uses; v6 and v8 are not changed.

Mark region
  Mark      on: press and drag on the image to draw a circle (centre where you press, edge where you let go). Up to 5
            circles; each one is numbered on the image and listed under the bar with its image number (counted from the
            head, as in the status line), view, display mode, centre (mm, scanner coordinates) and radius (mm).
  Delete last / Clear all.
  Nothing is computed from the pixels inside a circle. The marks are read by the reading form (window.__viewer.marks())
  and saved in the reader's CSV. Not allowed on the MIP 10 mm view (a maximum through 10 mm is not one image).
The CT value at the cross-hair stays in the status line, as in every earlier viewer and on a PACS workstation: it is the
stored image value at one pixel, not a derived measurement.
"""
from __future__ import annotations

import json

import viewer_v6 as v6
from viewer_v6 import _once

VIEWER_BUILD = "study_viewer_v9_1_canvas2d_axial25_mip10_marks"
# v9.1 (Phase 5 brief section 8, pilot readiness): marks survive a page reload (markRaw / markRestore, used by the reading
# form), "marks-changed" is also sent when the last mark is removed, and markLock(true) makes the Mark region bar read-only
# once the reader has saved and locked the answers. Display, presets and the mark record are unchanged.
MAX_MARKS = 5
MARK_COLOUR = "#22d3ee"

CSS = v6.CSS + """
/* viewer v9: Mark region bar */
#markbar button.on{background:#0e7490;border-color:#22d3ee}
#markout{flex:1 1 0;min-width:0;color:#e6edf7;font-size:14px;margin-left:8px;line-height:1.3em;max-height:6.6em;overflow-y:auto}
#markout>div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#markbar button:disabled{opacity:.4;cursor:not-allowed}
"""

_MARK_BAR = (' <div class="bar" id="markbar"><b title="Mark representative regions; nothing is measured inside a mark">Mark region</b>'
             '<button id="markon" title="On: press and drag on the image to draw a circle. Off: the mouse moves the cross-hair and the image as before">Mark</button>'
             '<button id="markdel" title="remove the last mark">Delete last</button>'
             '<button id="markclr" title="remove all marks">Clear all</button>'
             '<span id="markout">Mark off. Press &ldquo;Mark&rdquo;, then drag on the image.</span></div>\n')
VIEWER_HTML = _once(v6.VIEWER_HTML, ' <div id="vbanner"></div>', _MARK_BAR.rstrip("\n") + '\n <div id="vbanner"></div>')
# fourth window preset: W 700 / L -750 (COPDGene emphysema window, Lynch 2018 Appendix E1) = -1100 to -400 HU
VIEWER_HTML = _once(VIEWER_HTML, '<button data-w="-500,1300">Bone</button>',
                    '<button data-w="-500,1300">Bone</button><button data-w="-1100,-400" title="W 700 / L -750 (COPDGene emphysema window)">Emphysema</button>')
EARLY_JS = v6.EARLY_JS

_JS_MARK = r"""
 // ---------- Mark region (viewer v9): circles without any measurement ----------
 const MK = {on: false, d: null, list: [], max: __MAX_MARKS__}, MK_COL = '__MARK_COLOUR__';
 function mkKind(view) { return slabKind(view) || 'native'; }
 function mkRecord(c) {
   const g = G[c.view], col = Math.min(g.w - 1, Math.max(0, Math.floor(c.c0))), row = Math.min(g.h - 1, Math.max(0, Math.floor(c.r0)));
   const vox = g.vox(c.s, col, row);
   return {n: 0, view: c.view, mode: c.kind === 'mean' ? 'axial_2.5mm_mean' : 'native', image_no: imageNo(c.view, c.s), images: g.n,
           centre_mm: voxToMm(vox).map(x => Math.round(x * 10) / 10), centre_vox: vox, radius_mm: Math.round(c.rmm * 10) / 10,
           c0: c.c0, r0: c.r0, s: c.s, kind: c.kind};
 }
 function mkShow() {
   const out = $('#markout'); if (!out) return;
   if (!MK.list.length) { out.textContent = MK.locked ? 'Marking is not available now (see the form on the right).' : MK.on ? 'Mark on: press and drag on the image to draw a circle (up to ' + MK.max + ').' : 'Mark off. Press \u201cMark\u201d, then drag on the image.';
     document.dispatchEvent(new CustomEvent('marks-changed')); return; }
   out.innerHTML = '';
   MK.list.forEach(m => { const d = document.createElement('div');
     d.textContent = '#' + m.n + '  ' + m.view[0].toUpperCase() + m.view.slice(1) + ' image ' + m.image_no + ' of ' + m.images + (m.mode === 'native' ? '' : ' (Axial 2.5 mm view)') +
                     '  \u00b7  radius ' + m.radius_mm.toFixed(1) + ' mm';
     out.appendChild(d); });
   document.dispatchEvent(new CustomEvent('marks-changed'));
 }
 function mkAt(ev) {
   const xy = canvasXY(ev), R = paneAt(xy[0], xy[1]); if (!R) return null;
   const L = layout(R.view, R); return {view: R.view, L: L, fc: (xy[0] - L.x) / L.sx, fr: (xy[1] - L.y) / L.sy};
 }
 function mkDown(e) {
   if (MK.locked || !MK.on || e.button !== 0 || e.shiftKey) return false;
   const p = mkAt(e); if (!p) return false;
   const g = G[p.view];
   if (p.fc < 0 || p.fr < 0 || p.fc >= g.w || p.fr >= g.h) return false;
   if (slabKind(p.view) === 'mip') { $('#markout').textContent = 'Not on the MIP: choose Axial 2.5 mm or the native slices (Details) to mark.'; return true; }
   if (MK.list.length >= MK.max) { $('#markout').textContent = 'Up to ' + MK.max + ' marks: delete one first.'; return true; }
   if (S.mode === 'three') S.focus = p.view;
   MK.d = {view: p.view, s: S.cur[g.ax], kind: mkKind(p.view), c0: p.fc, r0: p.fr, rmm: 0}; draw(); return true;
 }
 function mkMove(e) {
   if (!MK.d) return false;
   const p = mkAt(e); if (!p || p.view !== MK.d.view) return true;
   const g = G[p.view]; MK.d.rmm = Math.hypot((p.fc - MK.d.c0) * g.pw, (p.fr - MK.d.r0) * g.ph);
   $('#markout').textContent = 'Radius ' + MK.d.rmm.toFixed(1) + ' mm \u2014 let go to place the mark'; draw(); return true;
 }
 function mkUp(e) {
   if (!MK.d) return false;
   const c = MK.d; MK.d = null;
   if (c.rmm >= 0.5) { const m = mkRecord(c); MK.list.push(m); MK.list.forEach((x, i) => x.n = i + 1); }
   mkShow(); draw(); return true;
 }
 function mkPaint(view, s, L, dpr) {
   const all = MK.list.concat(MK.d ? [MK.d] : []);
   all.forEach(c => {
     if (c.view !== view || c.s !== s || mkKind(view) !== c.kind) return;
     const g = G[view], rx = c.rmm / g.pw * L.sx, ry = c.rmm / g.ph * L.sy, x = L.x + c.c0 * L.sx, y = L.y + c.r0 * L.sy;
     ctx.strokeStyle = MK_COL; ctx.lineWidth = 1.6 * dpr; ctx.beginPath(); ctx.ellipse(x, y, Math.max(rx, 0.5), Math.max(ry, 0.5), 0, 0, 2 * Math.PI); ctx.stroke();
     if (c.n) { ctx.fillStyle = MK_COL; ctx.font = (12 * dpr) + 'px sans-serif'; ctx.fillText('#' + c.n, x + rx + 3 * dpr, y - ry); }
   });
 }
"""

_JS_HOOKS = r"""
   marks: () => MK.list.map(m => ({n: m.n, view: m.view, mode: m.mode, image_no: m.image_no, images: m.images, centre_mm: m.centre_mm, centre_vox: m.centre_vox, radius_mm: m.radius_mm})),
   markOn: on => { MK.on = !!on; $('#markon').classList.toggle('on', MK.on); mkShow(); return MK.on; },
   markSet: (view, s, c0, r0, rmm) => { const g = G[view]; S.view = view; S.mode = 'single'; S.cur[g.ax] = s; const m = mkRecord({view: view, s: s, kind: mkKind(view), c0: c0, r0: r0, rmm: rmm});
     MK.list.push(m); MK.list.forEach((x, i) => x.n = i + 1); mkShow(); draw(); return m; },
   markText: () => ($('#markout') || {}).textContent,
   markClear: () => { MK.list = []; MK.d = null; mkShow(); draw(); },
   markRaw: () => MK.list.map(m => ({view: m.view, s: m.s, c0: m.c0, r0: m.r0, rmm: m.radius_mm, kind: m.kind})),
   markRestore: list => { MK.list = (list || []).filter(c => G[c.view]).slice(0, MK.max).map(c => mkRecord(c)); MK.list.forEach((x, i) => x.n = i + 1); mkShow(); draw(); return MK.list.length; },
   markLock: on => { MK.locked = !!on; MK.on = false; MK.d = null; $('#markon').classList.remove('on'); canvas.style.cursor = '';
     ['markon', 'markdel', 'markclr'].forEach(id => { $('#' + id).disabled = MK.locked; }); mkShow(); return MK.locked; },
"""

_JS_WIRING = r"""
   $('#markon').onclick = () => { if (MK.locked) return; MK.on = !MK.on; $('#markon').classList.toggle('on', MK.on); canvas.style.cursor = MK.on ? 'crosshair' : ''; mkShow(); };
   $('#markdel').onclick = () => { if (MK.locked) return; MK.list.pop(); MK.list.forEach((x, i) => x.n = i + 1); mkShow(); draw(); };
   $('#markclr').onclick = () => { if (MK.locked) return; MK.list = []; MK.d = null; mkShow(); draw(); };
   mkShow();
"""


def _build_js() -> str:
    js = v6.JS
    js = _once(js, " function pick(ev) {", _JS_MARK.replace("__MAX_MARKS__", str(MAX_MARKS)).replace("__MARK_COLOUR__", MARK_COLOUR).lstrip("\n")
               + " function pick(ev) {")
    js = _once(js, "   canvas.addEventListener('pointerdown', e => {\n     canvas.setPointerCapture(e.pointerId);\n",
               "   canvas.addEventListener('pointerdown', e => {\n     canvas.setPointerCapture(e.pointerId);\n     if (mkDown(e)) return;\n")
    js = _once(js, "   canvas.addEventListener('pointermove', e => {\n     if (!drag) return;\n",
               "   canvas.addEventListener('pointermove', e => {\n     if (mkMove(e)) return;\n     if (!drag) return;\n")
    js = _once(js, "   const end = e => {\n     if (!drag) return;\n", "   const end = e => {\n     if (mkUp(e)) return;\n     if (!drag) return;\n")
    js = _once(js, "     ctx.restore();\n   }\n   const av = AV()", "     mkPaint(view, s, L, dpr);\n     ctx.restore();\n   }\n   const av = AV()")
    js = _once(js, " Object.assign(V, {\n", " Object.assign(V, {\n" + _JS_HOOKS.lstrip("\n"))
    js = _once(js, "   $('#z11').onclick = () => oneToOne();\n", "   $('#z11').onclick = () => oneToOne();\n" + _JS_WIRING.lstrip("\n"))
    return js


JS = _build_js()


def viewer_html(agentonly: bool) -> str:
    return VIEWER_HTML.replace("__AO__", " agentonly" if agentonly else "")


def viewer_script(meta: dict) -> str:
    return "<script>\n" + JS.replace("__META__", json.dumps(meta)) + "\n</script>"
