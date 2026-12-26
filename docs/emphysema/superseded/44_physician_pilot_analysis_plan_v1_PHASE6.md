# 44 Physician pilot: proposed statistical analysis plan (DRAFT)

Phase 6 brief §6. **Status: proposed, not frozen. No physician response exists.**
- Freeze rule: the lead approves this plan, and its SHA-256 and the analysis script hash are recorded, **before any response is opened for analysis**. B0 files may be checked for completeness and usability only (doc 43 §3).
- Data: the archived CSV exports (`runs/EM26_pilot_responses/`, ledger + read-only files; doc 43 §5) and the B0 feedback forms.
- Sharing: per-reading answers stay local. The external reviewer receives aggregate tables only.

## 1. Design facts that limit the analysis

| Item | Value |
|---|---|
| Readers | 2 thoracic radiologists (R1, R2), reading independently |
| Stage A readings | 14 pages from 13 patients: one patient contributes two reconstructions of one acquisition (sharp and soft), at least four reading positions apart |
| Sampling | **Enriched**, not consecutive. By design category: report-positive with high / low quantitative proxy 3 / 3; report-negative with high / low proxy 2 / 2; random 2; the two-reconstruction case 2 (study-team manifest) |
| Stage C | 2 pages (the two reconstructions), optional, after stage A |
| Form | `emphysema_fleischner_v1_1` (fields listed in §3) |
| Prior exposure | Some Cohort A patients were in the TR02 threshold-fitting half; this matters only for any later comparison with model outputs (§7), not for reader agreement |

Consequences:
- **No population-level diagnostic performance** (prevalence, sensitivity, specificity, predictive values) can be estimated. The enrichment also changes kappa, which depends on prevalence.
- With 14 readings, every agreement statistic has a very wide interval. Results are descriptive; **no hypothesis test** is planned.
- Neither reader is the reference standard. Both are treated symmetrically.

## 2. Analysis units and populations

- **Primary unit:** the reading (n = 14 per reader pair). Each reader's **latest accepted save** for that reading counts; earlier saves are kept and counted as changes (§6).
- **Sensitivity population:** 13 readings with one reconstruction per patient (the soft reconstruction of the two-reconstruction case is kept, chosen by rule before any answer is seen), to remove the within-patient dependence.
- **Completeness:** each analysis reports its n. No imputation. A reading missing for one reader is excluded from paired statistics for that field and listed.
- **Version rule:** responses from different form versions are analysed separately unless the field is unchanged between versions (doc 43 §4).

## 3. Measures by question

Uncertainty for every agreement statistic: percentile bootstrap over readings (5,000 resamples, seed 20261221). With n = 14, the bootstrap understates uncertainty, so the interval is labelled "approximate". Each statistic is shown with its raw cross-table (aggregate counts).

| Domain | Field(s) | Statistic(s) | Handling of "indeterminate" |
|---|---|---|---|
| **Presence** (main) | `emphysema_presence` (present / absent / indeterminate) | percentage agreement (3 categories); Cohen's κ (unweighted, 3 categories); Gwet's AC1 as a prevalence-robust companion; binary agreement and κ on readings where both readers gave present/absent | kept as its own category in the main analysis; binary analysis excludes it, n reported |
| Visibility | `visibility` (clearly visible / equivocal), shown when present | percentage agreement on readings where both said present | n/a |
| **Subtype** | `cle_grade`, `pse_grade`, `ple` | agreement on subtype presence for each subtype (absent vs any grade/present): percentage agreement, κ | excluded from κ; counted in §4 |
| | `subtype_mix`, `dominant_subtype` | percentage agreement on readings where both said present; cross-table | "not assessable" kept as a category |
| **Ordinal severity** | `cle_grade` (absent, trace, mild, moderate, confluent, advanced destructive) | **quadratic-weighted κ** (primary for severity), linear-weighted κ (sensitivity), exact agreement, agreement within one grade | excluded from weighted κ (no position on the scale); counted separately |
| | `pse_grade` (absent, mild, substantial) | linear-weighted κ, exact agreement | as above |
| **Regional localisation** | `distribution_lobes` (5 lobes + uncertain) | per lobe: percentage agreement and κ over the 14 readings; per reading: Jaccard index of the two lobe sets (median and range) | "uncertain" reported, not treated as a lobe |
| | `predominance` (upper / lower / diffuse-or-none) | percentage agreement, unweighted κ | kept as a category |
| | `extent_pattern` (focal / multifocal / diffuse) | linear-weighted κ, exact agreement | excluded from weighted κ |
| | representative region marks | descriptive: for each reading where both readers marked, the lobe of each mark (assigned from the TotalSegmentator lobe mask, a prediction) and the distance in mm from each mark centre to the nearest mark of the other reader | n/a |
| Bullae | `bullae` | percentage agreement, κ | own category |
| **Image quality** | `reconstruction_limits` (no / somewhat / substantially), `image_quality` (multi-select) | frequency per reader; agreement descriptive; cross-tab of presence disagreement against "limits reading" by either reader | n/a |
| Alternatives | `alternatives` (multi-select), free text | frequencies; free text summarised by theme | n/a |
| Confidence | `confidence` (low / medium / high) | distribution per reader; presence disagreement by the lower of the two confidences | n/a |

Kappa is not interpreted with fixed labels ("moderate", "good") because of the small n and the enrichment; values are reported with their cross-tables.

## 4. Indeterminate and equivocal responses

- For every field, the share of indeterminate / equivocal / not-assessable answers per reader, with counts.
- Whether these answers cluster on particular readings, and how they relate to image-quality answers (descriptive).
- They are treated as information, not as missing data.

## 5. Reading time and usability

- **Reading time:** reader-reported minutes per page (feedback form item 7, B0 only) and, for all batches, the interval between consecutive `saved_utc` values within a batch, as a rough upper bound when pages are read in one sitting. The page opening time is not recorded, so neither is exact. Report median and range per reader. The 10–15 min estimate is replaced by these measurements.
- **Usability:** ratings 1–5 per item and reader (median, range); free text grouped by theme (viewer, marking, questions, saving, other); list of missing and unnecessary questions; actions taken (doc 46).

## 6. Missing responses and protocol deviations

Reported in a table, never silently dropped:
- readings not returned; required fields missing at save (`__missing_required`);
- saves with consistency warnings (`__consistency_warnings`) and which warnings;
- changed answers (save number > 1, `__changed_after_save_utc`), with the fields that changed;
- rejected files (wrong form version or page hash) from the ledger;
- rereads after a version change (doc 43 §4);
- stage C answers saved before the stage A archive was complete; stage C opened without the gate;
- any reader report of discussing cases, reading out of order, or using another viewer.

## 7. Outside this plan

- **Stage C** (one patient, two reconstructions): a case description per reader (presence on each reconstruction, "same abnormality", confidence). No statistic.
- **Comparison with report-derived labels, quantitative CT or model outputs:** not part of this plan. Each needs separate authorisation and its own frozen plan. Any such comparison would be exploratory and would have to show TR02 fit-half patients separately (optimistic bias). Pilot responses are not used to tune a model, threshold, prompt or preprocessing.

## 8. How disagreement would be handled in a later validation study (proposal, not part of the pilot)

1. Fix the reference process before any reading: for example, two independent readers plus a third, blinded adjudicator for readings that disagree on presence or differ by ≥ 2 CLE grades; or a consensus panel with a recorded first independent answer.
2. Report the independent reads and the adjudicated reference separately; the adjudicated label is a reference standard, not "truth".
3. Keep indeterminate as a reference category, or analyse with and without it, as prespecified.
4. Size the study for the target interval width (for example, presence κ ± 0.10 would need of the order of 100+ readings at the expected prevalence; to be calculated in that protocol).
5. Use consecutive or prevalence-representative sampling if accuracy is to be estimated.

## 9. Software and outputs

- One scripted analysis (`scripts/emphysema_pilot_analysis.py`, to be written after this plan is approved and frozen), reading only the archive ledger and files that pass `verify`.
- Outputs: a local results folder with per-reading tables (local only) and an aggregate summary (shareable after review).
