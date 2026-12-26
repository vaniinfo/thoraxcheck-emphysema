"""FROZEN copy of the v1.14 page code (2026-12-26). Do not edit: v1.14 pages rebuild byte-identically from this file. Current code: parenchyma_viewer_assets.py.
v1.10 - v1.13 are kept unchanged in scripts/parenchyma_viewer_assets_v1_10.py / _v1_11.py / _v1_12.py / _v1_13.py.

v1.14 (lead, 2026-12-25, during the control parity audit): projection display modes, DISPLAY ONLY.
  * Options: Native slice, Average 2.5 / 3 / 5 mm, MIP 10 mm (restored from the QCT demonstration viewer v6/v8), MinIP 10 mm (new).
  * Same slab plan for all of them (viewer v6 rule, reused): n = max(1, floor(T / spacing + 0.5)) from the physical spacing along
    the viewing direction, centred (even n: the extra image on the + side), shortened at the edge of the stored volume, never shifted
    or padded. MIP = maximum, MinIP = minimum, Average = mean rounded half up, of the STORED HU, before windowing. Any view
    (the demonstration viewer offered MIP in the axial view only).
  * The badge states the mode, the slab thickness actually used and the number of contributing images.
  * Outlines / overlays and the ROI tool switch back to native images (as for averages). No number is computed from a projection.

v1.13 (lead, Phase 3 approval 2026-12-25; narrowly scoped, no new visualisation):
  * Physician-facing method names instead of A/B/C/D-only labels; the identifiers stay in descriptions and exports.
  * Headline at the top of the panel: whole-lung LAA-950, measured lung volume, low-attenuation volume (LAV-950).
  * Larger panel fonts, larger histogram with a %-of-voxels axis and the below -950 share written on it.
  * Restored circular ROI tool ("Measure ROI"; the earlier Measure HU circle of viewer_v8, reworked): yellow outline with
    handles, move / resize / clear, axial / coronal / sagittal. Statistics from the NATIVE HU of the stored voxels whose centre
    lies inside the circle in physical mm (pixel spacing per axis); values below the page's padding limit are excluded and
    counted. Turning the tool on switches to native images. Local 2D values only; nothing on the page is recomputed from an ROI.

v1.12 (lead decisions after the viewer quality checkpoint, 2026-12-25):
  * Default display thickness by page mode: clinical = 2.5 mm mean slab, qc = native images. Smoothing on in both.
  * The active display thickness is shown as a badge on every view ("Display: ...").
  * Ticking an outline / overlay while a slab is shown switches to native images, with a short on-screen message;
    choosing a slab while outlines are on hides them, with a message. (v1.11 disabled the outline boxes instead.)
  * Reset display returns to the page mode's defaults. A clinical page therefore opens with no overlay drawn.
  * Slab rule unchanged: n = max(1, floor(T / spacing + 0.5)) from the PHYSICAL spacing along the viewing direction;
    at the first / last images the slab is shortened (images outside the scan are left out; never shifted or padded)
    and the badge says "shortened at the scan edge" with the images and mm actually used.

v1.11 notes:

2D canvas only (no WebGL): works on laptops with integrated graphics and offline from file://. Voxels arrive losslessly
(int16 HU, uint16 labels; optional z-delta and byte shuffle, gzip, base64) and are decoded with the browser's built-in
DecompressionStream. Labels: bits 0-6 = E erosion edge, L airway lumen, R lumen dilation ring, W airway wall, Ar arteries,
V veins, M trachea/aorta/heart; bits 7-9 = lobe 1..5 (0 = outside the lung). Method masks are computed from these bits exactly
as in src/lung_ct/parenchyma/components.py, so every overlay shows the same voxels the numbers were computed on.

v1.11 display changes (viewer quality checkpoint, 2026-12-25). All of them are DISPLAY ONLY: no number on the page is computed
in the browser from what is drawn; every measurement comes from the native HU of the original grid (build-time, PQ2 run).
  * Two layers per view: the CT image (grey values from native HU, or from a mean slab) and the overlays (native voxels only).
    The CT layer is enlarged / reduced with the browser's high-quality smoothing by default ("Smooth display" on); off = every
    image pixel drawn as a sharp square (nearest neighbour, the v1.10 behaviour). Overlays are always drawn nearest neighbour.
  * Image thickness: Native (default; the stored images) or a 2.5 / 3 / 5 mm MEAN slab along the viewing direction, viewer v6
    rule: n = max(1, floor(T / spacing + 0.5)) images centred on the current image (with an even n the extra image is on the
    + side of the RAS+ axis: head for axial, front for coronal, patient's right for sagittal), mean of the stored HU rounded with halves up, shortened (never
    shifted) at the scan edge. If n = 1 nothing is averaged and the label says so. Outlines and the -950 overlay are shown on
    native images only: an outline belongs to one image, and a value below -950 HU in a mean is not a voxel below -950 HU.
  * Window: Lung / Mediastinum presets and free level / width. Reset display = native images, smoothing on, lung window, fit.
  * 1:1 = one CT pixel per DEVICE pixel (true native resolution on high-DPI screens; v1.10 used one CSS pixel).
  * Layout: canvases follow their box with a ResizeObserver (panel shown / hidden, full screen, loading message, toolbar wrap)
    and the device-pixel-ratio is watched; the image is centred on whole device pixels; orientation letters sit on the edges
    of the drawn image, not of the box.
"""

CSS = r"""
*{box-sizing:border-box}
html,body{margin:0;height:100%;font:14px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#1f2933;background:#f4f5f7}
#top{display:flex;align-items:center;gap:10px;padding:4px 10px;background:#1f2933;color:#fff;height:34px}
#top h1{font-size:15px;margin:0;font-weight:600;white-space:nowrap}
#top .badge{background:#3e4c59;border-radius:4px;padding:1px 7px;font-size:12px;white-space:nowrap}
#top .badge.qc{background:#8d2b0b}
#top .sp{flex:1}
#app{display:flex;height:calc(100% - 34px)}
#vwrap{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;background:#111;color:#e4e7eb}
#vwrap.maxed{position:fixed;inset:0;z-index:50}
.tb{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;padding:4px 6px;background:#222;border-bottom:1px solid #333}
.tb .grp{display:flex;gap:3px;align-items:center;padding-right:6px;border-right:1px solid #3a3a3a}
.tb .grp:last-child{border-right:0}
.tb label.lab{font-size:12px;color:#9aa5b1;margin-right:2px}
.tb input[type=number]{width:62px;font:13px system-ui;padding:3px;border-radius:4px;border:1px solid #52606d;background:#1b1b1b;color:#fff}
button.b{font:600 14px system-ui,sans-serif;min-height:34px;padding:3px 10px;border-radius:6px;border:1px solid #52606d;background:#323f4b;color:#fff;cursor:pointer}
button.b:hover{background:#3e4c59}
button.b.on{background:#2186eb;border-color:#2186eb}
button.b.big{font-size:16px;min-width:44px}
button.b.exit{background:#d64545;border-color:#d64545;display:none}
.fs button.b.exit,#vwrap.maxed button.b.exit{display:inline-block}
.fs #bFull,#vwrap.maxed #bFull{display:none}
#views{flex:1;display:grid;grid-template-columns:1fr;gap:2px;min-height:0;position:relative}
#views.three{grid-template-columns:1fr 1fr 1fr}
.vp{position:relative;min-width:0;min-height:0;overflow:hidden;background:#000}
.vp canvas{position:absolute;inset:0;width:100%;height:100%;cursor:crosshair;touch-action:none}
.vp .ttl{position:absolute;left:8px;top:6px;font:600 13px system-ui;color:#fff;text-shadow:0 0 3px #000;pointer-events:none}
.vp .mth{position:absolute;left:8px;top:24px;font:600 13px system-ui;color:#ffd166;text-shadow:0 0 3px #000;pointer-events:none;max-width:90%}
.vp .dsp{position:absolute;left:8px;bottom:6px;font:600 13px system-ui;color:#fff;background:rgba(62,76,89,.9);border-radius:4px;padding:2px 8px;pointer-events:none;max-width:70%;text-align:left}
.vp .dsp.slab{background:rgba(33,134,235,.92)}
#toast{display:none;position:absolute;left:50%;top:12px;transform:translateX(-50%);z-index:30;background:#fffbea;color:#1f2933;border:1px solid #f0b429;border-radius:6px;padding:6px 12px;font:600 13px system-ui;box-shadow:0 2px 8px rgba(0,0,0,.4);max-width:80%;pointer-events:none}
.vp .ori{position:absolute;font:700 15px system-ui;color:#ffd166;text-shadow:0 0 3px #000;pointer-events:none;left:0;top:0}
.vp .ori.t,.vp .ori.b{transform:translateX(-50%)}
.vp .ori.l,.vp .ori.r{transform:translateY(-50%)}
.vp .sl{position:absolute;right:8px;bottom:6px;font:12px system-ui;color:#e4e7eb;text-shadow:0 0 3px #000;pointer-events:none;text-align:right}
#srow{display:flex;align-items:center;gap:8px;background:#1a1a1a;padding:2px 8px;min-height:24px}
#srow input[type=range]{flex:0 0 30%}
#status{flex:1;font:12px ui-monospace,Consolas,monospace;color:#cbd2d9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vstat{padding:4px 10px;font:13px system-ui;color:#ffd166}
#vstat.err{color:#ff8a80}
#panel{flex:0 0 27vw;min-width:330px;max-width:660px;overflow:auto;background:#fff;border-left:1px solid #cbd2d9;padding:10px 14px;font-size:15px}
#panel.collapsed{display:none}
#panel h2{font-size:16px;margin:14px 0 6px}
#panel h2:first-child{margin-top:2px}
.methods{display:grid;grid-template-columns:1fr;gap:4px}
.methods button{font:600 15px system-ui;padding:6px 8px;border:1px solid #9aa5b1;background:#f5f7fa;border-radius:6px;cursor:pointer;text-align:left}
.methods button small{font-weight:400;color:inherit;opacity:.75;margin-left:6px}
.head{border:2px solid #1f2933;border-radius:8px;padding:8px 12px;margin:2px 0 8px;background:#f8fafc}
.head .hl{font-size:14px;color:#52606d;font-weight:600}
.head .big{font:700 34px/1.1 system-ui;color:#1f2933;margin:2px 0 6px}
.head .kv{display:flex;justify-content:space-between;gap:10px;font-size:15px;border-top:1px solid #e4e7eb;padding:3px 0}
.head .kv b{font-size:17px;white-space:nowrap}
.head .hm{font-size:13px;color:#3e4c59;margin-top:4px}
.methods button.on{background:#1f2933;color:#fff;border-color:#1f2933}
.mdef{background:#fffbea;border:1px solid #f0b429;border-radius:6px;padding:6px 8px;margin:6px 0;font-size:14px}
table.t{border-collapse:collapse;width:100%;font-size:14px}
table.t th,table.t td{border-bottom:1px solid #e4e7eb;padding:3px 4px;text-align:right}
table.t th:first-child,table.t td:first-child{text-align:left}
table.t tr.sel td{background:#e6f6ff}
table.t tr.whole td{font-weight:600}
table.t td.yes{color:#0b6e4f;font-weight:700;text-align:center}
table.t td.no{color:#9aa5b1;text-align:center}
table.t td.part{color:#b44d12;text-align:center}
.crit{border:1px solid #9aa5b1;border-radius:6px;padding:6px 8px;font-size:14px;margin:6px 0}
.crit b.above{color:#8d2b0b}
.note{font-size:13px;color:#52606d}
details{margin:6px 0}
summary{cursor:pointer;font-weight:600}
.ovl{display:grid;grid-template-columns:1fr 1fr;gap:2px 10px;font-size:13px}
.toolbarovl .ovl{display:flex;flex-wrap:wrap;gap:2px 14px}
.ovl label{display:flex;align-items:center;gap:6px;cursor:pointer;white-space:nowrap}
.sw{display:inline-block;width:14px;height:14px;border-radius:3px;border:1px solid #888}
#hist{width:100%;height:270px;display:block;border:1px solid #e4e7eb;border-radius:4px}
#htip{font:13px ui-monospace,Consolas,monospace;color:#3e4c59;min-height:16px}
select{font:13px system-ui;padding:2px}
.toolbarovl{display:flex;flex-wrap:wrap;align-items:center;gap:2px 14px;background:#1b1b1b;color:#e4e7eb;border-bottom:1px solid #333;padding:3px 8px}
.toolbarovl .ovl label{color:#e4e7eb}
.toolbarovl details{margin:0}
#ovnote{font-size:12px;color:#ffd166}
.ovoff label{opacity:.45}
input[type=range]{vertical-align:middle}
button.b:disabled{opacity:.4;cursor:default}
button.b.roi.on{background:#a16207;border-color:#facc15}
#roibox{display:none;position:absolute;right:8px;top:8px;z-index:25;width:330px;max-width:60%;background:rgba(255,255,255,.96);color:#1f2933;border:2px solid #ca8a04;border-radius:6px;padding:6px 8px;font:13px system-ui;box-shadow:0 2px 8px rgba(0,0,0,.4)}
#roibox table{border-collapse:collapse;width:100%}
#roibox td,#roibox th{padding:1px 4px;text-align:right;border-bottom:1px solid #e4e7eb}
#roibox td:first-child,#roibox th:first-child{text-align:left}
#roibox .rh{font-weight:700}
#roibox .rn{font-size:12px;color:#52606d;margin-top:3px}
"""

JS = r"""
(function(){
'use strict';
const D = JSON.parse(document.getElementById('pvdata').textContent);
const BIT = {E:1, L:2, R:4, W:8, Ar:16, V:32, M:64};
const METHOD_BITS = {A:0, B:BIT.E|BIT.L|BIT.R, C:BIT.L|BIT.W|BIT.Ar|BIT.V|BIT.M, D:127};
const NX = D.dims[0], NY = D.dims[1], NZ = D.dims[2], PL = NX*NY;
const SP = D.spacing_mm;
const W = {lung:[-600,1500], mediastinum:[50,350]};
const DEF = {slab:(D.mode==='clinical' ? 2.5 : 0), proj:'mean', smooth:true, wl:W.lung.slice()};
const S = {view:'ax', layout:1, cur:[Math.floor(NX/2), Math.floor(NY/2), Math.floor(NZ/2)], method:D.default_method,
           wl:DEF.wl.slice(), slab:DEF.slab, proj:DEF.proj, smooth:DEF.smooth, ov:{}, opacity:0.55, zoom:{ax:1,co:1,sa:1}, pan:{ax:[0,0],co:[0,0],sa:[0,0]}, region:'lung'};
let HU = null, LAB = null;
const OVL = D.overlays;   // [key, label, rgb, group, default_on]
for (const o of OVL) S.ov[o[0]] = !!o[4];
if (DEF.slab) for (const k in S.ov) S.ov[k] = false;   // a page opening on a slab opens without overlays (drawn on native images only)
const pv = window.__pv = {ready:false, err:null, timings:{}, S:S, version:'v1.14', messages:[]};
const PROJ = {mean:{name:'Average', verb:'mean of'}, mip:{name:'MIP', verb:'brightest of'}, minip:{name:'MinIP', verb:'lowest of'}};
const MN = D.method_name;   // physician-facing names; identifiers A-D kept in descriptions and exports
const $ = id => document.getElementById(id);
function status(msg, err){ const s=$('vstat'); s.textContent = msg; s.className = err ? 'err' : ''; if (err) pv.err = msg; }

async function decode(id){
  const el = document.getElementById(id);
  const meta = JSON.parse(el.dataset.meta);
  const t0 = performance.now();
  const bin = atob(el.textContent.trim());
  const u8 = new Uint8Array(bin.length);
  for (let i=0;i<bin.length;i++) u8[i] = bin.charCodeAt(i);
  const t1 = performance.now();
  const ab = await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  let raw = new Uint8Array(ab);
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
  pv.timings[id] = {base64_ms:+(t1-t0).toFixed(1), gunzip_ms:+(t2-t1).toFixed(1), unshuffle_delta_ms:+(t3-t2).toFixed(1), total_ms:+(t3-t0).toFixed(1), bytes:raw.length};
  if (arr.length !== PL*NZ) throw new Error(id+': decoded size '+arr.length+' != '+(PL*NZ));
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

// ---------- display-only mean slab (viewer v6 rule)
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
  } else if (S.proj === 'mip' || S.proj === 'minip'){   // projections of the stored HU before windowing (viewer v6 MIP, reused; MinIP its mirror)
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
  const box = $('views'); box.innerHTML='';
  const vs = S.layout===3 ? VIEWS : [S.view];
  box.className = S.layout===3 ? 'three' : '';
  for (const v of vs){
    const d = document.createElement('div'); d.className='vp'; d.dataset.view=v;
    d.innerHTML = '<canvas></canvas><div class="ttl"></div><div class="mth"></div><div class="dsp"></div><div class="ori t"></div><div class="ori b"></div><div class="ori l"></div><div class="ori r"></div><div class="sl"></div>';
    box.appendChild(d);
    VP[v] = {el:d, cv:d.querySelector('canvas'), off:document.createElement('canvas'), ovc:document.createElement('canvas')};
    attach(v);
  }
  for (const v of VIEWS) if (!vs.includes(v)) delete VP[v];
  resize(true);
  if (typeof roiShow === 'function' && HU) roiShow();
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
function overlaysWanted(){ return OVL.some(o => S.ov[o[0]]); }
function draw(v){
  if (!HU || !VP[v]) return;
  const [cols, rows] = dimsOf(v), s = sliceOf(v);
  const PV = planeValues(v, s), vals = PV.vals, P = PV.P;
  // CT layer: grey values from the drawn values (native HU or slab mean), window applied
  const off = VP[v].off; if (off.width!==cols || off.height!==rows){ off.width=cols; off.height=rows; }
  const octx = off.getContext('2d'); const img = octx.createImageData(cols, rows); const px = img.data;
  const lo = S.wl[0] - S.wl[1]/2, sc = 255/S.wl[1];
  for (let p=0, q=0; p<vals.length; p++, q+=4){ let g = (vals[p] - lo)*sc; g = g<0?0:g>255?255:g; px[q]=g; px[q+1]=g; px[q+2]=g; px[q+3]=255; }
  octx.putImageData(img, 0, 0);
  // overlay layer: native images only; colours composited "over" in the order of the overlay list
  const ovOn = P.native && overlaysWanted();
  if (ovOn){
    const ovc = VP[v].ovc; if (ovc.width!==cols || ovc.height!==rows){ ovc.width=cols; ovc.height=rows; }
    const ctx2 = ovc.getContext('2d'), oim = ctx2.createImageData(cols, rows), op = oim.data;
    const fills = OVL.filter(o => S.ov[o[0]] && o[3] !== 'outline').map(o => o[0]);
    const al = S.opacity, lobe = new Uint8Array(cols*rows), k = P.k0;
    for (let r=0;r<rows;r++){
      for (let c=0;c<cols;c++){
        const i = vox(v,c,r,k), h = HU[i], lab = LAB[i], p = (r*cols+c)*4;
        let A=0, R=0, G=0, B=0;
        for (const key of fills){ if (pred(key, lab, h)){ const q = COL[key]; R = R*(1-al)+q[0]*al; G = G*(1-al)+q[1]*al; B = B*(1-al)+q[2]*al; A = A*(1-al)+al; } }
        if (A>0){ op[p]=R/A; op[p+1]=G/A; op[p+2]=B/A; op[p+3]=A*255; }
        lobe[r*cols+c] = lab>>7;
      }
    }
    const wantLung = S.ov.lung, wantLobes = S.ov.lobes;
    if (wantLung || wantLobes){
      const cl = COL.lung, cb = COL.lobes;
      for (let r=0;r<rows;r++) for (let c=0;c<cols;c++){
        const a = lobe[r*cols+c]; if (!a) continue;
        let edgeOut=false, edgeLobe=false;
        const nb = [[c-1,r],[c+1,r],[c,r-1],[c,r+1]];
        for (const [cc,rr] of nb){ const b = (cc<0||rr<0||cc>=cols||rr>=rows) ? 0 : lobe[rr*cols+cc]; if (b===0) edgeOut=true; else if (b!==a) edgeLobe=true; }
        const p=(r*cols+c)*4;
        if (wantLung && edgeOut){ op[p]=cl[0]; op[p+1]=cl[1]; op[p+2]=cl[2]; op[p+3]=255; }
        else if (wantLobes && edgeLobe){ op[p]=cb[0]; op[p+1]=cb[1]; op[p+2]=cb[2]; op[p+3]=255; }
      }
    }
    ctx2.putImageData(oim, 0, 0);
  }
  const ctx = VP[v].cv.getContext('2d'), T = xform(v);
  ctx.fillStyle='#000'; ctx.fillRect(0,0,T.cw,T.ch);
  ctx.imageSmoothingEnabled = S.smooth; if (S.smooth) ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(off, T.x0, T.y0, T.w, T.h);
  if (ovOn){ ctx.imageSmoothingEnabled = false; ctx.drawImage(VP[v].ovc, T.x0, T.y0, T.w, T.h); }
  if (S.layout===3 || S.cross){ // crosshair at the shared cursor
    const cr = crossPix(v); ctx.strokeStyle='rgba(255,209,102,0.7)'; ctx.lineWidth=1;
    const X = T.x0 + (cr[0]+0.5)*T.dx*T.s, Y = T.y0 + (cr[1]+0.5)*T.dy*T.s;
    ctx.beginPath(); ctx.moveTo(X,0); ctx.lineTo(X,T.ch); ctx.moveTo(0,Y); ctx.lineTo(T.cw,Y); ctx.stroke();
  }
  roiPaint(v, s, P, T);
  const el = VP[v].el, o = ORI[v];
  el.querySelector('.ttl').textContent = {ax:'Axial', co:'Coronal', sa:'Sagittal'}[v];
  el.querySelector('.mth').textContent = MN[S.method] + ' (method ' + S.method + ')';
  const ds = el.querySelector('.dsp'); ds.textContent = displayText(v, P); ds.classList.toggle('slab', !P.native);
  placeOri(v, T, o);
  el.querySelector('.sl').textContent = 'image ' + (s+1) + ' / ' + nSlices(v) + '   zoom ' + Math.round(S.zoom[v]*100) + ' % of fit   ' + (T.dx*T.s).toFixed(2) + ' screen px per image px' + (S.smooth ? ', smoothed' : ', not smoothed');
}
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
function drawAll(){ for (const v in VP) draw(v); updSlider(); }
pv.drawAll = drawAll;

function attach(v){
  const c = VP[v].cv; let drag=null;
  c.addEventListener('wheel', e => { e.preventDefault();
    if (e.ctrlKey || e.metaKey){ zoomAt(v, e.deltaY<0 ? 1.15 : 1/1.15, e.clientX, e.clientY); }
    else { setSlice(v, sliceOf(v) + (e.deltaY>0 ? 1 : -1)*(e.shiftKey?5:1)); S.view = S.layout===3 ? S.view : v; drawAll(); }
  }, {passive:false});
  c.addEventListener('pointerdown', e => { c.setPointerCapture(e.pointerId); if (roiDown(v, e)) return; drag = {x:e.clientX, y:e.clientY, p:[...S.pan[v]], moved:false}; });
  c.addEventListener('pointermove', e => {
    if (roiMove(v, e)){ readout(v, e.clientX, e.clientY); return; }
    if (drag){ const dpr = window.devicePixelRatio||1, dx=(e.clientX-drag.x)*dpr, dy=(e.clientY-drag.y)*dpr; if (Math.abs(dx)+Math.abs(dy)>4) drag.moved=true; if (drag.moved){ S.pan[v]=[drag.p[0]+dx, drag.p[1]+dy]; draw(v); } }
    readout(v, e.clientX, e.clientY);
  });
  c.addEventListener('pointerup', e => { if (roiUp(v, e)) return; if (drag && !drag.moved){ const [cc, rr] = screenToPix(v, e.clientX, e.clientY); const [cols, rows] = dimsOf(v); if (cc>=0&&rr>=0&&cc<cols&&rr<rows){ S.cur = ijk(v, cc, rr); drawAll(); } } drag=null; });
  c.addEventListener('dblclick', () => { S.zoom[v]=1; S.pan[v]=[0,0]; draw(v); });
}
function zoomAt(v, f, ex, ey){
  const T = xform(v), r = VP[v].cv.getBoundingClientRect(), dpr = window.devicePixelRatio||1;
  const nz = Math.max(0.5, Math.min(32, S.zoom[v]*f)); f = nz/S.zoom[v];
  const x = ex===undefined ? VP[v].cv.width/2 : (ex-r.left)*dpr, y = ey===undefined ? VP[v].cv.height/2 : (ey-r.top)*dpr;
  const cx = VP[v].cv.width/2 + S.pan[v][0], cy = VP[v].cv.height/2 + S.pan[v][1];
  S.pan[v] = [S.pan[v][0] + (x-cx)*(1-f), S.pan[v][1] + (y-cy)*(1-f)];
  S.zoom[v] = nz; draw(v);
}
function readout(v, ex, ey){
  if (!HU) return;
  const [c, r] = screenToPix(v, ex, ey), [cols, rows] = dimsOf(v);
  if (c<0||r<0||c>=cols||r>=rows){ $('status').textContent=''; return; }
  const [i,j,k] = ijk(v,c,r), n = k*PL + j*NX + i, lab = LAB[n];
  const A = D.affine_ras; const x = A[0][0]*i + A[0][3], y = A[1][1]*j + A[1][3], z = A[2][2]*k + A[2][3];
  const lobe = lab>>7 ? D.lobes[(lab>>7)-1] : 'outside lung';
  const st = []; for (const [b,nm] of [['L','airway lumen'],['W','airway wall'],['Ar','artery'],['V','vein'],['M','trachea/aorta/heart']]) if (lab & BIT[b]) st.push(nm);
  const PV = planeValues(v, sliceOf(v)), slabTxt = PV.P.used > 1 ? '   ' + PROJ[S.proj].name + ' ' + S.slab + ' mm: ' + PV.vals[r*cols+c] + ' (display only)' : '';
  $('status').textContent = 'HU ' + HU[n] + ' (native image)' + slabTxt + '   ' + lobe + (st.length ? ' | ' + st.join(', ') : '') + (lab>>7 ? (inMethod(lab, S.method) ? ' | measured (method ' + S.method + ')' : ' | not measured (method ' + S.method + ')') : '') + '   RAS mm ' + x.toFixed(1) + ', ' + y.toFixed(1) + ', ' + z.toFixed(1);
}
function updSlider(){ const v = S.view; const sl = $('slice'); sl.max = nSlices(v)-1; sl.value = sliceOf(v); }

// ---------- toolbar
function setView(v){ S.view = v; S.layout = 1; buildViewports(); syncButtons(); }
function syncButtons(){
  for (const v of VIEWS) $('bv_'+v).classList.toggle('on', S.layout===1 && S.view===v);
  $('bv_3').classList.toggle('on', S.layout===3);
  $('bw_lung').classList.toggle('on', S.wl[0]===W.lung[0] && S.wl[1]===W.lung[1]); $('bw_mediastinum').classList.toggle('on', S.wl[0]===W.mediastinum[0] && S.wl[1]===W.mediastinum[1]);
  $('wl_l').value = S.wl[0]; $('wl_w').value = S.wl[1];
  for (const b of document.querySelectorAll('button[data-slab]')) b.classList.toggle('on', +b.dataset.slab === S.slab && (!S.slab || (b.dataset.proj || 'mean') === S.proj));
  $('bSmooth').classList.toggle('on', S.smooth); $('bSmooth').textContent = S.smooth ? 'Smooth display: on' : 'Smooth display: off';
  for (const m of ['A','B','C','D']){ $('bm_'+m).classList.toggle('on', S.method===m); const q = $('pm_'+m); if (q) q.classList.toggle('on', S.method===m); }
  $('bPanel').textContent = $('panel').classList.contains('collapsed') ? 'Show measurements' : 'Hide measurements';
  $('bRoi').classList.toggle('on', R.mode); $('bRoiExit').disabled = !R.mode; $('bRoiClr').disabled = !R.c;
  const slab = slabShown();
  for (const cb of document.querySelectorAll('input[data-k]')) cb.checked = !!S.ov[cb.dataset.k];
  $('ovnote').textContent = slab ? 'Slab view: outlines are drawn on native images only — ticking one switches to native images.' : '';
}
function fit(){ for (const v of VIEWS){ S.zoom[v]=1; S.pan[v]=[0,0]; } drawAll(); }
function oneToOne(){ for (const v in VP){ const T = xform(v); S.zoom[v] = (1/T.dx)/T.fit; S.pan[v]=[0,0]; } drawAll(); }  // one CT pixel per device pixel
function zoomBtn(f){ for (const v in VP) zoomAt(v, f); }
function setSlab(mm, quiet, proj){
  proj = proj || 'mean'; if (!PROJ[proj]) return;
  if (mm && (R.mode || R.c)){ roiExit(); R.c = null; R.last = null; roiShow(); if (!quiet) message('ROI closed: ROI measurement uses native images only.'); }
  S.slab = mm; S.proj = mm ? proj : 'mean'; for (const v in PCACHE) delete PCACHE[v];
  if (slabShown() && overlaysWanted()){ for (const k in S.ov) S.ov[k] = false; if (!quiet) message('Outlines hidden: they are drawn on native images only. Tick an outline to return to native images.'); }
  syncButtons(); drawAll();
}
function overlayOn(k, on){
  S.ov[k] = on;
  if (on && slabShown()){ S.slab = 0; S.proj = 'mean'; for (const v in PCACHE) delete PCACHE[v]; message('Switched to native images: outlines and the −950 overlay are drawn on native images only (slabs are for viewing).'); }
  syncButtons(); drawAll();
}
function setSmooth(on){ S.smooth = on; syncButtons(); drawAll(); }
function setWL(l, w){ if (!(w >= 1)) return; S.wl = [l, w]; syncButtons(); drawAll(); }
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
function togglePanel(){ $('panel').classList.toggle('collapsed'); syncButtons(); scheduleResize(); }
pv.togglePanel = togglePanel;
function setMethod(m){ S.method = m; syncButtons(); renderPanel(); if (R.c) roiCompute(); drawAll(); }
pv.setMethod = setMethod; pv.setView = setView; pv.fit = fit; pv.zoomBtn = zoomBtn; pv.oneToOne = oneToOne;
pv.setSlab = setSlab; pv.setSmooth = setSmooth; pv.setWL = setWL; pv.resetDisplay = resetDisplay; pv.slabPlan = (v, mm) => slabPlan(v, sliceOf(v), mm);
pv.setLayout = n => { S.layout = n; buildViewports(); syncButtons(); };
pv.setSlice = (v, s) => { setSlice(v, s); drawAll(); };
pv.planeB64 = v => { const a = planeValues(v, sliceOf(v)).vals, u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i=0;i<u.length;i+=32768) s += String.fromCharCode.apply(null, u.subarray(i, i+32768)); return btoa(s); };
pv.layerPNG = v => VP[v].off.toDataURL('image/png');
pv.canvasPNG = v => VP[v].cv.toDataURL('image/png');

// ---------- circular ROI (v1.13): local 2D statistics on ONE NATIVE image, from the stored HU (never from grey values)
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
  const all = [], meth = []; let inside = 0, pad = 0;
  for (let rr=ra; rr<=rb; rr++) for (let cc=ca; cc<=cb; cc++){
    const ex = (cc+0.5-c.fc)*dx, ey = (rr+0.5-c.fr)*dy; if (ex*ex + ey*ey > r2) continue;
    inside++; const i = vox(c.view, cc, rr, c.s), h = HU[i];
    if (h < PAD_BELOW){ pad++; continue; }
    all.push(h); if (inMethod(LAB[i], S.method)) meth.push(h);
  }
  return {inside, padding:pad, all, meth, pixel_mm2:dx*dy};
}
function roiCompute(){
  const c = R.c; if (!c || c.rmm <= 0) { R.last = null; roiShow(); return null; }
  const sm = roiSample(c), A = roiCore(sm.all), B = roiCore(sm.meth);
  A.area_mm2 = A.n*sm.pixel_mm2; B.area_mm2 = B.n*sm.pixel_mm2;
  R.last = {view:c.view, image:c.s+1, of:nSlices(c.view), centre_px:[c.fc, c.fr], radius_mm:c.rmm, circle_area_mm2:Math.PI*c.rmm*c.rmm,
            voxels_inside:sm.inside, padding_excluded:sm.padding, pixel_mm:[dimsOf(c.view)[2], dimsOf(c.view)[3]], method:S.method,
            all_valid:A, in_method:B, display_native:true, local_2d:true};
  roiShow(); return R.last;
}
function roiShow(){
  if ($('bRoiClr')) $('bRoiClr').disabled = !R.c;
  let b = $('roibox'); if (!b){ b = document.createElement('div'); b.id = 'roibox'; $('views').appendChild(b); }
  if (!R.mode && !R.c){ b.style.display = 'none'; return; }
  b.style.display = 'block';
  const z = R.last, c = R.c;
  let h = '<div class="rh">ROI — local 2D measurement on one native image</div>';
  if (!c || !z){ h += '<div class="rn">Press and drag on the image to draw a circle. Drag inside it to move it, drag its edge or a handle to resize. Shift + drag moves the image.</div>'; b.innerHTML = h; return; }
  const f = (x, d) => (x===null || x===undefined) ? '—' : Number(x).toFixed(d), A = z.all_valid, B = z.in_method;
  const row = (nm, a, bb) => '<tr><td>' + nm + '</td><td>' + a + '</td><td>' + bb + '</td></tr>';
  h += '<div class="rn">' + {ax:'Axial', co:'Coronal', sa:'Sagittal'}[z.view] + ' image ' + z.image + ' / ' + z.of + ', radius ' + z.radius_mm.toFixed(1) + ' mm (circle ' + z.circle_area_mm2.toFixed(0) + ' mm²)' +
       ((c.view !== S.view && S.layout === 1) || sliceOf(c.view) !== c.s ? ' — <b>go back to that image to see the circle</b>' : '') + '</div>';
  h += '<table><tr><th></th><th>All valid voxels in ROI</th><th>In measured lung (' + z.method + ')</th></tr>' +
       row('Mean HU', f(A.mean,1), f(B.mean,1)) + row('Median HU', f(A.median,1), f(B.median,1)) +
       row('Min / max HU', A.n ? f(A.min,0) + ' / ' + f(A.max,0) : '—', B.n ? f(B.min,0) + ' / ' + f(B.max,0) : '—') +
       row('SD (HU)', f(A.sd,1), f(B.sd,1)) + row('Perc15 (HU)', f(A.perc15,1), f(B.perc15,1)) +
       row('Area (mm²)', f(A.area_mm2,1), f(B.area_mm2,1)) + row('Voxels', A.n, B.n) +
       row('Below −950 HU (%)', A.n ? f(A.pct_below950,1) : '—', B.n ? f(B.pct_below950,1) : '—') + '</table>';
  h += '<div class="rn">From the stored (native) HU of ' + z.voxels_inside + ' voxels whose centre is inside the circle' + (z.padding_excluded ? '; ' + z.padding_excluded + ' padding voxels (below ' + PAD_BELOW + ' HU) left out' : '') +
       '. Measured lung = ' + MN[z.method] + '. A local value: not comparable with the whole-lung LAA-950, and the research criterion does not apply to an ROI. The whole-lung and lobe numbers are not changed by an ROI.</div>';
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
  if (R.c && R.c.rmm < 0.5){ R.c = null; R.last = null; roiShow(); draw(v); return true; }
  roiCompute(); draw(v); return true;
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
  if (S.slab){ S.slab = 0; S.proj = 'mean'; for (const v in PCACHE) delete PCACHE[v]; message('Measure ROI uses the native images: switched to native images.'); }
  for (const v in VP) VP[v].cv.style.cursor = 'crosshair';
  syncButtons(); roiShow(); drawAll();
}
function roiExit(){ R.mode = false; R.drag = null; syncButtons(); roiShow(); drawAll(); }
function roiClear(){ R.c = null; R.last = null; R.drag = null; roiShow(); drawAll(); }
pv.roiMode = on => { if (on) roiEnter(); else roiExit(); return R.mode; };
pv.roiSet = (v, s, fc, fr, rmm) => { if (!R.mode) roiEnter(); setSlice(v, s); R.c = {view:v, s:s, fc:fc, fr:fr, rmm:rmm}; const z = roiCompute(); drawAll(); return z; };
pv.roiStats = () => R.last; pv.roiClear = roiClear; pv.roiCircle = () => R.c ? Object.assign({}, R.c) : null;
pv.roiBoxText = () => ($('roibox') || {}).textContent || '';
pv.roiScreen = v => { if (!R.c || !VP[v]) return null; const T = xform(v), dpr = window.devicePixelRatio||1, r = VP[v].cv.getBoundingClientRect();
  return {x:r.left + (T.x0 + R.c.fc*T.dx*T.s)/dpr, y:r.top + (T.y0 + R.c.fr*T.dy*T.s)/dpr, r:R.c.rmm*T.s/dpr}; };

// ---------- panel
function fmt(x, d){ return (x===null || x===undefined) ? '—' : Number(x).toFixed(d); }
function fmtN(x){ return (x===null || x===undefined) ? '—' : Math.round(x).toLocaleString('en-US'); }
function renderPanel(){
  const m = S.method, M = D.measurements[m];
  const L0 = M.lung;
  $('headline').innerHTML = '<div class="hl">Whole-lung LAA-950 (share of measured lung below −950 HU)</div><div class="big">' + fmt(L0.laa950,2) + ' %</div>' +
    '<div class="kv"><span>Measured lung volume</span><b>' + fmtN(L0.volume_ml) + ' mL</b></div>' +
    '<div class="kv"><span>Low-attenuation volume (below −950 HU)</span><b>' + fmtN(L0.lav950_ml) + ' mL</b></div>' +
    '<div class="kv"><span>Segmented lung volume, before exclusions</span><b>' + fmtN(L0.segmented_volume_ml) + ' mL</b></div>' +
    '<div class="hm">Measurement: <b>' + MN[m] + '</b> (method ' + m + '). Research values; low attenuation is not a diagnosis.</div>';
  $('mdef').innerHTML = '<b>' + MN[m] + ' (method ' + m + ').</b> ' + D.method_definition[m];
  let h = '<tr><th>Region</th><th>Measured (mL)</th><th>LAA-950 (%)</th><th>LAV-950 (mL)</th><th>Perc15 (HU)</th><th>Mean (HU)</th></tr>';
  for (const r of ['lung'].concat(D.lobes)){
    const x = M[r];
    h += '<tr class="' + (r==='lung'?'whole ':'') + (r===S.region?'sel':'') + '" data-r="' + r + '"><td>' + (r==='lung'?'Whole lung':r) + '</td><td>' + fmt(x.volume_ml,0) + '</td><td>' + fmt(x.laa950,2) + '</td><td>' + fmt(x.lav950_ml,0) + '</td><td>' + fmt(x.perc15_hu,0) + '</td><td>' + fmt(x.mean_hu,0) + '</td></tr>';
  }
  $('mtab').innerHTML = h;
  for (const tr of $('mtab').querySelectorAll('tr[data-r]')) tr.onclick = () => { S.region = tr.dataset.r; renderPanel(); };
  const L = M.lung;
  $('removed').innerHTML = '<tr><th>Not measured (whole lung)</th><th>mL</th><th>% of lung</th></tr>' + D.removed_rows.map(([k, nm]) => '<tr><td>' + nm + '</td><td>' + fmt(L[k],0) + '</td><td>' + fmt(100*L[k]/L.segmented_volume_ml,1) + '</td></tr>').join('') +
    '<tr class="whole"><td>Total not measured</td><td>' + fmt(L.removed_ml,0) + '</td><td>' + fmt(100*L.removed_ml/L.segmented_volume_ml,1) + '</td></tr>';
  const cr = D.criterion, above = L.laa950 > cr.value_pct;
  $('crit').innerHTML = 'Research criterion (clinical lead proposal, <b>not a validated diagnostic threshold</b>): whole-lung LAA-950 &gt; ' + cr.value_pct + ' %. It applies to the whole lung only, not to a lobe or an ROI.<br>' + MN[m] + ' (method ' + m + '): LAA-950 ' + fmt(L.laa950,2) + ' % → <b class="' + (above?'above':'') + '">' + (above ? 'above the research criterion' : 'not above the research criterion') + '</b>.' +
    '<div class="note">Which method the criterion is meant for is still to be confirmed by the clinical lead.</div>';
  let c = '<tr><th>Method</th><th>Measured (mL)</th><th>LAA-950 (%)</th><th>&gt; ' + cr.value_pct + ' %?</th></tr>';
  for (const mm of ['A','B','C','D']){ const y = D.measurements[mm].lung; c += '<tr class="' + (mm===m?'sel':'') + '"><td>' + MN[mm] + ' (' + mm + ')</td><td>' + fmt(y.volume_ml,0) + '</td><td>' + fmt(y.laa950,2) + '</td><td>' + (y.laa950 > cr.value_pct ? 'yes' : 'no') + '</td></tr>'; }
  $('cmp').innerHTML = c;
  $('hreg').value = S.region;
  drawHist();
}
function drawHist(){
  const cv = $('hist'), dpr = window.devicePixelRatio||1, r = cv.getBoundingClientRect();
  if (r.width < 2) return;
  cv.width = Math.round(r.width*dpr); cv.height = Math.round(r.height*dpr);
  const ctx = cv.getContext('2d'); ctx.setTransform(dpr,0,0,dpr,0,0);
  const H = D.histograms[S.method][S.region], E = D.hist_edges, n = H.counts.length;
  const w = r.width, h = r.height, pl = 48, pb = 40, pt = 30, pr = 10;
  ctx.clearRect(0,0,w,h);
  const tot = H.counts.reduce((a,b)=>a+b,0) + H.below_first_edge + H.above_last_edge;
  const mxp = 100*(Math.max(...H.counts) || 1)/tot;                       // y axis: % of measured voxels per 10 HU bin
  const steps = [0.1,0.2,0.5,1,2,5,10,20,50]; let st = steps.find(q => mxp/q <= 5) || 50; const top = Math.ceil(mxp/st)*st;
  const X = hu => pl + (hu - E[0])/(E[n]-E[0])*(w-pl-pr), Y = pc => (h-pb) - pc/top*(h-pb-pt);
  const below = pv.histShareBelow950(S.method, S.region);
  ctx.fillStyle='#fff7ed'; ctx.fillRect(X(E[0]), pt, X(-950)-X(E[0]), h-pb-pt);  // the below -950 HU range
  ctx.font='13px system-ui'; ctx.strokeStyle='#e4e7eb'; ctx.lineWidth=1; ctx.fillStyle='#52606d'; ctx.textAlign='right';
  for (let y=0; y<=top+1e-9; y+=st){ ctx.beginPath(); ctx.moveTo(pl, Y(y)); ctx.lineTo(w-pr, Y(y)); ctx.stroke(); ctx.fillText((st<1 ? y.toFixed(1) : String(Math.round(y))) + ' %', pl-4, Y(y)+4); }
  for (let b=0;b<n;b++){
    const x0 = X(E[b]), x1 = X(E[b+1]), y = Y(100*H.counts[b]/tot);
    ctx.fillStyle = E[b+1] <= -950 ? '#d97706' : '#64748b';
    ctx.fillRect(x0+0.5, y, Math.max(1, x1-x0-1), (h-pb)-y);
  }
  ctx.strokeStyle='#9aa5b1'; ctx.beginPath(); ctx.moveTo(pl, h-pb); ctx.lineTo(w-pr, h-pb); ctx.stroke();
  const x950 = X(-950); ctx.strokeStyle='#b91c1c'; ctx.setLineDash([5,3]); ctx.lineWidth=1.5; ctx.beginPath(); ctx.moveTo(x950, pt-4); ctx.lineTo(x950, h-pb); ctx.stroke(); ctx.setLineDash([]);
  ctx.fillStyle='#52606d'; ctx.textAlign='center';
  for (const t of [-1100,-950,-800,-600,-400,-200,0,200]) ctx.fillText(String(t).replace('-','−'), X(t), h-pb+16);
  ctx.fillText('CT density (HU), 10 HU bins', pl + (w-pl-pr)/2, h-6);
  ctx.textAlign='left'; ctx.fillStyle='#9a3412'; ctx.font='600 14px system-ui';
  ctx.fillText('Below −950 HU: ' + below.toFixed(2) + ' % of measured voxels', pl+2, 18);
  ctx.save(); ctx.translate(12, pt + (h-pb-pt)/2); ctx.rotate(-Math.PI/2); ctx.textAlign='center'; ctx.fillStyle='#52606d'; ctx.font='12px system-ui'; ctx.fillText('% of measured voxels', 0, 0); ctx.restore();
  cv.onmousemove = e => { const rr = cv.getBoundingClientRect(), hu = E[0] + (e.clientX-rr.left-pl)/(w-pl-pr)*(E[n]-E[0]); const b = Math.floor((hu-E[0])/(E[1]-E[0]));
    $('htip').textContent = (b>=0 && b<n) ? (E[b] + ' to ' + E[b+1] + ' HU: ' + H.counts[b].toLocaleString() + ' voxels (' + (100*H.counts[b]/tot).toFixed(2) + ' %)') : ''; };
  cv.onmouseleave = () => { $('htip').textContent = ''; };
  $('hnote').textContent = MN[S.method] + ' (method ' + S.method + '), ' + (S.region==='lung'?'whole lung':S.region) + ': all ' + tot.toLocaleString() + ' measured voxels of the native CT (' + H.below_first_edge + ' below ' + E[0] + ', ' + H.above_last_edge + ' above ' + E[n] + ' HU, not drawn). Amber bars = below −950 HU. Not affected by the display settings or by an ROI.';
}
pv.histShareBelow950 = function(m, r){ const H = D.histograms[m][r], E = D.hist_edges; let a = H.below_first_edge, t = a + H.above_last_edge; for (let b=0;b<H.counts.length;b++){ t += H.counts[b]; if (E[b+1] <= -950) a += H.counts[b]; } return 100*a/t; };

function overlayControls(){
  const mk = (grp) => OVL.filter(o => o[3]===grp || (grp==='main' && o[3]==='outline' && o[0]==='lung')).map(o => '<label><input type="checkbox" data-k="' + o[0] + '"' + (S.ov[o[0]]?' checked':'') + '><span class="sw" style="background:' + o[2] + '"></span>' + o[1] + '</label>').join('');
  $('ovmain').innerHTML = mk('main');
  $('ovqc').innerHTML = OVL.filter(o => o[3]==='qc' || (o[3]==='outline' && o[0]!=='lung')).map(o => '<label><input type="checkbox" data-k="' + o[0] + '"' + (S.ov[o[0]]?' checked':'') + '><span class="sw" style="background:' + o[2] + '"></span>' + o[1] + '</label>').join('');
  for (const cb of document.querySelectorAll('input[data-k]')) cb.onchange = () => overlayOn(cb.dataset.k, cb.checked);
}
pv.setOverlay = (k, on) => overlayOn(k, on);
pv.setProjection = (kind, mm) => setSlab(kind === 'native' ? 0 : (mm || (kind === 'mean' ? 2.5 : 10)), false, kind === 'native' ? 'mean' : kind);
pv.projection = () => ({slab: S.slab, proj: S.proj});
pv.defaults = () => ({slab: DEF.slab, proj: DEF.proj, smooth: DEF.smooth, wl: DEF.wl.slice(), mode: D.mode});
pv.displayBadge = v => VP[v].el.querySelector('.dsp').textContent;

function wire(){
  for (const v of VIEWS) $('bv_'+v).onclick = () => setView(v);
  $('bv_3').onclick = () => pv.setLayout(3);
  $('bZin').onclick = () => zoomBtn(1.25); $('bZout').onclick = () => zoomBtn(1/1.25); $('bFit').onclick = fit; $('b11').onclick = oneToOne;
  $('bFull').onclick = full; $('bExit').onclick = restore; $('bPanel').onclick = togglePanel;
  $('bw_lung').onclick = () => setWL(W.lung[0], W.lung[1]); $('bw_mediastinum').onclick = () => setWL(W.mediastinum[0], W.mediastinum[1]);
  $('wl_l').onchange = () => setWL(+$('wl_l').value, S.wl[1]); $('wl_w').onchange = () => setWL(S.wl[0], +$('wl_w').value);
  for (const b of document.querySelectorAll('button[data-slab]')) b.onclick = () => setSlab(+b.dataset.slab, false, b.dataset.proj || 'mean');
  $('bSmooth').onclick = () => setSmooth(!S.smooth); $('bReset').onclick = resetDisplay;
  $('bRoi').onclick = () => R.mode ? roiExit() : roiEnter(); $('bRoiClr').onclick = roiClear; $('bRoiExit').onclick = roiExit;
  for (const m of ['A','B','C','D']) $('bm_'+m).onclick = () => setMethod(m);
  $('opac').oninput = e => { S.opacity = e.target.value/100; drawAll(); };
  $('slice').oninput = e => { setSlice(S.view, +e.target.value); drawAll(); };
  $('hreg').onchange = e => { S.region = e.target.value; renderPanel(); };
  new ResizeObserver(scheduleResize).observe($('views'));
  window.addEventListener('resize', scheduleResize);
  watchDpr();
  document.addEventListener('keydown', e => {
    if (e.target.tagName==='INPUT' || e.target.tagName==='SELECT') return;
    const v = S.view;
    if (e.key==='ArrowUp' || e.key==='PageUp'){ setSlice(v, sliceOf(v)-(e.key==='PageUp'?10:1)); drawAll(); e.preventDefault(); }
    else if (e.key==='ArrowDown' || e.key==='PageDown'){ setSlice(v, sliceOf(v)+(e.key==='PageDown'?10:1)); drawAll(); e.preventDefault(); }
    else if (e.key==='+' || e.key==='='){ zoomBtn(1.25); } else if (e.key==='-'){ zoomBtn(1/1.25); } else if (e.key==='0'){ fit(); }
    else if (e.key==='f' || e.key==='F'){ full(); } else if (e.key==='a'){ setView('ax'); } else if (e.key==='c'){ setView('co'); } else if (e.key==='s'){ setView('sa'); }
    else if (e.key==='r' || e.key==='R'){ resetDisplay(); }
    else if (e.key==='Escape' && R.mode){ roiExit(); } else if ((e.key==='Delete' || e.key==='Backspace') && R.c){ roiClear(); e.preventDefault(); }
  });
}

async function start(){
  try {
    if (typeof DecompressionStream === 'undefined') throw new Error('This browser cannot decompress the image data (DecompressionStream missing). Use a current Chrome, Edge, Firefox or Safari.');
    status('Loading CT…');
    const t0 = performance.now();
    HU = await decode('ct');
    status('Loading outlines…');
    LAB = await decode('lab');
    pv.timings.decode_total_ms = +(performance.now()-t0).toFixed(1);
    S.cur = D.start_ijk.slice();
    status(''); $('vstat').style.display='none';
    overlayControls(); wire(); buildViewports(); renderPanel(); syncButtons();
    const t1 = performance.now(); drawAll(); pv.timings.first_draw_ms = +(performance.now()-t1).toFixed(1);
    pv.ready = true;
  } catch(e){ status('Could not open the image data: ' + e.message, true); }
}
start();
})();
"""
