# 44 Physician pilot: statistical analysis plan — v2 (DRAFT for final approval)

Phase 6 brief §6; revised per Phase 7 brief §2. **Status: v2, proposed, not frozen. No physician response exists, and none has been accessed or analysed.**
- **v1** (Phase 6) is kept unchanged in `docs/emphysema/superseded/44_physician_pilot_analysis_plan_v1_PHASE6.md`.
- **Implementation:**
  - `scripts/emphysema_pilot_analysis.py` with `configs/emphysema_pilot_analysis_v1.json`;
  - tested on **synthetic responses only** (`tests/test_emphysema_pilot_analysis.py`, 17 tests; log `runs/test_logs/phase7_pilot_analysis_synthetic_tests.log`).
- **Freeze rule:**
  - the lead approves v2;
  - the SHA-256 of this file, the script and the config is recorded in a freeze run;
  - all of this happens **before any response is opened for analysis**.
  - B0 files may be checked for completeness and usability only (doc 43 §3).
- **Data:** the archived CSV exports (`runs/EM26_pilot_responses/`: ledger plus read-only files, doc 43 §5) and the B0 feedback forms. The script re-hashes the archive and stops on any mismatch.
- **Sharing:** per-reading answers stay local; the external reviewer receives aggregate tables only.

## Changes from v1

| # | Change |
|---|---|
| 1 | The bootstrap resamples **patient clusters**: both reconstructions of the paired patient are drawn together. |
| 2 | Raw agreement counts are reported beside every percentage. |
| 3 | Valid and undefined bootstrap replicates are reported, with a prespecified rule for withholding an unstable CI. |
| 4 | Undefined point estimates are reported as "undefined" with their reason, never dropped. |
| 5 | v1's claim that the bootstrap "understates" uncertainty is replaced by a description of its limitations (§3.4). |
| 6 | Four response states (value, indeterminate, not applicable, missing); hidden fields are never converted into absent findings. |
| 7 | An eligible denominator is defined for every subtype and regional statistic. |
| 8 | Jaccard handling when both readers select no lobe. |
| 9 | Inter-save intervals are described as approximate proxies only. |
| 10 | Analysis script, config and synthetic tests added. |

## 1. Design facts that limit the analysis (unchanged)

| Item | Value |
|---|---|
| Readers | 2 thoracic radiologists (R1, R2), reading independently |
| Stage A readings | 14 pages from **13 patients**: one patient contributes two reconstructions of one acquisition (sharp and soft), at least four reading positions apart |
| Sampling | **Enriched**, not consecutive. By design category: report-positive with high / low quantitative proxy 3 / 3; report-negative with high / low proxy 2 / 2; random 2; the two-reconstruction case 2 (study-team manifest) |
| Stage C | 2 pages (the two reconstructions), optional, after stage A |
| Form | `emphysema_fleischner_v1_1` |
| Prior exposure | Some Cohort A patients were in the TR02 threshold-fitting half; this matters only for a later comparison with model outputs (§7), not for reader agreement |

Consequences:
- No population-level diagnostic performance (prevalence, sensitivity, specificity, predictive values).
- The enrichment changes kappa, which depends on the category distribution.
- With 14 readings from 13 patients, intervals are wide and may be unstable. Results are descriptive; **no hypothesis test** is planned.
- Neither reader is the reference standard. Both are treated symmetrically.
- **This plan does not compare physician answers with model outputs, report labels or quantitative CT.** The pilot therefore cannot answer RQ4 on its own; a separate validation study is outlined in doc 50.

## 2. Populations and units

- **Primary population:** the 14 stage A readings (13 patient clusters). For each reader and reading, the **latest accepted save** counts; earlier saves are kept and reported as changes (§6).
- **Sensitivity population (prespecified):** 13 readings, one reconstruction per patient. The soft reconstruction (EMR08) is kept and the sharp one (EMR02) dropped; this rule is fixed in the config before any response is seen. Every primary statistic is repeated here.
- **Version rule:** a response whose form id differs from the frozen form is excluded and listed as a protocol deviation (incompatible form version). Responses from different versions are never pooled. A later version needs its own approved plan amendment, including which fields are comparable.

## 3. Response states, denominators and statistics

### 3.1 Response states

Every field of every reading and reader has exactly one state.

| State | Meaning | How it is derived |
|---|---|---|
| **value** | an answer on the field's scale (including "absent") | exported answer |
| **indeterminate** | indeterminate, equivocal, not assessable or unsure | exported answer |
| **not applicable** | the form hid the field because its display condition was false (e.g. subtype mix when presence is not "present") | the form's own condition, re-evaluated from the exported presence answers. A hidden field is never counted as "absent", even if a stale value appears in the file |
| **missing** | the reading was not returned, or a displayed field was left empty | ledger and CSV |

Form logic relevant to the denominators:
- The three subtype questions (CLE grade, PSE grade, panlobular) and bullae are **always displayed and required**. "Absent" there is a reader's answer, not a derived value.
- Visibility is shown when presence is present or indeterminate.
- Subtype mix, lobes, predominance and extent are shown only when presence is "present".
- Dominant subtype is shown only for "one subtype only" or "mixed, one dominant".

### 3.2 Eligible denominators

A reading enters a statistic only if **both** readers are in an eligible state. Readings excluded for each reason (missing, indeterminate, not applicable, or combinations) are counted and reported with every statistic.

| Domain | Field(s) | Eligible readings | Statistics (each with raw counts and cross-table) |
|---|---|---|---|
| **Presence** (main) | presence, 3 categories | both value or indeterminate | % agreement; Cohen's κ; Gwet's AC1 |
| | presence, binary | both "present" or "absent" | % agreement; κ; AC1 |
| Visibility | visibility | both shown and answered | % agreement |
| **Subtype presence** | CLE grade, PSE grade, panlobular, each as absent vs any grade/present | both answered with a value (indeterminate excluded and counted) | % agreement; κ; AC1 |
| | subtype mix; dominant subtype | both shown and answered ("not assessable" is a category) | % agreement |
| **Ordinal severity** | CLE grade (6 levels) | both answered with a grade | **quadratic-weighted κ (primary)**; linear-weighted κ; exact agreement; agreement within one grade |
| | PSE grade (3 levels) | both answered with a grade | linear-weighted κ; exact agreement |
| | extent (focal / multifocal / diffuse) | both shown and answered, indeterminate excluded | linear-weighted κ; exact agreement |
| **Regional, primary** | lobes | both readers answered "present" and gave the lobe question an answer | per lobe: % agreement and κ; per reading: Jaccard index of the two lobe sets (median, range) |
| **Regional, secondary** | lobes | all readings where each reader answered present (lobe set as given) or absent (**empty lobe set**, justified by the form definition: absent means no emphysema in any lobe); readings with indeterminate or missing presence are excluded | as above, labelled secondary |
| | predominance | both shown and answered (indeterminate is a category) | % agreement; κ |
| Bullae | bullae | both value or indeterminate | % agreement; κ; AC1 |
| Region marks | representative regions | readings where both readers marked | descriptive: marks per reader; distance in mm from each mark centre to the nearest mark of the other reader (lobe assignment of marks is a separate, later step) |
| Image quality, confidence | reconstruction limits, image quality, confidence | all readings | per-reader distributions, including state counts |

**Jaccard rule (prespecified):**
- If both readers selected no lobe (only "uncertain", or an empty set in the secondary analysis), the Jaccard index is **undefined**. Such readings are counted and reported, and they are excluded from the median.
- If exactly one set is empty, Jaccard = 0.
- "Uncertain" is reported but is not a lobe.

### 3.3 Uncertainty

- **Cluster bootstrap:** percentile 95 % interval from 5,000 resamples of the 13 patient clusters with replacement (seed 20261221). A drawn cluster brings all its readings, so the paired patient's two reconstructions stay together.
- **Undefined statistics:**
  - A statistic can be undefined, for example κ when both readers use a single category (expected agreement = 1), or weighted κ with no expected disagreement.
  - An undefined **point estimate** is reported as "undefined", with the raw counts and cross-table, and no interval.
  - Undefined **replicates** are counted: every interval is reported with its numbers of replicates, valid replicates and undefined replicates.
- **Instability rule (prespecified):** the interval is reported as "not reported (unstable)" if either:
  - fewer than 5 readings are eligible; or
  - fewer than 80 % of replicates give a defined value.

  The replicate counts are still shown.
- **No verbal labels:** kappa is not given labels such as "moderate", because of the small n and the enrichment.

### 3.4 Limitations of the bootstrap here

With 13 clusters:
- The bootstrap distribution is coarse and depends on a few influential patients.
- Percentile intervals can be biased or too narrow or too wide, depending on the statistic and the category balance.
- Replicates that omit rare categories are undefined, and conditioning on the defined ones changes the distribution that is summarised.

Intervals are therefore approximate descriptions of sampling variability under resampling, not calibrated coverage statements.

## 4. Indeterminate, equivocal and not-applicable answers

- For every field and reader: counts of value, indeterminate, not applicable and missing.
- Whether indeterminate answers cluster on particular readings, and how they relate to image-quality answers (descriptive).
- Indeterminate answers are information, not missing data.

## 5. Reading time and usability

- **Reader-reported time:** minutes per page from the B0 feedback form (item 7). This is the only direct, though self-reported, measure.
- **Inter-save interval:** the time between consecutive first saves of one reader within one batch. It is **not a reading duration**. It includes page loading, breaks and time between pages, and it approximates reading time only under the assumption that pages were read one after another without breaks. It is reported as an approximate proxy (median and range per reader), never as measured reading time.
- **Usability:** ratings 1–5 per item and reader (median, range); free text grouped by theme (viewer, marking, questions, saving, other); lists of missing and unnecessary questions; actions taken (doc 46).

## 6. Missing responses and protocol deviations

Reported in a table, never silently dropped:
- readings not returned;
- required fields missing at save;
- saves with consistency warnings, and which warnings;
- answers changed after a save (save number > 1);
- rejected files (wrong form version or page hash);
- incompatible form versions;
- rereads after a version change (doc 43 §4);
- stage C saved before the stage A archive was complete;
- any reader report of discussing cases, reading out of order, or using another viewer.

## 7. Outside this plan

- **Stage C** (one patient, two reconstructions): a case description per reader. No statistic.
- **Comparison with report labels, quantitative CT or model outputs:** not part of this plan. It requires the separate clinical validation study (doc 50, concept only). Pilot responses are not used to tune any model, threshold, prompt or preprocessing.

## 8. Disagreement handling in a later validation study

See doc 50. In brief:
- prespecified adjudication with the independent reads recorded first;
- an adequate sample size;
- representative sampling if accuracy is to be estimated.

## 9. Limitations (preserved from v1, plus v2 additions)

1. Two readers, 14 readings, 13 patients: no generalisation to readers or patients.
2. An enriched sample: agreement statistics depend on the case mix and do not describe consecutive practice.
3. No reference standard, and no estimate of accuracy.
4. Prior exposure of some Cohort A patients matters for any later model comparison.
5. Reading time is not measured directly; both measures are approximate (§5).
6. Bootstrap intervals with 13 clusters are approximate and may be unstable (§3.4).
7. Mark lobe assignment would depend on predicted lobe masks.
8. Form-version changes after B0 may make some responses non-comparable (doc 43 §4).
