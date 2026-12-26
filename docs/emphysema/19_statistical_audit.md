# EM6: statistical audit of the Phase 2 presence predictions (2026-12-21)

**Status:** EXPLORATORY. The task is predicting the CT-RATE report-derived label on the 278-patient development set (32 report-positive).
- This is **not clinical diagnostic performance** and not a prespecified test. Every p-value below is exploratory.
- No physician reference is involved.

**Run:** `runs/EM6_stats_dev278_20261221_163140`
- Files: `stats.json`, `per_patient.csv`, `distributions_by_label.png`, `scatter_laa_vs_vlm.png`, and `run_manifest.json` (input sha256, seed 20261221).
- Script: `scripts/emphysema_stats.py`.

**Inputs:**
- Scores: the saved PX04 scores (ens_embed "emphysema") and the EM3 sampling-proxy densitometry. Nothing was re-run.
- Missing: no feature has missing values; all 278 patients are complete.
- Exclusions: those that defined the development set are listed in EM3 `excluded.csv` (doc 14).

## 1. Each score alone

**Prevalence:** 32 / 278 = 11.5 %. This is also the baseline PR-AUC, the value a score with no information would get.

| Score | AUROC | 95 % CI (bootstrap) | 95 % CI (DeLong) | PR-AUC (avg. precision) | 95 % CI |
|---|---|---|---|---|---|
| COLIPRI | 0.827 | 0.750–0.895 | 0.750–0.903 | 0.458 | 0.313–0.626 |
| CT-CLIP | 0.751 | 0.657–0.837 | 0.658–0.843 | 0.325 | 0.219–0.477 |
| LAA-950 | 0.704 | 0.606–0.790 | 0.608–0.799 | 0.212 | 0.157–0.301 |
| LAA-910 | 0.660 | 0.554–0.755 | 0.557–0.764 | 0.206 | 0.145–0.326 |
| Perc15 (lower = more) | 0.619 | 0.503–0.724 | 0.505–0.732 | 0.187 | 0.135–0.309 |

**Method:** bootstrap = 2000 patient resamples, stratified by label, seed 20261221. The AUROCs reproduce the PX04 values (0.827 / 0.751 / 0.704).

## 2. Paired differences (same 278 patients)

| Difference | AUROC diff | 95 % CI (paired bootstrap) | DeLong p (exploratory) |
|---|---|---|---|
| COLIPRI − LAA-950 | +0.123 | +0.009 to +0.234 | 0.033 |
| CT-CLIP − LAA-950 | +0.047 | −0.081 to +0.179 | 0.49 |
| COLIPRI − CT-CLIP | +0.076 | −0.010 to +0.158 | 0.09 |
| COLIPRI − Perc15 | +0.208 | +0.073 to +0.340 | 0.003 |
| CT-CLIP − Perc15 | +0.132 | −0.026 to +0.293 | 0.11 |
| LAA-950 − Perc15 | +0.085 | +0.016 to +0.159 | 0.019 |
| LAA-950 − LAA-910 | +0.043 | −0.005 to +0.093 | 0.07 |

**COLIPRI vs LAA-950.** The interval for COLIPRI − LAA-950 excludes 0, but its lower end is close to 0 (+0.009). It is one of
seven unadjusted comparisons on an exploratory set, so it is **not** evidence that COLIPRI is superior to quantitative CT.
The reference is report text from the same hospital whose reports trained COLIPRI (section 6).

**CT-CLIP vs LAA-950.** No difference can be shown.

## 3. Score distributions by report label (median, IQR)

| Score | Report-positive (32) | Report-negative (246) |
|---|---|---|
| LAA-950 % | 0.63 (0.21–1.92) | 0.09 (0.03–0.47) |
| LAA-910 % | 8.7 (2.2–17.5) | 2.0 (0.24–7.3) |
| Perc15 HU | −896 (−913 to −851) | −874 (−898 to −836) |
| COLIPRI | 0.5066 (0.5048–0.5087); package convention: median 0.995 | 0.5030 (0.5007–0.5046); package convention: median 0.918 |
| CT-CLIP | 0.62 (0.49–0.71) | 0.39 (0.29–0.57) |

**The overlap is large for every score.**
- Many report-negative scans have higher LAA-950 than most report-positive scans (figure `distributions_by_label.png`).
- COLIPRI's stored range is narrow (about 0.495–0.513). **This was a scaling error in our script, found by EM7:** it multiplied
  the margin by the temperature, while the COLIPRI package divides by it. Corrected scores (run
  `runs/PX04_colipri_emphysema_rescored_20261221_165222`) span 0.017–1.000. Every AUROC, CI, PR-AUC, correlation and paired
  difference in this document uses ens_embed, which is a monotone transform of the margin, so they are unchanged (Spearman ρ
  old vs new = 1.000). The out-of-fold logistic models standardise the features; on the old scale the score is almost linear in
  the margin, so those models used the margin in effect; they were not re-run on the saturating corrected scale. Scores are
  uncalibrated similarities, not probabilities, on either scale.

## 4. Do the image models and densitometry measure the same thing? (Spearman ρ)

| Pair | All | Report + | Report − |
|---|---|---|---|
| COLIPRI ~ LAA-950 | 0.18 | 0.09 | 0.09 |
| CT-CLIP ~ LAA-950 | 0.05 | 0.02 | −0.02 |
| COLIPRI ~ CT-CLIP | 0.53 | 0.18 | 0.49 |
| LAA-950 ~ LAA-910 | 0.87 | 0.80 | 0.87 |
| LAA-950 ~ Perc15 (negated) | 0.71 | 0.75 | 0.69 |

**The CLIP scores are almost unrelated to LAA-950** (ρ ≤ 0.18). Whatever separates report-positive scans in the CLIP
models is not the share of lung below −950 HU.

## 5. Does COLIPRI add information beyond LAA-950 in this data?

**Method:**
- Model: L2 logistic regression with C = 1.0 fixed in advance (no tuning) and features standardised inside each training fold; LAA-950 enters as log(1 + %).
- Evaluation: repeated stratified 5-fold cross-validation (50 repeats), scored by out-of-fold AUROC.
- Differences: computed within the same folds.
- CI: 300 patient bootstrap resamples, with the models refitted inside each.
- Size: with 32 positives this is a small, simple check, not a fusion model.

| Model | Out-of-fold AUROC, mean (range over 50 repeats) |
|---|---|
| 1 LAA-950 | 0.686 (0.651–0.711) |
| 2 Perc15 | 0.595 (0.558–0.619) |
| 3 COLIPRI | 0.821 (0.812–0.826) |
| 4 CT-CLIP | 0.740 (0.720–0.750) |
| 5 LAA-950 + COLIPRI | 0.828 (0.810–0.838) |
| 6 LAA-950 + CT-CLIP | 0.755 (0.732–0.768) |
| 7 LAA-950 + COLIPRI + CT-CLIP | 0.830 (0.810–0.842) |

| Comparison (same folds) | Mean gain | 95 % CI (bootstrap, refitted) | Repeats with a gain |
|---|---|---|---|
| (5) − (1): adding COLIPRI to LAA-950 | +0.142 | +0.049 to +0.254 | 50/50 |
| (5) − (3): adding LAA-950 to COLIPRI | +0.007 | −0.012 to +0.046 | 45/50 |
| (6) − (1): adding CT-CLIP to LAA-950 | +0.069 | — | 50/50 |
| (7) − (3): adding LAA-950 and CT-CLIP to COLIPRI | +0.009 | — | 44/50 |

**Answer, in this data and against report labels:**
- **COLIPRI adds information beyond LAA-950.** Adding it raises the out-of-fold AUROC by about 0.14, and the interval excludes 0.
- **LAA-950 adds little or nothing measurable beyond COLIPRI** (+0.007; the interval includes 0).

Single-feature out-of-fold values are slightly below the raw AUROCs in section 1, because scores from different folds are pooled.

**Descriptive coefficients for model 7 on all data** (standardised): COLIPRI 1.08, CT-CLIP 0.44, LAA-950 0.27.

These results say nothing about physician-confirmed emphysema. The report label may itself follow what the CLIP models
learned from the same hospital's reports (section 6).

## 6. Subsets (the sampling proxy mixes segmentation modes)

| Subset | n (positive) | LAA-950 | Perc15 | COLIPRI | CT-CLIP |
|---|---|---|---|---|---|
| Soft kernel | 239 (28) | 0.755 | 0.634 | 0.843 | 0.744 |
| Sharp kernel | 39 (4) | 0.593 | 0.525 | 0.714 | 0.836 |
| calib400, fast-mode masks | 246 (31) | 0.701 | 0.618 | 0.827 | 0.740 |
| Local, full-mode masks | 32 (1) | not computed (1 positive) | | | |

- **Sharp kernel:** only 4 positives, so these values are anecdotal.
- **Mask modes:** almost all development patients use the fast-mode proxy. The two mask modes cannot be compared.

## 7. Subtype and distribution prompts (brief section 14)

There are **no subtype reference labels**. Report mentions in development are: centrilobular 0, paraseptal 5, panlobular 0,
bullous 1, upper predominance 8, lower predominance 2. **No subtype accuracy is reported.**

| Measure | COLIPRI | CT-CLIP |
|---|---|---|
| Spearman, presence ~ subtype (CLE, PSE, PLE, bullous) | 0.83–0.90 | 0.97–0.99 |
| Spearman, presence ~ upper / lower predominance | 0.63 / 0.65 | 0.81 / 0.79 |
| Spearman, among the 4 subtype scores | 0.91–0.97 | 0.95–0.99 |
| Rank variation left after removing presence (residual SD / SD) | 0.43–0.56 | 0.13–0.26 |
| Prompt-variant stability within a subtype (Spearman between pairs) | 0.74–0.995 | 0.76–0.95 |
| Prompt-variant stability, lower predominance | −0.31 to 0.95 | −0.81 to 0.86 |
| Largest of CLE / PSE / PLE scores (ens_embed): count of scans | CLE 235, PLE 40, PSE 3 | PSE 136, PLE 85, CLE 57 |
| Scans whose largest subtype changes with a single prompt variant | 8–13 % | 23–40 % |

**Result (negative):**
- **CT-CLIP:** its subtype scores are almost the same ranking as its presence score. After removing a straight-line fit on the presence rank, only 13–26 % of the rank spread (SD) is left.
- **COLIPRI:** its subtype scores keep more independent variation (43–56 % of the rank SD left). Without reference labels there is no way to tell whether that variation is subtype information or noise.
- **Largest subtype score:** for any scan it depends on the model and, for CT-CLIP, on the prompt wording. The two models disagree on which subtype is commonest. Raw scores of different prompts are not on a common scale.
- **Lower-predominance prompts:** one variant gives an inverted ranking in both models.

**Zero-shot subtype classification is uninformative on this data.** It should not be used until physician subtype labels exist.

## 8. Caveats

1. The reference labels are report-derived. CT-CLIP, COLIPRI and NV-Reason-CT were trained on reports from the same hospital (CT-RATE training split), so a report-label AUROC favours them.
2. The CT-CLIP authors chose their prompt on this validation split (Fig 4b).
3. The densitometry values are the EM3 sampling proxy: fast-mode masks with trachea-only airway exclusion for 246 of 278 patients. The full-mode EM1 engine would give somewhat different values.
4. With 32 positives, every interval is wide, and the seven paired comparisons are not adjusted for multiplicity.
5. The development set was used for PX04 prompt selection (frozen rule; ens_embed kept). These numbers are not a held-out estimate.

## 9. Multiplicity audit (Phase 4 brief section 14, 2026-12-21)

**Run:** `runs/EM6b_multiplicity_20261221_190409`
- Script: `scripts/emphysema_stats_multiplicity.py`.
- It reproduces EM6's bootstrap draw for draw. All 7 unadjusted intervals and DeLong p-values equal the stored EM6 values.

**Prespecified or exploratory:**
- None of the seven comparisons was prespecified. The PX04 plan fixed only the per-target AUROC, its bootstrap and the prompt-form rule (ens_embed primary).
- The seven pairs were chosen when EM6 was written, as the comparisons the Phase 3 brief asked about. No document fixed them before the run, and there is no primary endpoint.
- They are treated as one exploratory family of 7. The primary endpoint is not redefined after seeing results.

| Comparison | AUROC diff | 95 % CI, unadjusted | 99.29 % CI (Bonferroni, 7) | DeLong p | Holm p | BH (FDR) p |
|---|---|---|---|---|---|---|
| COLIPRI − LAA-950 | +0.123 | +0.009 to +0.234 | −0.033 to +0.269 | 0.033 | 0.17 | 0.078 |
| CT-CLIP − LAA-950 | +0.047 | −0.081 to +0.179 | −0.123 to +0.228 | 0.49 | 0.49 | 0.49 |
| COLIPRI − CT-CLIP | +0.076 | −0.010 to +0.158 | −0.042 to +0.194 | 0.091 | 0.30 | 0.13 |
| COLIPRI − Perc15 | +0.208 | +0.073 to +0.340 | +0.025 to +0.384 | 0.003 | 0.020 | 0.020 |
| CT-CLIP − Perc15 | +0.132 | −0.026 to +0.293 | −0.069 to +0.348 | 0.11 | 0.30 | 0.13 |
| LAA-950 − Perc15 | +0.085 | +0.016 to +0.159 | +0.001 to +0.187 | 0.019 | 0.11 | 0.065 |
| LAA-950 − LAA-910 | +0.043 | −0.005 to +0.093 | −0.022 to +0.108 | 0.075 | 0.30 | 0.13 |

**Consequences of correction:**
- **COLIPRI − LAA-950.** The unadjusted interval's lower bound of +0.009 is kept as the recorded observation. After a family-wise correction the interval includes 0 (Bonferroni −0.033 to +0.269; Holm p 0.17). There is no evidence, adjusted or not, for a claim that COLIPRI is superior to LAA-950.
- **COLIPRI − Perc15** is the only comparison that stays below 0.05 with Holm or Bonferroni. Perc15 is the weakest score here (AUROC 0.62). This is not a primary comparison and is not a superiority claim either.
- **LAA-950 − Perc15:** the Bonferroni bootstrap interval only just excludes 0 (+0.001), but the Holm-adjusted DeLong p is 0.11. The two methods disagree at the boundary, so we read it as not shown.
- **Not in this family:** the out-of-fold gain from adding COLIPRI to LAA-950 (section 5, +0.142, 95 % CI +0.049 to +0.254) is a separate exploratory analysis, not adjusted. It answers RQ1 ("complementary information") only against report labels.

**Limits that no correction removes:**
1. **Report-derived reference.** Labels come from a text classifier on report text, not images. Readers' reporting conventions (e.g. not mentioning minimal emphysema) shape them.
2. **Published evaluation on CT-RATE.** The validation split is COLIPRI's published test set, and CT-CLIP chose its prompt on it (06b).
3. **Shared reporting conventions.** CT-CLIP, COLIPRI and NV-Reason-CT learned from reports of the same hospital. A report-label AUROC rewards learning those conventions, which is not the same as seeing emphysema.
4. **Training-data dependencies.** Patient-level independence rests on author statements (06b).
5. **Small positive sample.** 32 positives, so every interval is wide.
6. **Development-cohort exposure.** The same 278 patients were used for PX04 prompt selection and for EM6. Nothing here is a held-out estimate.
