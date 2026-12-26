"""FROZEN v1.15 page code (final physician demonstration candidate, accepted by the lead 2026-12-25; docs/parenchyma/43). Do not edit. CSS and JavaScript of the quantitative parenchyma viewer page, page type v1.15 (scripts/build_parenchyma_viewer.py).
v1.10 - v1.14 are kept unchanged in scripts/parenchyma_viewer_assets_v1_10.py ... _v1_14.py.

v1.15 (lead, "Final Physician Viewer - Control Parity Approval" and "Additional Viewer Layout Corrections", 2026-12-26). The final
planned feature revision before human usability testing. v1.14 (MIP / MinIP / averages / native) is the baseline; display modes unchanged.
  * Regions: the ten regions of the original demonstration page (whole lung, right, left, upper = RUL + LUL, lower = RLL + LLL,
    five lobes; RML in neither group). Every value comes from the build (frozen statistics on the region's own voxels; whole lung and
    lobes equal to the run). Clicking a row highlights the region's segmented lobes on the CT and shows the region's histogram;
    "Clear selection" returns to the whole lung. The highlight is drawn on native images only (like every outline).
  * CT controls: right-drag or Shift + drag = window width (horizontal) and level (vertical), as in the demonstration viewer
    (4 / 3 HU per screen pixel); middle-drag pans in any mode; left-drag pans (or draws the ROI in measurement mode).
    Cross-hair on / off (all views; one shared position). "Clear all overlays". Physical scale bar from the current
    screen transform (pixels per mm), redrawn on every zoom / resize. Keyboard shortcuts ignore Ctrl / Alt / Cmd, so browser zoom
    (Ctrl + minus) no longer zooms the CT as well (the cause of the "64 % of fit" opening seen in the v1.14 screenshot).
  * ROI: unchanged statistics, plus the location of the circle: share of its voxels in each segmented lobe, outside the segmented
    lung, and padding. Several lobes are listed with their shares; no single-lobe label is given unless the circle is entirely in one lobe.
  * Scan information (collapsible): recorded metadata only; missing items are shown as not available. Text-size buttons for the
    panel, a draggable divider between image and panel (default 67 % image), a loading progress bar.
  * Layout: one method selector (panel), one Display selector (native / averages / MIP / MinIP), window presets with level / width,
    a prominent image slider with the image number, the method explanations, histogram, comparison, scan information and export
    in collapsible sections, no horizontal page overflow, panel always inside the window.
  * Local CSV export (Blob in the browser; no network request): research code, page version, the ten regions for methods A-D with
    units and definitions, ROI values if present, scan information.
  No measurement is computed from a projection, an average, the screen or an ROI; nothing is sent anywhere.

v1.14: projection display modes (MIP 10 mm restored, MinIP 10 mm), display only. v1.13: method names, headline, ROI tool.
v1.12: default thickness by page mode; badge; overlays on native images only. v1.11: two layers, smoothing, slabs, W/L, 1:1.
2D canvas only (no WebGL). Labels: bits 0-6 = E, L, R, W, Ar, V, M; bits 7-9 = lobe 1..5 (0 = outside the lung).
"""

CSS = r"""
*{box-sizing:border-box}
html,body{margin:0;height:100%;overflow:hidden;font:15px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#1f2933;background:#f4f5f7}
#top{display:flex;align-items:center;gap:10px;padding:4px 10px;background:#1f2933;color:#fff;height:34px;overflow:hidden}
#top h1{font-size:15px;margin:0;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 1 auto}
#top .badge{background:#3e4c59;border-radius:4px;padding:1px 7px;font-size:12px;white-space:nowrap;flex:0 0 auto}
#top .badge.qc{background:#8d2b0b}
#top .sp{flex:1 1 0;min-width:0}
#app{display:flex;height:calc(100% - 34px);width:100%;overflow:hidden;--split:67%}
#vwrap{flex:0 1 var(--split);min-width:0;display:flex;flex-direction:column;background:#111;color:#e4e7eb;position:relative}
body.nopanel #vwrap{flex:1 1 auto}
#vwrap.maxed{position:fixed;inset:0;z-index:50}
#split{flex:0 0 8px;cursor:col-resize;background:#2d3748;position:relative;touch-action:none}
#split::after{content:'';position:absolute;top:50%;left:2px;width:4px;height:48px;margin-top:-24px;border-radius:2px;background:#9aa5b1}
#split:hover,#split.drag{background:#2186eb}
body.nopanel #split{display:none}
body.splitting{user-select:none;cursor:col-resize}
.tb{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;padding:4px 6px;background:#222;border-bottom:1px solid #333}
.tb .grp{display:flex;flex-wrap:wrap;gap:3px;align-items:center;padding-right:8px;border-right:1px solid #3a3a3a}
.tb .grp:last-child{border-right:0}
.tb .gl{font:700 11px system-ui;color:#9aa5b1;text-transform:uppercase;letter-spacing:.04em;margin-right:3px}
.tb label.lab{font-size:13px;color:#cbd2d9;white-space:nowrap}
.tb input[type=number]{width:68px;font:14px system-ui;padding:5px 4px;border-radius:5px;border:1px solid #52606d;background:#1b1b1b;color:#fff}
.tb select{font:600 15px system-ui;min-height:36px;padding:3px 6px;border-radius:6px;border:1px solid #52606d;background:#323f4b;color:#fff;cursor:pointer;max-width:100%}
button.b{font:600 15px system-ui,sans-serif;min-height:36px;padding:3px 10px;border-radius:6px;border:1px solid #52606d;background:#323f4b;color:#fff;cursor:pointer;white-space:nowrap}
button.b:hover{background:#3e4c59}
button.b.on{background:#2186eb;border-color:#2186eb}
button.b.big{font-size:18px;min-width:40px}
button.b.exit{background:#d64545;border-color:#d64545;display:none}
.fs button.b.exit,#vwrap.maxed button.b.exit{display:inline-block}
.fs #bFull,#vwrap.maxed #bFull{display:none}
button.b:disabled{opacity:.4;cursor:default}
button.b.roi.on{background:#a16207;border-color:#facc15}
.pop{position:relative}
.pop > summary{list-style:none;display:inline-flex;align-items:center}
.pop > summary::-webkit-details-marker{display:none}
.pop[open] > summary{background:#2186eb;border-color:#2186eb}
.pop:not([open]) .popc{display:none}
.popc{position:absolute;left:0;top:calc(100% + 4px);z-index:45;background:#1b1b1b;color:#e4e7eb;border:1px solid #52606d;border-radius:8px;padding:8px 10px;box-shadow:0 6px 18px rgba(0,0,0,.6);width:max-content;max-width:min(560px,90vw)}
.popc .ovl{display:grid;grid-template-columns:1fr 1fr;gap:3px 14px;font-size:14px}
.popc .ovl label{display:flex;align-items:center;gap:6px;cursor:pointer;white-space:nowrap;color:#e4e7eb}
.popc details{margin:6px 0}
.popc summary{cursor:pointer;font-weight:600;font-size:13px}
#ovnote{font-size:12px;color:#ffd166;max-width:520px}
.sw{display:inline-block;width:14px;height:14px;border-radius:3px;border:1px solid #888}
#views{flex:1 1 auto;display:grid;grid-template-columns:1fr;gap:2px;min-height:0;position:relative}
#views.three{grid-template-columns:1fr 1fr 1fr}
.vp{position:relative;min-width:0;min-height:0;overflow:hidden;background:#000}
.vp canvas{position:absolute;inset:0;width:100%;height:100%;cursor:crosshair;touch-action:none}
.vp .ttl{position:absolute;left:8px;top:6px;font:600 14px system-ui;color:#fff;text-shadow:0 0 3px #000;pointer-events:none}
.vp .mth{position:absolute;left:8px;top:26px;font:600 13px system-ui;color:#ffd166;text-shadow:0 0 3px #000;pointer-events:none;max-width:60%}
.vp .dsp{position:absolute;left:8px;bottom:6px;font:600 13px system-ui;color:#fff;background:rgba(62,76,89,.9);border-radius:4px;padding:2px 8px;pointer-events:none;max-width:58%;text-align:left}
.vp .dsp.slab{background:rgba(33,134,235,.92)}
.vp .hlb{position:absolute;left:8px;top:46px;font:600 13px system-ui;color:#0b1d2a;background:rgba(56,189,248,.92);border-radius:4px;padding:1px 7px;pointer-events:none;display:none;max-width:60%}
#toast{display:none;position:absolute;left:50%;top:12px;transform:translateX(-50%);z-index:30;background:#fffbea;color:#1f2933;border:1px solid #f0b429;border-radius:6px;padding:6px 12px;font:600 14px system-ui;box-shadow:0 2px 8px rgba(0,0,0,.4);max-width:80%;pointer-events:none}
.vp .ori{position:absolute;font:700 16px system-ui;color:#ffd166;text-shadow:0 0 3px #000;pointer-events:none;left:0;top:0}
.vp .ori.t,.vp .ori.b{transform:translateX(-50%)}
.vp .ori.l,.vp .ori.r{transform:translateY(-50%)}
.vp .sl{position:absolute;right:8px;bottom:4px;font:12px system-ui;color:#e4e7eb;text-shadow:0 0 3px #000;pointer-events:none;text-align:right;max-width:45%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#srow{display:flex;align-items:center;gap:8px;background:#1a1a1a;padding:5px 10px;border-top:1px solid #333}
#srow input[type=range]{flex:1 1 auto;min-width:60px;height:30px;accent-color:#2186eb;cursor:pointer}
#srow button.b{min-width:44px;padding:3px 8px}
#snum{font:700 17px system-ui;color:#fff;white-space:nowrap;text-align:right;min-width:9.5em}
#status{font:13px ui-monospace,Consolas,monospace;color:#cbd2d9;background:#1a1a1a;padding:0 10px 5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-height:22px}
#status.hint{font:13px system-ui;color:#9aa5b1}
#vstat{padding:8px 12px;font:600 15px system-ui;color:#ffd166}
#vstat.err{color:#ff8a80}
#pbar{height:10px;background:#333;border-radius:5px;margin-top:6px;overflow:hidden;max-width:560px}
#pbar i{display:block;height:100%;width:0;background:#2186eb;transition:width .15s}
#panel{flex:1 1 0;min-width:300px;overflow-y:auto;overflow-x:hidden;overflow-wrap:break-word;background:#fff;border-left:1px solid #cbd2d9;padding:8px 14px 16px;font-size:calc(15px * var(--tz,1))}
#panel.collapsed{display:none}
#panel h2{font-size:1.07em;margin:.9em 0 .35em;display:flex;align-items:center;justify-content:space-between;gap:8px}
.ptools{display:flex;align-items:center;gap:6px;justify-content:flex-end;font-size:13px;color:#52606d;margin-bottom:4px}
.ptools button{font:600 14px system-ui;min-width:40px;min-height:30px;border:1px solid #9aa5b1;background:#f5f7fa;border-radius:6px;cursor:pointer}
#tzVal{min-width:3.2em;text-align:center}
.head{border:2px solid #1f2933;border-radius:8px;padding:.5em .8em;margin:2px 0 .5em;background:#f8fafc}
.head .hl{font-size:.93em;color:#52606d;font-weight:600}
.head .big{font:700 2.27em/1.1 system-ui;color:#1f2933;margin:2px 0 .3em}
.head .kv{display:flex;justify-content:space-between;gap:10px;font-size:1em;border-top:1px solid #e4e7eb;padding:3px 0}
.head .kv b{font-size:1.13em;white-space:nowrap}
.head .hm{font-size:.87em;color:#3e4c59;margin-top:4px}
.msel{display:flex;flex-direction:column;gap:3px;margin:.6em 0 .3em}
.msel label{font-weight:700}
.msel select{font:600 1em system-ui;padding:.35em;border:2px solid #1f2933;border-radius:6px;background:#fff;color:#1f2933;max-width:100%}
.mdef{background:#fffbea;border:1px solid #f0b429;border-radius:6px;padding:6px 8px;margin:6px 0;font-size:.93em}
table.t{border-collapse:collapse;width:100%;font-size:.93em}
table.t th,table.t td{border-bottom:1px solid #e4e7eb;padding:.22em .3em;text-align:right}
table.t th{font-weight:600;vertical-align:bottom;color:#3e4c59}
table.t th:first-child,table.t td:first-child{text-align:left}
table.t tr[data-r]{cursor:pointer}
table.t tr[data-r]:hover td{background:#f0f4f8}
table.t tr.sel td{background:#dbeafe}
table.t tr.sel td:first-child{box-shadow:inset 4px 0 0 #38bdf8}
table.t tr.whole td{font-weight:600}
table.t tr.grp1 td{border-top:2px solid #cbd2d9}
table.t td.yes{color:#0b6e4f;font-weight:700;text-align:center}
table.t td.no{color:#9aa5b1;text-align:center}
table.t td.part{color:#b44d12;text-align:center}
table.kvt td:first-child{width:46%}
table.kvt td.na{color:#9aa5b1;font-style:italic}
table.kvt .src{display:block;font-size:.8em;color:#7b8794;text-align:right}
table.kvt td{overflow-wrap:anywhere}
.tw{overflow-x:auto;max-width:100%}
.crit{border:1px solid #9aa5b1;border-radius:6px;padding:6px 8px;font-size:.93em;margin:6px 0}
.crit b.above{color:#8d2b0b}
.note{font-size:.87em;color:#52606d}
#panel details{margin:.45em 0;border-top:1px solid #e4e7eb;padding-top:.3em}
#panel summary{cursor:pointer;font-weight:700;font-size:1em;padding:.15em 0}
#hist{width:100%;height:calc(270px * var(--tz,1));display:block;border:1px solid #e4e7eb;border-radius:4px;margin-top:4px}
#htip{font:.87em ui-monospace,Consolas,monospace;color:#3e4c59;min-height:1.2em}
.minibtn{font:600 .87em system-ui;padding:3px 9px;border:1px solid #9aa5b1;background:#f5f7fa;border-radius:6px;cursor:pointer;color:#1f2933}
#bCsv{font:600 1em system-ui;padding:.45em .9em;border:1px solid #1f2933;background:#1f2933;color:#fff;border-radius:6px;cursor:pointer;margin:4px 0}
input[type=range]{vertical-align:middle}
/* narrow panel (small windows, large OS scaling / browser zoom, wide image split): compact tables, nothing clipped */
#panel{container-type:inline-size;container-name:panel}
@container panel (max-width: 380px){ table.t{font-size:.8em} table.t th,table.t td{padding:.18em .18em} .head .big{font-size:2em} }
/* narrow image area: compact toolbar (group borders kept, group labels hidden, tighter buttons) */
#vwrap{container-type:inline-size;container-name:viewer}
@container viewer (max-width: 980px){ .tb .gl{display:none} .tb{gap:3px 5px} .tb .grp{padding-right:5px} button.b{font-size:14px;padding:3px 7px;min-height:34px} button.b.big{font-size:17px;min-width:34px} .tb select{font-size:14px;min-height:34px} .tb input[type=number]{width:58px} .lng{display:none} }
#roibox{display:none;position:absolute;right:8px;top:8px;z-index:25;width:350px;max-width:62%;max-height:calc(100% - 16px);overflow:auto;background:rgba(255,255,255,.96);color:#1f2933;border:2px solid #ca8a04;border-radius:6px;padding:6px 8px;font:13px system-ui;box-shadow:0 2px 8px rgba(0,0,0,.4)}
#roibox table{border-collapse:collapse;width:100%}
#roibox td,#roibox th{padding:1px 4px;text-align:right;border-bottom:1px solid #e4e7eb}
#roibox td:first-child,#roibox th:first-child{text-align:left}
#roibox .rh{font-weight:700}
#roibox .rl{margin:3px 0;padding:3px 5px;background:#eff6ff;border-radius:4px}
#roibox .rn{font-size:12px;color:#52606d;margin-top:3px}
"""

JS = r"""
(function(){
'use strict';
const $ = id => document.getElementById(id);
const pv = window.__pv = {ready:false, err:null, timings:{}, version:'v1.15', messages:[], progress:[]};
function progress(frac, label){
  frac = Math.max(0, Math.min(1, frac)); pv.progress.push(+(100*frac).toFixed(1));
  const b = $('pbar'); if (b) b.firstElementChild.style.width = (100*frac).toFixed(1) + '%';
  if (label !== undefined) $('vtxt').textContent = label + ' ' + Math.round(100*frac) + ' %';
}
function status(msg, err){ $('vtxt').textContent = msg; $('vstat').className = err ? 'err' : ''; if (err){ pv.err = msg; const b = $('pbar'); if (b) b.style.display = 'none'; } }
progress(0, 'Reading the page data…');
const D = JSON.parse($('pvdata').textContent);
const BIT = {E:1, L:2, R:4, W:8, Ar:16, V:32, M:64};
const METHOD_BITS = {A:0, B:BIT.E|BIT.L|BIT.R, C:BIT.L|BIT.W|BIT.Ar|BIT.V|BIT.M, D:127};
const NX = D.dims[0], NY = D.dims[1], NZ = D.dims[2], PL = NX*NY;
const SP = D.spacing_mm;
const W = {lung:[-600,1500], mediastinum:[50,350]};
const DEF = {slab:(D.mode==='clinical' ? 2.5 : 0), proj:'mean', smooth:true, wl:W.lung.slice()};
const REG = D.regions, HL_COL = REG.highlight_colour;
const S = {view:'ax', layout:1, cur:[Math.floor(NX/2), Math.floor(NY/2), Math.floor(NZ/2)], method:D.default_method,
           wl:DEF.wl.slice(), slab:DEF.slab, proj:DEF.proj, smooth:DEF.smooth, ov:{}, opacity:0.55, zoom:{ax:1,co:1,sa:1}, pan:{ax:[0,0],co:[0,0],sa:[0,0]},
           region:'lung', hl:false, cross:true};
pv.S = S;
let HU = null, LAB = null;
const OVL = D.overlays;   // [key, label, rgb, group, default_on]
for (const o of OVL) S.ov[o[0]] = !!o[4];
if (DEF.slab) for (const k in S.ov) S.ov[k] = false;   // a page opening on a slab opens without overlays (drawn on native images only)
const PROJ = {mean:{name:'Average', verb:'mean of'}, mip:{name:'MIP', verb:'brightest of'}, minip:{name:'MinIP', verb:'lowest of'}};
const MN = D.method_name;   // physician-facing names; identifiers A-D kept in descriptions and exports
const LOBE_LONG = {RUL:'right upper', RML:'right middle', RLL:'right lower', LUL:'left upper', LLL:'left lower'};
const REGSET = {};   // region -> Uint8Array(8): 1 for the lobe indices (1..5) of the region
for (const r of REG.order){ const a = new Uint8Array(8); for (const l of REG.lobes[r]) a[D.lobes.indexOf(l)+1] = 1; REGSET[r] = a; }

async function decode(id, f0, f1, label){   // progress from f0 to f1 of the whole load
  const el = $(id);
  const meta = JSON.parse(el.dataset.meta);
  const t0 = performance.now();
  const bin = atob(el.textContent.trim());
  const u8 = new Uint8Array(bin.length);
  for (let i=0;i<bin.length;i++) u8[i] = bin.charCodeAt(i);
  const t1 = performance.now();
  const expected = PL*NZ*2, out = new Uint8Array(expected);
  const reader = new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip')).getReader();
  let off = 0, last = performance.now();
  for (;;){
    const {done, value} = await reader.read();
    if (done) break;
    if (off + value.length > expected) throw new Error(id + ': more data than the image size');
    out.set(value, off); off += value.length;
    if (performance.now() - last > 50){ last = performance.now(); progress(f0 + (f1-f0)*off/expected, label); await new Promise(r => setTimeout(r, 0)); }
  }
  if (off !== expected) throw new Error(id + ': decoded size ' + off + ' != ' + expected);
  let raw = out;
  const t2 = performance.now();
  const n = raw.length/2;
  if (meta.shuffle){
    const o = new Uint8Array(raw.length);
    for (let i=0;i<n;i++){ o[2*i] = raw[i]; o[2*i+1] = raw[n+i]; }
    raw = o;
  }
  const arr = meta.dtype === 'int16' ? new Int16Array(raw.buffer) : new Uint16Array(raw.buffer);
  if (meta.zdelta){
    for (let k=1;k<NZ;k++){ const b=k*PL, a=(k-1)*PL; for (let p=0;p<PL;p++) arr[b+p] += arr[a+p]; }
  }
  const t3 = performance.now();
  progress(f1, label);
  pv.timings[id] = {base64_ms:+(t1-t0).toFixed(1), gunzip_ms:+(t2-t1).toFixed(1), unshuffle_delta_ms:+(t3-t2).toFixed(1), total_ms:+(t3-t0).toFixed(1), bytes:raw.length};
  return arr;
}

// ---------- geometry: view -> slice index axis and pixel mapping (radiological display; RAS+ voxel order)
function dimsOf(v){ return v==='ax' ? [NX,NY,SP[0],SP[1]] : v==='co' ? [NX,NZ,SP[0],SP[2]] : [NY,NZ,SP[1],SP[2]]; }
function nSlices(v){ return v==='ax' ? NZ : v==='co' ? NY : NX; }
function axisSp(v){ return v==='ax' ? SP[2] : v==='co' ? SP[1] : SP[0]; }
function sliceOf(v){ return v==='ax' ? S.cur[2] : v==='co' ? S.cur[1] : S.cur[0]; }
function setSlice(v, s){ s = Math.max(0, Math.min(nSlices(v)-1, s)); if (v==='ax') S.cur[2]=s; else if (v==='co') S.cur[1]=s; else S.cur[0]=s; }
function vox(v, c, r, s){ // column c, row r of view v at slice s -> linear voxel index
  if (v==='ax') return s*PL + (NY-1-r)*NX + (NX-1-c);
  if (v==='co') return (NZ-1-r)*PL + s*NX + (NX-1-c);
  return (NZ-1-r)*PL + (NY-1-c)*NX + s;
}
function ijk(v, c, r){ // view pixel -> voxel ijk at the view's current slice
  const s = sliceOf(v);
  if (v==='ax') return [NX-1-c, NY-1-r, s];
  if (v==='co') return [NX-1-c, s, NZ-1-r];
  return [s, NY-1-c, NZ-1-r];
}
const ORI = {ax:['A','P','R','L'], co:['S','I','R','L'], sa:['S','I','A','P']};

// ---------- display-only slabs and projections (viewer v6 rule, unchanged from v1.14)
function slabPlan(v, s, mm){
  mm = (mm===undefined) ? S.slab : mm;
  const d = axisSp(v);
  if (!mm) return {n:1, k0:s, k1:s, used:1, mm:d, native:true, requested:0, spacing:d};
  const n = Math.max(1, Math.floor(mm/d + 0.5));
  let k0 = s - Math.floor((n-1)/2), k1 = k0 + n - 1;
  const N = nSlices(v), short = k0 < 0 || k1 > N-1;
  k0 = Math.max(0, k0); k1 = Math.min(N-1, k1);
  return {n, k0, k1, used:k1-k0+1, mm:(k1-k0+1)*d, native:n===1, short, requested:mm, spacing:d};
}
const PCACHE = {};
function planeValues(v, s){ // Int16Array of the values drawn (native HU, rounded slab mean, slab maximum or minimum), cached per view
  const P = slabPlan(v, s), key = v+'|'+s+'|'+S.slab+'|'+S.proj;
  if (PCACHE[v] && PCACHE[v].key === key) return PCACHE[v];
  const [cols, rows] = dimsOf(v), out = new Int16Array(cols*rows);
  if (P.used === 1){
    for (let r=0;r<rows;r++) for (let c=0;c<cols;c++) out[r*cols+c] = HU[vox(v,c,r,P.k0)];
  } else if (S.proj === 'mip' || S.proj === 'minip'){
    const mx = S.proj === 'mip';
    for (let r=0;r<rows;r++) for (let c=0;c<cols;c++) out[r*cols+c] = HU[vox(v,c,r,P.k0)];
    for (let k=P.k0+1;k<=P.k1;k++) for (let r=0;r<rows;r++) for (let c=0;c<cols;c++){ const q = HU[vox(v,c,r,k)], p = r*cols+c; if (mx ? q > out[p] : q < out[p]) out[p] = q; }
  } else {
    const sum = new Int32Array(cols*rows);
    for (let k=P.k0;k<=P.k1;k++) for (let r=0;r<rows;r++) for (let c=0;c<cols;c++) sum[r*cols+c] += HU[vox(v,c,r,k)];
    for (let p=0;p<sum.length;p++) out[p] = Math.floor(sum[p]/P.used + 0.5);
  }
  PCACHE[v] = {key, vals:out, P};
  return PCACHE[v];
}

function inMethod(lab, m){ return (lab>>7)!==0 && (lab & METHOD_BITS[m])===0; }
function pred(key, lab, hu){
  const inl = (lab>>7)!==0;
  switch(key){
    case 'below950': return inMethod(lab, S.method) && hu < -950;
    case 'parenchyma': return inMethod(lab, S.method);
    case 'airways': return (lab & (BIT.L|BIT.W))!==0;
    case 'vessels': return (lab & (BIT.Ar|BIT.V))!==0;
    case 'arteries': return (lab & BIT.Ar)!==0;
    case 'veins': return (lab & BIT.V)!==0;
    case 'lumen': return (lab & BIT.L)!==0;
    case 'wall': return (lab & BIT.W)!==0;
    case 'mediastinal': return (lab & BIT.M)!==0;
    case 'removed': return inl && !inMethod(lab, S.method);
    case 'removed950': return inl && !inMethod(lab, S.method) && hu < -950;
    default: return false;
  }
}
pv.countSlice = function(v, s, key, method){ // number of voxels of an overlay on one NATIVE slice (for tests)
  const keep = S.method; if (method) S.method = method;
  const [cols, rows] = dimsOf(v); let n = 0;
  for (let r=0;r<rows;r++) for (let c=0;c<cols;c++){ const i = vox(v,c,r,s); if (pred(key, LAB[i], HU[i])) n++; }
  S.method = keep; return n;
};
pv.checksum = function(){ let a=0, b=0; for (let i=0;i<HU.length;i++){ a = (a + (HU[i] & 0xffff)) >>> 0; b = (b + LAB[i]) >>> 0; } return [a, b]; };

const VIEWS = ['ax','co','sa'];
const VP = {};
function buildViewports(){
  const box = $('views'); for (const e of [...box.querySelectorAll('.vp')]) e.remove();
  const vs = S.layout===3 ? VIEWS : [S.view];
  box.className = S.layout===3 ? 'three' : '';
  for (const v of vs){
    const d = document.createElement('div'); d.className='vp'; d.dataset.view=v;
    d.innerHTML = '<canvas></canvas><div class="ttl"></div><div class="mth"></div><div class="hlb"></div><div class="dsp"></div><div class="ori t"></div><div class="ori b"></div><div class="ori l"></div><div class="ori r"></div><div class="sl"></div>';
    box.insertBefore(d, box.querySelector('#toast') || box.querySelector('#roibox') || null);
    VP[v] = {el:d, cv:d.querySelector('canvas'), off:document.createElement('canvas'), ovc:document.createElement('canvas')};
    attach(v);
  }
  for (const v of VIEWS) if (!vs.includes(v)) delete VP[v];
  resize(true);
  if (HU) roiShow();
}
function resize(force){
  const dpr = window.devicePixelRatio||1; let changed = !!force;
  for (const v in VP){ const c = VP[v].cv, r = c.getBoundingClientRect(), w = Math.max(1, Math.round(r.width*dpr)), h = Math.max(1, Math.round(r.height*dpr));
    if (c.width!==w || c.height!==h){ c.width = w; c.height = h; changed = true; } }
  if (changed) drawAll();
  pv.resizes = (pv.resizes||0) + 1;
}
let rzPending = false;
function scheduleResize(){ if (rzPending) return; rzPending = true; requestAnimationFrame(() => { rzPending = false; resize(); if (!$('panel').classList.contains('collapsed')) drawHist(); }); }
function watchDpr(){ const mq = window.matchMedia('(resolution: ' + (window.devicePixelRatio||1) + 'dppx)'); mq.addEventListener('change', () => { scheduleResize(); watchDpr(); }, {once:true}); }
function xform(v){ // screen transform in device pixels: pixels per mm, origin on whole pixels
  const c = VP[v].cv, [cols, rows, dx, dy] = dimsOf(v);
  const fit = Math.min(c.width/(cols*dx), c.height/(rows*dy));
  const s = fit*S.zoom[v];
  const w = cols*dx*s, h = rows*dy*s;
  return {s, dx, dy, cols, rows, w, h, x0:Math.round((c.width-w)/2 + S.pan[v][0]), y0:Math.round((c.height-h)/2 + S.pan[v][1]), fit, cw:c.width, ch:c.height};
}
pv.xform = v => xform(v);
function screenToPix(v, ex, ey){
  const r = VP[v].cv.getBoundingClientRect(), dpr = window.devicePixelRatio||1, T = xform(v);
  const x = (ex - r.left)*dpr, y = (ey - r.top)*dpr;
  return [Math.floor((x - T.x0)/(T.dx*T.s)), Math.floor((y - T.y0)/(T.dy*T.s)), T];
}
function hexrgb(h){ return [parseInt(h.slice(1,3),16), parseInt(h.slice(3,5),16), parseInt(h.slice(5,7),16)]; }
const COL = {}; for (const o of OVL) COL[o[0]] = hexrgb(o[2]);
const HLRGB = hexrgb(HL_COL);
function hlOn(){ return S.hl && S.region !== 'lung'; }
function overlaysWanted(){ return OVL.some(o => S.ov[o[0]]) || hlOn(); }
function draw(v){
  if (!HU || !VP[v]) return;
  const [cols, rows] = dimsOf(v), s = sliceOf(v);
  const PV = planeValues(v, s), vals = PV.vals, P = PV.P;
  const off = VP[v].off; if (off.width!==cols || off.height!==rows){ off.width=cols; off.height=rows; }
  const octx = off.getContext('2d'); const img = octx.createImageData(cols, rows); const px = img.data;
  const lo = S.wl[0] - S.wl[1]/2, sc = 255/S.wl[1];
  for (let p=0, q=0; p<vals.length; p++, q+=4){ let g = (vals[p] - lo)*sc; g = g<0?0:g>255?255:g; px[q]=g; px[q+1]=g; px[q+2]=g; px[q+3]=255; }
  octx.putImageData(img, 0, 0);
  // overlay layer: native images only; fills composited "over" in list order, then the region highlight, then outlines
  const ovOn = P.native && overlaysWanted();
  if (ovOn){
    const ovc = VP[v].ovc; if (ovc.width!==cols || ovc.height!==rows){ ovc.width=cols; ovc.height=rows; }
    const ctx2 = ovc.getContext('2d'), oim = ctx2.createImageData(cols, rows), op = oim.data;
    const fills = OVL.filter(o => S.ov[o[0]] && o[3] !== 'outline').map(o => o[0]);
    const al = S.opacity, lobe = new Uint8Array(cols*rows), k = P.k0, hl = hlOn(), set = REGSET[S.region], ha = 0.28;
    for (let r=0;r<rows;r++){
      for (let c=0;c<cols;c++){
        const i = vox(v,c,r,k), h = HU[i], lab = LAB[i], p = (r*cols+c)*4;
        let A=0, R=0, G=0, B=0;
        for (const key of fills){ if (pred(key, lab, h)){ const q = COL[key]; R = R*(1-al)+q[0]*al; G = G*(1-al)+q[1]*al; B = B*(1-al)+q[2]*al; A = A*(1-al)+al; } }
        if (hl && set[lab>>7]){ R = R*(1-ha)+HLRGB[0]*ha; G = G*(1-ha)+HLRGB[1]*ha; B = B*(1-ha)+HLRGB[2]*ha; A = A*(1-ha)+ha; }
        if (A>0){ op[p]=R/A; op[p+1]=G/A; op[p+2]=B/A; op[p+3]=A*255; }
        lobe[r*cols+c] = lab>>7;
      }
    }
    const wantLung = S.ov.lung, wantLobes = S.ov.lobes;
    if (wantLung || wantLobes || hl){
      const cl = COL.lung, cb = COL.lobes;
      for (let r=0;r<rows;r++) for (let c=0;c<cols;c++){
        const a = lobe[r*cols+c]; if (!a) continue;
        let edgeOut=false, edgeLobe=false, edgeHl=false;
        for (const [cc,rr] of [[c-1,r],[c+1,r],[c,r-1],[c,r+1]]){ const b = (cc<0||rr<0||cc>=cols||rr>=rows) ? 0 : lobe[rr*cols+cc]; if (b===0) edgeOut=true; else if (b!==a) edgeLobe=true; if (hl && set[a] && !set[b]) edgeHl=true; }
        const p=(r*cols+c)*4;
        if (edgeHl){ op[p]=HLRGB[0]; op[p+1]=HLRGB[1]; op[p+2]=HLRGB[2]; op[p+3]=255; }
        else if (wantLung && edgeOut){ op[p]=cl[0]; op[p+1]=cl[1]; op[p+2]=cl[2]; op[p+3]=255; }
        else if (wantLobes && edgeLobe){ op[p]=cb[0]; op[p+1]=cb[1]; op[p+2]=cb[2]; op[p+3]=255; }
      }
    }
    ctx2.putImageData(oim, 0, 0);
  }
  VP[v].ovDrawn = ovOn;
  const ctx = VP[v].cv.getContext('2d'), T = xform(v), dpr = window.devicePixelRatio||1;
  ctx.fillStyle='#000'; ctx.fillRect(0,0,T.cw,T.ch);
  ctx.imageSmoothingEnabled = S.smooth; if (S.smooth) ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(off, T.x0, T.y0, T.w, T.h);
  if (ovOn){ ctx.imageSmoothingEnabled = false; ctx.drawImage(VP[v].ovc, T.x0, T.y0, T.w, T.h); }
  if (S.cross){ // cross-hair at the shared cursor (one position for every view)
    const cr = crossPix(v); ctx.strokeStyle='rgba(255,209,102,0.75)'; ctx.lineWidth=Math.max(1, dpr);
    const X = T.x0 + (cr[0]+0.5)*T.dx*T.s, Y = T.y0 + (cr[1]+0.5)*T.dy*T.s;
    ctx.beginPath(); ctx.moveTo(X,0); ctx.lineTo(X,T.ch); ctx.moveTo(0,Y); ctx.lineTo(T.cw,Y); ctx.stroke();
    VP[v].crossXY = [X, Y];
  } else VP[v].crossXY = null;
  roiPaint(v, s, P, T);
  if (S.scalebar !== false) scaleBar(v, ctx, T, dpr);
  const el = VP[v].el, o = ORI[v];
  el.querySelector('.ttl').textContent = {ax:'Axial', co:'Coronal', sa:'Sagittal'}[v];
  el.querySelector('.mth').textContent = MN[S.method] + ' (method ' + S.method + ')';
  const hb = el.querySelector('.hlb'); hb.style.display = hlOn() ? 'block' : 'none'; hb.textContent = hlOn() ? 'Highlighted: ' + REG.short[S.region] + (P.native ? '' : ' (native images only)') : '';
  const ds = el.querySelector('.dsp'); ds.textContent = displayText(v, P); ds.classList.toggle('slab', !P.native);
  placeOri(v, T, o);
  el.querySelector('.sl').textContent = 'zoom ' + Math.round(S.zoom[v]*100) + ' % of fit · ' + (T.dx*T.s).toFixed(2) + ' screen px per image px' + (S.smooth ? ', smoothed' : ', not smoothed');
}
const SB_STEPS = [1, 2, 5, 10, 20, 50, 100, 200, 500];
function scaleBar(v, ctx, T, dpr){ // physical scale bar: length in mm x device pixels per mm of the current transform
  let mm = SB_STEPS[0]; for (const c of SB_STEPS) if (c*T.s <= 0.22*T.cw) mm = c;
  const px = mm*T.s, x1 = T.cw - 14*dpr, x0 = x1 - px, y = T.ch - 30*dpr;
  ctx.save(); ctx.lineCap = 'butt';
  ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.lineWidth = 6*dpr; ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke();
  ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 2.5*dpr; ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y);
  ctx.moveTo(x0, y-6*dpr); ctx.lineTo(x0, y+6*dpr); ctx.moveTo(x1, y-6*dpr); ctx.lineTo(x1, y+6*dpr); ctx.stroke();
  ctx.font = '600 ' + Math.round(13*dpr) + 'px system-ui'; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
  ctx.lineWidth = 3*dpr; ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.strokeText(mm + ' mm', (x0+x1)/2, y-7*dpr); ctx.fillStyle = '#fff'; ctx.fillText(mm + ' mm', (x0+x1)/2, y-7*dpr);
  ctx.restore();
  VP[v].sb = {mm, px_device:px, x0, x1, y, px_per_mm_device:T.s};
}
pv.scaleBar = v => VP[v] && VP[v].sb ? Object.assign({}, VP[v].sb) : null;
pv.setScaleBar = on => { S.scalebar = !!on; drawAll(); };   // tests only: compare the canvas with and without the bar
function displayText(v, P){
  const sp = (+P.spacing.toFixed(2)).toString();
  const nm = PROJ[S.proj].name + ' ' + S.slab + ' mm';
  if (!S.slab) return 'Display: native slice (images ' + sp + ' mm apart)';
  if (P.native) return 'Display: native slice — ' + nm + ' not possible here (images ' + sp + ' mm apart)';
  return 'Display: ' + nm + ' — ' + PROJ[S.proj].verb + ' ' + P.used + (P.used === 1 ? ' image, ' : ' images, ') + P.mm.toFixed(1) + ' mm' + (P.short ? ', shortened at the scan edge' : '') + ' — display only';
}
function slabShown(){ return S.slab > 0 && Object.keys(VP).some(v => !slabPlan(v, sliceOf(v)).native); }
let toastT = null;
function message(txt){
  pv.messages.push(txt); let t = $('toast');
  if (!t){ t = document.createElement('div'); t.id = 'toast'; $('views').appendChild(t); }
  t.textContent = txt; t.style.display = 'block'; clearTimeout(toastT); toastT = setTimeout(() => { t.style.display = 'none'; }, 6000);
}
function placeOri(v, T, o){ // letters on the edges of the drawn image (clamped inside the box), in CSS pixels
  const el = VP[v].el, dpr = window.devicePixelRatio||1, cw = T.cw/dpr, ch = T.ch/dpr;
  const L = T.x0/dpr, Tp = T.y0/dpr, R = (T.x0+T.w)/dpr, Bt = (T.y0+T.h)/dpr;
  const cl = (x, a, b) => Math.max(a, Math.min(b, x));
  const cx = cl((L+R)/2, 16, cw-16), cy = cl((Tp+Bt)/2, 16, ch-16);
  const put = (cls, txt, x, y) => { const e = el.querySelector('.ori.'+cls); e.textContent = txt; e.style.left = x+'px'; e.style.top = y+'px'; };
  put('t', o[0], cx, cl(Tp+4, 4, ch-40));
  put('b', o[1], cx, cl(Bt-22, 22, ch-22));
  put('l', o[2], cl(L+6, 4, cw-40), cy);
  put('r', o[3], cl(R-18, 22, cw-18), cy);
}
pv.oriBoxes = v => { const out = {}; for (const k of ['t','b','l','r']){ const b = VP[v].el.querySelector('.ori.'+k).getBoundingClientRect(), c = VP[v].cv.getBoundingClientRect(); out[k] = [b.left-c.left, b.top-c.top, b.width, b.height]; } return out; };
function crossPix(v){ const [i,j,k] = S.cur; if (v==='ax') return [NX-1-i, NY-1-j]; if (v==='co') return [NX-1-i, NZ-1-k]; return [NY-1-j, NZ-1-k]; }
pv.crossScreen = v => { if (!VP[v] || !VP[v].crossXY) return null; const r = VP[v].cv.getBoundingClientRect(), dpr = window.devicePixelRatio||1; return [r.left + VP[v].crossXY[0]/dpr, r.top + VP[v].crossXY[1]/dpr]; };
function drawAll(){ for (const v in VP) draw(v); updSlider(); }
pv.drawAll = drawAll;

// ---------- pointer: left = pan (ROI mode: circle), right or Shift + left = window, middle = pan, click = cross-hair position
function attach(v){
  const c = VP[v].cv; let drag=null;
  c.addEventListener('contextmenu', e => e.preventDefault());
  c.addEventListener('mousedown', e => { if (e.button === 1) e.preventDefault(); });   // no auto-scroll on middle click
  c.addEventListener('wheel', e => { e.preventDefault();
    if (e.ctrlKey || e.metaKey){ zoomAt(v, e.deltaY<0 ? 1.15 : 1/1.15, e.clientX, e.clientY); }
    else { setSlice(v, sliceOf(v) + (e.deltaY>0 ? 1 : -1)*(e.shiftKey?5:1)); S.view = S.layout===3 ? S.view : v; drawAll(); }
  }, {passive:false});
  c.addEventListener('pointerdown', e => {
    c.setPointerCapture(e.pointerId);
    if (e.button === 2 || (e.button === 0 && e.shiftKey)){ drag = {kind:'wl', x:e.clientX, y:e.clientY, wl:S.wl.slice(), moved:false}; return; }
    if (e.button === 0 && roiDown(v, e)) return;
    if (e.button === 0 || e.button === 1) drag = {kind:'pan', x:e.clientX, y:e.clientY, p:[...S.pan[v]], moved:false, button:e.button};
  });
  c.addEventListener('pointermove', e => {
    if (roiMove(v, e)){ readout(v, e.clientX, e.clientY); return; }
    if (drag){
      const ddx = e.clientX-drag.x, ddy = e.clientY-drag.y;
      if (Math.abs(ddx)+Math.abs(ddy)>4) drag.moved=true;
      if (drag.moved && drag.kind === 'wl'){ setWL(Math.round(drag.wl[0] + ddy*3), Math.max(1, Math.round(drag.wl[1] + ddx*4))); }   // right = wider, down = darker (demonstration viewer)
      else if (drag.moved){ const dpr = window.devicePixelRatio||1; S.pan[v]=[drag.p[0]+ddx*dpr, drag.p[1]+ddy*dpr]; draw(v); }
    }
    readout(v, e.clientX, e.clientY);
  });
  c.addEventListener('pointerup', e => {
    if (roiUp(v, e)) return;
    if (drag && drag.kind === 'pan' && !drag.moved && drag.button === 0){ const [cc, rr] = screenToPix(v, e.clientX, e.clientY); const [cols, rows] = dimsOf(v); if (cc>=0&&rr>=0&&cc<cols&&rr<rows){ S.cur = ijk(v, cc, rr); drawAll(); } }
    drag=null;
  });
  c.addEventListener('dblclick', () => { S.zoom[v]=1; S.pan[v]=[0,0]; draw(v); });
  c.addEventListener('pointerleave', () => { if (!drag) hint(); });
}
function zoomAt(v, f, ex, ey){
  const r = VP[v].cv.getBoundingClientRect(), dpr = window.devicePixelRatio||1;
  const nz = Math.max(0.5, Math.min(32, S.zoom[v]*f)); f = nz/S.zoom[v];
  const x = ex===undefined ? VP[v].cv.width/2 : (ex-r.left)*dpr, y = ey===undefined ? VP[v].cv.height/2 : (ey-r.top)*dpr;
  const cx = VP[v].cv.width/2 + S.pan[v][0], cy = VP[v].cv.height/2 + S.pan[v][1];
  S.pan[v] = [S.pan[v][0] + (x-cx)*(1-f), S.pan[v][1] + (y-cy)*(1-f)];
  S.zoom[v] = nz; draw(v);
}
const HINT = 'Wheel: next image · Ctrl + wheel: zoom · drag: move the image · right-drag or Shift + drag: brightness / contrast · click: cross-hair · middle-drag: move (also in ROI mode)';
function hint(){ const s = $('status'); s.textContent = HINT; s.className = 'hint'; }
function readout(v, ex, ey){
  if (!HU) return;
  const [c, r] = screenToPix(v, ex, ey), [cols, rows] = dimsOf(v);
  if (c<0||r<0||c>=cols||r>=rows){ hint(); return; }
  const [i,j,k] = ijk(v,c,r), n = k*PL + j*NX + i, lab = LAB[n];
  const A = D.affine_ras; const x = A[0][0]*i + A[0][3], y = A[1][1]*j + A[1][3], z = A[2][2]*k + A[2][3];
  const lobe = lab>>7 ? D.lobes[(lab>>7)-1] : 'outside lung';
  const st = []; for (const [b,nm] of [['L','airway lumen'],['W','airway wall'],['Ar','artery'],['V','vein'],['M','trachea/aorta/heart']]) if (lab & BIT[b]) st.push(nm);
  const PV = planeValues(v, sliceOf(v)), slabTxt = PV.P.used > 1 ? '   ' + PROJ[S.proj].name + ' ' + S.slab + ' mm: ' + PV.vals[r*cols+c] + ' (display only)' : '';
  const s = $('status'); s.className = '';
  s.textContent = 'HU ' + HU[n] + ' (native image)' + slabTxt + '   ' + lobe + (st.length ? ' | ' + st.join(', ') : '') + (lab>>7 ? (inMethod(lab, S.method) ? ' | measured (method ' + S.method + ')' : ' | not measured (method ' + S.method + ')') : '') + '   RAS mm ' + x.toFixed(1) + ', ' + y.toFixed(1) + ', ' + z.toFixed(1);
}
function updSlider(){ const v = S.view; const sl = $('slice'); sl.max = nSlices(v)-1; sl.value = sliceOf(v);
  $('snum').textContent = {ax:'Axial', co:'Coronal', sa:'Sagittal'}[v] + ' image ' + (sliceOf(v)+1) + ' / ' + nSlices(v); }

// ---------- toolbar
function setView(v){ S.view = v; S.layout = 1; buildViewports(); syncButtons(); }
function syncButtons(){
  for (const v of VIEWS) $('bv_'+v).classList.toggle('on', S.layout===1 && S.view===v);
  $('bv_3').classList.toggle('on', S.layout===3);
  $('bw_lung').classList.toggle('on', S.wl[0]===W.lung[0] && S.wl[1]===W.lung[1]); $('bw_mediastinum').classList.toggle('on', S.wl[0]===W.mediastinum[0] && S.wl[1]===W.mediastinum[1]);
  if (document.activeElement !== $('wl_l')) $('wl_l').value = S.wl[0];
  if (document.activeElement !== $('wl_w')) $('wl_w').value = S.wl[1];
  $('dsel').value = S.slab ? S.slab + ':' + S.proj : '0:mean';
  $('bSmooth').classList.toggle('on', S.smooth); $('bSmooth').textContent = S.smooth ? 'Smooth: on' : 'Smooth: off';
  $('msel').value = S.method;
  $('bPanel').textContent = $('panel').classList.contains('collapsed') ? 'Show measurements' : 'Hide measurements';
  $('bRoi').classList.toggle('on', R.mode); $('bRoiExit').disabled = !R.mode; $('bRoiClr').disabled = !R.c;
  $('bRoiExit').style.display = R.mode ? '' : 'none'; $('bRoiClr').style.display = R.c ? '' : 'none';   // shown only when they apply
  $('bCross').classList.toggle('on', S.cross);
  $('bClear').disabled = !overlaysWanted();
  for (const cb of document.querySelectorAll('input[data-k]')) cb.checked = !!S.ov[cb.dataset.k];
  $('ovnote').textContent = slabShown() ? 'Slab view: outlines are drawn on native images only — ticking one switches to native images.' : '';
  $('bRegClr').disabled = S.region === 'lung';
}
function fit(){ for (const v of VIEWS){ S.zoom[v]=1; S.pan[v]=[0,0]; } drawAll(); }
function oneToOne(){ for (const v in VP){ const T = xform(v); S.zoom[v] = (1/T.dx)/T.fit; S.pan[v]=[0,0]; } drawAll(); }  // one CT pixel per device pixel
function zoomBtn(f){ for (const v in VP) zoomAt(v, f); }
function toNative(msg){ S.slab = 0; S.proj = 'mean'; for (const v in PCACHE) delete PCACHE[v]; if (msg) message(msg); }
function setSlab(mm, quiet, proj){
  proj = proj || 'mean'; if (!PROJ[proj]) return;
  if (mm && (R.mode || R.c)){ roiExit(); R.c = null; R.last = null; roiShow(); if (!quiet) message('ROI closed: ROI measurement uses native images only.'); }
  S.slab = mm; S.proj = mm ? proj : 'mean'; for (const v in PCACHE) delete PCACHE[v];
  if (slabShown() && overlaysWanted()){ for (const k in S.ov) S.ov[k] = false; S.hl = false; if (!quiet) message('Outlines and the region highlight hidden: they are drawn on native images only. Tick an outline or click a region to return to native images.'); }
  syncButtons(); drawAll();
}
function overlayOn(k, on){
  S.ov[k] = on;
  if (on && slabShown()) toNative('Switched to native images: outlines and the −950 overlay are drawn on native images only (slabs are for viewing).');
  syncButtons(); drawAll();
}
function clearOverlays(){ for (const k in S.ov) S.ov[k] = false; S.hl = false; syncButtons(); drawAll(); }
function setCross(on){ S.cross = !!on; syncButtons(); drawAll(); }
function setSmooth(on){ S.smooth = on; syncButtons(); drawAll(); }
function setWL(l, w){ if (!(w >= 1) || !isFinite(l)) return; S.wl = [l, w]; syncButtons(); drawAll(); }
function resetDisplay(){ S.smooth = DEF.smooth; S.wl = DEF.wl.slice(); for (const v of VIEWS){ S.zoom[v]=1; S.pan[v]=[0,0]; } setSlab(DEF.slab, false, DEF.proj); }
async function full(){
  const w = $('vwrap');
  if (document.fullscreenElement || w.classList.contains('maxed')){ return restore(); }
  try { if (w.requestFullscreen){ await w.requestFullscreen(); } else throw new Error('no fullscreen'); }
  catch(e){ w.classList.add('maxed'); document.body.classList.add('fs'); scheduleResize(); }
}
async function restore(){
  const w = $('vwrap');
  if (document.fullscreenElement){ try { await document.exitFullscreen(); } catch(e){} }
  w.classList.remove('maxed'); document.body.classList.remove('fs'); scheduleResize();
}
pv.full = full; pv.restore = restore;
document.addEventListener('fullscreenchange', () => { document.body.classList.toggle('fs', !!document.fullscreenElement); scheduleResize(); });
function togglePanel(){ const c = $('panel').classList.toggle('collapsed'); document.body.classList.toggle('nopanel', c); syncButtons(); scheduleResize(); }
pv.togglePanel = togglePanel;
function setMethod(m){ if (!MN[m]) return; S.method = m; syncButtons(); renderPanel(); if (R.c) roiCompute(); drawAll(); }
function selectRegion(r){
  if (!REG.short[r]) return;
  S.region = r; S.hl = r !== 'lung';
  if (S.hl && slabShown()) toNative('Switched to native images: the region highlight is drawn on native images only.');
  syncButtons(); renderPanel(); drawAll();
}
function clearRegion(){ S.region = 'lung'; S.hl = false; syncButtons(); renderPanel(); drawAll(); }
pv.setMethod = setMethod; pv.setView = setView; pv.fit = fit; pv.zoomBtn = zoomBtn; pv.oneToOne = oneToOne;
pv.setSlab = setSlab; pv.setSmooth = setSmooth; pv.setWL = setWL; pv.resetDisplay = resetDisplay; pv.slabPlan = (v, mm) => slabPlan(v, sliceOf(v), mm);
pv.selectRegion = selectRegion; pv.clearRegion = clearRegion; pv.clearOverlays = clearOverlays; pv.setCross = setCross;
pv.region = () => ({region:S.region, highlight:hlOn()});
pv.setLayout = n => { S.layout = n; buildViewports(); syncButtons(); };
pv.setSlice = (v, s) => { setSlice(v, s); drawAll(); };
pv.planeB64 = v => { const a = planeValues(v, sliceOf(v)).vals, u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i=0;i<u.length;i+=32768) s += String.fromCharCode.apply(null, u.subarray(i, i+32768)); return btoa(s); };
pv.ovAlphaB64 = v => { if (!VP[v].ovDrawn) return null; const c = VP[v].ovc, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, a = new Uint8Array(c.width*c.height);
  for (let i=0;i<a.length;i++) a[i] = d[4*i+3]; let s = ''; for (let i=0;i<a.length;i+=32768) s += String.fromCharCode.apply(null, a.subarray(i, i+32768)); return btoa(s); };
pv.layerPNG = v => VP[v].off.toDataURL('image/png');
pv.canvasPNG = v => VP[v].cv.toDataURL('image/png');

// ---------- circular ROI (v1.13; v1.15 adds the location): local 2D statistics on ONE NATIVE image, from the stored HU
const ROI_COL = D.roi.colour, PAD_BELOW = D.roi.padding_below_hu;  // stored values below PAD_BELOW = padding / outside the field
const R = {mode:false, c:null, drag:null, last:null};
function roiCore(vals){ // statistics of a list of HU values (any real numbers). Perc15 / median: linear interpolation (numpy default)
  const n = vals.length; if (!n) return {n:0};
  const a = Float64Array.from(vals).sort();
  let sum = 0; for (let i=0;i<n;i++) sum += a[i];
  const mean = sum/n; let ss = 0, below = 0;
  for (let i=0;i<n;i++){ ss += (a[i]-mean)*(a[i]-mean); if (a[i] < -950) below++; }
  const q = f => { const h = (n-1)*f, lo = Math.floor(h), hi = Math.min(n-1, lo+1); return a[lo] + (h-lo)*(a[hi]-a[lo]); };
  return {n, mean, median:q(0.5), min:a[0], max:a[n-1], sd:(n > 1 ? Math.sqrt(ss/(n-1)) : null), perc15:q(0.15), n_below950:below, pct_below950:100*below/n};
}
pv.roiCore = roiCore;
function roiSample(c){ // voxels of image c.s of view c.view whose CENTRE lies inside the circle (distance in physical mm)
  const [cols, rows, dx, dy] = dimsOf(c.view), r2 = c.rmm*c.rmm;
  const ca = Math.max(0, Math.floor(c.fc - c.rmm/dx - 1)), cb = Math.min(cols-1, Math.ceil(c.fc + c.rmm/dx + 1));
  const ra = Math.max(0, Math.floor(c.fr - c.rmm/dy - 1)), rb = Math.min(rows-1, Math.ceil(c.fr + c.rmm/dy + 1));
  const all = [], meth = [], lobes = {}; let inside = 0, pad = 0, outside = 0;
  for (let rr=ra; rr<=rb; rr++) for (let cc=ca; cc<=cb; cc++){
    const ex = (cc+0.5-c.fc)*dx, ey = (rr+0.5-c.fr)*dy; if (ex*ex + ey*ey > r2) continue;
    inside++; const i = vox(c.view, cc, rr, c.s), h = HU[i];
    if (h < PAD_BELOW){ pad++; continue; }
    const lb = LAB[i]>>7; if (lb){ const nm = D.lobes[lb-1]; lobes[nm] = (lobes[nm]||0) + 1; } else outside++;
    all.push(h); if (inMethod(LAB[i], S.method)) meth.push(h);
  }
  return {inside, padding:pad, all, meth, pixel_mm2:dx*dy, lobes, outside};
}
function roiCompute(){
  const c = R.c; if (!c || c.rmm <= 0) { R.last = null; roiShow(); return null; }
  const sm = roiSample(c), A = roiCore(sm.all), B = roiCore(sm.meth);
  A.area_mm2 = A.n*sm.pixel_mm2; B.area_mm2 = B.n*sm.pixel_mm2;
  const pct = x => sm.inside ? 100*x/sm.inside : null, lp = {}; for (const k in sm.lobes) lp[k] = pct(sm.lobes[k]);
  R.last = {view:c.view, image:c.s+1, of:nSlices(c.view), centre_px:[c.fc, c.fr], radius_mm:c.rmm, circle_area_mm2:Math.PI*c.rmm*c.rmm,
            voxels_inside:sm.inside, padding_excluded:sm.padding, pixel_mm:[dimsOf(c.view)[2], dimsOf(c.view)[3]], method:S.method,
            all_valid:A, in_method:B, display_native:true, local_2d:true,
            location:{voxels:sm.inside, lobes:sm.lobes, outside_lung:sm.outside, padding:sm.padding, pct_lobes:lp, pct_outside_lung:pct(sm.outside), pct_padding:pct(sm.padding)}};
  roiShow(); return R.last;
}
function locationText(L){
  const ks = Object.keys(L.lobes).sort((a, b) => L.lobes[b] - L.lobes[a]);
  if (!L.voxels) return 'Location: —';
  if (ks.length === 1 && L.lobes[ks[0]] === L.voxels) return 'Location: entirely inside the segmented ' + ks[0] + ' (' + LOBE_LONG[ks[0]] + ' lobe)';
  const parts = ks.map(k => k + ' ' + L.pct_lobes[k].toFixed(1) + ' %');
  if (L.outside_lung) parts.push('outside the segmented lung ' + L.pct_outside_lung.toFixed(1) + ' %');
  if (L.padding) parts.push('padding ' + L.pct_padding.toFixed(1) + ' %');
  return 'Location' + (ks.length > 1 ? ' (several lobes)' : '') + ': ' + (ks.length ? '' : 'no segmented lobe; ') + parts.join(', ');
}
function roiShow(){
  if ($('bRoiClr')){ $('bRoiClr').disabled = !R.c; $('bRoiClr').style.display = R.c ? '' : 'none'; }
  let b = $('roibox'); if (!b){ b = document.createElement('div'); b.id = 'roibox'; $('views').appendChild(b); }
  if (!R.mode && !R.c){ b.style.display = 'none'; return; }
  b.style.display = 'block';
  const z = R.last, c = R.c;
  let h = '<div class="rh">ROI — local 2D measurement on one native image</div>';
  if (!c || !z){ h += '<div class="rn">Press and drag on the image to draw a circle. Drag inside it to move it, drag its edge or a handle to resize. Middle-drag moves the image; right-drag changes brightness / contrast.</div>'; b.innerHTML = h; return; }
  const f = (x, d) => (x===null || x===undefined) ? '—' : Number(x).toFixed(d), A = z.all_valid, B = z.in_method;
  const row = (nm, a, bb) => '<tr><td>' + nm + '</td><td>' + a + '</td><td>' + bb + '</td></tr>';
  h += '<div class="rn">' + {ax:'Axial', co:'Coronal', sa:'Sagittal'}[z.view] + ' image ' + z.image + ' / ' + z.of + ', radius ' + z.radius_mm.toFixed(1) + ' mm (circle ' + z.circle_area_mm2.toFixed(0) + ' mm²)' +
       ((c.view !== S.view && S.layout === 1) || sliceOf(c.view) !== c.s ? ' — <b>go back to that image to see the circle</b>' : '') + '</div>';
  h += '<div class="rl" id="roiloc">' + locationText(z.location) + '</div>';
  h += '<table><tr><th></th><th>All valid voxels in ROI</th><th>In measured lung (' + z.method + ')</th></tr>' +
       row('Mean HU', f(A.mean,1), f(B.mean,1)) + row('Median HU', f(A.median,1), f(B.median,1)) +
       row('Min / max HU', A.n ? f(A.min,0) + ' / ' + f(A.max,0) : '—', B.n ? f(B.min,0) + ' / ' + f(B.max,0) : '—') +
       row('SD (HU)', f(A.sd,1), f(B.sd,1)) + row('Perc15 (HU)', f(A.perc15,1), f(B.perc15,1)) +
       row('Area (mm²)', f(A.area_mm2,1), f(B.area_mm2,1)) + row('Voxels', A.n, B.n) +
       row('Below −950 HU (%)', A.n ? f(A.pct_below950,1) : '—', B.n ? f(B.pct_below950,1) : '—') + '</table>';
  h += '<div class="rn">From the stored (native) HU of ' + z.voxels_inside + ' voxels whose centre is inside the circle' + (z.padding_excluded ? '; ' + z.padding_excluded + ' padding voxels (below ' + PAD_BELOW + ' HU) left out' : '') +
       '. Location = share of those voxels in each segmented lobe. Measured lung = ' + MN[z.method] + '. A local value: not comparable with the whole-lung LAA-950, and the research criterion does not apply to an ROI. The whole-lung and regional numbers are not changed by an ROI.</div>';
  b.innerHTML = h;
}
function roiPix(v, e){ // pointer -> continuous image pixel coordinates (0..cols, 0..rows) of view v
  const r = VP[v].cv.getBoundingClientRect(), dpr = window.devicePixelRatio||1, T = xform(v);
  return {fx:((e.clientX - r.left)*dpr - T.x0)/(T.dx*T.s), fy:((e.clientY - r.top)*dpr - T.y0)/(T.dy*T.s), T};
}
function roiOnThis(v){ return R.c && R.c.view === v && R.c.s === sliceOf(v); }
function roiDown(v, e){
  if (!R.mode || e.button !== 0 || e.shiftKey) return false;
  const p = roiPix(v, e), [cols, rows, dx, dy] = dimsOf(v);
  if (p.fx < 0 || p.fy < 0 || p.fx > cols || p.fy > rows) return true;
  if (roiOnThis(v)){
    const c = R.c, d = Math.hypot((p.fx-c.fc)*dx, (p.fy-c.fr)*dy), tol = 9*(window.devicePixelRatio||1)/p.T.s;   // 9 screen px, in mm
    if (Math.abs(d - c.rmm) <= tol){ R.drag = {kind:'resize'}; return true; }
    if (d < c.rmm){ R.drag = {kind:'move', ox:p.fx-c.fc, oy:p.fy-c.fr}; return true; }
  }
  R.c = {view:v, s:sliceOf(v), fc:p.fx, fr:p.fy, rmm:0}; R.last = null; R.drag = {kind:'new'}; draw(v); return true;
}
function roiMove(v, e){
  if (!R.drag || !R.c || R.c.view !== v) return false;
  const p = roiPix(v, e), [cols, rows, dx, dy] = dimsOf(v), c = R.c;
  if (R.drag.kind === 'move'){ c.fc = Math.max(0, Math.min(cols, p.fx - R.drag.ox)); c.fr = Math.max(0, Math.min(rows, p.fy - R.drag.oy)); }
  else c.rmm = Math.hypot((p.fx-c.fc)*dx, (p.fy-c.fr)*dy);
  draw(v); return true;
}
function roiUp(v, e){
  if (!R.drag) return false;
  R.drag = null;
  if (R.c && R.c.rmm < 0.5){ R.c = null; R.last = null; roiShow(); draw(v); syncButtons(); return true; }
  roiCompute(); draw(v); syncButtons(); return true;
}
function roiPaint(v, s, P, T){
  if (!R.c || R.c.view !== v || R.c.s !== s || !P.native) return;
  const ctx = VP[v].cv.getContext('2d'), dpr = window.devicePixelRatio||1, c = R.c;
  const X = T.x0 + c.fc*T.dx*T.s, Y = T.y0 + c.fr*T.dy*T.s, rp = Math.max(0.5, c.rmm*T.s);
  ctx.save(); ctx.beginPath(); ctx.arc(X, Y, rp, 0, 2*Math.PI);
  ctx.strokeStyle = 'rgba(0,0,0,0.75)'; ctx.lineWidth = 4*dpr; ctx.stroke();
  ctx.strokeStyle = ROI_COL; ctx.lineWidth = 2*dpr; ctx.stroke();
  if (R.mode){ const hs = 7*dpr; for (const [hx, hy] of [[X+rp,Y],[X-rp,Y],[X,Y+rp],[X,Y-rp]]){ ctx.fillStyle = ROI_COL; ctx.fillRect(hx-hs/2, hy-hs/2, hs, hs); ctx.strokeStyle = '#000'; ctx.lineWidth = 1*dpr; ctx.strokeRect(hx-hs/2, hy-hs/2, hs, hs); } }
  ctx.restore();
}
function roiEnter(){
  R.mode = true;
  if (S.slab) toNative('Measure ROI uses the native images: switched to native images.');
  syncButtons(); roiShow(); drawAll();
}
function roiExit(){ R.mode = false; R.drag = null; syncButtons(); roiShow(); drawAll(); }
function roiClear(){ R.c = null; R.last = null; R.drag = null; roiShow(); syncButtons(); drawAll(); }
pv.roiMode = on => { if (on) roiEnter(); else roiExit(); return R.mode; };
pv.roiSet = (v, s, fc, fr, rmm) => { if (!R.mode) roiEnter(); setSlice(v, s); R.c = {view:v, s:s, fc:fc, fr:fr, rmm:rmm}; const z = roiCompute(); syncButtons(); drawAll(); return z; };
pv.roiStats = () => R.last; pv.roiClear = roiClear; pv.roiCircle = () => R.c ? Object.assign({}, R.c) : null;
pv.roiBoxText = () => ($('roibox') || {}).textContent || '';
pv.roiScreen = v => { if (!R.c || !VP[v]) return null; const T = xform(v), dpr = window.devicePixelRatio||1, r = VP[v].cv.getBoundingClientRect();
  return {x:r.left + (T.x0 + R.c.fc*T.dx*T.s)/dpr, y:r.top + (T.y0 + R.c.fr*T.dy*T.s)/dpr, r:R.c.rmm*T.s/dpr}; };

// ---------- panel
const EF = D.export_fields;   // [key, label, unit, definition]
function fmt(x, d){ return (x===null || x===undefined) ? '—' : Number(x).toFixed(d); }
function fmtN(x){ return (x===null || x===undefined) ? '—' : Math.round(x).toLocaleString('en-US'); }
const DEC = {voxels:0, volume_ml:0, segmented_volume_ml:0, laa950:2, laa950_le:2, lav950_ml:0, laa910:2, lav910_ml:0, mean_hu:0, median_hu:0, sd_hu:1, perc15_hu:0,
             removed_ml:0, erosion_ml:0, airway_ml:0, vessel_ml:0, mediastinal_ml:0};
function esc(s){ return String(s).replace(/[&<>"]/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch])); }
function renderPanel(){
  const m = S.method, M = D.measurements[m];
  const L0 = M.lung;
  $('headline').innerHTML = '<div class="hl">Whole-lung LAA-950 (share of measured lung below −950 HU)</div><div class="big">' + fmt(L0.laa950,2) + ' %</div>' +
    '<div class="kv"><span>Measured lung volume</span><b>' + fmtN(L0.volume_ml) + ' mL</b></div>' +
    '<div class="kv"><span>Low-attenuation volume (below −950 HU)</span><b>' + fmtN(L0.lav950_ml) + ' mL</b></div>' +
    '<div class="kv"><span>Segmented lung volume, before exclusions</span><b>' + fmtN(L0.segmented_volume_ml) + ' mL</b></div>' +
    '<div class="hm">Measurement: <b>' + MN[m] + '</b> (method ' + m + '). Research values; low attenuation is not a diagnosis.</div>';
  $('mdef').innerHTML = '<b>' + MN[m] + ' (method ' + m + ').</b> ' + D.method_definition[m];
  let h = '<tr><th>Region</th><th>Measured (mL)</th><th>LAA-950 (%)</th><th>LAV-950 (mL)</th><th>Perc15 (HU)</th><th>Median (HU)</th></tr>';
  for (const r of REG.order){
    const x = M[r], cls = (r==='lung' ? 'whole ' : '') + (r===S.region ? 'sel ' : '') + (r==='RUL' || r==='right' ? 'grp1' : '');
    h += '<tr class="' + cls + '" data-r="' + r + '" title="' + esc(REG.name[r]) + ' — click to highlight on the image and show its histogram"><td>' + REG.short[r] + '</td><td>' + fmt(x.volume_ml,0) + '</td><td>' + fmt(x.laa950,2) + '</td><td>' + fmt(x.lav950_ml,0) + '</td><td>' + fmt(x.perc15_hu,0) + '</td><td>' + fmt(x.median_hu,0) + '</td></tr>';
  }
  $('mtab').innerHTML = h;
  for (const tr of $('mtab').querySelectorAll('tr[data-r]')) tr.onclick = () => selectRegion(tr.dataset.r);
  $('regnote').textContent = REG.note + ' Selected: ' + REG.name[S.region] + '.';
  const X = M[S.region];
  $('rdname').textContent = REG.name[S.region] + ', ' + MN[m] + ' (method ' + m + ')';
  $('rdtab').innerHTML = EF.map(([k, lab, u]) => '<tr><td>' + lab + '</td><td>' + (k === 'voxels' ? fmtN(X[k]) : fmt(X[k], DEC[k])) + ' ' + (u === 'voxels' ? '' : u) + '</td></tr>').join('');
  const L = M.lung;
  $('removed').innerHTML = '<tr><th>Not measured (whole lung)</th><th>mL</th><th>% of lung</th></tr>' + D.removed_rows.map(([k, nm]) => '<tr><td>' + nm + '</td><td>' + fmt(L[k],0) + '</td><td>' + fmt(100*L[k]/L.segmented_volume_ml,1) + '</td></tr>').join('') +
    '<tr class="whole"><td>Total not measured</td><td>' + fmt(L.removed_ml,0) + '</td><td>' + fmt(100*L.removed_ml/L.segmented_volume_ml,1) + '</td></tr>';
  const cr = D.criterion, above = L.laa950 > cr.value_pct;
  $('crit').innerHTML = 'Research criterion (clinical lead proposal, <b>not a validated diagnostic threshold</b>): whole-lung LAA-950 &gt; ' + cr.value_pct + ' %. It applies to the whole lung only, not to a region, a lobe or an ROI.<br>' + MN[m] + ' (method ' + m + '): LAA-950 ' + fmt(L.laa950,2) + ' % → <b class="' + (above?'above':'') + '">' + (above ? 'above the research criterion' : 'not above the research criterion') + '</b>.' +
    '<div class="note">Which method the criterion is meant for is still to be confirmed by the clinical lead.</div>';
  let c = '<tr><th>Method</th><th>Measured (mL)</th><th>LAA-950 (%)</th><th>&gt; ' + cr.value_pct + ' %?</th></tr>';
  for (const mm of ['A','B','C','D']){ const y = D.measurements[mm].lung; c += '<tr class="' + (mm===m?'sel':'') + '"><td>' + MN[mm] + ' (' + mm + ')</td><td>' + fmt(y.volume_ml,0) + '</td><td>' + fmt(y.laa950,2) + '</td><td>' + (y.laa950 > cr.value_pct ? 'yes' : 'no') + '</td></tr>'; }
  $('cmp').innerHTML = c;
  $('hname').textContent = REG.short[S.region];
  drawHist();
}
function renderScanInfo(){
  $('scaninfo').innerHTML = D.scan_info.map(([lab, val, src]) => '<tr><td>' + esc(lab) + '</td><td' + (val === null ? ' class="na"' : '') + '>' + (val === null ? 'Not available' : esc(val)) +
    '<span class="src">' + esc(src) + '</span></td></tr>').join('');
}
let TZ = 1;
function drawHist(){
  const cv = $('hist'), dpr = window.devicePixelRatio||1, r = cv.getBoundingClientRect();
  if (r.width < 2) return;
  cv.width = Math.round(r.width*dpr); cv.height = Math.round(r.height*dpr);
  const ctx = cv.getContext('2d'); ctx.setTransform(dpr,0,0,dpr,0,0);
  const H = D.histograms[S.method][S.region], E = D.hist_edges, n = H.counts.length, z = TZ;
  const w = r.width, h = r.height, pl = 48*z, pb = 40*z, pt = 30*z, pr = 10;
  ctx.clearRect(0,0,w,h);
  const tot = H.counts.reduce((a,b)=>a+b,0) + H.below_first_edge + H.above_last_edge;
  const mxp = 100*(Math.max(...H.counts) || 1)/(tot || 1);
  const steps = [0.1,0.2,0.5,1,2,5,10,20,50]; let st = steps.find(q => mxp/q <= 5) || 50; const top = Math.ceil(mxp/st)*st;
  const X = hu => pl + (hu - E[0])/(E[n]-E[0])*(w-pl-pr), Y = pc => (h-pb) - pc/top*(h-pb-pt);
  const below = pv.histShareBelow950(S.method, S.region);
  ctx.fillStyle='#fff7ed'; ctx.fillRect(X(E[0]), pt, X(-950)-X(E[0]), h-pb-pt);
  ctx.font=Math.round(13*z)+'px system-ui'; ctx.strokeStyle='#e4e7eb'; ctx.lineWidth=1; ctx.fillStyle='#52606d'; ctx.textAlign='right';
  for (let y=0; y<=top+1e-9; y+=st){ ctx.beginPath(); ctx.moveTo(pl, Y(y)); ctx.lineTo(w-pr, Y(y)); ctx.stroke(); ctx.fillText((st<1 ? y.toFixed(1) : String(Math.round(y))) + ' %', pl-4, Y(y)+4); }
  for (let b=0;b<n;b++){
    const x0 = X(E[b]), x1 = X(E[b+1]), y = Y(tot ? 100*H.counts[b]/tot : 0);
    ctx.fillStyle = E[b+1] <= -950 ? '#d97706' : '#64748b';
    ctx.fillRect(x0+0.5, y, Math.max(1, x1-x0-1), (h-pb)-y);
  }
  ctx.strokeStyle='#9aa5b1'; ctx.beginPath(); ctx.moveTo(pl, h-pb); ctx.lineTo(w-pr, h-pb); ctx.stroke();
  const x950 = X(-950); ctx.strokeStyle='#b91c1c'; ctx.setLineDash([5,3]); ctx.lineWidth=1.5; ctx.beginPath(); ctx.moveTo(x950, pt-4); ctx.lineTo(x950, h-pb); ctx.stroke(); ctx.setLineDash([]);
  ctx.fillStyle='#52606d'; ctx.textAlign='center';
  for (const t of [-1100,-950,-800,-600,-400,-200,0,200]) ctx.fillText(String(t).replace('-','−'), X(t), h-pb+16*z);
  ctx.fillText('CT density (HU), 10 HU bins', pl + (w-pl-pr)/2, h-6);
  ctx.textAlign='left'; ctx.fillStyle='#9a3412'; ctx.font='600 '+Math.round(14*z)+'px system-ui';
  ctx.fillText(REG.short[S.region] + ' — below −950 HU: ' + below.toFixed(2) + ' %', pl+2, 18*z);
  ctx.save(); ctx.translate(12*z, pt + (h-pb-pt)/2); ctx.rotate(-Math.PI/2); ctx.textAlign='center'; ctx.fillStyle='#52606d'; ctx.font=Math.round(12*z)+'px system-ui'; ctx.fillText('% of measured voxels', 0, 0); ctx.restore();
  cv.onmousemove = e => { const rr = cv.getBoundingClientRect(), hu = E[0] + (e.clientX-rr.left-pl)/(w-pl-pr)*(E[n]-E[0]); const b = Math.floor((hu-E[0])/(E[1]-E[0]));
    $('htip').textContent = (b>=0 && b<n) ? (E[b] + ' to ' + E[b+1] + ' HU: ' + H.counts[b].toLocaleString() + ' voxels (' + (100*H.counts[b]/tot).toFixed(2) + ' %)') : ''; };
  cv.onmouseleave = () => { $('htip').textContent = ''; };
  $('hnote').textContent = MN[S.method] + ' (method ' + S.method + '), ' + REG.name[S.region] + ': all ' + tot.toLocaleString() + ' measured voxels of the native CT (' + H.below_first_edge + ' below ' + E[0] + ', ' + H.above_last_edge + ' above ' + E[n] + ' HU, not drawn). Amber bars = below −950 HU. Not affected by the display settings or by an ROI.';
  pv.histShown = {method:S.method, region:S.region, total:tot};
}
pv.histShareBelow950 = function(m, r){ const H = D.histograms[m][r], E = D.hist_edges; let a = H.below_first_edge, t = a + H.above_last_edge; for (let b=0;b<H.counts.length;b++){ t += H.counts[b]; if (E[b+1] <= -950) a += H.counts[b]; } return t ? 100*a/t : 0; };

// ---------- text size and divider (remembered in this browser)
const TZ_KEY = 'thoraxcheck.pv.textsize', SPLIT_KEY = 'thoraxcheck.pv.split', SPLIT_DEF = 67;
function store(k, v){ try { localStorage.setItem(k, String(v)); } catch(e){} }
function stored(k){ try { const v = parseFloat(localStorage.getItem(k)); return isFinite(v) ? v : null; } catch(e){ return null; } }
function setTextSize(z, save){
  TZ = Math.max(0.8, Math.min(1.6, Math.round(z*10)/10));
  $('panel').style.setProperty('--tz', TZ); $('tzVal').textContent = Math.round(TZ*100) + ' %';
  $('tzDown').disabled = TZ <= 0.8; $('tzUp').disabled = TZ >= 1.6;
  if (save) store(TZ_KEY, TZ);
  drawHist();
}
let SPLIT = SPLIT_DEF;
function setSplit(p, save){
  const W0 = $('app').getBoundingClientRect().width || window.innerWidth;
  const maxP = 100*(W0 - 300 - 8)/W0;
  SPLIT = Math.max(40, Math.min(85, maxP, p));
  $('app').style.setProperty('--split', SPLIT.toFixed(2) + '%');
  if (save) store(SPLIT_KEY, SPLIT);
  scheduleResize();
}
function wireSplit(){
  const bar = $('split'); let on = false;
  bar.addEventListener('pointerdown', e => { on = true; bar.setPointerCapture(e.pointerId); bar.classList.add('drag'); document.body.classList.add('splitting'); e.preventDefault(); });
  bar.addEventListener('pointermove', e => { if (!on) return; const r = $('app').getBoundingClientRect(); setSplit(100*(e.clientX - r.left)/r.width); });
  const end = () => { if (!on) return; on = false; bar.classList.remove('drag'); document.body.classList.remove('splitting'); setSplit(SPLIT, true); };
  bar.addEventListener('pointerup', end); bar.addEventListener('pointercancel', end);
  bar.addEventListener('dblclick', () => setSplit(SPLIT_DEF, true));
}
pv.setTextSize = z => setTextSize(z, false); pv.textSize = () => TZ;
pv.setSplit = p => setSplit(p, false); pv.split = () => SPLIT;

// ---------- local CSV export (a Blob made in this browser; nothing is sent)
function csvText(){
  const q = x => { const s = (x===null || x===undefined) ? '' : String(x); return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const rows = [['section','method','method_name','region','measure','value','unit','definition']];
  const add = (...a) => rows.push(a);
  add('case', '', '', '', 'research_code', D.code, '', 'research code only; no patient identifier or source file name');
  add('case', '', '', '', 'viewer_page_version', pv.version, '', 'ThoraxCheck quantitative parenchyma viewer page type');
  add('case', '', '', '', 'measurement_run', D.run_id, '', 'run that produced the whole-lung and lobe values (QCT engine outputs; native HU, native grid)');
  add('case', '', '', '', 'page_build', D.build, '', 'combined regions measured at page build from the same voxels, frozen statistics');
  add('case', S.method, MN[S.method], '', 'method_selected_in_viewer', S.method, '', D.method_definition[S.method]);
  add('case', '', '', '', 'research_criterion', 'whole-lung LAA-950 ' + D.criterion.operator + ' ' + D.criterion.value_pct, '%', 'clinical lead proposal; not a validated diagnostic threshold; whole lung only');
  add('case', '', '', '', 'exported_at_utc', new Date().toISOString(), '', 'local export from the page; nothing was sent');
  for (const m of ['A','B','C','D']) for (const r of REG.order){ const x = D.measurements[m][r];
    for (const [k, lab, u, d] of EF) add('region', m, MN[m], REG.name[r], lab, x[k], u, d); }
  add('definitions', '', '', '', 'region_groups', REG.note, '', '');
  for (const m of ['A','B','C','D']) add('definitions', m, MN[m], '', 'method_definition', D.method_definition[m], '', '');
  const z = R.last;
  if (z){
    const g = (nm, a, b, u) => { add('roi', z.method, MN[z.method], 'all valid voxels in ROI', nm, a, u, 'local 2D value on one native image'); add('roi', z.method, MN[z.method], 'in measured lung', nm, b, u, 'local 2D value on one native image'); };
    add('roi', '', '', '', 'view_and_image', {ax:'axial', co:'coronal', sa:'sagittal'}[z.view] + ' image ' + z.image + ' of ' + z.of, '', 'native image');
    add('roi', '', '', '', 'radius', z.radius_mm, 'mm', 'voxels whose centre is inside the circle (physical mm)');
    add('roi', '', '', '', 'voxels_inside_circle', z.voxels_inside, 'voxels', '');
    add('roi', '', '', '', 'padding_voxels_left_out', z.padding_excluded, 'voxels', 'stored value below ' + PAD_BELOW + ' HU');
    for (const k in z.location.lobes) add('roi', '', '', '', 'location_share_' + k, z.location.pct_lobes[k], '%', 'share of the circle\'s voxels in the segmented lobe');
    add('roi', '', '', '', 'location_share_outside_segmented_lung', z.location.pct_outside_lung, '%', '');
    add('roi', '', '', '', 'location_share_padding', z.location.pct_padding, '%', '');
    const A = z.all_valid, B = z.in_method;
    g('Mean', A.mean, B.mean, 'HU'); g('Median', A.median, B.median, 'HU'); g('Min', A.min, B.min, 'HU'); g('Max', A.max, B.max, 'HU');
    g('SD (sample, divisor n-1)', A.sd, B.sd, 'HU'); g('Perc15', A.perc15, B.perc15, 'HU'); g('Area', A.area_mm2, B.area_mm2, 'mm2'); g('Voxels', A.n, B.n, 'voxels');
    g('Below -950 HU', A.pct_below950, B.pct_below950, '%');
    add('roi', '', '', '', 'note', 'not comparable with the whole-lung LAA-950; the research criterion does not apply to an ROI', '', '');
  }
  for (const [lab, val, src] of D.scan_info) add('acquisition', '', '', '', lab, val === null ? 'not available' : val, '', src);
  return rows.map(r => r.map(q).join(',')).join('\r\n') + '\r\n';
}
function exportCsv(){
  const txt = csvText(), name = 'ThoraxCheck_' + D.code + '_measurements_' + pv.version + '.csv';
  const blob = new Blob(['\ufeff' + txt], {type:'text/csv;charset=utf-8'}), url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
  pv.lastExport = {name, bytes:blob.size, scheme:url.split(':')[0], rows:txt.split('\r\n').length - 2};
  return pv.lastExport;
}
pv.csvText = csvText; pv.exportCsv = exportCsv;

function overlayControls(){
  const mk = (grp) => OVL.filter(o => o[3]===grp || (grp==='main' && o[3]==='outline' && o[0]==='lung')).map(o => '<label><input type="checkbox" data-k="' + o[0] + '"' + (S.ov[o[0]]?' checked':'') + '><span class="sw" style="background:' + o[2] + '"></span>' + o[1] + '</label>').join('');
  $('ovmain').innerHTML = mk('main');
  $('ovqc').innerHTML = OVL.filter(o => o[3]==='qc' || (o[3]==='outline' && o[0]!=='lung')).map(o => '<label><input type="checkbox" data-k="' + o[0] + '"' + (S.ov[o[0]]?' checked':'') + '><span class="sw" style="background:' + o[2] + '"></span>' + o[1] + '</label>').join('');
  for (const cb of document.querySelectorAll('input[data-k]')) cb.onchange = () => overlayOn(cb.dataset.k, cb.checked);
}
pv.setOverlay = (k, on) => overlayOn(k, on);
pv.setProjection = (kind, mm) => setSlab(kind === 'native' ? 0 : (mm || (kind === 'mean' ? 2.5 : 10)), false, kind === 'native' ? 'mean' : kind);
pv.projection = () => ({slab: S.slab, proj: S.proj});
pv.defaults = () => ({slab: DEF.slab, proj: DEF.proj, smooth: DEF.smooth, wl: DEF.wl.slice(), mode: D.mode, split: SPLIT_DEF, cross: true});
pv.displayBadge = v => VP[v].el.querySelector('.dsp').textContent;

function placePop(){ const p = $('ovpop').querySelector('.popc'); p.style.left = '0px'; const r = p.getBoundingClientRect(), lim = (document.fullscreenElement ? window.innerWidth : $('vwrap').getBoundingClientRect().right) - 8;
  if (r.right > lim) p.style.left = Math.round(lim - r.right) + 'px'; }
function wire(){
  for (const v of VIEWS) $('bv_'+v).onclick = () => setView(v);
  $('bv_3').onclick = () => pv.setLayout(3);
  $('bZin').onclick = () => zoomBtn(1.25); $('bZout').onclick = () => zoomBtn(1/1.25); $('bFit').onclick = fit; $('b11').onclick = oneToOne;
  $('bFull').onclick = full; $('bExit').onclick = restore; $('bPanel').onclick = togglePanel;
  $('bw_lung').onclick = () => setWL(W.lung[0], W.lung[1]); $('bw_mediastinum').onclick = () => setWL(W.mediastinum[0], W.mediastinum[1]);
  $('wl_l').onchange = () => setWL(+$('wl_l').value, S.wl[1]); $('wl_w').onchange = () => setWL(S.wl[0], +$('wl_w').value);
  $('dsel').onchange = e => { const [mm, pj] = e.target.value.split(':'); setSlab(+mm, false, pj); };
  $('bSmooth').onclick = () => setSmooth(!S.smooth); $('bReset').onclick = resetDisplay;
  $('bRoi').onclick = () => R.mode ? roiExit() : roiEnter(); $('bRoiClr').onclick = roiClear; $('bRoiExit').onclick = roiExit;
  $('bCross').onclick = () => setCross(!S.cross); $('bClear').onclick = clearOverlays;
  $('msel').onchange = e => setMethod(e.target.value);
  $('bRegClr').onclick = clearRegion;
  $('tzDown').onclick = () => setTextSize(TZ - 0.1, true); $('tzUp').onclick = () => setTextSize(TZ + 0.1, true);
  $('bCsv').onclick = exportCsv;
  $('ovpop').addEventListener('toggle', () => { if ($('ovpop').open) placePop(); });
  document.addEventListener('pointerdown', e => { const p = $('ovpop'); if (p.open && !p.contains(e.target)) p.open = false; });
  $('hdet').addEventListener('toggle', () => drawHist());
  $('opac').oninput = e => { S.opacity = e.target.value/100; drawAll(); };
  $('slice').oninput = e => { setSlice(S.view, +e.target.value); drawAll(); };
  $('sPrev').onclick = () => { setSlice(S.view, sliceOf(S.view)-1); drawAll(); }; $('sNext').onclick = () => { setSlice(S.view, sliceOf(S.view)+1); drawAll(); };
  new ResizeObserver(scheduleResize).observe($('views'));
  new ResizeObserver(() => drawHist()).observe($('panel'));
  window.addEventListener('resize', scheduleResize);
  watchDpr(); wireSplit();
  document.addEventListener('keydown', e => {
    if (e.target.tagName==='INPUT' || e.target.tagName==='SELECT') return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;   // browser shortcuts (Ctrl + minus = browser zoom) never act on the image
    const v = S.view;
    if (e.key==='ArrowUp' || e.key==='PageUp'){ setSlice(v, sliceOf(v)-(e.key==='PageUp'?10:1)); drawAll(); e.preventDefault(); }
    else if (e.key==='ArrowDown' || e.key==='PageDown'){ setSlice(v, sliceOf(v)+(e.key==='PageDown'?10:1)); drawAll(); e.preventDefault(); }
    else if (e.key==='+' || e.key==='='){ zoomBtn(1.25); } else if (e.key==='-'){ zoomBtn(1/1.25); } else if (e.key==='0'){ fit(); }
    else if (e.key==='f' || e.key==='F'){ full(); } else if (e.key==='a'){ setView('ax'); } else if (e.key==='c'){ setView('co'); } else if (e.key==='s'){ setView('sa'); }
    else if (e.key==='x' || e.key==='X'){ setCross(!S.cross); }
    else if (e.key==='r' || e.key==='R'){ resetDisplay(); }
    else if (e.key==='Escape' && R.mode){ roiExit(); } else if ((e.key==='Delete' || e.key==='Backspace') && R.c){ roiClear(); e.preventDefault(); }
  });
}

async function start(){
  try {
    if (typeof DecompressionStream === 'undefined') throw new Error('This browser cannot decompress the image data (DecompressionStream missing). Use a current Chrome, Edge, Firefox or Safari.');
    const z0 = stored(TZ_KEY), s0 = stored(SPLIT_KEY);
    setTextSize(z0 || 1, false); setSplit(s0 || SPLIT_DEF, false);
    renderScanInfo();
    const t0 = performance.now();
    HU = await decode('ct', 0.02, 0.88, 'Loading the CT…');
    LAB = await decode('lab', 0.88, 0.97, 'Loading the outlines…');
    pv.timings.decode_total_ms = +(performance.now()-t0).toFixed(1);
    S.cur = D.start_ijk.slice();
    progress(0.99, 'Drawing…');
    overlayControls(); wire(); buildViewports(); renderPanel(); syncButtons(); hint();
    const t1 = performance.now(); drawAll(); pv.timings.first_draw_ms = +(performance.now()-t1).toFixed(1);
    progress(1, 'Ready');
    $('vstat').style.display = 'none';
    pv.ready = true;
  } catch(e){ status('Could not open the image data: ' + e.message, true); }
}
start();
})();
"""
