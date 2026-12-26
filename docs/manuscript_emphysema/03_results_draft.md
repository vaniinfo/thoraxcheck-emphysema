# Results (draft, completed experiments only)

**Status:** planning draft accepted by supervisor 2026-12-22; Phase 7 corrections applied. Each number is followed by a `[src: …]` tag naming the artifact it was read from; strip the tags before submission. "doc only" means that the number was taken from a project document and was not re-read from a run artifact for this draft. All results are exploratory. AUROC values measure report-label discrimination (agreement with CT-RATE report-derived labels), not diagnostic accuracy. Reconstruction and preprocessing results describe stability under the evaluated conditions, not general robustness.

Abbreviations used in the tags:
- EM3 = `runs/EM3_cohort_20261221_130429`
- EM6 = `runs/EM6_stats_dev278_20261221_163140/stats.json`
- EM6b = `runs/EM6b_multiplicity_20261221_190409/multiplicity.json`
- EM7 = `runs/EM7_recon_robustness_20261221_163645/stats.json`
- EM12q = `runs/EM12_cohortB_20261221_220345/stats_quant.json`
- EM12m = `runs/EM12_cohortB_20261221_220345/stats_models.json`
- EM12p = `runs/EM12_cohortB_20261221_220345/stats_posthoc_by_label.json`
- EM16 = `runs/EM16_coverage_audit_20261221_220452/summary.json`
- EM21 = `runs/EM21_coverage_audit_20261222_021611/summary.json`
- EM24 = `runs/EM24_D3_20261222_022621/stats.json`
- EM24add = `runs/EM24_D3_20261222_022621/addendum_tr02_by_manufacturer.json`

## 1. Cohorts and data flow

**Development set and physician cohort.** From 398 eligible validation patients, we drew:
- a 60-patient physician characterization cohort (Cohort A);
- a 60-patient reserve;
- a 278-patient development set [src: EM3/selection.json].

A further 70 patients were excluded before the draw [src: EM3/selection.json]. The development set had 32 report-positive patients, a prevalence of 11.5 % [src: EM6 n_positive, prevalence]. After one geometry exclusion, 277 development scans remained for the preprocessing analysis [src: EM24 eligible].

**Cohort B.** All 60 pairs were measured without failure [src: EM12q ok]. The mask mapping passed validation in 59 pairs, which were therefore used in arms B and C [src: EM12q mapping_validated]. 45 of the 60 patients also contributed one scan to the 277-scan development set (local check: EM12 pairs.csv against EM24 results.csv).

**Coverage.** Coverage was first measured for 229 of 527 scored scans [src: EM16 with_masks]. A later audit added 247 more, so 476 of 527 scored scans now have measured coverage. The remaining 51 are reserve scans awaiting approval [src: EM21 scans; doc 39].

**Cohort C.** None of the 726 Cohort C patients has an image on disk, a model prediction or a measurement [src: `runs/EM13_cohortC_exposure_20261221_192410/summary.json`].

## 2. Report-label discrimination on the development set

Report-label discrimination, as AUROC against report-derived labels (n = 278, 32 positive), was:

| Score | AUROC | 95 % CI |
|---|---|---|
| COLIPRI | 0.827 | 0.750–0.895 |
| CT-CLIP | 0.751 | 0.657–0.837 |
| LAA-950 | 0.704 | 0.606–0.790 |
| LAA-910 | 0.660 | 0.554–0.755 |
| Perc15 | 0.619 | 0.503–0.724 |

[src: EM6 single_feature.*]

**Paired differences.**
- COLIPRI − LAA-950: +0.123 (95 % CI 0.009 to 0.234) [src: EM6 paired_auroc_differences]. After post hoc correction for the seven comparisons, the interval included zero (Bonferroni 99.29 % CI −0.033 to 0.269; Holm p = 0.17) [src: EM6b rows[0]].
- COLIPRI − Perc15 was the only comparison that remained below 0.05 after Holm correction (p = 0.020) [src: EM6b rows[3]].
- COLIPRI − CT-CLIP: +0.076 (−0.010 to 0.158) [src: EM6 paired_auroc_differences].
- CT-CLIP − LAA-950: +0.047 (−0.081 to 0.179) [src: EM6 paired_auroc_differences].

**Correlation and incremental report-label discrimination.** The model scores were only weakly rank-correlated with LAA-950: Spearman ρ 0.175 for COLIPRI and 0.049 for CT-CLIP [src: EM6 spearman.all]. In exploratory cross-validated logistic models (50 repeats of stratified 5-fold cross-validation; out-of-fold report-label AUROC):
- adding COLIPRI to LAA-950 improved the out-of-fold report-label AUROC by 0.142 (95 % bootstrap CI 0.049 to 0.254), with a gain in 50 of 50 repeats;
- adding LAA-950 to COLIPRI improved it by 0.007 (95 % bootstrap CI −0.012 to 0.046), with a gain in 45 of 50 repeats [src: EM6 incremental_value].

These results indicate different or potentially complementary signals with respect to report-derived labels. **They do not establish that combining the two approaches improves report-label discrimination over COLIPRI alone**: the +0.142 gain mostly reflects the higher report-label discrimination of COLIPRI itself (out-of-fold 0.821 against 0.686 for LAA-950 alone) [src: EM6 incremental_value], and the gain from adding LAA-950 to COLIPRI has an interval that includes zero. The analysis reused the development set, was not prespecified or multiplicity-adjusted, and has the methodological limitations documented in the cross-validation audit (doc 49), including patient copies across folds within bootstrap replicates.

**Kernel subsets.**

| Subset | n (positive) | LAA-950 | COLIPRI | CT-CLIP |
|---|---|---|---|---|
| Soft kernel | 239 (28) | 0.755 | 0.843 | 0.744 |
| Sharp kernel | 39 (4) | 0.593 | 0.714 | 0.836 |

[src: EM6 subsets]

With 4 positives, the sharp-kernel AUROCs are not interpretable.

**Subtype prompts.** These gave no usable subtype signal. The development set contained no report mention of centrilobular or panlobular emphysema [src: EM6 subtype_reference]. Subtype scores correlated with the presence score at ρ 0.83–0.90 (COLIPRI) and 0.97–0.99 (CT-CLIP) [src: EM6 subtype_prompts.*.presence_vs_subtype_spearman].

**Geometry exclusion.** Removing the excluded development scan changed these AUROCs by at most 0.0005; for example, COLIPRI 0.8267 to 0.8270 and CT-CLIP 0.7506 to 0.7501 [src: EM24 invalid_mask_sensitivity; doc 34].

## 3. RQ1: reconstruction effect on quantitative measures

### Precursor: 15 pairs (EM7)

LAA-950 was higher on the sharp reconstruction in 15 of 15 pairs, with a median difference of +8.58 percentage points (95 % CI 4.51 to 10.86) [src: EM7 quantitative.paired.LAA-950].

### Cohort B: 60 pairs (frozen protocol)

**Arm A (each reconstruction's own mask).**

| Measure | Median sharp − soft (95 % CI) | Sharp higher | Other |
|---|---|---|---|
| LAA-950 | +9.06 points (6.65 to 11.12) | 60 of 60 | Bland–Altman bias 9.87, limits −4.38 to 24.11 |
| LAA-910 | +14.32 points (11.36 to 17.14) | 59 of 60 | |
| Perc15 | −45 HU (−47 to −42) | 0 of 60 | |
| LAV-950 | +329 mL | | |
| Mean lung attenuation | −2.1 HU | | |

[src: EM12q arms.A.all.*]

**Arms B and C.** The LAA-950 shift persisted when the lung region was held fixed:
- arm B (common mask): +9.05 points (6.90 to 11.05), 59 of 59;
- arm C (common region): +9.07 points (6.90 to 11.15), 59 of 59 [src: EM12q arms.B/C.all.laa950].

Lung volume differed by a median of +5.8 mL in arm A and 0.0 mL in arm B [src: EM12q arms.A/B.all.volume_ml].

**Strata.**
- Siemens pairs with shared geometry (n = 22): +9.65 points (6.65 to 15.95), 22 of 22.
- Philips pairs, which differ in kernel and slice geometry (n = 38): +7.45 points (4.90 to 10.86), 38 of 38 [src: EM12q arms.A.<stratum>.laa950].

**Standardized scale.** On the log-standardized scale, the median sharp − soft LAA-950 change was 2.76 development SD (2.58 to 3.12) [src: EM12m laa950_standardised.strata.all]. Agreement between reconstructions:
- absolute agreement was poor: ICC(A,1) 0.12 overall, 0.21 in Siemens pairs and 0.08 in Philips pairs;
- rank association was moderate: Spearman 0.79 [src: EM12m laa950_standardised.strata].

**Threshold curve.** At −950 HU, the median share of lung below threshold was 9.11 % (sharp) against 0.09 % (soft). At −910 HU it was 18.87 % against 2.25 %, and at −850 HU 44.62 % against 34.23 % [src: EM12q threshold_curve_A].

**By lobe.** The difference was positive in every lobe of every pair, with lobe medians from +6.16 (left lower) to +11.40 points (right middle) [src: EM12q lobar_A].

**Noise.** Image noise was higher on the sharp reconstruction in 60 of 60 pairs (median +66 HU) [src: EM12q factors.noise].

**Minimal-disease case.** One development case had a single-reader "minimal" grade. Its whole-lung LAA-950 was 0.015 % on the soft reconstruction and 16.7 % on the sharp reconstruction of the probable same acquisition. The rise was spread evenly over all lobes, so the sharp value does not locate disease [src: doc 15 §8; doc only].

## 4. RQ2: stability of vision-language model signals across reconstructions (under the evaluated conditions)

**Margin change, sharp − soft (Cohort B, 60 pairs; development-SD units).**

| Model | Signed median (95 % CI) | Median absolute change (95 % CI) | Sharp higher | Spearman | ICC(A,1) |
|---|---|---|---|---|---|
| COLIPRI | +0.218 (0.107 to 0.312) | 0.277 (0.198 to 0.404) | 45 of 60 | 0.961 | 0.937 |
| CT-CLIP | +0.013 (−0.038 to 0.063) | 0.124 (0.080 to 0.173) | 32 of 60* | 0.978 | 0.976 |

[src: EM12m models.*.strata.all; median-absolute CIs from EM12p groups.all]

\*32 of 60 on unrounded margins; 31 of 60 on values rounded to 3 decimals.

**Provenance of the median absolute changes.**
- The values 0.277 and 0.124 are the medians over 60 patient pairs of |sharp − soft| margin, divided by the development-SD computed in the same run from 278 development scans: 0.180386 and 0.260942 [src: EM12m dev_margin_sd].
- These SDs are population SDs (ddof 0). The D3 constants (0.1807, 0.2614) are sample SDs (ddof 1). The difference is about 0.2 % and does not change any rounded value.

**Strata.**
- Siemens kernel-only pairs (n = 22): COLIPRI +0.107 signed and 0.219 absolute; CT-CLIP +0.037 and 0.080.
- Philips pairs (n = 38): COLIPRI +0.299 and 0.354; CT-CLIP −0.007 and 0.155 [src: EM12m strata].

**Decisions.**
- The COLIPRI condition classifier gave the same call on both reconstructions in 59 of 60 pairs [src: EM12m colipri_condition_classifier].
- NV-Reason-CT presence was the same in 56 of 60 pairs: 3 changed from present (sharp) to absent (soft) and 1 the other way [src: EM12m nvreason_presence].
- Every reconstruction-dependent change in either output occurred in a report-negative patient (post hoc) [src: EM12p groups].
- NV-Reason-CT's severity answer contradicted its own presence answer in 46 (sharp) and 48 (soft) of 60 scans [src: EM12m nvreason_presence.per_reconstruction].

**By report label (post hoc, descriptive).**
- In report-negative patients, the COLIPRI shift was +0.277 (0.175 to 0.484), with the sharp reconstruction higher in 40 of 48.
- In report-positive patients it was −0.016 (−0.258 to 0.128), sharp higher in 5 of 12 [src: EM12p groups].
- With 12 report-positive patients, a single patient can move the median.

Report-label AUROC per reconstruction was descriptive only (12 positives): COLIPRI 0.898 on sharp and 0.932 on soft; CT-CLIP 0.875 and 0.877 [src: EM12m report_label_auroc_descriptive].

**Texture perturbations (EM17, 6 pairs).**
- COLIPRI margins rose with unsharp-masking strength: median +0.09, +0.22 and +0.57 development SD. They did not rise consistently with added noise.
- CT-CLIP median changes stayed within ±0.16 SD [src: `runs/EM17_texture_20261221/results.csv`, recomputed medians; doc 32].
- This does not show that CT-CLIP ignores texture.

## 5. RQ3: anatomical coverage and crop placement

### Coverage under original preprocessing

**Phase 4 audit.** The audit covered 229 scored scans with masks, 227 of them with reliable masks. COLIPRI and CT-CLIP inputs were each partially covered on 3 scans, and NV-Reason-CT inputs on 1 [src: EM16 models.*.status_counts]. The lowest whole-lung coverage was 22.78 % for COLIPRI, 14.14 % for CT-CLIP and 94.72 % for NV-Reason-CT, whose input is cropped around the lung [src: EM16 whole_lung_pct_reliable_masks].

**Audit of the 247 previously unknown scans.**
- All 247 were segmented with no unreliable mask.
- COLIPRI: 247 fully covered.
- CT-CLIP: 244 fully covered and 3 near complete.
- 0 partially covered [src: EM21].
- Two scans showed acquisition truncation: lung reached the edge of the acquired volume [src: EM21].

"Fully covered" refers to the segmented lung within the acquired CT volume, at a 99.9 % engineering QA threshold. It does not mean that the whole anatomical lung was imaged.

### D3: original (A) versus lung-centered (B) input, 277 development scans

**Completeness.** All 277 scans were paired for both models, with 0 encode failures. Arm A reproduced the stored PX04 margins within 2 × 10⁻⁷ [src: EM24 models.*.n_paired, failures, identity_A_vs_PX04].

**Coverage.** Under A, 1 COLIPRI and 4 CT-CLIP inputs were partially covered (lowest whole-lung coverage 22.78 % and 14.14 %). Under B there were none, and every lobe was at 100 % in every scan [src: EM24 coverage]. Three of the four CT-CLIP cases had less than 0.3 % of one lobe outside the input (lowest lobe 99.70–99.89 %) [src: EM24 partially_covered_under_A].

**Score change, B − A (development SD).**

| Model | Group | n | Signed median (95 % CI) | Median absolute (95 % CI) |
|---|---|---|---|---|
| COLIPRI | all | 277 | −0.005 (−0.032 to 0.042) | 0.174 (0.160 to 0.199) |
| COLIPRI | fully covered | 276 | −0.006 (−0.031 to 0.042) | 0.173 (0.159 to 0.199) |
| CT-CLIP | all | 277 | +0.018 (−0.021 to 0.062) | 0.272 (0.211 to 0.314) |
| CT-CLIP | fully covered | 273 | +0.018 (−0.021 to 0.062) | 0.268 (0.207 to 0.311) |

[src: EM24 models.*.change]

The partially covered scans are case descriptions only:
- The scan with major lung loss rose under B in both models: +0.41 (COLIPRI) and +1.17 (CT-CLIP) SD.
- CT-CLIP's three near-complete scans changed by +0.49, −0.87 and −0.17 SD (one up, two down). All three are within the range seen on fully covered scans [src: EM24 partially_covered_under_A].

**Margin sign.** The sign is descriptive only; it is not a validated threshold. Sign agreement between arms (A+B+ / A+B− / A−B+ / A−B−) was 225 / 11 / 8 / 33 for COLIPRI and 96 / 14 / 14 / 153 for CT-CLIP [src: EM24 margin_sign_table].

**Report-label AUROC.**
- COLIPRI: 0.827 (0.747–0.898) under A and 0.820 (0.739–0.890) under B; B − A −0.007 (−0.031 to 0.020).
- CT-CLIP: 0.750 (0.651–0.839) and 0.745 (0.644–0.833); B − A −0.005 (−0.035 to 0.026) [src: EM24 models.*.auroc.all].

Lung-centered input therefore did not improve report-label AUROC.

**Classifier decisions at the existing cut-off (p ≥ 0.9890375).**
- 10 of 277 calls changed: 5 from present to absent and 5 from absent to present [src: EM24 tr02_classifier.all].
- One change was in a report-positive scan (present to absent). The other 9 were in report-negative scans [src: EM24 tr02_classifier.report_positive/negative].
- Distance from the cut-off: nine of the ten had an arm-A probability within 0.012 of the cut-off. One was 0.090 below it [src: EM24 tr02_classifier.changed, |A_tr02_p − cut_off|].
- Fit half: six of the ten were in the 118-scan threshold-fitting half, including the report-positive change. Four were among the other 159 scans (2 in each direction) [src: EM24 tr02_classifier.changed.tr02_fit_half; excluding_tr02_fit_half].

**By reconstruction.**
- By kernel: 0 of 39 sharp and 10 of 238 soft scans changed [src: EM24 tr02_classifier.kernel_*].
- By manufacturer: 6 of 171 Philips, 4 of 71 Siemens and 0 of 35 other [src: EM24add; computed after the analysis stage].

**Subgroups.** Among about 20 unadjusted subgroup comparisons, three intervals excluded zero. All are observations, not findings:
- COLIPRI signed change in sharp-kernel scans: −0.051 (−0.177 to −0.009);
- CT-CLIP signed change in Siemens scans: +0.136 (0.066 to 0.235);
- COLIPRI ΔAUROC in Siemens scans: −0.047 (−0.108 to −0.002) [src: EM24 change.kernel_sharp, change.siemens, auroc.siemens].

**Earlier feasibility (EM18, 12 scans).** A lung-fit input that changed the voxel size shifted CT-CLIP upward on all 10 fully covered scans, by a median of +0.65 SD. It was therefore not taken forward [src: doc 32; consistent with `runs/EM18_preproc_feasibility_20261221/results.csv`].

### Descriptive side-by-side: placement versus reconstruction

On fully covered development scans, the median absolute change from crop placement was 0.173 (COLIPRI) and 0.268 (CT-CLIP) SD [src: EM24]. In Cohort B, the median absolute change between reconstructions was 0.277 and 0.124 SD [src: EM12m].

These figures come from different experiments:
- different cohorts: 276 or 273 development scans against 60 patient pairs, of which 45 overlap with the development set;
- different perturbations;
- different label mixes.

They are placed side by side for orientation only. No ratio between them is a tested quantity.

## 6. Generative-model findings (negative)

- **MedGemma 1.5 4B** answered "present" to direct presence questions regardless of image content. Its answer followed the question wording, and all-black images received the same answers as real scans in 12 of 12 cases. Under a frozen rule, it was removed from active emphysema assessment [src: docs/prompt_tests/PX07 RESULT §2; doc 27; doc only].
- **MedGemma slice selection.** Evidence-guided slice selection did not change any presence answer: all 144 answers were "present" [src: docs/prompt_tests/PX06 RESULT §1; doc only].
- **NV-Reason-CT structured output.** NV-Reason-CT did not follow the structured output format in any of 42 responses. Its severity grade was "mild" in 38 of 42, including 34 scans where its presence answer was "no" [src: docs/prompt_tests/PX08 RESULT; doc only]. Severity and subtype outputs are excluded from all physician-facing views.

## 7. RQ4: complementary evidence against independent physician assessment (not yet studied)

**The current physician pilot cannot answer RQ4.** Its analysis plan (doc 44) covers inter-reader agreement, reading time and usability only, and makes no comparison of physician assessments with report-derived labels, QCT or model outputs. RQ4 requires a separate clinical validation study (concept: `docs/emphysema/50_clinical_validation_concept.md`; not frozen, not authorized).

`[PENDING: physician pilot — inter-reader agreement (reader 1, reader 2), reading time, usability; not yet distributed; not RQ4 evidence]`

`[PENDING: separate clinical validation study — agreement of LAA-950, COLIPRI, CT-CLIP and NV-Reason-CT presence with independent blinded physician reference assessments; discordance analysis; results shown separately for fit-half, confirm-half and other patients]`

`[PENDING: Cohort C internal evaluation — report-label AUROC with CI and sensitivity and specificity against report-derived labels at the frozen cut-off, if approved]`

`[PENDING: external validation (e.g., COPDGene), if access is granted]`

No physician, Cohort C or external result exists. Section 2 reports report-label discrimination only.
