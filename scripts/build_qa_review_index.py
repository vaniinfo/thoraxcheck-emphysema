"""Local index for the human anatomical QA of the 38 QC pages (docs/parenchyma/45). No CT pixels, no scan ids, no model.

Writes to local/human_review/ (git-ignored):
  index.html                    opens every v1.15 QC page, guides the review, keeps answers in this browser, exports a CSV
  anatomical_qa_register.csv    working copy of the archive register (created once, never overwritten)
  usability_checklist_demo.csv  working copy of the demonstration checklist (created once, never overwritten)
The archive (runs/) is read-only and is never written. This script never fills an answer: answers come only from a CSV that
a reviewer exported, and --import refuses incomplete reviews and never replaces an answer that is already recorded.

Usage:
  .venv/Scripts/python.exe scripts/build_qa_review_index.py [--verify]     build; --verify also checks each page's sha256
  .venv/Scripts/python.exe scripts/build_qa_review_index.py --import FILE  add an exported review to the working register
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QA = ROOT / "runs/PQ2_parenchyma_existing_masks_20261225_074000/qa"
DEMO = ROOT / "runs/PD4_physician_demo_package_v115_20261225"
OUT = ROOT / "local/human_review"
REG, USE = "anatomical_qa_register.csv", "usability_checklist_demo.csv"
PENDING = "PENDING - not inspected"
CODES = ("PASS", "CONCERN", "FAIL", "CANNOT_ASSESS")
WORST = ("FAIL", "CANNOT_ASSESS", "CONCERN", "PASS")
L1 = ("L1_coverage", "L1_orientation", "L1_alignment", "L1_leakage", "L1_missing")
L2 = ("lung_boundary", "lobes", "arteries_veins", "vessel_leak", "airways", "mediastinal", "below950", "removed950", "image_quality")
DEMO_CODES = ("PQ-05", "PQ-52", "PQ-74")
DONE = {"technical": "DONE - technical", "qualified reader": "DONE - qualified reader"}

# item: (title, outlines / view to use, PASS, CONCERN, FAIL); wording follows docs/parenchyma/33
GUIDE = {
    "L1_coverage": ("Lung coverage", "First and last axial image", "Both lungs start and end inside the images", "A few mm of lung may be cut off", "A clear part of a lung is missing from the scan"),
    "L1_orientation": ("Left and right", "Edge letters; heart, aortic arch, liver", "Heart and aortic arch on the side marked L; liver on the side marked R", "Unclear anatomy", "The anatomy contradicts the letters"),
    "L1_alignment": ("Outlines sit on the anatomy", "Default outlines; axial, coronal, sagittal", "Outlines follow the lungs and vessels on every image", "Slight offset on some images", "Shifted, mirrored, or belonging to another scan"),
    "L1_leakage": ("Obvious over-segmentation", "All default outlines", "No colour where it obviously does not belong", "Small spill, e.g. a few mm into the chest wall", "Lung outline over heart, liver, stomach or chest wall; vessel or airway colour over large areas of plain lung"),
    "L1_missing": ("Obvious under-segmentation", "Lobe boundaries, vessels, airways", "Five lobes, central vessels and central airways are coloured", "A small segment is uncoloured", "A whole lobe, lung, central vessel tree or main bronchus is missing"),
    "lung_boundary": ("Lung boundary accuracy", "Lung outline", "Follows the lung edge at chest wall, mediastinum and diaphragm", "Small local errors", "Includes non-lung tissue, or leaves out more than a small rim of lung"),
    "lobes": ("Lobe segmentation", "Lobe boundaries; hover for the lobe name", "Boundaries lie on the visible fissures; names correct", "Fissure hard to see, or a short boundary is off", "Boundary far from the fissure, wrong name, or wrong side"),
    "arteries_veins": ("Pulmonary arteries and veins", "Pulmonary arteries (red), Pulmonary veins (blue)", "Central and segmental vessels labelled correctly", "Doubtful label on a segmental vessel", "Artery and vein swapped along a central vessel, or a central vessel unlabelled"),
    "vessel_leak": ("Vessel masks in plain lung", "Pulmonary arteries, Pulmonary veins", "Colour only where a vessel is visible", "Masks slightly wider than the vessels", "Colour over lung with no visible vessel"),
    "airways": ("Airway lumen and wall", "Airway lumen, Airway wall", "Lumen inside the airways, wall on the bronchial wall", "Small gaps in segmental airways", "Airway colour outside airways, or a main bronchus missing"),
    "mediastinal": ("Mediastinal structures", "Trachea / aorta / heart", "Stays outside aerated lung", "Touches the lung edge", "Heart or aorta mask inside aerated lung"),
    "below950": ("Low-attenuation overlay", "Below \u2212950 HU (measured)", "Lies in the lung tissue", "Partly along an edge or in noise", "Mostly at a mask edge, in the trachea, or in artifact"),
    "removed950": ("Measured region after exclusions", "Methods C and D: Measured parenchyma, then Not measured and below \u2212950 HU", "Removed dark voxels are mainly airway lumen or lung edge", "Some low-attenuation lung is removed", "Large amounts of lung tissue removed"),
    "image_quality": ("Image quality and artifacts", "Clear all overlays", "No artifact that matters for density", "Noise, motion or streaks in part of the lung", "Artifact over a large part of the lung"),
}
WHY = {
    "PQ-04": "Lowest whole-lung LAA-950 in the set.", "PQ-05": "First demonstration case. Highest LAA-950 among the soft-kernel scans.",
    "PQ-21": "Highest LAA-950. Check whether the vessel masks are too large.", "PQ-41": "Largest share of lung labelled as vessel.",
    "PQ-47": "Smallest share of lung labelled as vessel.", "PQ-52": "Demonstration case (DEMO-B). Detailed review recommended.",
    "PQ-71": "Check the right middle lobe edges and fissures: that lobe crosses 15 % between methods. Slices are 3 mm apart.",
    "PQ-73": "Most dense tissue left after the exclusions. Check for missed vessels.", "PQ-74": "Demonstration case (DEMO-C). Detailed review recommended.",
    "PQ-88": "Middle LAA-950 of the set.", "PQ-46": "Metal near the lung. Check whether streaks reach the lung.",
    "PQ-61": "Metal near the lung. Check whether streaks reach the lung.", "PQ-94": "Metal near the lung. Check whether streaks reach the lung.",
    "PQ-75": "Confirm left and right: the heart is near the midline.",
}


def read(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        rows = list(r)
        return list(r.fieldnames or []), rows


def write(path: Path, fields: list[str], rows: list[dict]) -> None:
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def overall(values) -> str:
    v = [x for x in values if x]
    return next((c for c in WORST if c in v), "")


def scans(rows: list[dict], flags: dict[str, str]) -> list[dict]:
    """Suggested order: demonstration cases, then detailed-review scans, then the rest in register order."""
    out = []
    for r in rows:
        c = r["code"]
        detailed = r["qa_level"].startswith("1+2")
        out.append({"code": c, "page": r["qc_page_v115"].replace("\\", "/"), "detailed": detailed, "demo": c in DEMO_CODES,
                    "why": WHY.get(c, ""), "flags": ("no warning" if flags.get(c) == "none" else flags.get(c, "not run on addendum scans")), "status": r["visual_qa_status"]})
    return sorted(out, key=lambda s: (not s["demo"], not s["detailed"]))


def merge(fields: list[str], rows: list[dict], new: list[dict]) -> tuple[list[dict], list[str]]:
    """Add exported reviews to the register. Raises ValueError with every problem found; nothing is changed then."""
    by, errs, log = {r["code"]: dict(r) for r in rows}, [], []
    seen = set()
    for n in new:
        c, role = n.get("code", ""), n.get("reviewer_role", "")
        if c not in by:
            errs.append(f"{c or '(blank)'}: not in the register")
            continue
        if role not in DONE:
            errs.append(f"{c}: reviewer role must be one of {sorted(DONE)}")
            continue
        if (c, role) in seen:
            errs.append(f"{c}: listed twice for {role}")
        seen.add((c, role))
        items = L1 if role == "technical" else L2
        bad = [k for k in items if n.get(k) not in CODES]
        if bad:
            errs.append(f"{c}: unanswered or invalid: {', '.join(bad)}")
        if n.get("looked") != "yes":
            errs.append(f"{c}: the reviewer did not confirm having looked at the images")
        if not (n.get("reviewer_initials") or "").strip() or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", n.get("review_date") or ""):
            errs.append(f"{c}: initials and a date (YYYY-MM-DD) are needed")
        r = by[c]
        taken = [k for k in items if r.get(k)]
        if taken:
            errs.append(f"{c}: already recorded for {role}; correct the register by hand if it is wrong")
        if errs:
            continue
        for k in items:
            r[k] = n[k]
        def add(key, val, sep="; "):
            r[key] = (r[key] + sep if r.get(key) else "") + val
        add("reviewer_role", role)
        add("reviewer_initials", f"{n['reviewer_initials'].strip()} ({role})")
        add("review_date", n["review_date"])
        if (n.get("comments") or "").strip():
            add("comments", f"[{role}] {n['comments'].strip()}", " | ")
        r["overall"] = overall(r.get(k) for k in L1 + L2)
        first = overall(r.get(k) for k in L1)
        r["physician_review_needed"] = "yes" if (first and first != "PASS" and not r.get(L2[0])) else "no"
        if not (role == "technical" and r["visual_qa_status"] == DONE["qualified reader"]):
            r["visual_qa_status"] = DONE[role]
        log.append(f"{c}: {role}, overall {r['overall']}")
    if errs:
        raise ValueError("\n".join(errs))
    return [by[r["code"]] for r in rows], log


def drawing(kind: str) -> str:
    lung = "M60 24C36 28 22 70 24 112C25 134 44 138 66 128C84 120 82 60 78 36C75 24 68 22 60 24Z"
    out = {"ok": lung,
           "maybe": "M60 24C36 28 22 70 24 112C25 128 34 131 48 128C52 112 62 112 68 126C84 120 82 60 78 36C75 24 68 22 60 24Z",
           "bad": "M60 24C36 28 22 70 24 112C25 134 44 138 66 128C84 124 118 122 120 96C120 74 96 66 80 62C82 50 80 42 78 36C75 24 68 22 60 24Z"}[kind]
    return (f'<svg viewBox="0 0 150 150" role="img" aria-label="Drawing"><rect x="8" y="8" width="134" height="134" rx="30" fill="#8a929c"/>'
            f'<path d="{lung}" fill="#20262e"/><ellipse cx="102" cy="92" rx="24" ry="30" fill="#c3c8ce"/>'
            f'<path d="{out}" fill="none" stroke="#fff" stroke-width="3"/></svg>')


PAGE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Anatomical QA index (local)</title><style>
:root{--bg:#f4f6f8;--card:#fff;--ink:#17202a;--mut:#566270;--line:#d5dbe1;--acc:#175ea8;--soft:#e6f0fa}
@media(prefers-color-scheme:dark){:root{--bg:#14181d;--card:#1d232a;--ink:#e8ecf0;--mut:#a3aeb9;--line:#36404b;--acc:#7fb6f0;--soft:#22344a}}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,"Segoe UI",sans-serif;background:var(--bg);color:var(--ink)}
header{padding:14px 20px;border-bottom:1px solid var(--line);background:var(--card)}h1{font-size:19px;margin:0}h2{font-size:18px;margin:0 0 6px}h3{font-size:15px;margin:20px 0 6px}
.mut{color:var(--mut)}main{display:grid;grid-template-columns:250px minmax(0,1fr);gap:18px;padding:18px 20px;align-items:start}
nav{background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:auto;max-height:calc(100vh - 120px);position:sticky;top:12px}
nav button{display:flex;justify-content:space-between;gap:8px;width:100%;padding:8px 12px;border:0;border-bottom:1px solid var(--line);background:none;color:inherit;font:inherit;text-align:left;cursor:pointer}
nav button[aria-current=true]{background:var(--soft);font-weight:600}nav small{color:var(--mut);font-weight:400}
section{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px 18px;margin-bottom:16px}
a.open,button.act{display:inline-block;padding:8px 14px;border-radius:6px;border:1px solid var(--acc);background:none;color:var(--acc);font:inherit;font-weight:600;text-decoration:none;cursor:pointer}
a.open{background:var(--acc);color:var(--card)}table{width:100%;border-collapse:collapse}th,td{text-align:left;vertical-align:top;padding:8px 8px;border-top:1px solid var(--line)}th{font-size:13px;color:var(--mut)}
select,input,textarea{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:5px;padding:5px 7px}textarea{width:100%;min-height:60px}
.row{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:10px 0}.draw{display:flex;flex-wrap:wrap;gap:18px}.draw figure{margin:0;width:190px}.draw svg{width:130px}.draw figcaption{font-size:14px}
:focus-visible{outline:2px solid var(--acc);outline-offset:1px}@media(max-width:900px){main{grid-template-columns:1fr}nav{position:static;max-height:240px}.wide{display:none}}
</style></head><body><header><h1>Anatomical QA: 38 scans</h1><div class="mut">For the study workstation only. Nothing here leaves this computer. Never screenshot or upload a QC page. <span id="count"></span></div></header>
<main><nav id="list" aria-label="Scans"></nav><div>
<section id="scan"></section>
<section><h2>Finish</h2><p>Answers are kept in this browser only. Export them, then add them to the register with the command in the guide (<code>docs/parenchyma/45</code>).</p>
<div class="row"><button class="act" id="exp">Export completed reviews (CSV)</button><span id="msg" role="status"></span></div></section>
<section><h2>What the codes look like</h2><p class="mut">Drawings, not patient images. No scan has been judged by a person yet, so no real scan is shown as an example of a pass or a failure.</p><div class="draw">
<figure>__OK__<figcaption><b>PASS.</b> The white outline follows the lung edge.</figcaption></figure>
<figure>__MAYBE__<figcaption><b>CONCERN.</b> A small piece of lung is left out at the base.</figcaption></figure>
<figure>__BAD__<figcaption><b>FAIL.</b> The lung outline runs over the heart.</figcaption></figure></div>
<h3>Scans to start with</h3><p>Chosen from automated checks only. The checks do not show whether a segmentation is right.</p>
<ul><li><b>No automated warning:</b> PQ-88, PQ-74, PQ-05.</li><li><b>Look closely:</b> PQ-21 (vessel masks may be too large), PQ-73 (dense tissue left over), PQ-71 (right middle lobe edges).</li>
<li><b>Likely failure:</b> none of the 38. PQ-98 was excluded before measurement for a possible corrupted series and an implausibly long heart mask, and has no QC page.</li></ul></section>
</div></main><script>
const S=__SCANS__,G=__GUIDE__,L1=__L1__,L2=__L2__,CODES=__CODES__,KEY='thoraxcheck_anatomical_qa_v1';
let A={},cur=0,role='technical';try{A=JSON.parse(localStorage.getItem(KEY))||{}}catch(e){}
const $=i=>document.getElementById(i),esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const id=(c,r)=>c+'|'+r,items=r=>r==='technical'?L1:L2,rec=()=>A[id(S[cur].code,role)]||{};
function save(k,v){const n=id(S[cur].code,role);A[n]=A[n]||{};A[n][k]=v;try{localStorage.setItem(KEY,JSON.stringify(A))}catch(e){$('msg').textContent='This browser did not save the answer. Export before closing.'}nav()}
const complete=(c,r)=>{const a=A[id(c,r)];return !!a&&a.looked==='yes'&&(a.reviewer_initials||'').trim()&&a.review_date&&items(r).every(k=>CODES.includes(a[k]))};
function mark(s){const d=[];if(s.status!==__PENDING__)d.push('recorded');if(complete(s.code,'technical'))d.push('L1');if(complete(s.code,'qualified reader'))d.push('L2');return d.length?d.join(' + '):'not reviewed'}
function nav(){$('list').innerHTML=S.map((s,i)=>'<button data-i="'+i+'" aria-current="'+(i===cur)+'"><span>'+(s.detailed?'★ ':'')+s.code+(s.demo?' · demo':'')+'</span><small>'+mark(s)+'</small></button>').join('');
 for(const b of $('list').children)b.onclick=()=>{cur=+b.dataset.i;show()};
 $('count').textContent='Completed in this browser, not yet recorded: '+S.filter(s=>complete(s.code,'technical')).length+' Level 1, '+S.filter(s=>complete(s.code,'qualified reader')).length+' Level 2.'}
function show(){const s=S[cur],a=rec(),q=role!=='technical';
 $('scan').innerHTML='<h2>'+s.code+(s.detailed?' ★ detailed review':'')+'</h2>'+(s.why?'<p>'+esc(s.why)+'</p>':'')+'<p class="mut">Automated check: '+esc(s.flags)+'. Register: '+esc(s.status)+'.</p>'
 +'<div class="row"><a class="open" id="open" href="'+esc(s.href)+'" target="_blank" rel="noopener">Open the QC page</a><label>I am the <select id="role"><option value="technical">technical reviewer (Level 1)</option><option value="qualified reader">qualified reader (Level 2)</option></select></label></div>'
 +(q?'<p>For a radiologist or chest physician. '+(s.detailed||s.demo?'':'This scan needs Level 2 only if Level 1 raised something. ')+'In the QC page, choose method C and then D in the <b>Measured lung</b> list. The outlines are under <b>Outlines ▾</b>, then <b>More outlines</b>.</p>':'<p>For a trained student. Stay on <b>Native slice</b>. Scroll the axial images from top to bottom, then check Coronal and Sagittal. Code what is obviously wrong; do not judge fissures or artery and vein labels. Mention artifacts in the comment.</p>')
 +'<table><thead><tr><th>Check</th><th class="wide">PASS</th><th class="wide">CONCERN</th><th class="wide">FAIL</th><th>Answer</th></tr></thead><tbody>'
 +items(role).map(k=>{const g=G[k];return '<tr><td><b>'+esc(g[0])+'</b><br><span class="mut">'+esc(g[1])+'</span></td><td class="wide">'+esc(g[2])+'</td><td class="wide">'+esc(g[3])+'</td><td class="wide">'+esc(g[4])+'</td><td><select data-k="'+k+'" aria-label="'+esc(g[0])+'"><option value="">not answered</option>'+CODES.map(c=>'<option'+(a[k]===c?' selected':'')+'>'+c+'</option>').join('')+'</select></td></tr>'}).join('')+'</tbody></table>'
 +'<h3>Comment</h3><textarea data-k="comments" aria-label="Comment" placeholder="What you saw, with view and image number. No names or scan ids.">'+esc(a.comments||'')+'</textarea>'
 +'<div class="row"><label>Initials <input data-k="reviewer_initials" size="5" maxlength="6" value="'+esc(a.reviewer_initials||'')+'"></label><label>Date <input data-k="review_date" type="date" value="'+esc(a.review_date||'')+'"></label><label><input type="checkbox" id="looked"'+(a.looked==='yes'?' checked':'')+'> I looked at the images of this scan</label></div>';
 $('role').value=role;$('role').onchange=e=>{role=e.target.value;show()};$('looked').onchange=e=>save('looked',e.target.checked?'yes':'');
 for(const e of $('scan').querySelectorAll('[data-k]'))e.onchange=()=>save(e.dataset.k,e.value);nav()}
$('exp').onclick=()=>{const F=['code','reviewer_role','reviewer_initials','review_date','looked',...L1,...L2,'comments'],R=[];
 for(const s of S)for(const r of ['technical','qualified reader'])if(complete(s.code,r))R.push({code:s.code,reviewer_role:r,...A[id(s.code,r)]});
 if(!R.length){$('msg').textContent='Nothing to export. A review needs every answer, initials, a date and the confirmation box.';return}
 const cell=v=>'"'+String(v===undefined?'':v).replace(/"/g,'""')+'"',t='\ufeff'+[F,...R.map(o=>F.map(f=>o[f]))].map(l=>l.map(cell).join(',')).join('\r\n')+'\r\n';
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/csv'}));a.download='anatomical_qa_answers.csv';a.click();$('msg').textContent=R.length+' review(s) exported to your downloads folder.'};
show();
</script></body></html>"""


def build(out: Path = OUT, qa: Path = QA, demo: Path = DEMO, verify: bool = False) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    for src, dst in ((qa / "visual_qa_register.csv", out / REG), (demo / USE, out / USE)):
        if not dst.exists():
            shutil.copyfile(src, dst)
    _, rows = read(out / REG)
    flags = {r["code"]: r["automated_flags"] for r in read(qa / "automated_qa.csv")[1]}
    ss = scans(rows, flags)
    missing = [s["code"] for s in ss if not (ROOT / s["page"]).is_file()]
    if missing:
        raise FileNotFoundError(f"QC pages not found: {missing}")
    for s in ss:
        s["href"] = Path(os.path.relpath(ROOT / s.pop("page"), out)).as_posix() if out.drive == ROOT.drive else (ROOT / s.pop("page")).as_uri()
    page = PAGE
    for k, v in {"__SCANS__": ss, "__GUIDE__": GUIDE, "__L1__": L1, "__L2__": L2, "__CODES__": CODES, "__PENDING__": PENDING}.items():
        page = page.replace(k, json.dumps(v, ensure_ascii=False).replace("</", "<\\/"))
    for k, v in {"__OK__": "ok", "__MAYBE__": "maybe", "__BAD__": "bad"}.items():
        page = page.replace(k, drawing(v))
    (out / "index.html").write_text(page, encoding="utf-8")
    res = {"index": str(out / "index.html"), "scans": len(ss), "pending": sum(r["visual_qa_status"] == PENDING for r in rows)}
    if verify:
        def same(r):
            p = ROOT / r["qc_page_v115"].replace("\\", "/")
            h = hashlib.sha256()
            with open(p, "rb") as f:
                while b := f.read(1 << 22):
                    h.update(b)
            return h.hexdigest() == json.loads(p.with_suffix(".build.json").read_text(encoding="utf-8"))["sha256"]
        with ThreadPoolExecutor(4) as ex:
            res["pages_equal_build_record"] = sum(ex.map(same, rows))
    return res


def import_answers(src: Path, out: Path = OUT) -> list[str]:
    fields, rows = read(out / REG)
    merged, log = merge(fields, rows, read(src)[1])
    shutil.copyfile(out / REG, out / f"anatomical_qa_register_before_{time.strftime('%Y%m%d_%H%M%S')}.csv")
    write(out / REG, fields, merged)
    return log


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--import", dest="src", type=Path)
    a = ap.parse_args()
    if a.src:
        try:
            print("\n".join(import_answers(a.src)))
        except ValueError as e:
            print(f"Nothing was recorded.\n{e}")
            return 1
    print(json.dumps(build(verify=a.verify), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
