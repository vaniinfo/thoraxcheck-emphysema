# P02 statistical analysis plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S11). Version 0.1 is in Git history (`f1c9c8d`). For review by a statistician. All size calculations are hypothetical.

## 1. Primary analysis (P2-RQ1)

- **Outcome:** emphysema present according to the final physician reference.
- **Estimate:** ΔAUROC = AUROC(F\*) − AUROC(S\*). Both are chosen and locked on development data ([protocol](02_protocol_DRAFT.md) §3).
- **Patients:** the **same** patients for both methods: designated scan valid, both scores valid, reference present or absent.
- **Interval:** 95 %, paired bootstrap of patients, stratified by reference result.
- **Test:** two-sided, α = 0.05, DeLong for paired AUROCs. Valid here because each patient has **one** scan. It is not used for several scans per patient.
- If interval and test disagree, no superiority is claimed.
- **Reading the result:** table in the [protocol](02_protocol_DRAFT.md) §10.

## 2. Who is counted

| Group | Definition |
|---|---|
| Enrolled | All selected patients |
| Technically valid | Without T1 |
| Referenced | Final reference is "present" or "absent" |
| **Primary group** | Referenced, with valid scores of F\* and S\* |

All numbers are shown in one flow chart, with reasons. Each secondary comparison states its own number of patients. A second table uses the patients in whom **all** methods have a score.

## 3. Bounds for missing scores

*For sensitivity only. The assigned values are not predictions and could not be used in practice, because they need the reference.*

| | Combination F\* if missing | Single method S\* if missing |
|---|---|---|
| **Lower bound of the gain** | Worst rank | Best rank |
| **Upper bound of the gain** | Best rank | Worst rank |

- **Worst rank:** a patient with emphysema is placed below all others, one without emphysema above all others. **Best rank:** the reverse.
- Only the missing score is replaced. If both are missing, both rules apply. The patient is not in the primary group but is in the bounds.
- Observed equal scores count one half. Two failed patients with different reference results count fully wrong (worst) or fully right (best).
- **Reference "cannot decide":** no score is changed. The analysis is repeated with all such patients as present, then all as absent.
- **Reference missing:** counted. Not mixed with "cannot decide". Same two repeats, shown separately.

## 4. Secondary analyses

**Holm-corrected family:**
1. F\* minus LAA-950
2. F\* minus the QCT model
3. F\* minus its own VLM
4. The other combination minus its own best single part, chosen on development data
5. F\* minus P2-E10, only if E10 is eligible

The comparison identical to the primary one is removed. The family is therefore 3 tests, or 4 with E10. It is fixed before the test.

| Analysis | Measure |
|---|---|
| Fixed operating point | Cutoff from development. Sensitivity, specificity, full counts, intervals |
| Calibration | Slope, intercept and plot, only for the logistic models. **In an enriched sample, intercept and probabilities do not transfer to other populations** |
| Predictive values | Not reported, or only for stated example prevalences |
| Readers | Repeated for reader 1, reader 2, final reference, and with "trace" counted either way |
| Groups | Scanner maker, kernel, thickness, site: estimates and intervals, no tests |

## 5. Low LAA-950 and low VLM groups (P2-RQ2, P2-RQ3)

| Group | Definition, fixed on development data | Shown |
|---|---|---|
| Low LAA-950 | Method A below 1 % (sensitivity: below 5 %), whole counts | Positives, negatives, AUROC of the VLM with interval |
| Low VLM score | At or below the development median of physician-negative patients | Same for the QCT model |

- Fewer than 10 positives or 10 negatives: counts only.
- **Selection effect:** the group is formed by one of the methods. That method then has little range and looks weak. The other method may look related to disease only because of the selection. The result is a description of the group.
- **Added value inside a group** can be estimated only if both methods still vary there and the F\* score is compared with S\* in the same patients. Before the freeze, the statistician decides whether the expected numbers allow this. If not, no statement about added value is made.

## 6. Reconstructions (P2-RQ4)

| Part | Measure |
|---|---|
| Change of score | **Signed** mean change (shift) and **absolute** change (spread), in development standard deviations |
| Agreement | Intraclass correlation, two-way, absolute agreement, single measurement, with interval |
| Decisions | Patients changing sides at the fixed cutoff, in both directions |
| **Accuracy** | AUROC per reconstruction and the paired difference against one patient reference |

- Samples draw patients; both images stay together.
- **Margin for maintained accuracy:** set by faculty before the test. Accuracy is called "maintained" only if the lower limit of the difference lies above minus this margin. Otherwise "inconclusive" or "reduced".
- "Robust" needs both small score changes and maintained accuracy. A score that never changes is stable and useless.
- With 50–100 pairs the accuracy part will probably be inconclusive. This is stated beforehand.

## 7. Protection against optimistic results

- Duplicates and all scans of one patient are found and grouped **before** any split.
- Bootstrap copies of one patient carry one group number and stay in one fold.
- Scaling, transformation, tuning, cutoffs and choices happen inside training folds.
- Bootstrap samples without a valid result (for example one class only) are counted and reported.
- One opening of the test set. Later ideas are labeled "after the test".

## 8. Sample size

**Hypothetical, no promise of power.** Hanley–McNeil standard errors; r = correlation of the two AUROC estimates. **r is unknown,** and no value here is validated.

*Interval and power for 0.80 against 0.85:*

| Positive / negative | r = 0.5: half-width | r = 0.5: power | r = 0.8: half-width | r = 0.8: power |
|---|---|---|---|---|
| 80 / 120 | 0.062 | 0.35 | 0.040 | 0.69 |
| 100 / 100 | 0.058 | 0.39 | 0.037 | 0.75 |
| 100 / 200 | 0.054 | 0.44 | 0.035 | 0.81 |
| 150 / 150 | 0.047 | 0.54 | 0.030 | 0.90 |
| 200 / 200 | 0.041 | 0.67 | 0.026 | 0.96 |
| 250 / 250 | 0.037 | 0.76 | 0.023 | 0.99 |

*Positives needed (and as many negatives) for 80 % power, starting from 0.80:*

| True gain | r = 0.5 | r = 0.7 | r = 0.8 | r = 0.9 |
|---|---:|---:|---:|---:|
| 0.03 | 798 | 481 | 322 | 164 |
| 0.05 | 275 | 167 | 113 | 60 |
| 0.08 | 101 | 63 | 44 | 25 |

- This is power to show a gain **above 0**. To show a gain above 0.05, the true gain must be clearly larger than 0.05.
- Our pilot gain over COLIPRI was +0.007 (−0.012 to 0.046), against report labels and with a known fault in the bootstrap. It is no evidence of an improvement and is not used as an input.
- The final size is calculated from approved feasibility data with physician labels. If it cannot be reached, the plan goes back to review.

**Human time (assumptions: 12 minutes per reading; third reading in 25 %; 10 % read again by both):**

| Item | 150 + 300 patients | 150 + 400 patients |
|---|---:|---:|
| Two readers | 900 | 1,100 |
| Third reader | 112 | 138 |
| Repeat readings | 90 | 110 |
| Second image of 75 pairs, two readers | 150 | 150 |
| **Total readings** | **1,252** | **1,498** |
| **Hours** | **about 250** | **about 300** |

The second image needs a reading only if visual assessment per image is wanted. With one reference per patient it can be left out.

## 9. Before the freeze

Fix: candidates and choice rules; features; prompts; preprocessing; lung coverage minimum; cutoffs; group limits; reference rules; relevant gain; margin for maintained accuracy; treatment of unknown exposure; size; seed. Test the code on artificial data.
