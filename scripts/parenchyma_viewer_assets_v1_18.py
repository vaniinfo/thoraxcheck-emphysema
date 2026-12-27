"""Page code of viewer page type v1.18 (docs/parenchyma/88): v1.17 with the 5 % research reference shown for comparison. This file is the
complete difference to v1.17; each replacement must match exactly once. v1.15, v1.16 and v1.17 are not edited.

  * the box under the method selector compares Methods A-D with the reference, always with the reference counting rule (at or below -950 HU)
  * acquisition state, reasons and the notice are always in the same box; the eligibility check itself is the one of v1.17
  * with the strict counting rule, 'Compare the four measurements' shows the alternative count and names it as such
  * CSV: every row of v1.17 stays; new rows start with 'reference'"""
from __future__ import annotations

import parenchyma_viewer_assets_v1_17 as A17

VERSION = "v1.18"


def apply(text: str, changes) -> str:
    for old, new in changes:
        if text.count(old) != 1:
            raise RuntimeError(f"v1.18: expected one match, found {text.count(old)}: {old[:90]!r}")
        text = text.replace(old, new)
    return text


REF_JS = r"""
// ---------- v1.18: descriptive research reference (relations come from the page data, computed there from whole voxel counts)
const RF = D.reference;
function refText(m, which){ const x = RF.methods[m]; return x.status === 'measured' ? RF.labels[x[which].relation] : (x.status === 'not measurable' ? 'Not measurable: ' : 'Unavailable: ') + x.reason; }
function refBar(p){ const top = 2*RF.value_pct; return '<span class="rfbar" title="Scale 0 to ' + top + ' %; the line is the ' + RF.value_pct + '% research reference"><i style="width:' + Math.min(100, 100*p/top).toFixed(1) + '%"></i><u></u></span>'; }
function refRounded(m, which, p){ const x = RF.methods[m][which]; return Number(p.toFixed(2)) === RF.value_pct && x.relation !== 'equal' ? '<small>rounded; compared by whole counts</small>' : ''; }
function refBox(sel){
  const st = RF.acquisition_state;
  let h = '<div class="rfh">' + RF.value_pct + '% research reference, whole lung</div><div class="rfnotice">' + esc(RF.notice) + '</div>';
  if (st !== 'confirmed') h += '<div class="rfacq">Acquisition information: <b>' + st + '</b>. ' + (SUIT.reasons.length ? 'Known problem: ' + esc(SUIT.reasons.join('; ')) + '. ' : '') + (SUIT.missing.length ? 'Missing: ' + esc(SUIT.missing.join('; ')) + '. Missing information is not a finding.' : '') + '</div>';
  h += '<table class="t rft"><tr><th>Measured lung</th><th>LAA-950 (%)</th><th>Low-attenuation / measured</th><th>Comparison</th></tr>';
  for (const m of ['A','B','C','D']){
    const x = RF.methods[m], y = (D.measurements[m] || {}).lung || {}, on = x.status === 'measured';
    h += '<tr data-m="' + m + '" class="' + (m === sel ? 'sel' : '') + '"><td>' + MN[m] + ' (' + m + ')</td><td>' + (on ? fmt(y.laa950_le, 2) + refBar(y.laa950_le) + refRounded(m, 'primary', y.laa950_le) : '—') + '</td><td>' +
      (on ? fmtN(x.primary.n_low) + ' / ' + fmtN(x.n) + ' voxels<br>' + fmtN(y.lav950_le_ml) + ' / ' + fmtN(y.volume_ml) + ' mL' : '—') + '</td><td>' + esc(refText(m, 'primary')) + '</td></tr>';
  }
  h += '</table>';
  if (RF.methods_differ === true) h += '<div class="rfdiff"><b>' + esc(RF.differ) + '.</b> ' + esc(RF.differ_note) + '</div>';
  h += '<div class="note">Counted here: voxels at or below −950 HU. ' + (S.rule === RF.primary_count_rule ? '' : '<b>You selected below −950 HU for the other values. That is an alternative count, not the reference definition; see "Compare the four measurements".</b> ') + esc(RF.limitation) + ' Not used for lobes, combined regions or an ROI.</div>' +
    '<div class="note">Masks: ' + esc(SUIT.anatomical_review) + '.</div>';
  return h;
}
function refCsv(add){
  const v = RF.value_pct, yn = x => x === null ? 'not compared' : x ? 'yes' : 'no';
  add('reference', '', '', '', 'reference_display_version', RF.id, '', 'version of these rows');
  add('reference', '', '', REG.name.lung, 'reference_value', v, '%', 'proposed research reference; not validated; not a diagnosis; whole lung only');
  add('reference', '', '', '', 'reference_use', 'comparison only', '', RF.notice);
  add('reference', '', '', '', 'reference_count_rule', 'HU ' + RF.primary_count_rule + ' ' + RF.voxel_hu, '', 'always this rule, whatever is selected in the viewer');
  add('reference', '', '', '', 'reference_acquisition_status', RF.acquisition_state, '', 'result of the acquisition check');
  add('reference', '', '', '', 'reference_acquisition_known_problems', SUIT.reasons.join('; ') || 'none', '', '');
  add('reference', '', '', '', 'reference_acquisition_missing', SUIT.missing.join('; ') || 'none', '', 'missing information is not a finding');
  add('reference', '', '', '', 'reference_mask_review', SUIT.anatomical_review, '', 'separate from the acquisition check');
  add('reference', '', '', '', 'reference_methods_differ', yn(RF.methods_differ), '', 'arithmetic only; measured methods on both sides of the reference; no method is declared right');
  for (const m of ['A','B','C','D']){
    const x = RF.methods[m], y = (D.measurements[m] || {}).lung || {}, on = x.status === 'measured', a = (k, val, u, d) => add('reference', m, MN[m], REG.name.lung, k, val, u, d);
    a('reference_measurement_status', x.status, '', x.reason);
    a('reference_numerator', on ? x.primary.n_low : null, 'voxels', 'measured voxels at or below -950 HU');
    a('reference_denominator', on ? x.n : null, 'voxels', 'all measured voxels of this method');
    a('reference_laa950', on ? y.laa950_le : null, '%', 'numerator / denominator; stored value');
    a('reference_relation', on ? RF.labels[x.primary.relation] : x.status, '', '100 x numerator compared with ' + v + ' x denominator, whole counts; ' + (m === 'A' ? 'not a diagnosis' : 'not a diagnosis; reference not validated for this lung region'));
    a('alternative_count_numerator', on ? x.alternative.n_low : null, 'voxels', 'measured voxels below -950 HU; not the reference definition');
    a('alternative_count_relation', on ? RF.labels[x.alternative.relation] : x.status, '', 'alternative count below -950 HU against ' + v + '%; not the reference definition');
  }
}
pv.reference = () => RF;
"""

CRIT_JS = r"""  $('crit').innerHTML = refBox(m);
  const prim = S.rule === RF.primary_count_rule, which = prim ? 'primary' : 'alternative';
  let c = '<tr><th>Method</th><th>Measured (mL)</th><th>LAA-950 (%), ' + RU().txt + '</th><th>' + (prim ? 'Comparison, reference count' : 'Comparison, alternative count') + '</th></tr>';
  for (const mm of ['A','B','C','D']){ const y = D.measurements[mm].lung; c += '<tr class="' + (mm===m?'sel':'') + '"><td>' + MN[mm] + ' (' + mm + ')</td><td>' + fmt(y.volume_ml,0) + '</td><td>' + fmt(y[RU().pct],2) + '</td><td>' + esc(refText(mm, which)) + '</td></tr>'; }
  $('cmpnote').textContent = prim ? 'Counted: voxels at or below −950 HU, the reference definition. For comparison only.' : 'Alternative count: voxels below −950 HU. This is not the reference definition (at or below −950 HU) and not the primary protocol.';
"""

JS = apply(A17.JS, [
    ("version:'v1.17'", "version:'v1.18'"),
    ("function inMethod(lab, m){", REF_JS + "function inMethod(lab, m){"),
    (A17.CRIT_JS, CRIT_JS),
    ("  add('definitions', '', '', '', 'region_groups', REG.note, '', '');", "  refCsv(add);\n  add('definitions', '', '', '', 'region_groups', REG.note, '', '');"),
])
CSS = A17.CSS + """
.rfh{font-weight:700;font-size:1.08em}
.rfnotice{font-weight:600;border-left:4px solid #52606d;background:#f0f4f8;padding:4px 8px;margin:4px 0}
.rfacq,.rfdiff{margin:4px 0}
.rft td{vertical-align:top}
.rft td:last-child,.rft th:last-child{text-align:left;padding-left:.8em}
.rft small{display:block;color:#52606d}
.rfbar{display:block;position:relative;height:7px;min-width:56px;margin:3px 0 2px;background:#e4e7eb;border-radius:2px}
.rfbar i{position:absolute;left:0;top:0;bottom:0;background:#7b8794;border-radius:2px}
.rfbar u{position:absolute;left:50%;top:-3px;bottom:-3px;width:2px;margin-left:-1px;background:#1f2933}
"""
PAGE_CHANGES = [
    ('<meta name="format-version" content="v1.17">', '<meta name="format-version" content="v1.18">'),
    ('<div class="tw"><table class="t" id="cmp"></table></div></details>', '<div class="tw"><table class="t" id="cmp"></table></div><div class="note" id="cmpnote"></div></details>'),
    ("neither value is validated. ", "neither value is validated. The 5% research reference is shown for comparison even when scan information is incomplete or unsuitable; the criterion is then not applied for interpretation. "),
]
