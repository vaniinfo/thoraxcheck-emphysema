# Manuscript outline (planning draft)

**Working title:** Quantitative CT and Vision-Language Models for Emphysema Assessment: Reconstruction Robustness, Complementary Detection, and Model Limitations

**Status:** planning draft, 2026-12-22. The outline and RQ structure were accepted by the supervisor as a planning draft; Phase 7 corrections applied. Exploratory evidence from one public dataset (the CT-RATE validation split, one hospital). No independent physician assessment, no external validation, and no Cohort C evaluation exist yet.

**Title caveat.** The working title is retained for now. "Robustness" in the title means reconstruction stability under the evaluated conditions only. It must not be read as general model robustness. "Complementary detection" is RQ4, which currently has **no physician evidence**. The existing report-label analyses show only different or potentially complementary signals, not established clinical complementarity. If the physician and evaluation work is not completed, the title should be changed, for example to "…: Reconstruction Sensitivity, Crop-Placement Sensitivity, and Model Limitations".

**Terminology used throughout.** "Report-label discrimination" (AUROC against CT-RATE report-derived labels), never diagnostic accuracy or diagnostic performance. "Reconstruction stability under the evaluated conditions", never general robustness. "Different or potentially complementary signals", never established clinical complementarity.

---

## 1. Section outline

### Abstract
`[PENDING: written last; it must not report any physician, Cohort C or external result that does not exist]`

### 1. Introduction
1. Quantitative CT (QCT) emphysema measures (LAA-950, LAA-910, Perc15) are established research biomarkers [E10, E11, E27, E28]. They depend on reconstruction kernel, slice thickness, noise, inspiration and contrast [E13–E16, E18, E27, E42].
2. Visual Fleischner grading is the clinical reading scheme [E01, E02]. Agreement between visual and quantitative assessment is imperfect, especially for mild disease [E02, E03, E04, E32].
3. CT vision-language models (CT-CLIP, COLIPRI) and generative CT models now produce emphysema scores or answers. Their sensitivity to reconstruction and preprocessing has not been characterized for emphysema. Our searches found no study combining QCT emphysema measures with a vision-language model (01 §4.7; 01b §4f). This is a limit of the search, not a novelty claim.
4. Aims: RQ1–RQ4 (Section 2).

### 2. Methods
See `02_methods_draft.md`. The subsections are: data and cohorts; image QC; segmentation; QCT measures; models, prompts and score units; report-derived labels; Cohort B reconstruction-pair design; coverage audit; D3 preprocessing comparison; generative-model probes; statistics; prespecified versus post hoc analyses; physician pilot design `[PENDING]`; Cohort C and external evaluation `[PENDING]`.

### 3. Results
See `03_results_draft.md`. The order is: cohort flow; report-label discrimination (development set); RQ1; RQ2; RQ3; generative-model findings (negative); geometry exclusions; RQ4 `[PENDING]`.

### 4. Discussion
1. Main observation: reconstruction kernel moves LAA-950 substantially. Under the evaluated conditions, COLIPRI and CT-CLIP margins moved less in development-SD units. This reconstruction stability under the evaluated conditions is not evidence of diagnostic accuracy.
2. Both models are sensitive to crop placement even when the segmented lung is fully inside the input. Individual classifier decisions can change while aggregate AUROC hardly moves.
3. Why report-label AUROC favors models trained on reports from the same hospital (exposure; 02b, 10 #14).
4. What a physician reference is needed for: RQ4 and any statement about diagnostic accuracy or clinical usefulness. The current physician pilot does not provide it (RQ4 section).
5. Practical implication for tool builders: record model-input coverage and preprocessing as part of each score's provenance.

### 5. Limitations
These come from `docs/emphysema/10_limitations.md`, the RQ sections below, and registry entries with status "not supported", "inconclusive" or "pending".

### 6. Data and code availability
`[PENDING: governed by docs/DATA_SHARING_PERMISSIONS.md; aggregate-only; no patient-level derived results without permission]`

---

## 2. Research questions

### RQ1. How do reconstruction differences affect quantitative emphysema measures?

**Scientific motivation.** LAA-950 and Perc15 are used as emphysema extent measures, but public and clinical archives mix kernels and slice geometries. To interpret LAA-950 on such data, we need to know how much a reconstruction change of the same acquisition moves the value, and whether segmentation differences explain the shift.

**Existing evidence (literature; register ids, verification level in the register).**
- Sharp or edge-enhancing kernels raise LAA-950 [E15, E16, E42]. QIBA states that hard kernels raise RA-950 "irrespective of disease severity" [E27].
- The kernel effect shrinks at higher thresholds [E16].
- Deep-learning kernel conversion can reduce the gap; this is experimental [E29, E44–E46].
- **Needs verification before citation:** the abstract-only sources (most of the register; see `verification_level`) and the quotes read through an automated page reader [E01, E28].

**Relevant experiments.**
- EM4 and EM7: 15 sharp/soft pairs (docs 16, 20; `runs/EM4_recon_compare_20261221_151243`, `runs/EM7_recon_robustness_20261221_163645`).
- **EM12, Cohort B (primary):** 60 patient pairs, frozen protocol (doc 24), results in doc 33 (`runs/EM12_cohortB_20261221_220345/stats_quant.json`). Arms A, B and C are own mask, common mask and common region.
- EM5 and EM5b: one minimal-disease case, soft versus sharp (doc 15; single case).
- QIBA conditions check (doc 05b); EM2 technical audit (doc 13).

**Available figures and tables (existing files).**
- `runs/EM12_cohortB_20261221_220345/bland_altman_laa950_arms.png`
- `runs/EM7_recon_robustness_20261221_163645/bland_altman_LAA_950.png`, `bland_altman_LAA_950_log.png`, `bland_altman_LAA_910.png`, `bland_altman_Perc15.png`, `bland_altman_Mean_lung_HU.png`
- Tabulated, no figure yet: the threshold curve from −1000 to −850 HU and the per-lobe differences (`stats_quant.json`, keys `threshold_curve_A` and `lobar_A`). A figure would need to be made from these aggregates.
- The minimal-case views (EM5 and EM5b run folders) contain CT images, and their folder names contain a case identifier. They are local only.

**Limitations.**
- Pair equivalence is "probable", not confirmed: there is no acquisition UID, so it rests on 16 identical metadata fields.
- Only the 22 Siemens pairs share geometry. The 38 Philips pairs mix kernel and slice geometry.
- The "soft" kernels are not on QIBA's smooth-kernel list. Slice thickness is not in the metadata. No pair meets QIBA conditions.
- Masks are TotalSegmentator predictions. 48 of the 60 Cohort B patients are report-negative.
- No physician reference exists, so neither reconstruction can be called "correct".

**Missing evidence.**
- Which reconstruction agrees better with visual grading (needs physician reads).
- Kernel harmonization was not tested.
- No data from other hospitals.

**Conclusions currently supported.**
- In 60 of 60 pairs, LAA-950 was higher on the sharp reconstruction (median +9.06 percentage points).
- The shift persisted with a common mask (arm B) and a common region (arm C). Segmentation differences therefore do not explain it.
- Absolute agreement of LAA-950 across reconstructions was poor: ICC(A,1) 0.12.

**Conclusions not yet supported.**
- That either kernel gives the more valid LAA-950.
- Any correction factor.
- That the effect generalizes to other scanners or protocols.
- That the shift is caused by the kernel alone in the Philips pairs.

---

### RQ2. How stable are vision-language model emphysema signals across paired reconstructions?

**Scientific motivation.** If a model's emphysema score changes with the reconstruction, its outputs from mixed archives are not comparable. Stability is a necessary property, but it is not a sufficient one: a constant score would also be stable.

**Existing evidence (literature).**
- Deep-learning and radiomic features are known to be kernel-sensitive in other tasks [E49–E53, E55].
- We found no published evaluation of the reconstruction-kernel stability of CT vision-language models for emphysema (01b §4d, §4f).
- CT-CLIP's emphysema-specific results in the original paper were **not verified** [E63].

**Relevant experiments.**
- **EM12, Cohort B:** COLIPRI and CT-CLIP margins, the COLIPRI condition classifier (TR02 cut-off), NV-Reason-CT presence (`stats_models.json`). Post hoc by report label: `stats_posthoc_by_label.json` (Phase 5 §2).
- EM7: 15-pair precursor with ICC and a fixed operating point.
- EM17: texture perturbations on 6 pairs (doc 32).
- PX05 and PX08: NV-Reason-CT presence stability and its severity contradictions.

**Available figures and tables.**
- `runs/EM17_texture_20261221/em17_margin_vs_texture.png`
- Tables: doc 33 §§ (margins, ICC, classifier, NV-Reason-CT); `review_packages/emphysema_phase5/results/cohortB_posthoc_by_report_label.json`
- No paired-margin Bland–Altman figure exists for the models. It would need to be made from aggregates or under the sharing policy.

**Limitations.**
- 48 of 60 pairs are report-negative, so agreement is dominated by negatives.
- Only 12 report-positive patients.
- 45 of the 60 patients are development patients that were used in earlier prompt and analysis choices.
- Development-SD units use the development-set spread. They are a scale, not a clinical threshold.
- One classifier cut-off was fitted on report labels.
- The EM17 perturbations are not real kernels.

**Missing evidence.**
- Stability in report-positive patients with adequate numbers.
- Whether the remaining model shifts change physician-relevant decisions.
- Stability for other reconstruction factors (dose, iterative reconstruction, thickness alone).

**Conclusions currently supported.**
- Under the evaluated conditions, COLIPRI and CT-CLIP margins showed smaller reconstruction-related changes than LAA-950 in development-SD units:
  - median absolute change 0.277 (COLIPRI) and 0.124 (CT-CLIP), against a signed LAA-950 shift of 2.76 (log-transformed);
  - ICC(A,1) 0.94 and 0.98.
- COLIPRI still shifted upward on sharp kernels (signed median +0.22 SD; sharp higher in 45 of 60).
- Classifier and NV-Reason-CT presence calls changed in 1 and 4 of 60 pairs, all in report-negative patients.

**Conclusions not yet supported.**
- That the models are robust in general. Only reconstruction stability under the evaluated conditions was examined.
- That their stability reflects correct emphysema assessment.
- That the models are preferable to QCT.
- That CT-CLIP ignores texture.

---

### RQ3. How do anatomical coverage and crop placement affect model predictions?

**Scientific motivation.** COLIPRI and CT-CLIP center-crop a fixed physical field (384 mm and 360 mm). On long scans, the model may see only part of the lung while the score is reported as whole-lung. Fixing coverage by re-centering the crop changes the input in other ways too.

**Existing evidence (literature).** None specific to CT vision-language models was found. Translation sensitivity of convolutional or transformer encoders is a plausible explanation, but it is unverified here and needs a citation. `[CITATION NEEDED: verify before use]`

**Relevant experiments.**
- EM16 coverage audit, 527 scored scans (doc 20 §4.5).
- EM21 coverage audit of the 247 previously unknown scans (doc 39).
- EM18 feasibility, 12 scans (doc 32).
- **D3 / EM24 (primary):** original (A) versus lung-centered (B) input on 277 development scans, frozen protocol (doc 35, result doc 40; `runs/EM24_D3_20261222_022621/stats.json`).
- D4 geometry exclusions (doc 34).

**Available figures and tables.**
- Aggregate tables: `runs/EM24_D3_20261222_022621/stats.json`, `addendum_tr02_by_manufacturer.json`; `runs/EM21_coverage_audit_20261222_021611/summary.json`; `runs/EM16_coverage_audit_20261221_220452/summary.json`.
- The rendered model inputs (7 scans × 2 models) are in `runs/EM24_D3_20261222_022621/local_only/`. They contain CT and stay local unless the lead permits.
- No aggregate figure of the B − A change distribution exists yet.

**Limitations.**
- Only 1 (COLIPRI) and 4 (CT-CLIP) development scans were partially covered under A. They are case descriptions, not estimates.
- Coverage depends on TotalSegmentator masks.
- "Fully covered" is defined relative to the acquired CT volume. It is an engineering QA definition (whole lung and every lobe ≥ 99.9 %), not a clinically validated threshold.
- The development data were used earlier. No multiplicity adjustment was made.
- About 20 subgroup comparisons were made, and 3 of their intervals exclude zero.

**Missing evidence.**
- How placement sensitivity affects decisions against a physician reference.
- Behavior on data from other hospitals.
- The mechanism (padding versus translation).

**Conclusions currently supported.**
- Original preprocessing rarely truncated the lung in this dataset, but when it did, the loss could be severe: the lowest whole-lung coverage was 22.78 % (COLIPRI) and 14.14 % (CT-CLIP).
- Lung-centering restored full coverage in all 277 scans.
- On fully covered scans, moving the crop changed scores by a median absolute 0.173 (COLIPRI) and 0.268 (CT-CLIP) development SD, with no consistent direction.
- Report-label AUROC did not improve (B − A −0.007 and −0.005, CIs spanning zero).
- 10 of 277 classifier calls changed. 9 of the 10 were within 0.012 of the cut-off, and one was 0.090 below it. 6 of the 10 were in the 118-scan threshold-fitting half and 4 among the other 159 scans.

**Conclusions not yet supported.**
- That lung-centered input is better, worse or equivalent.
- That it improves report-label discrimination or diagnostic accuracy.
- Any choice between A and B.
- Any formal comparison of placement sensitivity with reconstruction sensitivity. The two experiments use different cohorts and perturbations, so the comparison is descriptive only.

**Decision already taken (Phase 6).** Original preprocessing is retained, with anatomical coverage flags. No further crop-offset experiments will be run.

---

### RQ4. Do QCT and vision-language model signals provide complementary evidence against independent physician assessments?

**Status: NO PHYSICIAN EVIDENCE EXISTS.** No independent, blinded physician assessment has been collected. The pilot (14 + 2 pages) is technically ready but has not been distributed. Four scans were graded by one physician early in Phase 1 on open, unblinded pages that showed tool answers (doc 09, Phase 1). Those grades are not independent, and they are not a reference standard.

**The current physician pilot cannot answer RQ4.** The pilot analysis plan (`docs/emphysema/44_physician_pilot_analysis_plan_DRAFT.md`, section "Outside this plan") covers inter-reader agreement, form behavior and usability only. It explicitly does not compare physician assessments with report-derived labels, quantitative CT or model outputs. The pilot therefore cannot independently answer RQ4, even after it is completed. RQ4 requires a separate clinical validation study with independent physician reference assessments, its own case selection, blinding, adjudication and sample-size planning (concept protocol: `docs/emphysema/50_clinical_validation_concept.md`; not frozen and not authorized for execution).

**Scientific motivation.** QCT measures low attenuation. Visual reading recognizes patterns, including mild and paraseptal disease that densitometry can miss [E02, E28, E32]. Whether model scores add information beyond QCT can only be judged against an independent reading.

**Existing evidence (literature).**
- Visual–quantitative discordance is common [E03, E04, E32, E33].
- Fusion studies combine image AI with QCT for spirometric or COPD targets, not for visual emphysema grade, and none uses a language model [E68–E72].

**Relevant experiments (report-derived labels only, so these do not answer RQ4).**
- EM6: development-set report-label discrimination (AUROC); incremental out-of-fold report-label AUROC in cross-validated logistic models (doc 19 §5). Cross-validation methodology audit: doc 49.
- EM6b: multiplicity (doc 19 §9).

**Available figures and tables.** `runs/EM6_stats_dev278_20261221_163140/distributions_by_label.png` and `scatter_laa_vs_vlm.png` (the scatter is patient-level and stays internal).

**Limitations.**
- The report-derived labels come from reports of the same hospital whose reports trained the models. This favors the models over QCT.
- 32 positives.
- The EM6 densitometry is a sampling proxy: fast-mode masks with trachea-only airway exclusion for 246 of the 278 patients.
- Cohort A has 33 fit-half patients, which will bias any model-versus-physician result on them.
- The incremental-value analysis reused the development set (also used for PX04 prompt-form selection), was not prespecified, is unadjusted for multiplicity, and its bootstrap CI assigned folds after resampling, so copies of one patient could fall in training and test folds of a replicate (doc 49).

**Missing evidence (all of RQ4).**
- The physician pilot (inter-reader agreement, usability) is **not** RQ4 evidence: its analysis plan makes no comparison with model outputs or QCT (doc 44).
- `[PENDING: separate clinical validation study — independent physician reference assessments; QCT and model comparison with readers; discordance analysis (concept: docs/emphysema/50_clinical_validation_concept.md)]`
- `[PENDING: internal evaluation reserve (Cohort C) with a frozen protocol]`
- `[PENDING: external dataset (e.g., COPDGene) with visual grades, if access is granted]`

**Conclusions currently supported (report-derived labels only).**
- On the development set, report-label discrimination (AUROC) was COLIPRI 0.827, CT-CLIP 0.751 and LAA-950 0.704.
- In exploratory cross-validated logistic models, adding COLIPRI to LAA-950 improved out-of-fold report-label AUROC by 0.142 (95 % CI 0.049 to 0.254). Adding LAA-950 to COLIPRI improved it by 0.007 (95 % CI −0.012 to 0.046) (doc 19 §5; audit doc 49).
- COLIPRI and LAA-950 therefore carry different or potentially complementary signals with respect to report-derived labels.
- These are report-label discrimination results, not diagnostic accuracy.

**Conclusions not yet supported.**
- That combining LAA-950 and COLIPRI improves report-label discrimination over COLIPRI alone. The +0.007 gain has a CI that includes zero.
- Established clinical complementarity, or complementarity against physician assessment.
- Clinical or diagnostic accuracy.
- That any model is superior to QCT. COLIPRI − LAA-950 did not survive multiplicity correction (Bonferroni CI −0.033 to +0.269).

---

## 3. Items to settle before drafting prose
1. Whether to keep the current title, which depends on RQ4 evidence. Retained for now (supervisor, Phase 7). The physician pilot alone cannot provide that evidence.
2. Whether EM18 (12 scans) is reported, or only cited as the feasibility step before D3.
3. Whether the generative-model negative findings (MedGemma, NV-Reason-CT severity) belong in this paper or in a separate short report.
4. Figure permissions: the CT-containing figures need the lead's confirmation before any external use.
