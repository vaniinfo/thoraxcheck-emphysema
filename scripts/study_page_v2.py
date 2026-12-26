"""Study UI v2 (viewer v10.1) of the blinded emphysema reading page. Interface approved by the project lead on 2026-12-24
("Final Physician Interface Approval", with changes). It replaces the frozen v1 pages (study_page.py, viewer v9.1, pack EM19),
which are kept unchanged.

Same scan payload, same form (configs/emphysema_review_form_v1_1.json, unchanged), same answers,
same CSV (columns, rows, field names, values, meta rows), same lock / unlock / consistency-warning / hidden-answer logic.
The response logic is the frozen page's own source text: FORM_JS_V2 is study_page.FORM_JS with ONLY these parts replaced
(asserted at build time):
  render()       questions grouped in six clinical sections; definitions in expandable "Definitions" boxes and option
                 tooltips; option text capitalised (underscores already shown as spaces in v1); lobe tooltips.
  renderMarks()  one row per region: pattern, visibility, Go to, Delete; pattern tag shown on the image.
  progress()     progress bar, "n of N required answers given", per-section status, clickable list of open questions.
  doSave()       additionally remembers the exported file name, to show it in the confirmation (not written to the CSV).
  window.__study additionally exposes the page stamp (for the optional feedback record) and the reader functions.
  storage        VERSION-, STAGE-, CASE- AND READER-AWARE (lead's approval section 3). The reader chooses or types initials
                 before answering. Answers are kept under 'thoraxcheck_ui2_<form>_<stage>_<reading id>__<reader>'; the
                 frozen v1 key ('lungct_study_<form>_<reading id>') is never read or written, so old answers cannot populate
                 the new page and nothing old is deleted. Each reader has an own record; "Switch reader" never deletes one.
                 The active reader is remembered per browser tab (sessionStorage), so a reload resumes the same reader while
                 a new browser session asks again. The page is closed (the v1 gated() state) until a reader is chosen.
Everything else in FORM_JS is unchanged text: cond(), shown(), warnings(), missing(), csv(), unlock(), the gate, Clear,
the reader-role field and the marks-reload code.
Optional usability feedback is a SEPARATE record (own storage key, own CSV file, own form id usability_feedback_v0_PROPOSED);
it never enters the clinical CSV.
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage

import study_page as sp1
import viewer_v4 as v4
import viewer_v10 as v10

E = html.escape
UI_VERSION = "study_ui_v2"
STORE_UI = "ui2"
INSTRUCTION = ("Review the entire CT scan, complete the clinical assessment, mark representative regions if appropriate, "
               "and export your responses.")
# six clinical sections (brief section 3). Every stage A field appears exactly once (asserted). Field labels are the form's own.
SECTIONS = [
    ("1", "Emphysema presence", ["emphysema_presence", "visibility"], None),
    ("2", "Subtype characterization", ["subtype_mix", "dominant_subtype", "bullae"],
     "Mixed subtypes and dominant subtype appear when emphysema is present."),
    ("3", "Visual severity: Fleischner grade for each subtype", ["cle_grade", "pse_grade", "ple"], "RULES"),
    ("4", "Distribution and location", ["distribution_lobes", "predominance", "extent_pattern", "representative_regions"], None),
    ("5", "Image quality and assessment limitations", ["reconstruction_limits", "image_quality"], None),
    ("6", "Confidence and additional observations", ["alternatives", "alternatives_text", "confidence", "comment"], None),
]
# stage C (paired comparison, form paired_fields): one section, the form's own order
SECTIONS_C = [("1", "Comparison of the two reconstructions", ["c_presence_this", "c_same_abnormality", "representative_regions", "c_subtype", "c_extent",
                                                              "c_recon_confidence", "c_comment"], None)]
OPEN_DEFS = ["cle_grade", "pse_grade", "ple"]   # Fleischner grading definitions expanded by default (lead approval section 2)
FEEDBACK_FORM_ID = "usability_feedback_v1"
# items 1-9 and 11 of docs/emphysema/pilot_materials/05_usability_feedback_form.md (draft), per page
FEEDBACK = [
    ("fb_opening", "Opening the page (loading time)", "rate"),
    ("fb_images", "Image quality and scrolling", "rate"),
    ("fb_window", "Window presets (Lung, Emphysema) and manual brightness / contrast", "rate"),
    ("fb_marking", "Marking regions (drawing circles, choosing the pattern, deleting)", "rate"),
    ("fb_questions", "Clarity of the questions and answer options", "rate"),
    ("fb_saving", "Saving and exporting the assessment", "rate"),
    ("fb_minutes", "Approximate reading time for this case, start to export (minutes)", "text"),
    ("fb_missing", "Questions that were missing (something you wanted to record but could not)", "text"),
    ("fb_unclear", "Questions that were unnecessary, confusing or hard to answer", "text"),
    ("fb_problems", "Anything that did not work (errors, freezes, lost answers or marks)", "text"),
]

PAGE_CSS = """
*{box-sizing:border-box}body{margin:0;font:13px/1.4 'Segoe UI',Arial,sans-serif;background:#0b0d11;color:#e6e6e6;overflow:hidden}
.page{display:grid;height:100vh}
.viewer{display:flex;flex-direction:column;border-right:1px solid #262b35;min-width:0;min-height:0}
button{background:#232937;color:#e6e6e6;border:1px solid #333b4d;border-radius:6px;padding:4px 9px;cursor:pointer;font:inherit}
button.on{background:#2f6feb;border-color:#2f6feb}
canvas{flex:1;width:100%;min-height:0;display:block}
.side{display:flex;flex-direction:column;min-height:0;background:#f3f4f6;color:#1f2328;font-size:14px}
.side button{background:#fff;color:#1f2328;border-color:#c9d1d9}
.shead{padding:9px 14px 8px;background:#fff;border-bottom:1px solid #d8dce2}
.shead h1{font-size:1.2em;margin:0}.muted{color:#5f6b76;font-size:.86em}
.instr{margin-top:6px;padding:7px 10px;background:#eef4ff;border:1px solid #b9cff5;border-radius:8px;color:#14325c}
.instr a{color:#1d4ed8;cursor:pointer;text-decoration:underline}
.sbody{flex:1;overflow:auto;padding:6px 12px 14px}
.sec{background:#fff;border:1px solid #d8dce2;border-radius:10px;margin-top:10px;padding:4px 12px 6px}
.sech{display:flex;align-items:center;gap:8px;padding:6px 0 4px;border-bottom:1px solid #eceef1}
.secn{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:50%;background:#1f3a5f;color:#fff;font-weight:700;font-size:.85em;flex:none}
.sect{font-weight:700;color:#1f3a5f;flex:1}.secst{font-size:.82em;color:#9a3412;white-space:nowrap}.secst.ok{color:#15803d}
.secintro{font-size:.86em;color:#4b5563;margin:6px 0 0}.secintro ul{margin:4px 0 2px 18px;padding:0}.secintro li{margin:1px 0}
.fld{border-bottom:1px solid #f0f1f3;padding:8px 0}.fld:last-child{border-bottom:0}.fld.hiddenf{display:none}.fld .lab{font-weight:600;margin-bottom:5px}
.fld .req{color:#b42318;font-weight:700}.fld.missing .lab{color:#b42318}.fld.flash{background:#fff7d6;transition:background .6s}
.opt{display:inline-block;margin:2px 4px 2px 0;padding:4px 11px;border:1px solid #c3cad3;border-radius:16px;cursor:pointer;background:#fff;user-select:none}
.opt:hover{border-color:#2f6feb}.opt.sel{background:#2f6feb;color:#fff;border-color:#2f6feb}
.fld.ro .opt{cursor:not-allowed;opacity:.7}
details.defs{margin-top:5px;font-size:.86em;color:#4b5563}details.defs>summary{cursor:pointer;color:#1d4ed8;width:max-content}
details.defs .def{margin:4px 0 0 0}.def{font-size:.86em;color:#57606a}.def b{color:#1f2328}
textarea,input[type=text]{width:100%;font:inherit;padding:5px;border:1px solid #c3cad3;border-radius:6px}
.marktools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:4px}
.markp{background:#0e5f6e !important;color:#fff !important;border-color:#0e5f6e !important;font-weight:600}
.markp.on{background:#22d3ee !important;color:#04232a !important;border-color:#22d3ee !important}
.markrow{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:4px 0;padding:5px 7px;border:1px solid #d8dce2;border-radius:8px;background:#fafbfc}
.markrow.nopat{border-color:#f0a46b;background:#fff8f1}.markrow.fresh{box-shadow:0 0 0 2px #22d3ee}
.markrow select{font:inherit;padding:2px}.mnum{font-weight:700;color:#0e7490;min-width:24px}.mwhere{flex:1 1 180px;font-size:.88em;color:#374151}
.sfoot{border-top:1px solid #c9d1d9;background:#fff;padding:8px 12px 9px;box-shadow:0 -4px 12px rgba(0,0,0,.06)}
.progrow{display:flex;gap:8px;align-items:center}.prog{flex:1;height:7px;background:#e5e7eb;border-radius:4px;overflow:hidden;margin:0}
body.locked .saverow,body.locked #savenote,body.locked #unans{display:none}.prog i{display:block;height:100%;width:0;background:#16a34a;transition:width .2s}
#unans{font-size:.84em;color:#9a3412;max-height:3.1em;overflow:auto}#unans a{color:#b42318;cursor:pointer;text-decoration:underline;margin-right:8px}#unans .adv{color:#9a5b00}
.saverow{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px}
.savebtn{background:#15803d !important;color:#fff !important;border-color:#15803d !important;font-weight:700;font-size:1.05em;padding:7px 16px !important}
.side button:disabled{opacity:.45;cursor:not-allowed}
.lock{background:#e6f4ea;border:1px solid #7fc79a;border-radius:8px;padding:7px 10px;margin-top:6px;color:#14532d}
.warn{background:#fff1e6;border:1px solid #f0a46b;border-radius:8px;padding:7px 10px;margin-top:6px;color:#4a2400;max-height:9em;overflow:auto}.warn ul{margin:4px 0 0 18px;padding:0}
.rcard{background:#fff;border:2px solid #2f6feb;border-radius:10px;margin-top:10px;padding:10px 12px}.rcard .rbtn{display:block;margin:4px 0}
.lnk{background:none !important;border:0 !important;color:#1d4ed8 !important;text-decoration:underline;padding:0 4px !important}
.gate{background:#fde8e8;border:1px solid #e59a9a;border-radius:10px;padding:8px 10px;margin-top:8px}
details.more{font-size:.85em;color:#4b5563;margin-top:6px}details.more>summary{cursor:pointer}
.fb{background:#fbfbfd}.fbf{border-bottom:1px solid #f0f1f3;padding:8px 0}.fbf .lab{font-weight:600;margin-bottom:5px}.fb .rate .opt{min-width:34px;text-align:center}
#toast{position:fixed;right:14px;top:12px;z-index:90;background:#14532d;color:#fff;padding:10px 14px;border-radius:8px;box-shadow:0 8px 20px rgba(0,0,0,.35);display:none;max-width:420px}
"""

_RENDER = r"""
 const SECTIONS = __SECTIONS__, RETURN = __RETURN__;
 const nice = s => { const t = pretty(s); return t.charAt(0).toUpperCase() + t.slice(1); };
 const plain = s => String(s).replace(/<[^>]*>/g, '');
 const TIPS = {RUL: 'right upper lobe', RML: 'right middle lobe', RLL: 'right lower lobe', LUL: 'left upper lobe', LLL: 'left lower lobe'};
 const openDefs = {}, OPEN_DEFS = __OPEN_DEFS__;
 function fieldEl(f, L) {
   const vis = shown(f);
   const d = document.createElement('div'); d.className = 'fld' + (vis ? '' : ' hiddenf') + (L ? ' ro' : ''); d.dataset.key = f.key;
   const need = f.required || (f.required_if && vis);
   d.innerHTML = '<div class="lab">' + f.label + (need ? ' <span class="req" title="required">*</span>' : '') + '</div>';
   if (f.type === 'single' || f.type === 'multi') {
     f.options.forEach(o => {
       const b = document.createElement('span'); b.className = 'opt'; b.textContent = nice(o); b.dataset.v = o;
       const tip = (f.definitions && f.definitions[o]) || TIPS[o]; if (tip) b.title = tip;
       const cur = A[f.key]; if (f.type === 'single' ? cur === o : (cur || []).includes(o)) b.classList.add('sel');
       b.onclick = () => {
         if (locked() || gated()) return;
         if (f.type === 'single') A[f.key] = (A[f.key] === o ? undefined : o);
         else { const s = new Set(A[f.key] || []); s.has(o) ? s.delete(o) : s.add(o); A[f.key] = Array.from(s); }
         save(); render(); };
       d.appendChild(b);
     });
     if (f.type === 'multi') { const h = document.createElement('div'); h.className = 'def'; h.textContent = 'Choose all that apply.'; d.appendChild(h); }
     if (f.definitions) { const dd = document.createElement('details'); dd.className = 'defs'; dd.open = (f.key in openDefs) ? openDefs[f.key] : OPEN_DEFS.includes(f.key);
       dd.ontoggle = () => { openDefs[f.key] = dd.open; };
       dd.innerHTML = '<summary>Definitions</summary><div class="def">' + Object.entries(f.definitions).map(([k, v]) => '<b>' + nice(k) + ':</b> ' + v.replace(/</g, '&lt;')).join('<br>') + '</div>';
       d.appendChild(dd); }
   } else if (f.type === 'text') {
     const t = document.createElement('textarea'); t.rows = 2; t.value = A[f.key] || ''; t.readOnly = L;
     t.oninput = () => { if (locked()) return; A[f.key] = t.value; save(); progress(); }; d.appendChild(t);
   } else if (f.type === 'roi_list') {
     const tools = document.createElement('div'); tools.className = 'marktools';
     tools.innerHTML = '<button id="markfrompanel" class="markp">Mark region on the image</button><span class="def">Press, then drag on the image. Up to 5 regions. Choose a pattern for each.</span>';
     d.appendChild(tools);
     const list = document.createElement('div'); list.id = 'marklist'; d.appendChild(list);
     setTimeout(() => { const mb = $('#markfrompanel'); if (!mb) return; mb.disabled = L || gated();
       const v = window.__viewer; if (v && v.markMode) mb.classList.toggle('on', v.markMode());
       mb.onclick = () => { if (locked() || gated()) return; const v = window.__viewer; if (!v || !v.ready) return; v.markOn(!v.markMode()); v.draw(); mb.classList.toggle('on', v.markMode()); }; }, 0);
   }
   return d;
 }
 function render() {
   const box = $('#formfields'); box.innerHTML = '';
   const L = locked(); document.body.classList.toggle('locked', L);
   $('#lockcard').style.display = L ? '' : 'none';
   $('#gatecard').style.display = (READER && FORM.stage === 'C' && !A.__session1_ack) ? '' : 'none';
   renderReader();
   if (L) $('#locktext').innerHTML = '<b>&#10003; Assessment exported and locked</b> (save ' + A.__saves.length + ', ' + A.__saves[A.__saves.length - 1].slice(0, 16).replace('T', ' ') + ' UTC).<br>'
     + 'File: <b>' + String(A.__lastfile || 'see your Downloads folder').replace(/</g, '&lt;') + '</b> in your Downloads folder. ' + RETURN;
   $('#clearform').disabled = L || A.__saves.length > 0;
   $('#clearform').title = A.__saves.length ? 'Not available after the first save: change single answers instead.' : 'Clear every answer on this page';
   $('#readerrole').readOnly = true; $('#readerrole').value = READER || '';
   $('#savecsv').disabled = L || gated();
   box.style.display = gated() ? 'none' : '';
   SECTIONS.forEach(sec => {
     const card = document.createElement('section'); card.className = 'sec'; card.dataset.sec = sec.n;
     card.innerHTML = '<div class="sech"><span class="secn">' + sec.n + '</span><span class="sect">' + sec.title + '</span><span class="secst"></span></div>' + (sec.intro ? '<div class="secintro">' + sec.intro + '</div>' : '');
     sec.keys.forEach(k => { const f = fld(k); if (f) card.appendChild(fieldEl(f, L)); });
     box.appendChild(card);
   });
   renderMarks(); progress();
 }
"""

_RENDER_MARKS = r"""
 const TAG = {centrilobular: 'CLE', paraseptal: 'PSE', panlobular: 'PLE', bulla: 'bulla', other: 'other', unsure: '?'};
 let lastN = -1;
 function renderMarks() {
   const list = $('#marklist'); if (!list) return; list.innerHTML = '';
   const ms = marks(), tags = {}, L = locked() || gated();
   if (!ms.length) list.innerHTML = '<div class="def">No region marked yet.</div>';
   ms.forEach(m => {
     const k = markKey(m); const st = A.__marks[k] = A.__marks[k] || {};
     if (st.pattern) tags[m.n] = TAG[st.pattern] || st.pattern;
     const r = document.createElement('div'); r.className = 'markrow' + (st.pattern ? '' : ' nopat'); r.dataset.n = m.n;
     r.innerHTML = '<span class="mnum">#' + m.n + '</span><span class="mwhere">' + nice(m.view) + ' image ' + m.image_no + ' / ' + m.images
       + (m.mode === 'native' ? ' (thin slice)' : ' (axial slab)') + ' &middot; radius ' + m.radius_mm.toFixed(1) + ' mm</span>';
     [['pattern', 'Pattern', ['centrilobular', 'paraseptal', 'panlobular', 'bulla', 'other', 'unsure']], ['visibility', 'Visibility', ['clear', 'equivocal']]].forEach(([nm, lab, opts]) => {
       const s = document.createElement('select'); s.disabled = L; s.dataset.nm = nm; s.title = lab;
       s.innerHTML = '<option value="">' + lab + '&hellip;</option>' + opts.map(o => '<option value="' + o + '"' + (st[nm] === o ? ' selected' : '') + '>' + nice(o) + '</option>').join('');
       s.onchange = () => { if (locked()) return; st[nm] = s.value; save(); renderMarks(); progress(); }; r.appendChild(s); });
     const go = document.createElement('button'); go.textContent = 'Go to'; go.title = 'show this region on the image';
     go.onclick = () => { if (window.__viewer && window.__viewer.markGo) window.__viewer.markGo(m.n); };
     const del = document.createElement('button'); del.textContent = 'Delete'; del.disabled = L; del.title = 'remove this region';
     del.onclick = () => { if (locked() || gated()) return; if (confirm('Delete region #' + m.n + '?') && window.__viewer && window.__viewer.markDelete) window.__viewer.markDelete(m.n); };
     r.appendChild(go); r.appendChild(del);
     list.appendChild(r);
   });
   if (window.__viewer && window.__viewer.markTags) window.__viewer.markTags(tags);
   if (lastN >= 0 && ms.length > lastN) { const row = list.querySelector('.markrow[data-n="' + ms.length + '"]'); if (row) { row.classList.add('fresh'); row.scrollIntoView({block: 'nearest'}); } }
   lastN = ms.length;
   save();
 }
"""

_PROGRESS = r"""
 function progress() {
   const miss = missing(); document.querySelectorAll('.fld').forEach(d => d.classList.toggle('missing', miss.includes(d.dataset.key)));
   const req = FORM.fields.filter(f => f.type !== 'roi_list' && (f.required || (f.required_if && cond(f.required_if))));
   const done = req.length - miss.length;
   $('#formprog').textContent = miss.length ? done + ' of ' + req.length + ' required answers given' : 'All ' + req.length + ' required answers given';
   const pb = $('#progbar'); if (pb) pb.style.width = (req.length ? 100 * done / req.length : 100) + '%';
   SECTIONS.forEach(sec => { const el = document.querySelector('.sec[data-sec="' + sec.n + '"] .secst'); if (!el) return;
     const open = sec.keys.filter(k => miss.includes(k)).length; el.textContent = open ? open + ' open' : '\u2713 complete'; el.classList.toggle('ok', !open); });
   const un = $('#unans');
   if (un) {
     const nopat = marks().filter(m => !(A.__marks[markKey(m)] || {}).pattern).map(m => m.n);
     un.innerHTML = (miss.length ? 'Open: ' + miss.map(k => '<a data-k="' + k + '">' + plain(fld(k).label) + '</a>').join('') : '')
       + (nopat.length ? '<span class="adv">Choose a pattern for region ' + nopat.map(n => '#' + n).join(', ') + ' (section 4).</span>' : '');
     un.querySelectorAll('a[data-k]').forEach(a => a.onclick = () => { const el = document.querySelector('.fld[data-key="' + a.dataset.k + '"]');
       if (el) { el.scrollIntoView({block: 'center', behavior: 'smooth'}); el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1200); } });
   }
   showWarn();
 }
"""

FEEDBACK_JS = r"""
<script>
(function () {   // OPTIONAL usability feedback: a separate record (own key per reader, own CSV), never part of the clinical CSV,
                 // never required, never blocks the clinical export
 const RID = __RID__, FBID = __FBID__, ITEMS = __ITEMS__, STAGE = __STAGE__;
 const key = r => 'thoraxcheck___STORE_UI___feedback_' + FBID + '_' + STAGE + '_' + RID + '__' + String(r).trim().replace(/\s+/g, ' ').slice(0, 24).toLowerCase();
 const who = () => (window.__study && window.__study.reader && window.__study.reader()) || '';
 let F = {};
 const load = () => { F = {}; if (!who()) return; try { F = JSON.parse(localStorage.getItem(key(who())) || '{}'); } catch (e) { F = {}; } };
 const save = () => { if (!who()) return; try { localStorage.setItem(key(who()), JSON.stringify(F)); } catch (e) {} };
 const box = document.getElementById('fbfields');
 function render() {
   box.innerHTML = '';
   if (!who()) { box.innerHTML = '<div class="def">Choose the reader first (top of the panel).</div>'; document.getElementById('fbsave').disabled = true; return; }
   document.getElementById('fbsave').disabled = false;
   ITEMS.forEach(([k, label, type]) => {
     const d = document.createElement('div'); d.className = 'fbf' + (type === 'rate' ? ' rate' : ''); d.dataset.fb = k;
     d.innerHTML = '<div class="lab">' + label + '</div>';
     if (type === 'rate') { [1, 2, 3, 4, 5].forEach(n => { const b = document.createElement('span'); b.className = 'opt' + (F[k] === String(n) ? ' sel' : ''); b.textContent = n;
         b.title = n === 1 ? 'very poor' : n === 5 ? 'very good' : ''; b.onclick = () => { F[k] = F[k] === String(n) ? undefined : String(n); save(); render(); }; d.appendChild(b); }); }
     else { const t = document.createElement('textarea'); t.rows = 2; t.value = F[k] || ''; t.oninput = () => { F[k] = t.value; save(); }; d.appendChild(t); }
     box.appendChild(d);
   });
 }
 document.getElementById('fbsave').onclick = () => {
   const r = who(); if (!r) return;
   const t = new Date().toISOString(), pg = (window.__study && window.__study.page) || {};
   const rows = [['reading_id', 'reader_role', 'feedback_form_id', 'item', 'value', 'saved_utc', 'page_sha256', 'viewer_build']];
   ITEMS.forEach(([k]) => { if (F[k] !== undefined && F[k] !== '') rows.push([RID, r, FBID, k, F[k], t, pg.sha || '', pg.build || '']); });
   const csv = rows.map(x => x.map(y => '"' + String(y).replace(/"/g, '""') + '"').join(',')).join('\r\n');
   const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv'}));
   a.download = RID + '_' + FBID + '_' + r.replace(/\W+/g, '_') + '_' + t.replace(/[:.]/g, '-') + '.csv'; a.click();
   document.getElementById('fbdone').textContent = 'Feedback exported: ' + a.download + ' (Downloads folder). Thank you.';
 };
 document.addEventListener('reader-changed', () => { load(); render(); document.getElementById('fbdone').textContent = ''; });
 window.__feedback = {answers: () => JSON.parse(JSON.stringify(F)), set: (k, v) => { if (!who()) return false; F[k] = v; save(); render(); return true; }};
 load(); render();
})();
</script>
"""


_V1_STORAGE = """ const KEY = 'lungct_study_' + FORM.form_id + '_' + RID;
 let A = {}; try { A = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { A = {}; }
 A.__marks = A.__marks || {}; A.__saves = A.__saves || []; A.__unlocks = A.__unlocks || [];
 const $ = s => document.querySelector(s);
 const save = () => { try { localStorage.setItem(KEY, JSON.stringify(A)); } catch (e) {} };
 const locked = () => !!A.__locked;
 const gated = () => FORM.stage === 'C' && !A.__session1_ack;
"""
_V2_STORAGE = """ // storage: version-, stage-, case- and reader-aware (study UI v2). The frozen v1 key is never read or written.
 const STORE = 'thoraxcheck___STORE_UI___' + FORM.form_id + '_' + (FORM.stage || 'A') + '_' + RID + '__';
 const SESS = 'thoraxcheck___STORE_UI___active_reader_' + (FORM.stage || 'A') + '_' + RID;
 const norm = s => String(s || '').trim().replace(/\\s+/g, ' ').slice(0, 24);
 const rkey = r => STORE + norm(r).toLowerCase();
 const fresh = () => ({__marks: {}, __saves: [], __unlocks: []});
 function loadFor(r) { let x = {}; try { x = JSON.parse(localStorage.getItem(rkey(r)) || '{}'); } catch (e) { x = {}; }
   x.__marks = x.__marks || {}; x.__saves = x.__saves || []; x.__unlocks = x.__unlocks || []; return x; }
 let READER = null; try { READER = sessionStorage.getItem(SESS) || null; } catch (e) { READER = null; }
 let KEY = READER ? rkey(READER) : null;
 let A = READER ? loadFor(READER) : fresh();
 const $ = s => document.querySelector(s);
 const save = () => { if (!KEY) return; try { localStorage.setItem(KEY, JSON.stringify(A)); } catch (e) {} };
 const locked = () => !!A.__locked;
 const gated = () => !READER || (FORM.stage === 'C' && !A.__session1_ack);
"""
_V1_ROLE = " $('#readerrole').value = A.__role || ''; $('#readerrole').oninput = e => { if (locked()) return; A.__role = e.target.value; save(); };"
_V2_ROLE = " $('#readerrole').value = READER || ''; $('#readerrole').readOnly = true;"
_READER_JS = r"""
 // ---- reader choice (study UI v2): one record per reader, case, stage and page version; nothing is ever deleted ----
 function readersHere() {
   const out = [];
   for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (!k || !k.startsWith(STORE)) continue;
     let x = {}; try { x = JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) { x = {}; }
     out.push({name: x.__role || k.slice(STORE.length), n: Object.keys(x).filter(q => !q.startsWith('__')).length, saves: (x.__saves || []).length}); }
   return out.sort((a, b) => a.name.localeCompare(b.name));
 }
 function renderReader() {
   const card = $('#readercard'); if (!card) return;
   card.style.display = READER ? 'none' : '';
   $('#readerbadge').textContent = READER || 'not chosen';
   $('#readerswitch').style.display = READER ? '' : 'none';
   const list = $('#readerlist'); list.innerHTML = '';
   if (READER) return;
   const rs = readersHere();
   if (rs.length) list.innerHTML = '<div class="def">Assessments already started for this case on this computer. Choose yours only:</div>';
   rs.forEach(r => { const b = document.createElement('button'); b.className = 'rbtn';
     b.textContent = 'Continue as ' + r.name + ' (' + r.n + ' answer' + (r.n === 1 ? '' : 's') + (r.saves ? ', exported ' + r.saves + '×' : '') + ')';
     b.onclick = () => selectReader(r.name, false); list.appendChild(b); });
 }
 function selectReader(name, typed) {
   name = norm(name); if (!name) { alert('Please type your initials or study role (not your full name).'); return false; }
   const exists = localStorage.getItem(rkey(name)) !== null;
   if (typed && exists && !confirm('An assessment by "' + name + '" for this case already exists on this computer.\n\nOK = continue that assessment (only if it is yours).\nCancel = go back and use different initials.')) return false;
   const v = window.__viewer, live = !!(v && v.ready);
   if (live) { restoring = true; v.markClear(); }
   READER = null; KEY = rkey(name); A = loadFor(name); A.__role = A.__role || name; READER = A.__role; save();
   try { sessionStorage.setItem(SESS, READER); } catch (e) {}
   if (live) { if (A.__marklist && A.__marklist.length) v.markRestore(A.__marklist); restoring = false; v.markLock(locked() || gated()); }
   document.dispatchEvent(new CustomEvent('reader-changed', {detail: READER}));
   render(); return true;
 }
 function switchReader(ask) {
   if (!READER) return false;
   if (ask && !confirm('Switch reader?\n\nThe assessment by "' + READER + '" stays saved on this computer and is not changed.')) return false;
   const v = window.__viewer, live = !!(v && v.ready);
   if (live) { restoring = true; v.markClear(); }
   READER = null; KEY = null; A = fresh();
   try { sessionStorage.removeItem(SESS); } catch (e) {}
   if (live) { restoring = false; v.markLock(true); }
   document.dispatchEvent(new CustomEvent('reader-changed', {detail: null}));
   render(); return true;
 }
 $('#readerstart').onclick = () => selectReader($('#readernew').value, true);
 $('#readernew').onkeydown = e => { if (e.key === 'Enter') selectReader($('#readernew').value, true); };
 $('#readerswitch').onclick = () => switchReader(true);
"""


def _between(text: str, start: str, end: str, new: str) -> str:
    assert text.count(start) == 1 and text.count(end) == 1, f"frozen FORM_JS changed: {start[:40]!r} / {end[:40]!r}"
    a, b = text.index(start), text.index(end)
    assert a < b
    return text[:a] + new.lstrip("\n") + text[b:]


def _once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"frozen FORM_JS changed: {old[:60]!r}"
    return text.replace(old, new)


def form_js_v2() -> str:
    js = sp1.FORM_JS
    js = _between(js, " function render() {", " function marks() {", _RENDER)
    js = _between(js, " function renderMarks() {", " // marks survive a reload", _RENDER_MARKS)
    js = _between(js, " function progress() {", " function csv(t) {", _PROGRESS)
    js = _once(js, "   A.__saves.push(t); A.__locked = t; save();\n",
               "   A.__saves.push(t); A.__locked = t; A.__lastfile = a.download; save();\n"
               "   { const ts = document.getElementById('toast'); if (ts) { ts.textContent = 'Exported: ' + a.download + ' (Downloads folder)'; ts.style.display = 'block'; setTimeout(() => { ts.style.display = 'none'; }, 6000); } }\n")
    js = _once(js, " window.__study = {answers:", " window.__study = {page: PAGE, reader: () => READER, selectReader: n => selectReader(n, false), switchReader: () => switchReader(true), answers:")
    js = _once(js, _V1_STORAGE, _V2_STORAGE)
    js = _once(js, _V1_ROLE, _V2_ROLE)
    js = _once(js, "\n render();\n})();", "\n" + _READER_JS.strip("\n") + "\n render();\n})();")
    return js


# the response-logic functions that must be byte-identical to the frozen page's (checked by the build and the tests)
LOGIC_MARKERS = [(" function cond(expr) {", " const pretty"), (" function warnings() {", " function render() {"),
                 (" function missing() {", " function showWarn() {"), (" function csv(t) {", " function doSave() {"),
                 (" function unlock() {", " $('#savecsv').onclick")]


def logic_blocks(js: str) -> dict:
    out = {}
    for a, b in LOGIC_MARKERS:
        i = js.index(a)
        j = js.index(b, i) if b in js[i:] else None
        out[a.strip()] = js[i:j]
    return out


def logic_identical() -> dict:
    """Compare the response-logic blocks of the frozen FORM_JS with FORM_JS_V2 (the end marker of 'warnings' differs only
    because render() moved; the block text up to it is compared)."""
    v1, v2 = sp1.FORM_JS, form_js_v2()
    res = {}
    for a, b in LOGIC_MARKERS:
        i1, i2 = v1.index(a), v2.index(a)
        if a.strip().startswith("function warnings"):
            e1 = v1.index(" function render() {", i1)
            blk1 = v1[i1:e1]
            blk2 = v2[i2:i2 + len(blk1)]
        else:
            blk1 = v1[i1:v1.index(b, i1)]
            blk2 = v2[i2:v2.index(b, i2)]
        res[a.strip()] = blk1 == blk2
    return res


def side_html(form: dict, reading_id: str, stage: str, contact: str, pair_with: str | None = None) -> str:
    rules = form["rules_printed_on_form"]
    title = "Emphysema assessment" if stage == "A" else "Paired comparison (second session)"
    pair = (f'<div class="instr" style="background:#fde8e8;border-color:#e59a9a;color:#5c1a1a"><b>Second session.</b> This page and page <b>{E(pair_with)}</b> '
            "show two reconstructions of the same patient's scan. Open both pages side by side and compare them. Your first-session answers are not changed.</div>") if stage == "C" else ""
    return f"""<div class="side">
 <div class="shead">
  <h1>{E(reading_id)} &mdash; {title}</h1>
  <div class="muted">Research use only &middot; this page shows CT images only: no report, measurement or computer result &middot; patient's right is on the image left</div>
  <div class="instr">{E(INSTRUCTION)} {E(rules[4])} <a id="helplink">Viewer help</a></div>{pair}
 </div>
 <div class="sbody" id="sbody">
  <div class="gate" id="gatecard" style="display:none"><b>Second session.</b> Start this comparison only after you have saved your answers
   for every first-session page. <button id="gateok">I have saved my first-session answers</button></div>
  <div class="rcard" id="readercard"><b>Who is reading?</b> Type your initials or study role (not your full name) to start or continue your assessment.
   <div class="saverow"><input type="text" id="readernew" style="width:11em" placeholder="e.g. R1 or initials" maxlength="24"> <button id="readerstart" class="savebtn">Start</button></div>
   <div id="readerlist"></div>
   <div class="def">Each reader's answers are kept separately in this browser. Nothing is sent over the internet.</div></div>
  <div id="formfields"></div>
  <section class="sec fb"><div class="sech"><span class="secn">+</span><span class="sect">Optional: feedback about this page</span></div>
   <details class="more"><summary>Open the feedback questions (1 = very poor &hellip; 5 = very good). Exported as a separate file, not part of your assessment.</summary>
   <div id="fbfields"></div><div class="saverow"><button id="fbsave">Export feedback (separate file)</button><span id="fbdone" class="def"></span></div></details></section>
  <details class="more"><summary>Other actions</summary><button id="clearform">Clear all answers</button></details>
 </div>
 <div class="sfoot">
  <div class="progrow"><b>Progress</b><span id="formprog"></span><div class="prog"><i id="progbar"></i></div></div>
  <div id="unans"></div>
  <div class="warn" id="formwarn" style="display:none"></div>
  <div class="saverow">Reader: <b id="readerbadge"></b> <button id="readerswitch" class="lnk" title="another person reads on this computer">Switch reader</button>
   <input type="hidden" id="readerrole"> <button id="savecsv" class="savebtn">Save &amp; Export Assessment</button></div>
  <div class="def" id="savenote">One CSV file is saved to your Downloads folder and the page locks. {E(contact_sentence(contact))}</div>
  <div class="lock" id="lockcard" style="display:none"><span id="locktext"></span> <button id="unlockform">Change answers</button></div>
 </div>
 <div id="toast"></div>
</div>"""


def contact_sentence(contact: str) -> str:
    return f"Please email the file, unchanged, to {contact}."


def sections_json(form: dict, fields: list, stage: str = "A") -> list:
    keys = [f["key"] for f in fields]
    secs = SECTIONS if stage == "A" else SECTIONS_C
    listed = [k for _, _, ks, _ in secs for k in ks]
    assert sorted(listed) == sorted(keys) and len(listed) == len(set(listed)), f"sections must list every stage A field once: {set(keys) ^ set(listed)}"
    rules = form["rules_printed_on_form"]
    out = []
    for n, title, ks, intro in secs:
        if intro == "RULES":
            intro_html = "<b>Grading rules</b><ul>" + "".join(f"<li>{E(r)}</li>" for r in rules[:4]) + "</ul>"
        else:
            intro_html = E(intro) if intro else ""
        out.append({"n": n, "title": E(title), "keys": ks, "intro": intro_html})
    return out


FORBIDDEN_ANYWHERE = ("valid_", "COLIPRI", "CT-CLIP", "NV-Reason", "MedGemma", "TotalSegmentator", "LAA", "Perc15", "-950", "report label",
                      "report_label", "stratum", "poor_inflation", "poor inflation", "proxy", "classifier", "pilot_category", "calib400")


def build(ct_file: Path, reading_id: str, form_path: Path, out: Path, stage: str = "A", contact: str = "[study contact]", pair_with: str | None = None) -> dict:
    if stage not in ("A", "C"):
        raise SystemExit("study UI v2 builds stage A and stage C pages")
    if stage == "C" and not pair_with:
        raise SystemExit("stage C needs --pair-with")
    form = json.loads(form_path.read_text(encoding="utf-8"))
    img = nib.load(str(ct_file))
    hu = np.asanyarray(img.dataobj).astype(np.float32)
    body = ndimage.binary_opening(hu > -500, iterations=2)          # same crop as the frozen pages (study_page.build)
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
    meta = {"build": v10.VIEWER_BUILD, "case_id": reading_id, "ct": ct_meta, "vols": {}, "overlays": [], "targets": {}}
    fields = form["fields"] if stage == "A" else form["paired_fields"]
    stage_a = {"form_id": form["form_id"], "stage": stage, "fields": fields}   # one stage's fields only
    ret = E(contact_sentence(contact))
    js = (form_js_v2().replace("__SECTIONS__", json.dumps(sections_json(form, fields, stage))).replace("__RETURN__", json.dumps(ret))
          .replace("__OPEN_DEFS__", json.dumps(OPEN_DEFS)).replace("__STORE_UI__", STORE_UI)
          .replace("__FORM__", json.dumps(stage_a)).replace("__RID__", json.dumps(reading_id)))
    fb_js = (FEEDBACK_JS.replace("__RID__", json.dumps(reading_id)).replace("__FBID__", json.dumps(FEEDBACK_FORM_ID))
             .replace("__ITEMS__", json.dumps([list(x) for x in FEEDBACK])).replace("__STAGE__", json.dumps(stage)).replace("__STORE_UI__", STORE_UI))
    side = side_html(form, reading_id, stage, contact, pair_with)
    help_link = "<script>document.getElementById('helplink').onclick = () => document.getElementById('helpbtn').click();" \
                f"document.getElementById('pagever').textContent = 'Page version: {v10.VIEWER_BUILD} / {UI_VERSION} / form {form['form_id']}';</script>"
    page_wo_sha = ("<!DOCTYPE html><html><head><meta charset='utf-8'><title>" + E(reading_id) + "</title><style>" + PAGE_CSS + v10.CSS
                   + "</style></head><body><div class='page'>" + v10.viewer_html() + side + "</div>\n<script>\n" + v10.EARLY_JS + "\n</script>\n"
                   + payload_html + v10.viewer_script(meta) + "\n" + js + "\n" + fb_js + help_link + "\n</body></html>")
    sha = hashlib.sha256(page_wo_sha.encode("utf-8")).hexdigest()
    page = page_wo_sha.replace("__PAGE__", json.dumps({"sha": sha, "build": v10.VIEWER_BUILD}))
    nonpayload = page.replace(payload_html, "")
    hits = [s for s in FORBIDDEN_ANYWHERE if s.lower() in nonpayload.lower()]
    if hits:
        raise SystemExit(f"{reading_id}: page not written, it contains {hits}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return {"reading_id": reading_id, "stage": stage, "file": str(out), "bytes": out.stat().st_size, "page_sha256_before_stamp": sha,
            "file_sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "viewer_build": v10.VIEWER_BUILD, "ui_version": UI_VERSION,
            "form_id": form["form_id"], "ct_shape": list(ct_arr.shape), "ct_payload_sha256": ct_meta.get("sha256"),
            "logic_identical_to_frozen": logic_identical(), "pair_with": pair_with, "forbidden_scan_terms": list(FORBIDDEN_ANYWHERE), "panel_forbidden_strings": []}
