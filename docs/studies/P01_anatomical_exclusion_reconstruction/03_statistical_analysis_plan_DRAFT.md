# P01 statistical analysis plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S08, S09). Version 0.1 is in Git history (`f1c9c8d`). For review by a statistician. All numerical examples are hypothetical.

## 1. General rules

- The unit is the **patient**. Paired images, lobes and repeated readings of one patient stay together.
- Intervals are 95 % and two-sided. Changes are in **percentage points**.
- δ is the clinically meaningful difference. Faculty sets it before any new value is seen. It may differ near 5 % and at high values.

## 2. Outcomes

| Question | Outcome | Main estimate | Tested? |
|---|---|---|---|
| **P1-RQ1 (primary)** | dᵢ = Cᵢ − Aᵢ | Weighted mean | **Yes, primary** |
| P1-RQ1b | \|dᵢ\| | Weighted share with \|d\| > δ; median, 90th and 95th percentile | No, interval |
| P1-RQ2 | Changes of side | Weighted share changing, in any direction | No, interval |
| P1-RQ3 | (C sharp − C soft) − (A sharp − A soft) | Mean within patients | **Yes, secondary** |
| P1-RQ4 | Reader reference | AUROC of C minus AUROC of A | **Yes, secondary** |
| P1-RQ5 | Lobes, components | Descriptive | No |
| P1-RQ6 | LAA-950 with program mask minus reference mask | Mean, percentiles | No, interval |

**Several tests:** one primary test. The two secondary tests use the Holm correction. All other results are intervals, labeled "not corrected".

**Change from version 0.1:** the test of direction (up against down) left the test family. It compares only the few patients who changed sides. It can be significant although almost nobody changes, and not significant although many change both ways. The total share that changes is the meaningful number. Direction is described with exact counts.

## 3. Primary analysis

Strata h = 1…H, target weights W_h (sum 1), n_h patients analyzed.

- **Estimate:** Σ W_h · mean_h(d).
- **Variance:** Σ W_h² · s_h² ÷ n_h, with a finite-population correction if a large part of a stratum is drawn.
- **Interval:** bootstrap of patients **within** strata; the normal interval is shown beside it.
- **Weights:** shares of the complete screening list. If the shares themselves are estimated from a sample of the source, their uncertainty is added. Without a list, fixed artificial weights are used, and no population statement is made.
- **Small strata:** fewer than 5 analyzed patients: merged with the neighbor by a rule fixed beforehand. **Empty stratum:** the target is redefined without it and named so. Its weight is not silently spread over the others.

**Conditional and unconditional results**

| Estimate | Population | Use |
|---|---|---|
| Conditional | Patients whose scan could be measured with A and C | Main result |
| Unconditional statement | All eligible patients, including refused and failed scans | Counts, and the assumptions of section 8 |

**Interpretation against δ**

| 95 % interval of the mean | Wording |
|---|---|
| Fully beyond +δ or −δ | Mean change is clinically meaningful |
| Fully inside −δ to +δ | Mean change is smaller than the meaningful difference. This is stricter than the usual equivalence test at 5 %, which uses the 90 % interval; the statistician chooses one of them beforehand |
| Neither | Inconclusive |

A small mean does not end the question. The share with |d| > δ is always reported beside it.

**Also reported:** results per stratum; signed percentiles; C_pred and the residual as a description (they follow from the counts, so they are not tested); limits of agreement per stratum, because the spread grows with LAA-950.

## 4. Changes of side (P1-RQ2)

- Exact counts per stratum: up, down, unchanged.
- **One stratum, unweighted:** Wilson or exact binomial interval.
- **Weighted over strata:** *not* a Wilson interval on pooled counts. Estimate Σ W_h p_h with a stratified bootstrap. If a stratum has 0 or all patients changing, the bootstrap gives it no uncertainty. In that case a stratified exact or Bayesian interval is used, chosen by the statistician.
- The share in the enriched sample and the weighted share are printed in separate columns.
- Each scan also gets its own limit A\* ([protocol](02_protocol_DRAFT.md) §5). This shows whether a change was possible at all.

| Patients changing in one stratum | 95 % Wilson interval |
|---|---|
| 0 of 25 | 0 to 13.3 % |
| 5 of 25 | 8.9 to 39.1 % |
| 12 of 25 | 30.0 to 66.5 % |
| 0 of 40 | 0 to 8.8 % |
| 8 of 40 | 10.5 to 34.8 % |
| 20 of 40 | 35.2 to 64.8 % |

**With 25 patients per narrow stratum, this stays a rough estimate.**

## 5. Reconstruction (P1-RQ3)

- The contrast is calculated within each patient and then summarized. The difference of two medians is not used.
- Main group: pure kernel pairs, common mask as control. Mixed-reconstruction pairs are a second table.
- Interval: bootstrap of patients within scanner maker.
- Every pair is counted: complete, one image refused, both refused, unconfirmed acquisition. Refusals are shown per scanner maker, because they can be very uneven.

## 6. Comparison with readers (P1-RQ4)

- AUROC per method and the paired difference; one image per patient.
- The sample is enriched by LAA-950, which is itself being judged. **The AUROC holds for this sample only.** A weighted AUROC is a sensitivity analysis.
- Rank correlation with the centrilobular grade. The paraseptal scale is analyzed separately.
- Repeated for reader 1, reader 2 and the final reference, and with "trace" counted either way.
- "Cannot decide" is a reference state, not a missing value. It is counted and left out of the main AUROC, then assigned to each side once.

## 7. Mask reference (P1-RQ6)

- Core subset with its drawing weights; challenging set in its own table.
- Structures absent in the reference: counted, no Dice value.
- Disagreement between the two reviewers is reported next to the program's error. An error within human disagreement is not called a program failure.

## 8. Missing and refused data

| Situation | Handling |
|---|---|
| Refused, unreadable, failed mask | Counted per stratum, scanner maker and reason |
| Mean change | Refused patients assigned the 5th or 95th percentile of their stratum. **This is an assumption. It is not a worst case:** a continuous value has no natural worst case |
| Changes of side | True bounds exist: all missing patients changed, or none did |
| Reader answer missing | Counted apart from "cannot decide" |

Fixed sensitivity analyses: "below −950 HU"; 1 mm slices or less; per scanner maker; Methods B and D; anatomy-reviewed group.

## 9. Precision and size

**This section is about precision, not power. The inputs are not taken from the pilot scans,** which had mostly very low LAA-950 and partly sharp kernels.

Patients needed for a 95 % half-width of the mean (one group, normal approximation):

| Hypothetical SD of d | ±0.03 | ±0.05 | ±0.10 |
|---|---:|---:|---:|
| 0.1 | 43 | 16 | 4 |
| 0.2 | 171 | 62 | 16 |
| 0.3 | 385 | 139 | 35 |
| 0.5 | 1,068 | 385 | 97 |

The earlier illustration (SD 1.5, ±0.35, 71 patients) is kept as arithmetic. It would be too coarse near 5 %.

**δ must be realistic.** At A = 5 % and f = 6 %, removing only dense tissue raises the value by 0.32 points at most. If faculty chooses δ = 0.5, an increase of δ is impossible there by arithmetic, and no study is needed for that question. Larger changes then require low voxels inside the excluded masks, or a higher LAA-950.

**Weights and precision.** The narrow strata serve P1-RQ2. In a source with mostly low LAA-950 they carry little weight. With invented weights (55, 20, 6, 3, 1, 1, 2, 7 and 5 %), the 165 patients are worth only about 42 patients of a simple random sample for a weighted mean with equal spread.

**Losses:** with 15 % technical loss, 25 analyzed patients require 30 drawn.

**Human time (assumptions: 12 minutes per reading; a third reading in 25 %; 10 % read again by both readers):**

| Item | Readings |
|---|---:|
| 165 patients, two readers | 330 |
| Third reader | 41 |
| Repeat readings | 32 |
| Second image of 75 pairs, two readers (only if visual reading of pairs is wanted) | 150 |
| **Total** | **553, about 111 hours** |

The mask reference adds 240–480 hours for 60 cases. Final numbers come from the faculty, the statistician and the feasibility stage.

## 10. Before the freeze

Fix: δ; primary outcome; weights; strata and merging rules; "trace" rule; suitability rules; one interval or equivalence method; reference subset; versions; random seed. Test the analysis code on artificial data.
