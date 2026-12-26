# The 6 % LAA-950 checklist rule: inventory and isolation (2026-12-21)

**Decision (project lead, 2026-12-21):** the emphysema research pipeline reports low-attenuation burden only. It does not
decide "emphysema present" from a threshold. The checklist's 6 % rule is kept only as a named legacy research baseline,
`legacy_checklist_laa950_ge_6pct`. Historical outputs are not rewritten.

## 1. What the rule is and where it lives

| Item | Location |
|---|---|
| Rule value | `configs/checklist_v1.json` to `configs/checklist_v3_13.json`, condition `emphysema`, `present_at_least: 6.0`. v1–v2 also had `absent_below: 2` (a value below 2 % meant "absent"). From v3 on, `absent_below` is null, so a low value means "cannot tell". |
| Decision code | `src/lung_ct/agent/checklist.py`, `_measured_status()`: a measured value ≥ `present_at_least` returns "present". The emphysema value is evidence row E31 (LAA-950, airways excluded) or E30 before v3. |
| Measurement feeding it | `src/lung_ct/agent/conditions.py` (E31 / E32 / E33) and `src/lung_ct/agent/evidence.py` (E30). The measurement is blocked when blood noise is above 45 HU (v3 on). |
| Wording that shows the limit | Config texts `grey_text`, `grey_label` and `absent_text`. Viewer code `scripts/viewer_measurements.py` (cut-off popup), `scripts/viewer_v2.py` ("Tool's provisional cut-offs"), and `scripts/dev_audit_reconcile.py` (copies the limit into audit rows). |
| Source | Not from the literature. The Fleischner 2015 statement uses LAA-950 < 6 % to mean "absence of significant emphysema" when defining airway-predominant disease. Its Figure 14 says people above 6 % with no visible emphysema "cannot currently be classified" (`03a_fleischner_definitions.md`). It does **not** support "≥ 6 % means emphysema present". No validated clinical LAA-950 cut-off exists (`01_literature_review.md`). |

## 2. Which outputs used it

The search covered every `checklist*.json` under `runs/` (850 files). The rule returned "present" in **30 files on 10 scans**, all from 2026-11-17/18 runs:

| Scan | LAA-950 (%) | Note |
|---|---|---|
| 10 scans (labels withheld, D5) | 7.6–28.7 | checklist v1 / v2; two of them also in the v3_2–v3_9 re-scores |

No v3_10 or later output returned "present" from the rule. Noisier scans are blocked from measurement, and the scans above were not re-scored in those versions.

**Experiments that used it:**
- E6 checklist scoring on test20 / test20b / test20c / test20_soft (v1–v3). For emphysema: 13 agree, 2 missed, 5 extras against report labels, and 4 of the 5 extras were noisy scans (docs/STATUS.md).
- E6 dev58 scoring (v3_8, v3_9).
- The E24 re-score.
- Every A1 pipeline run, because the checklist is built each time.

## 3. Did it reach physician-facing pages?

| Pack / page | Scans | Did the 6 % rule decide an answer? | Was the 6 % limit shown in the text? |
|---|---|---|---|
| M1–M4 and the adjudication package (grades were received on v3_2 / v3_3 pages; `runs/DISTRIBUTION_MANIFEST.json` marks M4 "current") | 4 development cases | No: all four are far below 6 % | Yes, in the "cannot tell" wording and the cut-off popup |
| M5, M8–M14 (built, not sent) | 4 development cases | No | Yes |
| M15 / M16 / M17 / M18, RS01 (46 scans) | 46 | No: no RS01 scan was answered "present" by the rule | Yes: 46 of 46 pages in M17 and M18 |
| E27 viewer v8 (not sent) | one demonstration scan | No (just below 6 %) | Yes |

**None of the 10 scans that the rule called "present" appears in any reader pack.** No physician answer was given in response to a "present" produced by this rule. Readers did see the sentence that the tool calls emphysema present from 6 %. That is a framing exposure, not an answer exposure. It is recorded in the cohort manifest as prior exposure for those patients, and those patients are left out of the blinded cohort.

## 4. What changes now

| Component | Change |
|---|---|
| Emphysema research engine (`src/lung_ct/emphysema/densitometry.py`, `quality.py`, `scripts/emphysema_quant.py`, `configs/emphysema_quant_v1.json`) | Never had the rule. A test now asserts that the engine output contains no presence, absence, diagnosis or severity field, and that the config has no `present_at_least` (`tests/test_emphysema_quant.py::test_engine_output_has_no_diagnosis`). |
| Legacy baseline | `src/lung_ct/emphysema/legacy.py`: `legacy_checklist_answer()` returns `legacy_rule_present` / `legacy_rule_below_limit` / `legacy_rule_not_measured` under the rule id `legacy_checklist_laa950_ge_6pct`. Use it only to label a comparison column. A test asserts that the engine modules do not import it. |
| Historical outputs (runs/, packs, E6 / E24 tables) | **Unchanged.** When a later document cites them, it calls their emphysema answer "legacy 6 % rule answer". |
| Checklist configs v1–v3_13 and the review pages | **Unchanged in this step** (see section 5). |

## 5. Open decision for the project lead

The general checklist (reader pages, policy v3_13) still applies the 6 % rule to emphysema. Removing it there would change
reader-facing pages, so it needs your approval. If approved, the proposal is:
- a new policy `checklist_v3_14` with emphysema `measured_by` kept and `present_at_least` removed;
- the page describes the burden ("x % of the lung below −950 HU; this number alone does not show whether emphysema is present") and the answer comes only from the reader;
- the 6 % sentence is removed from the cut-off popup;
- re-scoring the 46 RS01 scans should change no answer, because none was "present" by the rule. This would be checked, not assumed.

## 6. Done: checklist_v3_14 (approved in the Phase 3 brief, 2026-12-21)

| Item | What changed | Evidence |
|---|---|---|
| Config | `configs/checklist_v3_14.json`: emphysema `present_at_least`, `absent_below`, `absent_text`, `grey_text`, `grey_label` removed; new `measurement_shown` block (E31, E30 fallback). v1–v3_13 unchanged. | `tests/test_v3_14.py` asserts only the emphysema item differs from v3_13 |
| Decision code | `src/lung_ct/agent/checklist.py`: `_shown_measurement()` attaches the value with `decides_answer: False` and puts measurement, classifier and AI readers side by side ("shown side by side, not reconciled"); the answer stays "cannot tell" unless the reader decides. The v3_13 path is unchanged for older configs. | `tests/test_v3_14.py` (13 tests): ≥ 6 % is not "present"; < 6 % is not "absent"; classifier / AI reader cannot turn the number into a diagnosis; disagreement stays visible; indeterminate when not measured; E30 fallback; poor inflation; `legacy_checklist_answer` still reproduces the old rule |
| Page text | `scripts/build_viewer_page.py`: policy box sentence for v3_14 ("the measurement is shown for information; it does not decide…"). Review page format v1.4 records this. | M20 pack page checks |
| Re-scores (new files, nothing overwritten) | RS01 46 scans: `runs/E19_nodule_rows_rs01_all46/rescore_v3_14_{first10,rest36}.json` — **no status change** (wording only). 15 extra report-positive scans: `runs/E19_nodule_rows_emph15/rescore_v3_14.json` — **one change: one scan "present" → "cannot tell"** (the value is still shown). | rescore files |
| Reader pages | New pack M20 (`runs/M20_policy_v3_14_rs01`, v3_14, viewer v7). M15–M18 and older packs unchanged. E27 viewer v8 page (one scan, not sent): still v3_13; rebuild only if the lead wants it. | — |
| Research engine and studies | Unchanged (never had the rule). The study reading pages (EM8) show no measurement at all. | `tests/test_emphysema_quant.py` |
