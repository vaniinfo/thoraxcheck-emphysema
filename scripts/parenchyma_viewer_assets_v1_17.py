"""Page code of viewer page type v1.17 (docs/parenchyma/73): v1.16 with a stricter acquisition check. This file is the complete difference
to v1.16; each replacement must match exactly once. v1.15 and v1.16 are not edited.

  * three states: confirmed (criterion shown), incomplete (information missing: not applied), unsuitable (known problem: not applied)
  * a method without measured voxels is 'not measurable', never 'at or above'
  * the checks and their sources are rows of the existing scan information table and of the CSV"""
from __future__ import annotations

import parenchyma_viewer_assets_v1_16 as A16

VERSION = "v1.17"


def apply(text: str, changes) -> str:
    for old, new in changes:
        if text.count(old) != 1:
            raise RuntimeError(f"v1.17: expected one match, found {text.count(old)}: {old[:90]!r}")
        text = text.replace(old, new)
    return text


CRIT_JS = r"""  const refined = m !== 'A' ? '<div class="note">The ' + CR.value_pct + ' % value comes from published studies that measured the lung differently. It has not been validated for this refined region.</div>' : '';
  const review = '<div class="note">Masks: ' + esc(SUIT.anatomical_review) + '. This is separate from the technical check.</div>';
  $('crit').innerHTML = critState(m) === 'not measurable' ? 'No lung voxels were measured with ' + MN[m] + ' (method ' + m + '). There is no result.' + review
    : SUIT.state === 'confirmed'
    ? 'Proposed research criterion: ' + CR.value_pct + ' % of the whole lung. Not a diagnosis.<br>Rule: ' + critRule() + '.<br>' + MN[m] + ' (method ' + m + '): ' + fmtN(L[RU().n]) + ' of ' + fmtN(L.voxels) +
      ' voxels: <b>' + critState(m) + '</b> the proposed research criterion.' + refined + '<div class="note">All required scan information is recorded. This does not show that the scan is suitable for clinical use. The method the criterion is meant for is not decided. Not used for regions, lobes or an ROI.</div>' + review
    : 'The ' + CR.value_pct + ' % research criterion is <b>not applied</b> to this scan. ' + (SUIT.state === 'unsuitable'
      ? 'Known problem: ' + esc(SUIT.reasons.join('; ')) + '. ' + (SUIT.missing.length ? 'Also missing: ' + esc(SUIT.missing.join('; ')) + '. ' : '')
      : 'Information is missing: ' + esc(SUIT.missing.join('; ')) + '. Missing information is not a finding. ') + 'The measured values stay available.' + review;
  let c = '<tr><th>Method</th><th>Measured (mL)</th><th>LAA-950 (%)</th><th>Proposed ' + CR.value_pct + ' % criterion</th></tr>';
  for (const mm of ['A','B','C','D']){ const y = D.measurements[mm].lung; c += '<tr class="' + (mm===m?'sel':'') + '"><td>' + MN[mm] + ' (' + mm + ')</td><td>' + fmt(y.volume_ml,0) + '</td><td>' + fmt(y[RU().pct],2) + '</td><td>' + critState(mm) + '</td></tr>'; }
"""

JS = apply(A16.JS, [
    ("version:'v1.16'", "version:'v1.17'"),
    ("function critCompare(n, N){ const a", "function critCompare(n, N){ if (!(Number.isInteger(n) && Number.isInteger(N) && N > 0 && n >= 0 && n <= N)) return null; const a"),
    ("function critState(m){ if (!SUIT.suitable) return 'not applied'; const x = D.measurements[m].lung; return critCompare(x[RU().n], x.voxels) ? 'at or above' : 'below'; }",
     "function critState(m){ const x = D.measurements[m].lung, r = critCompare(x[RU().n], x.voxels); if (r === null) return 'not measurable'; return SUIT.state !== 'confirmed' ? 'not applied' : r ? 'at or above' : 'below'; }"),
    (A16.CRIT_JS, CRIT_JS),
    ("SUIT.suitable ? 'applied' : 'not applied', '', SUIT.suitable ? 'not recorded: ' + SUIT.not_recorded.join(', ') : SUIT.reasons.join('; '));",
     "SUIT.state === 'confirmed' ? 'applied' : 'not applied', '', 'state: ' + SUIT.state + (SUIT.reasons.length ? '; known problem: ' + SUIT.reasons.join('; ') : '') + (SUIT.missing.length ? '; missing: ' + SUIT.missing.join('; ') : ''));\n"
     "  add('case', '', '', '', 'mask_review', SUIT.anatomical_review, '', 'separate from the technical check');"),
])
if "SUIT.suitable" in JS or "SUIT.not_recorded" in JS:
    raise RuntimeError("v1.17: an old acquisition expression is left")
CSS = A16.CSS
PAGE_CHANGES = [('<meta name="format-version" content="v1.16">', '<meta name="format-version" content="v1.17">'),
                ('Recorded metadata only. Nothing is inferred from the image. "Not available" = not recorded in the source.',
                 'Recorded metadata, and the checks behind the research criterion with their sources. An indirect check can block the criterion but never confirms an item. "Not available" = not recorded in the source.')]
