# 49. Cross-validation methodology audit: EM6 incremental-value ("complementarity") analysis

**Status:** Phase 7 audit, 2026-12-22. Written from saved code and run artifacts only. **Nothing was rerun.** No new computation was made except file hashes and counts of rows and unique patient codes in the saved development-set table.

**Bottom line.**
- Adding COLIPRI to LAA-950 raised the exploratory out-of-fold report-label AUROC by **+0.142 (95 % CI 0.049 to 0.254)**.
- Adding LAA-950 to COLIPRI raised it by **+0.007 (95 % CI −0.012 to 0.046)**.
- **These results do not establish that combining the two approaches improves performance over COLIPRI alone.** They show different or potentially complementary signals against report-derived labels, on a development set that was already used for other choices. They are not evidence of established clinical complementarity, and they do not measure diagnostic accuracy.

---

## 1. Provenance

| Item | Value |
|---|---|
| Run | `runs/EM6_stats_dev278_20261221_163140/` (`stats.json`, key `incremental_value`) |
| Code | `scripts/emphysema_stats.py`, functions `strat_folds`, `oof_scores`, `fit_logreg`, `boot_idx`, `ci`; block "incremental value" (`main`, about lines 224–263) |
| Code hash | **Not recorded in the run manifest.** The script is untracked in git. Its current SHA-256 is `fd10cdc84771f2f2efef4b4b520523524373e8b17749535849e7ffb8b925603e`. Its file modification time (2026-12-21 16:31:35 local) is 8 s before the run folder was written (16:31:43), which is consistent with the current file being the version that ran. This is not proof. |
| `stats.json` SHA-256 | `3dfdce14e076b0c3285f0303836413263d5dda5917867d632382a96f794385f8`. This matches the hash recorded by `runs/EM6b_multiplicity_20261221_190409/run_manifest.json`, so the file is unchanged since EM6b. |
| Input hashes (manifest = current file) | development set `runs/EM3_cohort_20261221_130429/development_set.csv` 6957e896…; COLIPRI scores `runs/PX04_colipri_emphysema_20261221_124830/scores_long.csv` a02e4df7…; CT-CLIP scores `runs/PX04_ctclip_emphysema_20261221_124916/scores_long.csv` f3436373…. All three current hashes equal the manifest values. |
| Seed | 20261221. One `numpy.random.default_rng` stream is shared by the whole script, so the CV splits and bootstrap draws depend on everything drawn before them. |
| Software | Python 3.11.8, numpy 2.4.6, scipy 1.17.1 (manifest). scikit-learn was not used. Logistic regression is a custom L-BFGS-B implementation (`fit_logreg`). |
| Reported in | doc 19 §5 and §9; doc 09 (EM6 row); manuscript drafts in `docs/manuscript_emphysema/` |

## 2. Number check

| Quantity | Artifact value (`stats.json`) | Value in manuscript drafts | Match |
|---|---|---|---|
| (5) LAA-950 + COLIPRI minus (1) LAA-950, mean over 50 repeats | 0.1423 | 0.142 | yes |
| bootstrap CI | [0.0491, 0.2539] | 0.049 to 0.254 | yes |
| repeats with a gain | 50 of 50 | 50/50 (doc 19) | yes |
| (5) LAA-950 + COLIPRI minus (3) COLIPRI, mean over 50 repeats | 0.0068 | 0.007 | yes |
| bootstrap CI | [−0.0119, 0.046] | −0.012 to 0.046 | yes |
| repeats with a gain | 45 of 50 (range −0.0124 to 0.0151) | 45/50 (doc 19) | yes |
| Out-of-fold AUROC means: (1) 0.6855, (3) 0.8211, (5) 0.8279 | as stored | doc 19 §5 table | yes |

No mismatch was found.

## 3. Cohort

- Development set from EM3: **278 patients, 32 report-positive** (prevalence 0.1151). No feature was missing; all 278 are complete cases.
- Label: CT-RATE report-derived emphysema label (a text classifier applied to report text). It is not a reference standard and not a physician reading.
- The development set is the remainder of a 398-patient eligible pool after a 60-patient physician cohort (Cohort A) and a 60-patient reserve were drawn (`selection.json`). Cohort A was drawn with strata of report label × LAA-950 proxy tertile (12 per stratum plus 12 random). The remainder therefore has a slightly altered joint distribution of LAA-950 and label. The direction of any effect on the comparison is **not determinable from saved artifacts**.
- The EM6 analysis used all 278 patients. The later geometry exclusion (277) was not applied here; its effect on single-score AUROCs was at most 0.0005 (doc 34; D3 invalid-mask sensitivity). Its effect on the out-of-fold gains is **not determinable from saved artifacts**.

## 4. Patient-level split integrity

- **Main cross-validation: intact.** The development table has 278 rows, 278 unique scans and 278 unique de-identified patient codes (checked from the saved CSV). One scan per patient was the EM3 sampling rule. Rows are patients, so a row-level fold assignment is a patient-level assignment. No patient can appear in both a training and a test fold of the same split.
- **Bootstrap CI: not patient-disjoint.** In each bootstrap replicate, `boot_idx` resamples patients with replacement, and `strat_folds` then assigns folds **by position in the resampled array**. Copies of the same patient can therefore land in different folds. A test-fold row can have an identical copy in the training folds. About 37 % of draws in a bootstrap sample are repeat draws, so this affects many test rows in every replicate.
  - Effect: this can make each replicate's out-of-fold AUROCs optimistic. With one or two features and a fixed L2 penalty (C = 1.0), the model has little capacity to memorize single patients, so the effect is probably small. It may also partly cancel in a difference between two models fitted on the same folds. **The size and direction of its effect on the CI are not determinable from saved artifacts.**
- **Independence from the models' training data** rests on author statements about the CT-RATE splits (doc 19 §9, limit 4). It cannot be verified from local artifacts.

## 5. Fold construction

| Item | Value |
|---|---|
| k | 5 |
| Stratification | by report label. Positives and negatives are shuffled separately and dealt to folds in turn (`strat_folds`), so each fold has 6–7 positives |
| Repeats | 50 independent repeats on the original data (`NREP = 50`) |
| Pairing | In each repeat, all seven models use the same folds. Differences are computed within repeats, then averaged |
| Seed | shared stream from seed 20261221 (section 1) |
| Pooling | Out-of-fold linear predictors from the five fold models are pooled into one AUROC per repeat. Fold models have different intercepts and scales, so pooled single-feature out-of-fold AUROCs are slightly lower than the raw single-score AUROCs (e.g., LAA-950 0.686 against 0.704; doc 19 §5) |

## 6. Feature transformations

| Transformation | Fitted? | Where |
|---|---|---|
| LAA-950: log(1 + %) | fixed function, no parameters | applied to all data before CV; no leakage |
| COLIPRI, CT-CLIP: stored "ens_embed" score used as is | none | — |
| Standardization (mean and SD) | **fitted inside each training fold** and applied to the test fold (`oof_scores`) | yes, in-fold |
| Kernel or scanner adjustment | none | — |
| Descriptive model-7 coefficients | fitted on **all data** with all-data standardization | reported as descriptive only; not used for any out-of-fold value |

**COLIPRI score scale.** The COLIPRI score file read by EM6 is the one with the temperature scaling error found later by EM7 (doc 19 §3). That score is a monotone and, in this range, nearly linear transform of the margin, so rank-based AUROCs are unaffected. The logistic models were **not** re-fitted on the corrected (saturating) scale. Whether that would change the out-of-fold gains is **not determinable from saved artifacts**.

## 7. Model fitting and hyperparameters

- Model: L2-penalized logistic regression with an intercept (intercept not penalized), objective minimized with L-BFGS-B from zero weights.
- Regularization: C = 1.0 (penalty 1/C on the squared weights), **fixed in advance, no tuning**. There was no hyperparameter search, so nested cross-validation was not needed and was not used.
- Models: seven fixed specifications (LAA-950; Perc15; COLIPRI; CT-CLIP; LAA-950 + COLIPRI; LAA-950 + CT-CLIP; LAA-950 + COLIPRI + CT-CLIP). No feature selection was done inside or outside the folds.
- Convergence status of the optimizer was not saved. **Whether any fit failed to converge is not determinable from saved artifacts.**

## 8. Confidence interval method

- **Point estimate:** mean over the 50 CV repeats on the original 278 patients.
- **CI:** a separate procedure. 300 bootstrap replicates, each a patient resample **stratified by label** (32 positives and 246 negatives redrawn in every replicate). In each replicate, one new 5-fold split was drawn and models 1, 3 and 5 were **refitted inside the folds**. The CI is the 2.5th and 97.5th percentiles of the 300 replicate differences.
- Only (5) − (1) and (5) − (3) have a CI. The other incremental comparisons in `stats.json` report a mean and range over repeats only.
- Consequences:
  - The CI mixes sampling variability with split-to-split variability (one split per replicate), while the point estimate averages over 50 splits. The CI need not be centered on the point estimate.
  - Label stratification holds the number of positives fixed, which ignores variation in prevalence.
  - 300 replicates give each percentile bound from about 7–8 order statistics, so the bounds carry Monte Carlo error. That error was not estimated.
  - Every replicate contains both classes by construction, so no replicate had an undefined AUROC. The per-replicate values were not saved, so the bootstrap distribution itself **cannot be inspected from saved artifacts**.
  - The patient-overlap issue in section 4 applies to every replicate.

## 9. Potential sources of optimistic bias, or of bias in the comparison

1. **Development-set reuse.** The same 278 patients were used for PX04 prompt-form selection (frozen rule; ens_embed kept) and for EM6. The "ens_embed" form was fixed in advance, but the selection rule was evaluated on these patients. Nothing here is a held-out estimate.
2. **Prompt selection by model developers.** The CT-CLIP authors chose their prompt on the CT-RATE validation split. The split is COLIPRI's published test set (doc 19 §8–9).
3. **Same-hospital report conventions.** COLIPRI and CT-CLIP were trained on reports from the same hospital whose report text defines the labels. A report-label AUROC favors them over LAA-950. This inflates any "COLIPRI adds to LAA-950" gain relative to an image-based reference.
4. **TR02 exposure.** 246 of 278 development patients are calib400 patients on whom TR02 ran COLIPRI and fitted condition cut-offs on the fit half (118). The EM6 models do not use the TR02 cut-off, so this is exposure of the patients, not direct leakage into these models.
5. **LAA-950 proxy quality.** For 246 of 278 patients, LAA-950 comes from the EM3 sampling proxy: TotalSegmentator fast-mode (3 mm) masks with trachea-only airway exclusion. Noisier LAA-950 would make LAA-950 look weaker and inflate the gain from adding COLIPRI. The full-mode engine was not used for EM6.
6. **No adjustment for multiplicity.** Seven models and six incremental differences were computed, and the two with CIs were chosen when the script was written. None was prespecified in a frozen plan. These gains are outside the EM6b multiplicity family and are unadjusted (doc 19 §9).
7. **Small number of positives.** 32 positives, about 6–7 per test fold. Out-of-fold AUROCs and their differences are unstable, and the intervals are wide.
8. **Bootstrap patient overlap across folds** (section 4), which can make replicate AUROCs optimistic.
9. **Point estimate and CI from different procedures** (section 8).
10. **What the (5) − (1) gain measures.** Because adding LAA-950 to COLIPRI added only 0.007, the +0.142 gain is almost entirely the difference between COLIPRI alone and LAA-950 alone under out-of-fold fitting (0.821 against 0.686). It shows that COLIPRI carries report-label information that LAA-950 does not. It does **not** show that the two are complementary in the sense that both contribute, and it does not show that combining them improves over COLIPRI alone.

## 10. What can and cannot be claimed

| Statement | Status |
|---|---|
| In this development set, adding COLIPRI to LAA-950 improved exploratory out-of-fold report-label AUROC (+0.142, CI 0.049 to 0.254) | supported, exploratory |
| Adding LAA-950 to COLIPRI improved it by +0.007 (CI −0.012 to 0.046) | observed; the interval includes 0 |
| Combining LAA-950 and COLIPRI improves report-label discrimination over COLIPRI alone | **not supported** |
| QCT and COLIPRI provide clinically complementary evidence | not tested; requires independent physician assessment (RQ4) |
| COLIPRI and LAA-950 carry different or potentially complementary signals (low rank correlation, ρ 0.175; different single-score report-label AUROCs) | supported as a description only |

## 11. Items not determinable from saved artifacts

- The exact code version that ran (no script hash in the manifest; only consistent file times).
- Per-replicate bootstrap values, and therefore the shape of the bootstrap distribution and its Monte Carlo error.
- The size and direction of the optimism caused by patient copies across folds in bootstrap replicates.
- Optimizer convergence status for each fit.
- The effect of the later geometry exclusion and of the corrected COLIPRI scale on the out-of-fold gains.
- The direction of any effect of the Cohort A stratified draw on the development-set LAA-950 distribution.

Answering any of these would need a rerun, which is not authorized in Phase 7.
