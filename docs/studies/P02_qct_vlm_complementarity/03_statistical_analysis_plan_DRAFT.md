# P02 statistical analysis plan

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.1, 2026-12-27. For review by a statistician.

## 1. Primary analysis (P2-RQ1)

- **Outcome:** emphysema present according to the final physician reference.
- **Estimate:** ΔAUROC = AUROC (combined model P2-E5) − AUROC (strongest single method). Both are fixed on development data. Both are calculated on the **same** test patients.
- **Interval:** 95 %, paired bootstrap over patients, stratified by reference result.
- **Test:** two-sided, α = 0.05, DeLong for paired AUROCs. With one image per patient this is a patient-level test. If the interval and the test disagree, the interval is discussed and no superiority is claimed.
- **One image per patient,** chosen by a fixed rule (soft kernel, thinnest slices).
- **Reading the result:** gain shown (interval above 0); relevant gain unlikely (upper limit below +0.05); otherwise inconclusive. The value 0.05 is provisional and needs a faculty decision.

If the strongest single method on the test differs from the one chosen on development, the primary comparison does **not** change. The difference is reported.

## 2. Secondary analyses

**Holm-corrected family (proposed, 4 tests):** P2-E5 minus LAA-950; P2-E5 minus COLIPRI; P2-E5 minus the QCT model; P2-E6 minus its strongest single part. A comparison identical to the primary one is dropped from the family.

| Analysis | Measure |
|---|---|
| Fixed operating point | Sensitivity, specificity and full counts; cutoff fixed on development |
| Calibration | Slope, intercept and plot, **only** for the logistic models. Raw similarity scores are never called probabilities |
| Failures | Counted per method. Also AUROC over all patients with a fixed worst-case score for failures |
| Readers | Everything repeated for reader 1, reader 2, final reference, and with "trace" counted either way |
| Groups | Scanner maker, kernel, slice thickness, site: estimates and intervals, no tests |

## 3. Low-LAA and low-VLM groups (P2-RQ2, P2-RQ3)

The group limits are fixed on development data. Proposal:

| Group | Definition | Reported |
|---|---|---|
| Low LAA-950 | Method A below 1 % (sensitivity: below 5 %) | Physician-positive and -negative counts; AUROC of the VLM score inside the group |
| Low VLM score | At or below the development median of physician-negative patients | Same, for the QCT model |

- A value exactly on the limit belongs to the low group for the VLM score. For LAA-950, "below" is strict and uses whole counts.
- Groups with fewer than 10 positive or 10 negative patients get counts only, no AUROC.
- Selecting patients by one method makes that method look weak inside the group. The text must say so. The group result alone does **not** show that a method is complementary.

## 4. Reconstructions (P2-RQ4)

Two results are always shown side by side:

1. **Stability:** change in score within the pair, in units of the development standard deviation; intraclass correlation; changes across the fixed cutoff.
2. **Accuracy:** AUROC on the soft image, on the sharp image, and their paired difference, against one patient-level reference.

Bootstrap samples draw patients, so both images stay together. A method is called "robust" only if it is stable **and** its accuracy is maintained. With 50–100 pairs, the accuracy part will be imprecise.

## 5. Missing, refused and undecided

| Situation | Main analysis | Sensitivity |
|---|---|---|
| One method fails | Patient left out of that paired comparison; counted | Worst and best case for the failed method |
| Reference "cannot decide" | Left out; counted | Counted once as present, once as absent |
| Image refused | Left out; counted by reason and scanner maker | Worst and best case |
| Lung partly outside the model input | Kept and flagged | Repeated without these patients |

Nothing is dropped without a count.

## 6. Protection against optimistic results

- Patients are the unit for folds, bootstrap samples and tests. Duplicates are found and grouped **before** any split.
- In a bootstrap of the development procedure, copies of a patient carry one group number and stay in one fold.
- All scaling, tuning and choices happen inside training folds.
- One opening of the test set. No tuning afterwards. Later ideas are labeled "after the test".

## 7. Sample size

**Illustration with hypothetical inputs, not a promise of power.** Hanley–McNeil standard errors, AUROC 0.80 against 0.85, *r* = correlation between the two AUROC estimates:

| Positive / negative | r = 0.5: half-width | r = 0.5: power | r = 0.8: half-width | r = 0.8: power |
|---|---|---|---|---|
| 80 / 120 | 0.062 | 0.35 | 0.040 | 0.69 |
| 100 / 100 | 0.058 | 0.39 | 0.037 | 0.75 |
| 100 / 200 | 0.054 | 0.44 | 0.035 | 0.81 |
| 150 / 150 | 0.047 | 0.54 | 0.030 | 0.90 |
| 200 / 200 | 0.041 | 0.67 | 0.026 | 0.96 |
| 250 / 250 | 0.037 | 0.76 | 0.023 | 0.99 |

**Conflict to resolve:** the illustrative 80–100 positive patients are probably too few for a gain of 0.05 unless the two methods are highly correlated. The earlier concept ([50](../../emphysema/50_clinical_validation_concept.md) §8) already named 150–250 positives. The combined model contains the single method, so a high correlation is plausible, but it is unknown.

**Our pilot gain over COLIPRI was 0.007.** No realistic study could confirm a gain of that size. The final calculation uses authorized feasibility data with physician labels. It does **not** use our report-label AUROCs.

## 8. Before the freeze

Fix: comparators, features, prompts, preprocessing, choice rule for the strongest method, cutoffs, group limits, reference rules, smallest relevant gain, sample size, seed. Test the code on artificial data. Record versions and date.
