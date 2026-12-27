# P01 statistical analysis plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.1, 2026-12-27. For review by a statistician.

## 1. General rules

- The unit of analysis is the **patient**. Paired images and lobes of one patient are never counted as independent.
- Intervals are 95 % and two-sided. Bootstrap samples draw whole patients within strata, with all their images, lobes and readings.
- Changes are given in **percentage points**.
- The word "equivalent" is used only if an equivalence margin was fixed before the data were seen.

## 2. Outcomes

| Question | Outcome | Main estimate |
|---|---|---|
| **P1-RQ1 (primary)** | dᵢ = Cᵢ − Aᵢ, soft image, at or below −950 HU | **Mean of d with 95 % interval**, using fixed stratum weights |
| P1-RQ2 | Side of 5 % under A and under C | 2 × 2 table with exact counts: up, down, unchanged |
| P1-RQ3 | (C sharp − C soft) − (A sharp − A soft) | Mean of the contrast within patients |
| P1-RQ4 | Presence and grade from readers | Difference in AUROC between C and A; Spearman correlation with the centrilobular grade |
| P1-RQ5 | Lobes, sides, components | Descriptive, marked exploratory |

## 3. Primary analysis

1. **Target mix.** The primary weights are the stratum shares of the screened, eligible source. If no complete list exists, equal weights per stratum are used and the text says that no source population is represented. The choice is made before measurement.
2. Weighted mean of *d*, with an interval from a stratified patient bootstrap.
3. Beside it: median, mean absolute change, and results **per stratum**.
4. Relative change C ÷ A, only where A is at least 1 %, because the ratio is unstable near zero.
5. **Observed against predicted:** residual rᵢ = Cᵢ − Aᵢ ÷ (1 − fᵢ), where fᵢ is the excluded share. This separates pure scaling from the removal of low voxels.
6. **Interpretation** against a clinically important difference δ, fixed by faculty beforehand: interval fully within ±δ, fully outside, or neither ("inconclusive").

**Bland–Altman:** mean difference and limits of agreement with their intervals. The spread is expected to grow with LAA-950, so plain limits will mislead. Limits per stratum, or limits modeled on the level, are required.

## 4. Crossings (P1-RQ2)

- Exact counts up and down, in total and per stratum, with 95 % Wilson intervals.
- Direction: exact McNemar test (up against down).
- The rate in the enriched sample is labeled as such. The weighted rate is given separately.
- "No crossing observed" is reported with its upper limit.

| Illustration | 95 % interval |
|---|---|
| 0 of 140 | 0 to 2.7 % |
| 4 of 140 | 1.1 to 7.1 % |
| 4 of 30 (one stratum) | 5.3 to 29.7 % |

**This outcome will be imprecise at the planned size.** It should stay descriptive unless the strata near 5 % are enlarged.

## 5. Reconstruction (P1-RQ3)

- The contrast is calculated within each patient first and then summarized. The difference of two medians is **not** used.
- Fixed control: the same mask for both images, where the grids are identical.
- Fixed subgroup: pairs that differ only in the kernel. Pairs with geometry differences are shown separately and never described as a pure kernel effect.
- All refused images are counted. A pair with one refused image is incomplete. The numbers per scanner maker are shown, because refusals were very uneven in the pilot data (14 of the 15 lost pairs came from one maker).

## 6. Comparison with readers (P1-RQ4)

- Presence: AUROC per method and the paired difference (C minus A). Sensitivity and specificity at 5 % are descriptive.
- Grade: rank correlation. The paraseptal scale is analyzed separately.
- Everything is repeated for reader 1, reader 2 and the final reference, and with "trace" counted as present and as absent.
- "Cannot decide" on presence: left out of the main analysis, then counted once as present and once as absent.
- Between readers: percent agreement, kappa, AC1, weighted kappa ([shared plan](../01_shared_reader_reference_plan.md) §6).
- A higher AUROC does not show that 5 % establishes disease.

## 7. Several tests

- One primary analysis: P1-RQ1.
- **Key secondary family, Holm correction, three tests:** direction of crossings (P1-RQ2), reconstruction contrast (P1-RQ3), AUROC difference C minus A (P1-RQ4).
- Everything else is exploratory: intervals only, labeled "not corrected".

## 8. Missing and refused data

| Situation | Handling |
|---|---|
| Refused, unreadable, failed mask | Counted per stratum, scanner maker and reason. Never replaced by hand |
| Main analysis | Complete cases |
| Sensitivity of the mean change | Refused patients given the 5th and the 95th percentile of the change seen in their stratum |
| Sensitivity of crossings and presence | Worst case and best case |
| Failed anatomical review | Main analysis keeps all technically measured scans; a fixed second analysis leaves out scans that failed the review |

Other fixed sensitivity analyses: strictly below −950 HU; slices of 1 mm or less; per scanner maker; Methods B and D.

## 9. Sample size

**Illustration only, with hypothetical inputs.** Standard deviation of 1.5 points and a 95 % half-width of 0.35 points:

n = (1.96 × 1.5 ÷ 0.35)² = 70.6, so **about 71 patients**. This is a precision calculation. It is not a power calculation.

**These inputs should be reconsidered.** By the arithmetic in [protocol](02_protocol_DRAFT.md) §5, a scan at 5 % cannot rise by more than about 0.3 points when 5–6 % of the lung is excluded. A half-width of 0.35 is therefore too wide to be informative near 5 %, and a standard deviation of 1.5 looks high unless many patients have severe disease.

| Hypothetical SD | Half-width | Patients |
|---|---|---|
| 1.5 | 0.35 | 71 |
| 0.5 | 0.10 | 97 |
| 0.5 | 0.05 | 385 |
| 0.3 | 0.05 | 139 |

These numbers assume a simple random sample. Stratified weights change them.

**Reconstruction pairs:** the published pilot interval for the mean contrast (0.25 to 0.40, 45 pairs) corresponds to a standard deviation of roughly 0.26 points. With that value, 50 pairs give a half-width of about 0.07. The pilot patients had almost no low-density lung on soft images, so patients with emphysema may vary much more.

The final size is calculated after an authorized feasibility stage, from its standard deviation and the δ chosen by faculty. Feasibility patients are not part of the final sample.

## 10. Before the freeze

Fix δ; target weights; "trace" rule; final strata; suitability rules; software versions; random seed; analysis code tested on artificial data. Then record the date and the version.
