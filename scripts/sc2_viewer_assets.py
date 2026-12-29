"""Page code of the SC2 segmentation comparison page, version 0.1 (docs/parenchyma/94). Study team only, not approved for distribution.

A separate page type: it shares no code with the clinical viewer (v1.15-v1.18) or the blinded viewer and changes neither.
The page shows native CT voxels with mask outlines and counts HU again from its own data; it never changes a value."""

VERSION = "sc2-compare-0.1"

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITLE__</title><style>
*{box-sizing:border-box}html,body{height:100%;margin:0}body{display:flex;flex-direction:column;background:#0d1117;color:#e6edf3;font:14px/1.35 "Segoe UI",Arial,sans-serif;overflow:hidden}
header{padding:5px 10px;background:#161b22;display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}header b{font-size:16px}.warn{color:#ffd479}
#bar{padding:5px 10px;display:flex;gap:8px 12px;flex-wrap:wrap;align-items:center;background:#11161d;border-bottom:1px solid #30363d}
button,select{background:#21262d;color:#e6edf3;border:1px solid #484f58;border-radius:5px;padding:4px 9px;font:inherit}button[aria-pressed=true]{background:#1f6feb;border-color:#1f6feb}
button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #ffd479;outline-offset:1px}label{white-space:nowrap}input[type=range]{width:100px;vertical-align:middle}
main{flex:1;min-height:0;display:flex}#views{flex:1;min-width:0;display:grid;gap:4px;padding:4px;background:#000}.p{position:relative;min-width:0;min-height:0;background:#000;overflow:hidden}
.p canvas{position:absolute;inset:0;width:100%;height:100%;cursor:crosshair}.p .t{position:absolute;left:8px;top:5px;pointer-events:none;text-shadow:0 0 4px #000,0 0 4px #000;font-weight:600}
.p .m{position:absolute;inset:auto 8px 34px 8px;text-align:center;color:#ffb4a9;font-weight:600;text-shadow:0 0 4px #000;pointer-events:none}
aside{width:380px;overflow:auto;padding:8px 10px;background:#11161d;border-left:1px solid #30363d}table{border-collapse:collapse;width:100%;margin:4px 0 8px}td,th{border-bottom:1px solid #30363d;padding:3px 5px;text-align:left;vertical-align:top}td.n{text-align:right;font-variant-numeric:tabular-nums}
h2{font-size:15px;margin:10px 0 4px}.sw{display:inline-block;width:13px;height:13px;margin:0 5px -2px 0;border:1px solid #fff}.bad{color:#ff9d8f;font-weight:600}.ok{color:#7ee787}small{color:#adbac7}
#load{position:fixed;inset:0;background:#0d1117;display:flex;align-items:center;justify-content:center;font-size:18px;z-index:9;padding:20px;text-align:center}footer{padding:3px 10px;background:#161b22;font-size:13px;min-height:25px}
textarea{width:100%;height:46px;background:#0d1117;color:inherit;border:1px solid #484f58}#qa select{width:100%}@media(max-width:1200px){aside{width:300px}}
</style></head><body><div id="load" role="status">Loading the scan ...</div>
<header><b id="code"></b><span>Segmentation comparison</span><span class="warn">Study team only. Not approved for distribution. Research comparison, not a diagnosis.</span></header>
<div id="bar"><label>Compare with <select id="cand"></select></label>
<span role="group" aria-label="Plane"><button data-plane="ax">Axial</button> <button data-plane="co">Coronal</button> <button data-plane="sa">Sagittal</button> <button data-plane="all">All planes</button></span>
<label>Slice <input id="sl" type="range" min="0" step="1"> <span id="sln"></span></label>
<label>Window <select id="wl"><option value="-600,1500">Lung</option><option value="-850,400">Low density</option><option value="40,400">Soft tissue</option><option value="c">Own</option></select></label>
<label>Level <input id="lv" type="range" min="-1100" max="500" step="10"></label><label>Width <input id="wd" type="range" min="50" max="3000" step="10"></label>
<label><input id="con" type="checkbox" checked> Outlines</label><label>Opacity <input id="op" type="range" min="0" max="100" value="90"></label><label><input id="dif" type="checkbox" checked> Difference panel</label><label><input id="cr" type="checkbox" checked> Crosshair</label>
<button id="reset">Reset</button><button id="full">Full screen</button><button id="side" aria-pressed="true">Side panel</button></div>
<main><div id="views"></div><aside id="aside"><div id="info"></div>
<details><summary><b>Review checklist (nobody has filled it in)</b></summary><p><small>For a qualified reader. Nothing is stored or sent; "Save" writes a file on this computer.</small></p><table id="qa"></table><textarea id="note" aria-label="Comment" placeholder="Comment"></textarea><button id="save">Save checklist</button></details>
<h2>Keys</h2><small>Wheel or &uarr; &darr;: slice &middot; Ctrl + wheel or + &minus;: zoom &middot; drag: move the crosshair &middot; Shift + drag: move the image &middot; right drag: window &middot; 1 2 3 4: planes &middot; C outlines &middot; D difference &middot; M other mask &middot; R reset</small></aside></main>
<footer id="ft"></footer>
<script type="application/json" id="meta">__META__</script>__CHUNKS__
<script>(()=>{"use strict";
const $=i=>document.getElementById(i),M=JSON.parse($("meta").textContent),[NX,NY,NZ]=M.shape,[SX,SY,SZ]=M.spacing;           // stored order: x to the patient's left, y to the back, z upwards
let hu,mk,ready=false,cand=M.candidates[0].id,S;const PL={ax:"Axial",co:"Coronal",sa:"Sagittal"};
const home=()=>({plane:"ax",pos:M.start.slice(),L:-600,W:1500,zoom:1,pan:[0,0],con:true,dif:innerWidth>=1100,cr:true,op:90});
const P2=v=>v===null||v===undefined?"-":v.toFixed(2),P3=v=>v===null||v===undefined?"-":(v>0?"+":"")+v.toFixed(3);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const bit={TS:0,NV:2,LM:4},C=()=>M.candidates.find(c=>c.id===cand),usable=c=>c.status==="ok";
async function load(){const n=NX*NY*NZ;hu=new Int16Array(n);mk=new Uint8Array(n);
 const get=async e=>{const t=e.textContent;e.remove();const b=atob(t),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer()};
 let at=0;const H=[...document.querySelectorAll("script.hu")];for(let k=0;k<H.length;k++){const d=new Int16Array(await get(H[k]));for(let i=0;i<d.length;i++){d[i]=i%NX?d[i]+d[i-1]:d[i]}hu.set(d,at);at+=d.length;$("load").textContent="Loading the scan ... "+Math.round(100*(k+1)/H.length)+" %"}
 if(at!==n)throw Error("CT data are incomplete");at=0;for(const e of document.querySelectorAll("script.mk")){const d=new Uint8Array(await get(e));mk.set(d,at);at+=d.length}if(at!==n)throw Error("mask data are incomplete")}
function count(id){const s=bit[id];let n=0,lt=0,le=0;for(let i=0;i<hu.length;i++)if((mk[i]>>s)&3){n++;const h=hu[i];if(h<=-950){le++;if(h<-950)lt++}}return{n,lt,le}}
let checked={};
function verify(){for(const r of [M.baseline,...M.candidates])if(r.status==="ok"){const c=count(r.id);checked[r.id]={...c,same:c.n===r.n&&c.lt===r.lt&&c.le===r.le}}}
const dims=p=>p==="ax"?[NX,NY,SX,SY,2,NZ]:p==="co"?[NX,NZ,SX,SZ,1,NY]:[NY,NZ,SY,SZ,0,NX];                               // columns, rows, mm, fixed axis, slices
function index(p,k){if(p==="ax")return(c,r)=>c+NX*(r+NY*k);if(p==="co")return(c,r)=>c+NX*(k+NY*(NZ-1-r));return(c,r)=>k+NX*(c+NY*(NZ-1-r))}
const cache=new Map();function paths(p,k,id){const key=[p,k,id].join();if(cache.has(key))return cache.get(key);const[w,h]=dims(p),f=index(p,k),s=bit[id],q=new Path2D(),at=(c,r)=>c>=0&&r>=0&&c<w&&r<h&&((mk[f(c,r)]>>s)&3)>0;
 for(let r=0;r<h;r++){let a=-1,b=-1;for(let c=0;c<=w;c++){const m=c<w&&at(c,r),t=m&&!at(c,r-1),u=m&&!at(c,r+1);if(t&&a<0)a=c;if(!t&&a>=0){q.moveTo(a,r);q.lineTo(c,r);a=-1}if(u&&b<0)b=c;if(!u&&b>=0){q.moveTo(b,r+1);q.lineTo(c,r+1);b=-1}}}
 for(let c=0;c<w;c++){let a=-1,b=-1;for(let r=0;r<=h;r++){const m=r<h&&at(c,r),t=m&&!at(c-1,r),u=m&&!at(c+1,r);if(t&&a<0)a=r;if(!t&&a>=0){q.moveTo(c,a);q.lineTo(c,r);a=-1}if(u&&b<0)b=r;if(!u&&b>=0){q.moveTo(c+1,b);q.lineTo(c+1,r);b=-1}}}
 if(cache.size>60)cache.delete(cache.keys().next().value);cache.set(key,q);return q}
const off=document.createElement("canvas"),ox=off.getContext("2d");
function geom(v){const cv=v.cv,[w,h,mx,my]=dims(v.plane),W=cv.width,H=cv.height,s=Math.min(W/(w*mx),H/(h*my))*.96*S.zoom;return{w,h,sx:s*mx,sy:s*my,x0:W/2-w*mx*s/2+S.pan[0]*s,y0:H/2-h*my*s/2+S.pan[1]*s,s}}
const cr=p=>p==="ax"?[S.pos[0],S.pos[1]]:p==="co"?[S.pos[0],NZ-1-S.pos[2]]:[S.pos[1],NZ-1-S.pos[2]];
function draw(v){const cv=v.cv,r=cv.getBoundingClientRect(),d=devicePixelRatio||1;const W=Math.max(1,Math.round(r.width*d)),H=Math.max(1,Math.round(r.height*d));if(cv.width!==W||cv.height!==H){cv.width=W;cv.height=H}
 const x=cv.getContext("2d"),g=geom(v),k=S.pos[dims(v.plane)[4]],f=index(v.plane,k),lo=S.L-S.W/2,sc=255/S.W,c=C(),dif=v.kind==="dif"&&usable(c);off.width=g.w;off.height=g.h;const im=ox.createImageData(g.w,g.h),D=im.data,sb=bit[cand];
 for(let r0=0,o=0;r0<g.h;r0++)for(let c0=0;c0<g.w;c0++,o+=4){const i=f(c0,r0);let t=(hu[i]-lo)*sc;t=t<0?0:t>255?255:t;D[o]=D[o+1]=D[o+2]=t;D[o+3]=255}
 ox.putImageData(im,0,0);x.setTransform(1,0,0,1,0,0);x.fillStyle="#000";x.fillRect(0,0,W,H);x.imageSmoothingEnabled=true;x.drawImage(off,g.x0,g.y0,g.w*g.sx,g.h*g.sy);
 if(dif){for(let r0=0,o=0;r0<g.h;r0++)for(let c0=0;c0<g.w;c0++,o+=4){const m=mk[f(c0,r0)],a=m&3,b=(m>>sb)&3;if(!a===!b){D[o+3]=0;continue}const q=a?[255,140,0]:[60,150,255];D[o]=q[0];D[o+1]=q[1];D[o+2]=q[2];D[o+3]=190}ox.putImageData(im,0,0);x.imageSmoothingEnabled=false;x.drawImage(off,g.x0,g.y0,g.w*g.sx,g.h*g.sy)}
 if(S.con&&v.kind!=="dif"){const id=v.kind==="base"?"TS":cand;if(v.kind==="base"||usable(c)){x.save();x.globalAlpha=S.op/100;x.setTransform(g.sx,0,0,g.sy,g.x0,g.y0);const q=paths(v.plane,k,id);x.setTransform(1,0,0,1,0,0);const z=new Path2D();z.addPath(q,new DOMMatrix([g.sx,0,0,g.sy,g.x0,g.y0]));x.lineWidth=1.6*d;x.strokeStyle=v.kind==="base"?"#ffe14d":"#35e0ff";x.stroke(z);x.restore()}}
 if(S.cr){const[a,b]=cr(v.plane),X=g.x0+(a+.5)*g.sx,Y=g.y0+(b+.5)*g.sy;x.strokeStyle="rgba(120,255,120,.75)";x.lineWidth=d;x.beginPath();x.moveTo(X,0);x.lineTo(X,Y-9*d);x.moveTo(X,Y+9*d);x.lineTo(X,H);x.moveTo(0,Y);x.lineTo(X-9*d,Y);x.moveTo(X+9*d,Y);x.lineTo(W,Y);x.stroke()}
 x.fillStyle="#fff";x.font="600 "+15*d+"px Segoe UI,Arial";x.textAlign="center";x.shadowColor="#000";x.shadowBlur=4*d;const L=v.plane==="ax"?["R","L","A","P"]:v.plane==="co"?["R","L","S","I"]:["A","P","S","I"];x.fillText(L[0],12*d,H/2);x.fillText(L[1],W-12*d,H/2);x.fillText(L[2],W/2,18*d);x.fillText(L[3],W/2,H-8*d);
 const mm=50*g.s<W*.5?50:10;x.fillRect(W-16*d-mm*g.s,H-14*d,mm*g.s,3*d);x.fillText(mm/10+" cm",W-16*d-mm*g.s/2,H-19*d);x.shadowBlur=0}
let V=[];
function layout(){const pl=S.plane==="all"?["ax","co","sa"]:[S.plane],kinds=["base","cand"].concat(S.dif?["dif"]:[]),v=$("views");v.innerHTML="";v.style.gridTemplateColumns="repeat("+kinds.length+",minmax(0,1fr))";v.style.gridTemplateRows="repeat("+pl.length+",minmax(0,1fr))";V=[];
 for(const p of pl)for(const k of kinds){const d=document.createElement("div");d.className="p";d.innerHTML='<canvas tabindex="0"></canvas><div class="t"></div><div class="m"></div>';v.append(d);const o={plane:p,kind:k,cv:d.firstChild,t:d.children[1],m:d.children[2]};o.cv.setAttribute("aria-label",PL[p]+" "+k);V.push(o);wire(o)}all()}
let raf=0;function all(){if(!S)return;S.pos=S.pos.map((v,i)=>Math.max(0,Math.min([NX,NY,NZ][i]-1,Math.round(v))));if(!raf)raf=requestAnimationFrame(()=>{raf=0;paint()})}
function paint(){const c=C();for(const v of V){draw(v);v.t.textContent=PL[v.plane]+" - "+(v.kind==="base"?"Baseline: "+M.baseline.name:v.kind==="cand"?"Compared: "+c.name:"Difference");v.t.style.color=v.kind==="base"?"#ffe14d":v.kind==="cand"?"#35e0ff":"#fff";v.m.textContent=v.kind!=="base"&&!usable(c)?"No mask to compare: "+c.reason:""}
 const p=S.plane==="all"?"ax":S.plane,[,,,,a,n]=dims(p);$("sl").max=n-1;$("sl").value=S.pos[a];$("sln").textContent=(S.pos[a]+1)+" / "+n+(S.plane==="all"?" (axial)":"");$("lv").value=S.L;$("wd").value=S.W;$("wl").value=[...$("wl").options].some(o=>o.value===S.L+","+S.W)?S.L+","+S.W:"c";
 $("con").checked=S.con;$("dif").checked=S.dif;$("cr").checked=S.cr;$("op").value=S.op;$("cand").value=cand;document.querySelectorAll("[data-plane]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.plane===S.plane));
 const i=S.pos[0]+NX*(S.pos[1]+NY*S.pos[2]),m=mk[i],w=s=>["outside","right lung","left lung"][(m>>s)&3];$("ft").textContent="Crosshair: "+hu[i]+" HU | baseline: "+w(0)+" | "+c.name+": "+(usable(c)?w(bit[cand]):"no mask")+" | level "+S.L+", width "+S.W+" | native voxels "+[SX,SY,SZ].map(v=>v.toFixed(2)).join(" x ")+" mm, no slab, no interpolation of masks"}
function info(){const b=M.baseline,c=C(),good=r=>usable(r)&&checked[r.id]&&checked[r.id].same,ok=good(b)&&good(c),v=(r,f)=>good(r)?f(r):"-",vol=r=>r.n*M.voxel_ml,p=(r,k)=>100*r[k]/r.n,side=r=>20*r.le>=r.n?"at or above 5\u00a0%":"below 5\u00a0%";
 const row=(t,f,d)=>"<tr><td>"+t+"</td><td class=n>"+v(b,f)+"</td><td class=n>"+v(c,f)+"</td><td class=n>"+(ok&&d?d():"-")+"</td></tr>";
 $("info").innerHTML='<h2>Legend</h2><div><span class=sw style="background:#ffe14d"></span>outline, baseline</div><div><span class=sw style="background:#35e0ff"></span>outline, compared mask</div><div><span class=sw style="background:#ff8c00"></span>only in the baseline</div><div><span class=sw style="background:#3c96ff"></span>only in the compared mask</div>'
 +'<h2>Whole lung</h2><table id="res"><tr><th></th><th>Baseline</th><th>'+esc(c.name)+'</th><th>Difference</th></tr>'+row("Volume, mL",r=>vol(r).toFixed(0),()=>(vol(c)-vol(b)>0?"+":"")+(vol(c)-vol(b)).toFixed(0))+row("Below &minus;950 HU, %",r=>P2(p(r,"lt")),()=>P3(p(c,"lt")-p(b,"lt")))+row("At or below &minus;950 HU, %",r=>P2(p(r,"le")),()=>P3(p(c,"le")-p(b,"le")))+row("5 % reference",side,()=>side(b)===side(c)?"same side":"other side")+"</table>"
 +(usable(c)?"":'<p class=bad>Not evaluable: '+esc(c.reason)+". No value is shown, and none is replaced by zero.</p>")+([b,c].some(r=>usable(r)&&!good(r))?'<p class=bad id=mis>The page data do not agree with the stored measurement. Values are hidden.</p>':'<p class=ok>Counted again in this page: agrees with the stored measurement.</p>')
 +'<p><small>'+esc(M.reference_note)+'</small></p>'+(c.warnings.length?"<h2>Points to check</h2><ul>"+c.warnings.map(w=>"<li>"+esc(w)+"</li>").join("")+"</ul><small>Automatic warnings, not confirmed errors.</small>":"")
 +"<h2>What is outlined</h2><p><b>Baseline:</b> "+esc(b.region)+"</p><p><b>"+esc(c.name)+":</b> "+esc(c.region)+"</p><p>Neither mask is the truth. A difference can come from the definition and need not be an error.</p><small>"+esc(M.crop_note)+"</small>"}
const step=(p,d)=>{S.pos[dims(p)[4]]+=d;all()};
function wire(v){const at=e=>{const r=v.cv.getBoundingClientRect(),d=devicePixelRatio||1,g=geom(v);return[Math.floor(((e.clientX-r.left)*d-g.x0)/g.sx),Math.floor(((e.clientY-r.top)*d-g.y0)/g.sy),g]},go=e=>{const[a,b]=at(e);if(v.plane==="ax"){S.pos[0]=a;S.pos[1]=b}else if(v.plane==="co"){S.pos[0]=a;S.pos[2]=NZ-1-b}else{S.pos[1]=a;S.pos[2]=NZ-1-b}all()};let k=0;
 v.cv.addEventListener("wheel",e=>{e.preventDefault();if(e.ctrlKey){S.zoom=Math.max(.5,Math.min(20,S.zoom*(e.deltaY<0?1.15:1/1.15)));all()}else step(v.plane,(e.deltaY<0?1:-1)*(v.plane==="ax"?1:-1))},{passive:false});
 v.cv.addEventListener("pointerdown",e=>{v.cv.setPointerCapture(e.pointerId);k=e.button===2?3:e.shiftKey?2:1;if(k===1)go(e)});v.cv.addEventListener("pointermove",e=>{if(!k)return;if(k===1)go(e);else if(k===2){const g=geom(v),d=devicePixelRatio||1;S.pan[0]+=e.movementX*d/g.s;S.pan[1]+=e.movementY*d/g.s;all()}else{S.W=Math.max(50,Math.min(3000,S.W+4*e.movementX));S.L=Math.max(-1100,Math.min(500,S.L+2*e.movementY));all()}});
 v.cv.addEventListener("pointerup",()=>k=0);v.cv.addEventListener("pointercancel",()=>k=0);v.cv.addEventListener("contextmenu",e=>e.preventDefault())}
function setPlane(p){S.plane=p;layout()}function setCand(i){cand=i;info();all()}
function controls(){$("cand").innerHTML=M.candidates.map(c=>'<option value="'+c.id+'">'+esc(c.name)+(usable(c)?"":" (no mask)")+"</option>").join("");$("cand").onchange=e=>setCand(e.target.value);document.querySelectorAll("[data-plane]").forEach(b=>b.onclick=()=>setPlane(b.dataset.plane));
 $("sl").oninput=e=>{S.pos[dims(S.plane==="all"?"ax":S.plane)[4]]=+e.target.value;all()};$("lv").oninput=e=>{S.L=+e.target.value;all()};$("wd").oninput=e=>{S.W=+e.target.value;all()};$("wl").onchange=e=>{if(e.target.value!=="c"){[S.L,S.W]=e.target.value.split(",").map(Number);all()}};
 $("con").onchange=e=>{S.con=e.target.checked;all()};$("op").oninput=e=>{S.op=+e.target.value;all()};$("cr").onchange=e=>{S.cr=e.target.checked;all()};$("dif").onchange=e=>{S.dif=e.target.checked;layout()};const reset=()=>{S=home();layout()};$("reset").onclick=reset;
 $("full").onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();$("side").onclick=e=>{const h=$("aside").hidden=!$("aside").hidden;e.target.setAttribute("aria-pressed",!h);all()};
 const items=["Outer boundary","Fissures (if shown)","Heart and mediastinum","Diaphragm","Pleura and dense lung","Missed lung","Tissue outside the lung included","Uncertain, second reader needed"];$("qa").innerHTML=items.map((t,i)=>"<tr><td>"+t+'</td><td><select data-q="'+i+'" aria-label="'+t+'"><option>not reviewed</option><option>no problem</option><option>problem</option><option>unsure</option><option>not applicable</option></select></td></tr>').join("");
 $("save").onclick=()=>{const q=s=>'"'+String(s).replace(/"/g,'""')+'"',L=[["case","compared_mask","item","answer"].join()].concat(items.map((t,i)=>[M.code,cand,t,document.querySelector('[data-q="'+i+'"]').value].map(q).join()),[[M.code,cand,"comment",$("note").value].map(q).join()]),a=document.createElement("a");a.href=URL.createObjectURL(new Blob([L.join("\r\n")],{type:"text/csv"}));a.download=M.code+"_segmentation_checklist.csv";a.click()};
 addEventListener("keydown",e=>{if(/^(SELECT|TEXTAREA)$/.test(e.target.tagName)||e.target.type==="range"||e.ctrlKey||e.altKey||e.metaKey)return;const p=S.plane==="all"?"ax":S.plane,k=e.key,u=p==="ax"?1:-1;let h=true;if(k==="ArrowUp")step(p,u);else if(k==="ArrowDown")step(p,-u);else if(k==="PageUp")step(p,10*u);else if(k==="PageDown")step(p,-10*u);else if(k==="+"||k==="="){S.zoom=Math.min(20,S.zoom*1.2);all()}else if(k==="-"){S.zoom=Math.max(.5,S.zoom/1.2);all()}
  else if("1234".includes(k))setPlane(["ax","co","sa","all"][k-1]);else if(k==="c"||k==="C"){S.con=!S.con;all()}else if(k==="d"||k==="D"){S.dif=!S.dif;layout()}else if(k==="m"||k==="M"){const n=M.candidates.findIndex(c=>c.id===cand);setCand(M.candidates[(n+1)%M.candidates.length].id)}else if(k==="r"||k==="R")reset();else h=false;if(h)e.preventDefault()});new ResizeObserver(all).observe($("views"))}
window.__sc2={get ready(){return ready},get state(){return{...S,cand,shape:M.shape}},get checked(){return checked},panels:()=>V.map(v=>({plane:v.plane,kind:v.kind,w:v.cv.width,h:v.cv.height,slice:S.pos[dims(v.plane)[4]],msg:v.m.textContent,g:geom(v)})),paint,voxel:(x,y,z)=>{const i=x+NX*(y+NY*z);return{hu:hu[i],mask:mk[i]}},
 pixel:(n,x,y)=>[...V[n].cv.getContext("2d").getImageData(x,y,1,1).data]};
load().then(()=>{S=home();$("code").textContent=M.code;verify();controls();info();layout();paint();$("load").remove();ready=true}).catch(e=>{$("load").innerHTML='<span class="bad" id="fail"></span>';$("fail").textContent="This page cannot be shown: "+e.message;window.__sc2fail=String(e.message)});
})();</script></body></html>"""
