"""Page code of viewer page type v1.16 (docs/parenchyma/62, 65). The frozen v1.15 code is imported and changed ONLY by the replacements
listed here; each must match exactly once, so this file is the complete difference to v1.15. v1.15 itself is not edited.

  * counting rule selector: "at or below -950 HU" (default, from the criterion configuration) or "below -950 HU". It drives the headline,
    volume, region table, histogram share, overlay, ROI, criterion and CSV together.
  * proposed research criterion from configs/research_criterion_v1.json: whole lung only, from voxel counts, hidden for unsuitable scans.
  * methods in two groups (whole-lung measurement: A; refined measurement: B, C, D) with a note for the refined regions."""
from __future__ import annotations

import parenchyma_viewer_assets_v1_15 as A15

VERSION = "v1.16"


def apply(text: str, changes) -> str:
    for old, new in changes:
        if text.count(old) != 1:
            raise RuntimeError(f"v1.16: expected one match, found {text.count(old)}: {old[:90]!r}")
        text = text.replace(old, new)
    return text


RULES_JS = r"""
// ---------- v1.16: counting rule and research criterion
const CR = D.criterion, SUIT = D.suitability, T950 = CR.voxel_hu;
const RULE = {'<=':{pct:'laa950_le', ml:'lav950_le_ml', n:'n_le_950', txt:'at or below −950 HU', asc:'at or below -950 HU', cap:'At or below −950 HU'},
              '<':{pct:'laa950', ml:'lav950_ml', n:'n_below_950', txt:'below −950 HU', asc:'below -950 HU', cap:'Below −950 HU'}};
S.rule = CR.voxel_rule;
function RU(){ return RULE[S.rule]; }
function isLow(hu){ return S.rule === '<=' ? hu <= T950 : hu < T950; }
function lowShare(m, r){ const x = D.measurements[m][r]; return x.voxels ? 100*x[RU().n]/x.voxels : 0; }
function critCompare(n, N){ const a = 100*n, b = CR.value_pct*N; return (CR.scan_rule === '>=' ? a >= b : a > b); }   // whole voxel counts, exact
function critState(m){ if (!SUIT.suitable) return 'not applied'; const x = D.measurements[m].lung; return critCompare(x[RU().n], x.voxels) ? 'at or above' : 'below'; }
function critRule(){ return (CR.scan_rule === '>=' ? 'at or above ' : 'above ') + CR.value_pct + ' % of measured voxels ' + RU().txt + (S.rule === CR.voxel_rule ? ' (published form)' : ' (not the published counting form)'); }
function ovName(o){ return o[0] === 'below950' ? RU().cap + ' (measured)' : o[0] === 'removed950' ? 'Not measured and ' + RU().txt : o[1]; }
function setRule(r){ if (!RULE[r]) return; S.rule = r; overlayControls(); if (R.c) roiCompute(); syncButtons(); renderPanel(); drawAll(); }
pv.setRule = setRule; pv.rule = () => S.rule; pv.critCompare = critCompare; pv.critState = critState; pv.lowShare = lowShare;
"""

CRIT_JS = r"""  const refined = m !== 'A' ? '<div class="note">The ' + CR.value_pct + ' % value comes from published studies that measured the lung differently. It has not been validated for this refined region.</div>' : '';
  $('crit').innerHTML = SUIT.suitable
    ? 'Proposed research criterion: ' + CR.value_pct + ' % of the whole lung. Not a diagnosis.<br>Rule: ' + critRule() + '.<br>' + MN[m] + ' (method ' + m + '): ' + fmtN(L[RU().n]) + ' of ' + fmtN(L.voxels) +
      ' voxels: <b>' + critState(m) + '</b> the proposed research criterion.' + refined + '<div class="note">Not recorded for this scan: ' + esc(SUIT.not_recorded.join(', ')) + '. The method the criterion is meant for is not decided. Not used for regions, lobes or an ROI.</div>'
    : 'The ' + CR.value_pct + ' % research criterion is <b>not applied</b> to this scan: ' + esc(SUIT.reasons.join('; ')) + '. This image type can change LAA-950. The measured values stay available.';
  let c = '<tr><th>Method</th><th>Measured (mL)</th><th>LAA-950 (%)</th><th>Proposed ' + CR.value_pct + ' % criterion</th></tr>';
  for (const mm of ['A','B','C','D']){ const y = D.measurements[mm].lung; c += '<tr class="' + (mm===m?'sel':'') + '"><td>' + MN[mm] + ' (' + mm + ')</td><td>' + fmt(y.volume_ml,0) + '</td><td>' + fmt(y[RU().pct],2) + '</td><td>' + critState(mm) + '</td></tr>'; }
"""


def _between(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i:text.index(end, i)]


J = A15.JS
JS = apply(J, [
    ("version:'v1.15'", "version:'v1.16'"),
    ("function inMethod(lab, m){", RULES_JS + "function inMethod(lab, m){"),
    ("case 'below950': return inMethod(lab, S.method) && hu < -950;", "case 'below950': return inMethod(lab, S.method) && isLow(hu);"),
    ("case 'removed950': return inl && !inMethod(lab, S.method) && hu < -950;", "case 'removed950': return inl && !inMethod(lab, S.method) && isLow(hu);"),
    # ROI
    ("if (a[i] < -950) below++;", "if (isLow(a[i])) below++;"),
    ("perc15:q(0.15), n_below950:below, pct_below950:100*below/n}", "perc15:q(0.15), rule:S.rule, n_low950:below, pct_low950:100*below/n}"),
    ("row('Below −950 HU (%)', A.n ? f(A.pct_below950,1) : '—', B.n ? f(B.pct_below950,1) : '—')", "row(RU().cap + ' (%)', A.n ? f(A.pct_low950,1) : '—', B.n ? f(B.pct_low950,1) : '—')"),
    # headline and region table
    ("Whole-lung LAA-950 (share of measured lung below −950 HU)</div><div class=\"big\">' + fmt(L0.laa950,2) + ' %</div>'",
     "Whole-lung LAA-950 (share of measured lung ' + RU().txt + ')</div><div class=\"big\">' + fmt(L0[RU().pct],2) + ' %</div>'"),
    ("Low-attenuation volume (below −950 HU)</span><b>' + fmtN(L0.lav950_ml)", "Low-attenuation volume (' + RU().txt + ')</span><b>' + fmtN(L0[RU().ml])"),
    ("(method ' + m + '). Research values; low attenuation is not a diagnosis.</div>'",
     "(method ' + m + '): ' + D.method_short[m] + '. Counted: ' + RU().txt + '. Research values; low attenuation is not a diagnosis.</div>'"),
    ("'</td><td>' + fmt(x.laa950,2) + '</td><td>' + fmt(x.lav950_ml,0) + '</td>", "'</td><td>' + fmt(x[RU().pct],2) + '</td><td>' + fmt(x[RU().ml],0) + '</td>"),
    ("$('regnote').textContent = REG.note", "$('regnote').textContent = 'LAA-950 and LAV-950 count voxels ' + RU().txt + '. ' + REG.note"),
    ("$('rdtab').innerHTML = EF.map(", "$('rdtab').innerHTML = efNow().map("),
    ("const EF = D.export_fields;   // [key, label, unit, definition]",
     "const EF = D.export_fields;   // [key, label, unit, definition]\n"
     "function efNow(){ // the selected counting rule first, the other one beside it and named\n"
     "  const o = RULE[S.rule === '<=' ? '<' : '<='], u = RU(), out = [];\n"
     "  for (const e of EF){ if (e[0] !== 'laa950') { out.push(e); continue; }\n"
     "    for (const [q, w] of [[u, 'selected rule'], [o, 'other rule']]) out.push([q.pct, 'LAA-950, ' + w + ' (' + q.asc + ')', '%', '100 x measured voxels ' + q.asc + ' / measured voxels'],\n"
     "      [q.ml, 'LAV-950, ' + w + ' (' + q.asc + ')', 'mL', 'volume of the measured voxels ' + q.asc], [q.n, 'Voxels, ' + w + ' (' + q.asc + ')', 'voxels', 'whole count']); }\n"
     "  return out; }"),
    ("laa950:2, laa950_le:2, lav950_ml:0,", "laa950:2, laa950_le:2, lav950_ml:0, lav950_le_ml:0, n_below_950:0, n_le_950:0,"),
    (_between(J, "  const cr = D.criterion, above = L.laa950 > cr.value_pct;", "  $('cmp').innerHTML = c;"), CRIT_JS),
    # histogram
    ("const below = pv.histShareBelow950(S.method, S.region);", "const below = lowShare(S.method, S.region);"),
    ("' — below −950 HU: ' + below.toFixed(2)", "' — ' + RU().txt + ': ' + below.toFixed(2)"),
    ("HU, not drawn). Amber bars = below −950 HU.", "HU, not drawn). Amber bars = below −950 HU' + (S.rule === '<=' ? '; the ' + (D.measurements[S.method][S.region].n_le_950 - D.measurements[S.method][S.region].n_below_950).toLocaleString() + ' voxels at exactly −950 HU are counted in the percentage and drawn in the next bar' : '') + '."),
    # CSV
    ("  add('case', '', '', '', 'research_criterion', 'whole-lung LAA-950 ' + D.criterion.operator + ' ' + D.criterion.value_pct, '%', 'clinical lead proposal; not a validated diagnostic threshold; whole lung only');",
     "  add('case', '', '', '', 'counting_rule_selected_in_viewer', 'HU ' + S.rule + ' ' + T950, '', 'voxels ' + RU().asc + '; used for every value named selected rule, the ROI and the criterion');\n"
     "  add('case', '', '', '', 'research_criterion', 'whole-lung LAA-950 ' + CR.scan_rule + ' ' + CR.value_pct, '%', CR.status + '; whole lung only; from whole voxel counts; published counting form HU ' + CR.voxel_rule + ' ' + T950);\n"
     "  add('case', '', '', '', 'research_criterion_config', CR.id, '', 'sha256 ' + D.criterion_sha256);\n"
     "  add('case', '', '', '', 'research_criterion_suitability', SUIT.suitable ? 'applied' : 'not applied', '', SUIT.suitable ? 'not recorded: ' + SUIT.not_recorded.join(', ') : SUIT.reasons.join('; '));\n"
     "  for (const m of ['A','B','C','D']) add('case', m, MN[m], REG.name.lung, 'research_criterion_result', critState(m), '', m === 'A' ? 'not a diagnosis' : 'not a diagnosis; 5 % not validated for this refined region');"),
    ("for (const [k, lab, u, d] of EF) add('region'", "for (const [k, lab, u, d] of efNow()) add('region'"),
    ("g('Below -950 HU', A.pct_below950, B.pct_below950, '%');", "g('Share ' + RU().asc, A.pct_low950, B.pct_low950, '%'); g('Voxels ' + RU().asc, A.n_low950, B.n_low950, 'voxels');"),
    # controls
    ("$('msel').onchange = e => setMethod(e.target.value);", "$('msel').onchange = e => setMethod(e.target.value); $('rsel').onchange = e => setRule(e.target.value);"),
    ("$('bCross').classList.toggle('on', S.cross);", "$('bCross').classList.toggle('on', S.cross); $('rsel').value = S.rule;"),
])
if JS.count("'</span>' + o[1] + '</label>'") != 0 or JS.count("+ o[1] + '</label>'") != 2:
    raise RuntimeError("v1.16: overlay labels not found")
JS = JS.replace("+ o[1] + '</label>'", "+ ovName(o) + '</label>'")
if "D.criterion.operator" in JS or "cr.value_pct" in JS or ".laa950 >" in JS:
    raise RuntimeError("v1.16: an old criterion expression is left")

CSS = apply(A15.CSS, [(".crit b.above{color:#8d2b0b}", ".crit{font-size:.86em}")])

ABOUT = ("The proposed research criterion is read from a configuration file when the page is built and cannot be changed here. "
         "It was 15 % until 2026-12-26 and is now 5 %; neither value is validated. ")
PAGE_CHANGES = [
    ('<meta name="format-version" content="v1.15">', '<meta name="format-version" content="v1.16">'),
    ('<option value="A">', '<optgroup label="Whole-lung measurement"><option value="A">'),
    ('<option value="B">', '</optgroup><optgroup label="Refined measurement"><option value="B">'),
    ('</option></select></div>\n <details id="mdet">',
     '</option></optgroup></select></div>\n <div class="msel"><label for="rsel">Voxels counted</label><select id="rsel" title="Drives LAA-950, low-attenuation volume, overlay, ROI, criterion and CSV together">'
     '<option value="&lt;=">at or below −950 HU (published form)</option><option value="&lt;">below −950 HU</option></select></div>\n <details id="mdet">'),
    ("LAA-950 = share of measured voxels with HU strictly below −950. LAV-950 = their volume.",
     "LAA-950 = share of measured voxels that meet the counting rule shown above (at or below −950 HU, or below −950 HU). LAV-950 = their volume. " + ABOUT),
]
