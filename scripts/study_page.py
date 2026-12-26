"""Blinded emphysema reading page (stage A), called from scripts/build_viewer_page.py --study-form (docs/REVIEW_PAGE_FORMAT.md v1.4).

The page holds the CT volume (viewer v9: full volume, window presets incl. W700/L-750, Mark region tool without measurement)
and the reading form of configs/emphysema_review_form_v1_draft.json (stage A fields only). Nothing else: no scan id (only the
reading id), no report text or label, no measurement, overlay, model output or sampling stratum. Answers autosave in the
browser (key = form id + reading id) and are saved by the reader as CSV (one row per field; marks as one row each).

Phase 5 (brief section 8, pilot readiness; format v1.6 PROPOSED, awaiting the lead's approval):
  * Lock after save: saving the CSV locks the page (answers, reader role and marks read-only; Clear unavailable after the
    first save). "Change answers" unlocks after a confirm; the next CSV records the save number and the unlock times.
  * Stage C pages open with a gate: the reader confirms that every first-session page is saved before the comparison
    questions appear (the time is recorded in the CSV). Stage A and stage C answers are stored under different keys, so a
    stage C page cannot change stage A answers.
  * Consistency check (warning only, never blocks; 'indeterminate' never triggers it), e.g. emphysema absent with a
    graded subtype. The warning ids are written to the CSV (__consistency_warnings).
  * Hidden conditional answers (their condition no longer holds, including through a hidden parent question, e.g. dominant
    subtype when emphysema is changed to absent) are kept in the browser but are neither required nor written to the CSV.
  * Marks survive a reload (viewer v9.1).
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

import viewer_v4 as v4
import viewer_v9 as v9

E = html.escape

PAGE_CSS = """
*{box-sizing:border-box}body{margin:0;font:13px/1.35 'Segoe UI',Arial,sans-serif;background:#0f1115;color:#e6e6e6}
.page{display:grid;grid-template-columns:1.35fr 1fr;height:100vh}
.viewer{display:flex;flex-direction:column;border-right:1px solid #2a2f3a;min-width:0}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 10px;background:#161a22;border-bottom:1px solid #2a2f3a}
.bar b{font-size:12px;color:#9aa4b2;margin-right:2px}
button{background:#232937;color:#e6e6e6;border:1px solid #333b4d;border-radius:6px;padding:4px 9px;cursor:pointer;font:inherit}
button.on{background:#2f6feb;border-color:#2f6feb}
canvas{flex:1;width:100%;min-height:0;display:block}
#loc{padding:5px 10px;font:12px Consolas,monospace;color:#9aa4b2;background:#161a22;border-top:1px solid #2a2f3a}
.side{overflow:auto;padding:10px 12px;background:#f4f5f7;color:#1f2328;font-size:calc(13px * var(--tz,1.2))}
.side button{background:#fff;color:#1f2328;border-color:#c9d1d9}
h1{font-size:1.35em;margin:0 0 2px}.muted{color:#66707a;font-size:.88em}
.card{background:#fff;border:1px solid #d5d9de;border-radius:10px;padding:9px 10px;margin-top:9px}
.policy{background:#e8f1ff;border:1px solid #9cc0f5;border-radius:10px;padding:8px 10px;margin-top:8px}
.tip{background:#fff4cc;border:1px solid #f0d36b;border-radius:10px;padding:8px 10px;margin-top:8px;color:#3d3000}
.fld{border-bottom:1px solid #eceef1;padding:7px 0}.fld.hiddenf{display:none}.fld .lab{font-weight:600;margin-bottom:4px}
.fld .req{color:#b42318;font-weight:700}.fld.missing .lab{color:#b42318}
.opt{display:inline-block;margin:2px 4px 2px 0;padding:3px 9px;border:1px solid #c9d1d9;border-radius:14px;cursor:pointer;background:#fff;user-select:none}
.opt.sel{background:#2f6feb;color:#fff;border-color:#2f6feb}
.def{font-size:.85em;color:#57606a;margin:2px 0 0 0}.def b{color:#1f2328}
textarea,input[type=text]{width:100%;font:inherit;padding:4px;border:1px solid #c9d1d9;border-radius:6px}
.rules li{margin:2px 0}.savebtn{background:#1f883d !important;color:#fff !important;border-color:#1f883d !important;font-weight:600}
.markrow{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:3px 0}.markrow select{font:inherit}
.fld.ro .opt{cursor:not-allowed;opacity:.75}.side button:disabled{opacity:.45;cursor:not-allowed}
.lock{background:#e6f4ea;border:1px solid #7fc79a;border-radius:10px;padding:8px 10px;margin-top:8px}
.warn{background:#fff1e6;border:1px solid #f0a46b;border-radius:10px;padding:8px 10px;margin-top:8px;color:#4a2400}.warn ul{margin:4px 0 0 18px;padding:0}
.gate{background:#fde8e8;border:1px solid #e59a9a;border-radius:10px;padding:8px 10px;margin-top:8px}
"""

FORM_JS = r"""
<script>
(function () {
 const FORM = __FORM__, RID = __RID__, PAGE = __PAGE__;
 const KEY = 'lungct_study_' + FORM.form_id + '_' + RID;
 let A = {}; try { A = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { A = {}; }
 A.__marks = A.__marks || {}; A.__saves = A.__saves || []; A.__unlocks = A.__unlocks || [];
 const $ = s => document.querySelector(s);
 const save = () => { try { localStorage.setItem(KEY, JSON.stringify(A)); } catch (e) {} };
 const locked = () => !!A.__locked;
 const gated = () => FORM.stage === 'C' && !A.__session1_ack;
 function cond(expr) {                       // "k=v", "k in (a, b)", "k contains v"; false while field k is itself hidden (cascade)
   if (!expr) return true; let m;
   const ref = (expr.match(/^(\w+)/) || [])[1], rf = ref && FORM.fields.find(f => f.key === ref);
   if (rf && rf.required_if && !cond(rf.required_if)) return false;
   if ((m = expr.match(/^(\w+)=(\w+)$/))) return A[m[1]] === m[2];
   if ((m = expr.match(/^(\w+) in \(([^)]*)\)$/))) return m[2].split(',').map(s => s.trim()).includes(A[m[1]]);
   if ((m = expr.match(/^(\w+) contains (\w+)$/))) return Array.isArray(A[m[1]]) && A[m[1]].includes(m[2]);
   return true;
 }
 const pretty = s => s.replace(/_/g, ' ');
 const fld = k => FORM.fields.find(f => f.key === k);
 const shown = f => !f.required_if || cond(f.required_if);      // a hidden conditional answer is kept in the browser but not saved
 // ---- consistency checks (phase 5 brief section 8): a warning only; never blocks; 'indeterminate' never triggers one ----
 const graded = v => v !== undefined && v !== '' && v !== 'absent' && v !== 'indeterminate';
 function warnings() {
   const w = [], add = (id, msg) => w.push({id: id, msg: msg}), P = A.emphysema_presence;
   if (fld('emphysema_presence')) {
     if (P === 'absent') {
       if (fld('cle_grade') && graded(A.cle_grade)) add('absent_but_centrilobular_graded', 'Emphysema is answered absent, but the centrilobular grade is "' + pretty(A.cle_grade) + '".');
       if (fld('pse_grade') && graded(A.pse_grade)) add('absent_but_paraseptal_graded', 'Emphysema is answered absent, but the paraseptal grade is "' + pretty(A.pse_grade) + '".');
       if (fld('ple') && A.ple === 'present') add('absent_but_panlobular_present', 'Emphysema is answered absent, but panlobular emphysema is answered present.');
       const em = Object.values(A.__marks || {}).filter(s => ['centrilobular', 'paraseptal', 'panlobular'].includes(s.pattern)).length;
       if (em && marks().length) add('absent_but_emphysema_region_marked', 'Emphysema is answered absent, but a marked region is labelled with an emphysema pattern.');
     }
     if (P === 'present' && A.cle_grade === 'absent' && A.pse_grade === 'absent' && A.ple === 'absent' && A.bullae !== 'present')
       add('present_but_every_subtype_absent', 'Emphysema is answered present, but centrilobular, paraseptal and panlobular are all answered absent (and bullae not present).');
     const dom = {centrilobular: ['cle_grade', 'absent'], paraseptal: ['pse_grade', 'absent'], panlobular: ['ple', 'absent']}[A.dominant_subtype];
     if (dom && fld('dominant_subtype') && shown(fld('dominant_subtype')) && A[dom[0]] === dom[1])
       add('dominant_subtype_answered_absent', 'The dominant subtype is ' + A.dominant_subtype + ', but that subtype is answered absent.');
     if (fld('subtype_mix') && shown(fld('subtype_mix')) && A.subtype_mix === 'one_subtype_only' && [graded(A.cle_grade), graded(A.pse_grade), A.ple === 'present'].filter(Boolean).length >= 2)
       add('one_subtype_but_several_graded', '"One subtype only" is chosen, but more than one subtype is graded.');
   }
   ['alternatives', 'image_quality'].forEach(k => { const v = A[k], f = fld(k);
     if (f && Array.isArray(v) && v.includes('none') && v.length > 1) add('none_plus_other_' + k, '"none" and another option are both chosen in: ' + f.label.replace(/<[^>]*>/g, '')); });
   if (fld('c_presence_this')) {
     const cp = A.c_presence_this, cs = A.c_same_abnormality;
     if (cp === 'absent' && (cs === 'yes_on_both' || cs === 'only_on_this_page')) add('c_absent_but_abnormality_on_this_page', 'Emphysema on this page is answered absent, but the comparison says the abnormality is seen on this page.');
     if (cp === 'present' && (cs === 'no_abnormality_on_either' || cs === 'only_on_the_other_page')) add('c_present_but_no_abnormality_on_this_page', 'Emphysema on this page is answered present, but the comparison says the abnormality is not seen on this page.');
   }
   return w;
 }
 function render() {
   const box = $('#formfields'); box.innerHTML = '';
   const L = locked();
   $('#lockcard').style.display = L ? '' : 'none';
   $('#gatecard').style.display = gated() ? '' : 'none';
   if (L) $('#locktext').textContent = 'Saved (' + A.__saves.length + ' save' + (A.__saves.length > 1 ? 's' : '') + ', last ' + A.__saves[A.__saves.length - 1].slice(0, 16).replace('T', ' ') + ' UTC) and locked: answers cannot be changed by accident. Your CSV file is in your downloads folder.';
   $('#clearform').disabled = L || A.__saves.length > 0;
   $('#clearform').title = A.__saves.length ? 'Not available after the first save: change single answers instead.' : 'Clear every answer on this page';
   $('#readerrole').readOnly = L;
   $('#savecsv').disabled = L || gated();
   box.style.display = gated() ? 'none' : '';
   FORM.fields.forEach(f => {
     const vis = shown(f);
     const d = document.createElement('div'); d.className = 'fld' + (vis ? '' : ' hiddenf') + (L ? ' ro' : ''); d.dataset.key = f.key;
     const need = f.required || (f.required_if && vis);
     d.innerHTML = '<div class="lab">' + f.label + (need ? ' <span class="req">*</span>' : '') + '</div>';
     if (f.type === 'single' || f.type === 'multi') {
       f.options.forEach(o => {
         const b = document.createElement('span'); b.className = 'opt'; b.textContent = pretty(o); b.dataset.v = o;
         const cur = A[f.key]; if (f.type === 'single' ? cur === o : (cur || []).includes(o)) b.classList.add('sel');
         b.onclick = () => {
           if (locked() || gated()) return;
           if (f.type === 'single') A[f.key] = (A[f.key] === o ? undefined : o);
           else { const s = new Set(A[f.key] || []); s.has(o) ? s.delete(o) : s.add(o); A[f.key] = Array.from(s); }
           save(); render(); };
         d.appendChild(b);
       });
       if (f.definitions) { const dd = document.createElement('div'); dd.className = 'def';
         dd.innerHTML = Object.entries(f.definitions).map(([k, v]) => '<b>' + pretty(k) + ':</b> ' + v.replace(/</g, '&lt;')).join('<br>'); d.appendChild(dd); }
     } else if (f.type === 'text') {
       const t = document.createElement('textarea'); t.rows = 2; t.value = A[f.key] || ''; t.readOnly = L;
       t.oninput = () => { if (locked()) return; A[f.key] = t.value; save(); showWarn(); }; d.appendChild(t);
     } else if (f.type === 'roi_list') {
       const note = document.createElement('div'); note.className = 'def';
       note.innerHTML = 'Use the <b>Mark region</b> bar above the scan: press <b>Mark</b>, then drag on the image. For each mark, choose the pattern and how clearly it is seen.';
       d.appendChild(note);
       const list = document.createElement('div'); list.id = 'marklist'; d.appendChild(list);
     }
     box.appendChild(d);
   });
   renderMarks(); progress();
 }
 function marks() { return (window.__viewer && window.__viewer.marks) ? window.__viewer.marks() : []; }
 const markKey = m => m.view + ':' + m.image_no + ':' + m.centre_vox.join(',');
 function renderMarks() {
   const list = $('#marklist'); if (!list) return; list.innerHTML = '';
   const ms = marks(); if (!ms.length) { list.innerHTML = '<div class="def">No region marked yet.</div>'; return; }
   ms.forEach(m => {
     const k = markKey(m); const st = A.__marks[k] = A.__marks[k] || {};
     const r = document.createElement('div'); r.className = 'markrow';
     r.innerHTML = '<b>#' + m.n + '</b> ' + m.view + ' image ' + m.image_no + ' (r ' + m.radius_mm.toFixed(1) + ' mm)';
     [['pattern', ['centrilobular', 'paraseptal', 'panlobular', 'bulla', 'other', 'unsure']], ['visibility', ['clear', 'equivocal']]].forEach(([nm, opts]) => {
       const s = document.createElement('select'); s.disabled = locked();
       s.innerHTML = '<option value="">' + nm + '…</option>' + opts.map(o => '<option' + (st[nm] === o ? ' selected' : '') + '>' + o + '</option>').join('');
       s.onchange = () => { if (locked()) return; st[nm] = s.value; save(); showWarn(); }; r.appendChild(s); });
     list.appendChild(r);
   });
   save();
 }
 // marks survive a reload: the viewer's circles are stored with the answers and put back once the scan has loaded
 let restoring = true;
 document.addEventListener('marks-changed', () => {
   if (!restoring && window.__viewer && window.__viewer.markRaw) { A.__marklist = window.__viewer.markRaw(); save(); }
   renderMarks(); progress(); });
 const t0 = setInterval(() => { const v = window.__viewer; if (!v || !v.ready) return; clearInterval(t0);
   if (A.__marklist && A.__marklist.length && v.markRestore) v.markRestore(A.__marklist);
   restoring = false; if (v.markLock) v.markLock(locked() || gated()); renderMarks(); progress(); }, 200);
 function missing() {
   const miss = [];
   FORM.fields.forEach(f => {
     const need = f.required || (f.required_if && cond(f.required_if));
     if (!need || f.type === 'roi_list') return;
     const v = A[f.key]; if (v === undefined || v === '' || (Array.isArray(v) && !v.length)) miss.push(f.key);
   });
   return miss;
 }
 function showWarn() {
   const w = warnings(), el = $('#formwarn');
   el.style.display = w.length ? '' : 'none';
   el.innerHTML = w.length ? '<b>Please check</b> (this does not stop you saving; if it is what you see, keep it, and use &ldquo;indeterminate&rdquo; where you are unsure):<ul>'
     + w.map(x => '<li>' + x.msg.replace(/</g, '&lt;') + '</li>').join('') + '</ul>' : '';
 }
 function progress() {
   const miss = missing(); document.querySelectorAll('.fld').forEach(d => d.classList.toggle('missing', miss.includes(d.dataset.key)));
   $('#formprog').textContent = miss.length ? miss.length + ' required answer(s) still open (marked red)' : 'All required answers given';
   showWarn();
 }
 function csv(t) {
   const who = $('#readerrole').value.trim(); t = t || new Date().toISOString();
   const rows = [['reading_id', 'reader_role', 'form_id', 'stage', 'field', 'value', 'saved_utc', 'page_sha256', 'viewer_build']];
   const add = (f, v) => rows.push([RID, who, FORM.form_id, FORM.stage || 'A', f, v, t, PAGE.sha, PAGE.build]);
   FORM.fields.forEach(f => { if (f.type === 'roi_list' || !shown(f)) return; const v = A[f.key]; if (v === undefined) return; add(f.key, Array.isArray(v) ? v.join('|') : v); });
   marks().forEach(m => { const st = A.__marks[markKey(m)] || {};
     add('representative_region_' + m.n, JSON.stringify(Object.assign({}, m, {pattern: st.pattern || '', visibility: st.visibility || ''}))); });
   add('__save_no', A.__saves.length + 1);
   add('__changed_after_save_utc', A.__unlocks.join('|'));
   add('__consistency_warnings', warnings().map(x => x.id).join('|') || 'none');
   add('__missing_required', missing().join('|') || 'none');
   if (FORM.stage === 'C') add('__session1_saved_confirmed_utc', A.__session1_ack || '');
   return rows.map(r => r.map(x => '"' + String(x).replace(/"/g, '""') + '"').join(',')).join('\r\n');
 }
 function doSave() {
   if (locked() || gated()) return false;
   if (!$('#readerrole').value.trim()) { alert('Please type your reader role or initials first.'); return false; }
   const miss = missing(); if (miss.length && !confirm(miss.length + ' required answer(s) are still open. Save anyway?')) return false;
   const w = warnings(); if (w.length && !confirm('Please check these answers:\n\n- ' + w.map(x => x.msg).join('\n- ')
     + '\n\nThis is only a check. Press OK to save as they are, or Cancel to look again.')) return false;
   const t = new Date().toISOString();
   const b = new Blob([csv(t)], {type: 'text/csv'}); const a = document.createElement('a');
   a.href = URL.createObjectURL(b); a.download = RID + '_' + FORM.form_id + '_' + $('#readerrole').value.trim().replace(/\W+/g, '_') + '_save' + (A.__saves.length + 1) + '_' + t.replace(/[:.]/g, '-') + '.csv'; a.click();
   A.__saves.push(t); A.__locked = t; save();
   if (window.__viewer && window.__viewer.markLock) window.__viewer.markLock(true);
   render(); return true;
 }
 function unlock() {
   if (!locked()) return false;
   if (!confirm('Your saved file stays exactly as it is. If you change answers now, you need to save again, and the new file records that you changed them after saving. Continue?')) return false;
   A.__unlocks.push(new Date().toISOString()); A.__locked = false; save();
   if (window.__viewer && window.__viewer.markLock) window.__viewer.markLock(false);
   render(); return true;
 }
 $('#savecsv').onclick = doSave;
 $('#unlockform').onclick = unlock;
 $('#gateok').onclick = () => { if (!confirm('Please confirm that you have saved your answers for every first-session page before starting this comparison.')) return;
   A.__session1_ack = new Date().toISOString(); save(); if (window.__viewer && window.__viewer.markLock) window.__viewer.markLock(false); render(); };
 $('#clearform').onclick = () => { if (locked() || A.__saves.length) return;
   if (confirm('Clear every answer on this page?')) { A = {__marks: {}, __saves: [], __unlocks: [], __session1_ack: A.__session1_ack}; save(); if (window.__viewer && window.__viewer.markClear) window.__viewer.markClear(); render(); } };
 $('#readerrole').value = A.__role || ''; $('#readerrole').oninput = e => { if (locked()) return; A.__role = e.target.value; save(); };
 window.__study = {answers: () => JSON.parse(JSON.stringify(A)), csv: csv, missing: missing, warnings: warnings, locked: locked, save: doSave, unlock: unlock,
                   set: (k, v) => { if (locked() || gated()) return false; A[k] = v; save(); render(); return true; }};
 render();
})();
</script>
"""


def build(ct_file: Path, reading_id: str, form_path: Path, out: Path, stage: str = "A", pair_with: str | None = None) -> dict:
    form = json.loads(form_path.read_text(encoding="utf-8"))
    if stage not in ("A", "M", "C"):
        raise SystemExit("stages A (blinded independent reading), C (paired comparison) and M (v1 only, retired in v1.1) are built; B is not")
    if stage == "C" and not pair_with:
        raise SystemExit("stage C needs --pair-with (the reading id of the other reconstruction's stage C page)")
    if stage == "M" and "minimal_case_fields" not in form:
        raise SystemExit("this form has no stage M (retired in v1.1)")
    img = nib.load(str(ct_file))
    hu = np.asanyarray(img.dataobj).astype(np.float32)
    body = ndimage.binary_opening(hu > -500, iterations=2)
    idx = np.argwhere(body)
    lo = np.maximum(idx.min(0) - 8, 0)
    hi = np.minimum(idx.max(0) + 9, hu.shape)
    sl = tuple(slice(a, b) for a, b in zip(lo, hi))
    aff = img.affine.copy()
    aff[:3, 3] = (img.affine @ np.append(lo, 1.0))[:3]
    ct_arr = np.clip(hu[sl], -1024, 3071).astype(np.int16)
    del hu, body
    ornt, can_aff, orig_codes, oblique = v4.canonical_transform(aff, ct_arr.shape)
    payload_html, ct_meta = v4.ct_payload(v4.to_canonical(ct_arr, ornt), can_aff, orig_codes, oblique)
    meta = {"build": v9.VIEWER_BUILD, "case_id": reading_id, "ct": ct_meta, "vols": {}, "overlays": [], "targets": {}}
    fields = {"A": form["fields"], "C": form.get("paired_fields"), "M": form.get("minimal_case_fields")}[stage]
    stage_a = {"form_id": form["form_id"], "stage": stage, "fields": fields}   # one stage's fields only; the other stages' questions are not in the page
    rules = "".join(f"<li>{E(r)}</li>" for r in form["rules_printed_on_form"])
    if stage == "C":
        banner = (f"<b>Paired comparison (second session).</b> This page and page <b>{E(pair_with)}</b> show two reconstructions of the same "
                  "patient's scan. Open both pages side by side and compare them. Your earlier answers are kept unchanged. No tool answer, "
                  "measurement, outline, report or AI output is on either page.")
    else:
        banner = (f"<b>Blinded reading{E(' - follow-up of a case you read before' if stage == 'M' else '')}.</b> This page shows the scan and "
                  "the form only. No tool answer, measurement, outline, radiology report or AI output is on it. Please read the whole volume before answering.")
    side = f"""<div class="side">
 <h1>{E(reading_id)} &mdash; ThoraxCheck emphysema reading</h1>
 <div class="muted">Research use only &middot; patient's right is on the image left &middot; {E(v9.VIEWER_BUILD)} &middot; form {E(form['form_id'])} &middot; stage {E(stage)} (blinded)</div>
 <div class="policy">{banner}</div>
<div class="gate" id="gatecard" style="display:none"><b>Second session.</b> Start this comparison only after you have saved your answers
   for every first-session page. <button id="gateok">I have saved my first-session answers</button></div>
 <div class="tip"><b>&#128073; How to use this page:</b> scroll with the mouse wheel; the <b>Window</b> bar has Lung and Emphysema
 (W 700 / L &minus;750) presets; Axial 2.5 mm, MIP 10 mm and the native slices (Details) are in the second bar. To mark a region,
 press <b>Mark</b> in the Mark region bar and drag on the image. Answers are kept in this browser until you save them.
 <span style="display:inline-flex;gap:4px;margin-left:6px"><b>Text size</b><button id="tzout">A&minus;</button><span id="tzval"></span><button id="tzin">A+</button></span></div>
 <div class="card"><b>Rules</b><ul class="rules">{rules}</ul></div>
 <div class="card"><b>Your answers</b> &middot; <span id="formprog"></span><br>
  Reader role or initials (not your full name): <input type="text" id="readerrole" style="width:12em">
  <button id="savecsv" class="savebtn">Save answers (CSV)</button> <button id="clearform">Clear</button>
  <div class="lock" id="lockcard" style="display:none">&#128274; <span id="locktext"></span> <button id="unlockform">Change answers</button></div>
  <div class="warn" id="formwarn" style="display:none"></div>
  <div id="formfields"></div></div>
</div>"""
    page_wo_sha = ("<!DOCTYPE html><html><head><meta charset='utf-8'><title>" + E(reading_id) + "</title><style>" + PAGE_CSS + v9.CSS
                   + "</style></head><body><div class='page'>" + v9.viewer_html(False) + side + "</div>\n<script>\n" + v9.EARLY_JS + "\n</script>\n"
                   + payload_html + v9.viewer_script(meta) + "\n" + FORM_JS.replace("__FORM__", json.dumps(stage_a)).replace("__RID__", json.dumps(reading_id))
                   + "\n</body></html>")
    sha = hashlib.sha256(page_wo_sha.encode("utf-8")).hexdigest()
    page = page_wo_sha.replace("__PAGE__", json.dumps({"sha": sha, "build": v9.VIEWER_BUILD}))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    forbidden = [s for s in ("valid_", "LAA", "-950", "COLIPRI", "CT-CLIP", "NV-Reason", "MedGemma", "report label", "stratum") if s in side]
    return {"reading_id": reading_id, "file": str(out), "bytes": out.stat().st_size, "page_sha256_before_stamp": sha,
            "file_sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "viewer_build": v9.VIEWER_BUILD, "form_id": form["form_id"],
            "ct_shape": list(ct_arr.shape), "panel_forbidden_strings": forbidden}
