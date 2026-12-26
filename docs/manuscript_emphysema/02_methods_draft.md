# Methods (draft, completed experiments only)

**Status:** planning draft accepted by supervisor 2026-12-22; Phase 7 corrections applied. The source documents are in `docs/emphysema/` and are cited by number. Placeholders mark work that has not been done.

## Study design

This is a retrospective, exploratory analysis of public chest CT. No model was trained or fine-tuned. All model outputs are from pretrained weights used for inference only. No analysis in this report was designed or powered as a confirmatory test.

## Data source and reference labels

We used the validation split of CT-RATE, which contains chest CT volumes from a single hospital, distributed as NIfTI with metadata. The emphysema label for each volume is the dataset's report-derived label: a RadBERT-based text classifier applied to the radiology report. We use this label as a *report-derived label* and not as a reference standard. A report-negative scan may still contain emphysema that was not mentioned. CT-CLIP and COLIPRI were trained on the CT-RATE training split from the same hospital. The CT-RATE validation split is COLIPRI's published test set and was used by the CT-CLIP authors for prompt selection (docs 10 #14, 37). It is therefore not unseen by the model developers.

## Cohorts

| Cohort | Definition | Size | Source |
|---|---|---|---|
| Development set | One scan per patient, drawn from an eligible pool of 398 patients after the physician cohort and a reserve were set aside. Used for all analysis and prompt choices | 278 patients (32 report-positive); 277 after one geometry exclusion | doc 14; `runs/EM3_cohort_20261221_130429` |
| Cohort A | Physician characterization cohort, enriched: 12 per stratum of report label × quantitative proxy tertile, plus 12 random | 60 patients (55 soft, 5 sharp kernel) | docs 14, 21 |
| Reserve | Held back at sampling | 60 patients | doc 14 |
| Cohort B | Patients with a soft and a confirmed sharp reconstruction of one probable acquisition | 60 patient pairs (12 report-positive). 45 of the 60 are development patients | docs 24, 33 |
| Cohort C pool | Validation patients never imaged in this project | 726, including a 184-patient candidate internal evaluation reserve | docs 21, 26, 37 |

The sampling for Cohort A and the development set used report labels and a quantitative proxy only. No model output was read (`selection.json`). The Cohort B sample was fixed from metadata before any new pair was downloaded, measured or scored (doc 24 §1). Cohort C has not been downloaded, scored or measured. `[PENDING: Cohort C evaluation under a frozen protocol, if approved]`

## Image quality control

For each scan:
- **Intensity.** CT values were converted to Hounsfield units (HU) with the metadata rescale slope and intercept. HU validity was verified per scan, and display-scaled volumes were excluded.
- **Laterality.** Left and right were verified from anatomy (`anatomy_contrast_check.py`). A failed check excluded the scan; it was never corrected.
- **Contrast.** Aortic attenuation was recorded.
- **Integrity.** File hashes were recorded at QC and re-checked before measurement.
- **Kernel class.** Kernels were classified as soft (B, A, Br36d, Br40f, Br44f, SB, SA) or confirmed sharp (YA, YB, Bl56f, Bl57d, Br60f, Bl64f). Kernels outside both lists were analyzed separately as "uncertain".
- **Slice thickness.** It is not in the metadata. Where possible it was inferred from the series description and marked as inferred.

**Geometry exclusions (D4).** Scans were excluded only on label-independent geometry evidence (doc 34). Two scans met this rule:
- one volume holds two stacked acquisitions;
- one volume has anatomical proportions about twice the range of 8 reference scans at its header spacing.

## Segmentation

TotalSegmentator produced lobe masks, an airway mask (lung_vessels task) and mediastinal organ masks on each scan's own grid. Masks whose shape or affine differed from the CT were refused, never resampled.

A label-independent mask reliability screen flagged a mask if any of the following held:
- two lung components more than 50 mm apart;
- head-to-foot extent above 400 mm;
- volume outside 1–10 L;
- a missing lobe.

All masks are model predictions. No reader checked them.

## Quantitative CT measures

Measurements were made on the original grid without resampling or smoothing (doc 05).

- **Valid lung.** The union of the lobe masks, eroded by one voxel, minus the airway mask dilated by one voxel.
- **LAA-950.** The percentage of valid-lung voxels with HU strictly below −950. The "≤" variant was recorded beside it. LAA-910 was defined in the same way.
- **Perc15.** The 15th percentile of valid-lung HU (linear interpolation).
- **Other values.** Mean lung attenuation, lung volume, and absolute low-attenuation volume (LAV-950, mL) were also recorded.
- **Suitability.** Scans were checked against the QIBA conditions (slice thickness ≤ 1.0 mm, smooth kernel). No CT-RATE scan met them (docs 05b, 13). Every value is reported as "suitable with limitations".
- **Severity.** No LAA-950 severity cut-off was used.

In the development-set comparison (EM6), densitometry came from the cohort sampling proxy, which was available for all 278 patients. For 246 patients this used fast-mode masks with trachea-only airway exclusion (doc 19 §6). In Cohort B the full measurement engine was used on every scan.

## Vision-language models and score units

| Model | Version and preprocessing |
|---|---|
| COLIPRI | revision 892e42ec, colipri 0.1.3. RAS orientation, 2 mm isotropic resampling, HU clamp −1000 to 1000, CropOrPad 192³ (384 mm) |
| CT-CLIP | PX04 loader. 0.75 × 0.75 × 1.5 mm resampling, crop or pad to 480 × 480 × 240 (360 × 360 × 360 mm) |

**Prompts.** We used the frozen PX04 prompt set (`configs/emphysema_clip_prompts_v1.json`), target "emphysema". The "ens_embed" ensemble takes the unit-normalized mean of several positive and several negative text embeddings.

**Margin.** The score is the margin: the cosine similarity of the image embedding to the positive embedding minus its similarity to the negative embedding. The PX04 plan was frozen before scoring.

**Development-SD units.** Margin changes are expressed in development-SD units, the between-patient standard deviation of the margin on the 278 development scans:
- D3, EM17 and EM18 used the fixed constants 0.1807 (COLIPRI) and 0.2614 (CT-CLIP), ddof 1.
- Cohort B computed the SD in its own run: 0.180386 and 0.260942, which matches ddof 0.
- The two scalings differ by about 0.2 %.

**LAA-950 on the same scale.** For cross-method comparison in Cohort B, LAA-950 was log-transformed as log10(LAA-950 % + 0.1) and standardized by its development mean (−0.4604) and SD (0.5278). Raw percentage-point differences were never compared with raw model-score differences (doc 24 §4).

**COLIPRI condition classifier (TR02).** The classifier uses the pair "No emphysema present" / "Emphysema present". A call is "present" if p ≥ 0.9890375. This cut-off was fitted earlier on a "fit half" of scans whose report labels were used. In the 277-scan D3 set, 118 scans belong to that fit half.

**Generative models.**
- **NV-Reason-CT** answered frozen PX05 prompts. Presence (prompt P2) was parsed with a frozen reader into present / absent / indeterminate / invalid. The severity answer (P7) was recorded but is not used as an assessment.
- **MedGemma 1.5 4B** was tested in PX05–PX07 and removed from active emphysema assessment under a rule frozen in the PX07 plan (doc 27).

## Cohort B: reconstruction-pair design (frozen protocol, doc 24)

**Pair rules.**
- Each pair has one soft and one confirmed sharp reconstruction of the same patient and scan.
- Acquisition equivalence was called "probable" when all 16 recorded acquisition fields were identical. CT-RATE has no acquisition identifier, so no pair is "confirmed".
- One pair per patient.
- The sample was the 15 existing pairs plus the first 45 eligible development-patient pairs in ascending patient order. Cohort C and reserve patients were excluded.

**Densitometry arms.** Measurements were always made on each reconstruction's own grid.

| Arm | Lung region |
|---|---|
| A | Each reconstruction's own mask |
| B | The soft valid-lung mask mapped into the sharp grid |
| C | The intersection of the two masks after mapping |

Mapping used the NIfTI affines and nearest-neighbor label sampling. A pair was excluded from arms B and C if body-outline Dice was below 0.95 or the centroid offset exceeded 3 mm.

**Strata.**
- 22 Siemens pairs with shared geometry ("kernel only");
- 38 Philips pairs that differ in kernel and slice geometry;
- existing 15 versus new 45.

**Metrics.**
- Paired sharp − soft differences: median with bootstrap CI, median absolute difference, Bland–Altman bias and limits, and the count of pairs with the sharp value higher.
- Threshold curves from −1000 to −850 HU.
- Per-lobe differences.
- Rank association (Spearman) and absolute agreement, ICC(A,1).
- For the TR02 classifier and NV-Reason-CT presence, the counts of pairs whose call changed.

PX04 margins have no frozen threshold, so no classification agreement was computed for them.

**Post hoc analysis.** The Phase 5 review reproduced the margin changes by report label. This was not prespecified.

## Coverage audit (EM16, EM21)

For every scored scan with a reliable lobe mask, we recorded the share of segmented lung, and of each lobe, that lies inside each model's actual input window.

**Classes,** from the lowest of whole lung and the five lobes:

| Class | Lowest coverage |
|---|---|
| Fully covered | ≥ 99.9 % |
| Near complete | 99.0–99.9 % |
| Partially covered | < 99.0 % |

D3 uses two classes: fully covered (≥ 99.9 %) and partially covered (otherwise).

**What the definition means.** These are engineering quality-assurance definitions. They are not clinically validated thresholds. "Fully covered" means that the TotalSegmentator lung *within the acquired CT volume* lies inside the model input. It does not mean that the patient's entire anatomical lung was scanned.

**Acquisition truncation.** Lung touching the edge of the original volume was recorded separately as an acquisition limit.

**Scope of EM21.** The EM21 manifest was frozen before segmentation, with ordered exclusion rules (doc 39). Its 51 EM3 reserve scans were excluded pending approval.

## D3: original versus lung-centered input (frozen protocol, doc 35)

**Arms.**
- **Arm A:** the original CT with each model's unchanged preprocessing.
- **Arm B:** the same CT with the far side of each axis trimmed, so that the array center equals the center of the lung-mask bounding box. Voxel values and spacing are unchanged and the affine origin is updated. Each model's own physical crop size is unchanged.

**Scans.** Both arms were encoded in the same run, on the 277 eligible development scans.

**Pre-run checks.** The protocol was frozen with hashes before any input was made, and seven files were verified unchanged at analysis.

**Outputs.**
- Coverage per arm.
- The B − A margin change in development-SD units, signed and absolute, for all, fully covered and partially covered scans.
- Report-label AUROC per arm, with a paired bootstrap CI of B − A.
- TR02 classifier transitions, by report label and with the fit half marked.
- All outputs by kernel class and by manufacturer group.
- An invalid-mask sensitivity analysis.
- An identity check of arm A against the stored PX04 margins.

No threshold was tuned. The AUROC was not used to choose an arm.

**Deviations** (doc 40 §9).
- Left/right and half-lung coverage columns were not saved.
- The manufacturer table for the classifier was computed after the analysis stage.
- Rendering was split between environments.

## Earlier feasibility and texture experiments

- **EM18** (12 scans): tested lung-centered (B) and lung-fit (C) inputs before D3.
- **EM17** (6 pairs): applied the following perturbations to soft reconstructions and compared the changes with the real sharp reconstruction (doc 32):
  - an identity control;
  - a broad-shift control;
  - unsharp masking at three strengths;
  - band-limited sharpening at three strengths;
  - white noise at three strengths.
- **Deviations disclosed for EM17:**
  - the model-grid texture was approximated by linear resampling;
  - the σ_diff erosion was 2 voxels instead of 3.

## Statistics

**Development-set report-label discrimination (EM6, doc 19).**
- AUROC against report-derived labels, with 2,000 label-stratified patient bootstrap resamples (seed 20261221) and DeLong intervals.
- Paired bootstrap CIs for seven AUROC differences.
- PR-AUC.

**Incremental report-label discrimination (exploratory; methodology audited in doc 49).**
- Cohort: the 278-patient development set, one scan per patient, so cross-validation folds are patient-disjoint.
- Models: seven fixed specifications of L2 logistic regression with C = 1.0 fixed in advance (no tuning, so no nested cross-validation). LAA-950 entered as log(1 + %), a fixed transform. Feature standardization was fitted inside each training fold.
- Evaluation: 50 repeats of label-stratified 5-fold cross-validation. Out-of-fold linear predictors were pooled into one AUROC per repeat, and differences between models were computed within the same folds and averaged over repeats.
- CI: 300 label-stratified patient bootstrap resamples. In each, one new 5-fold split was drawn and the models were refitted inside the folds; the 2.5th and 97.5th percentiles of the differences form the interval. Folds were assigned after resampling, so copies of the same patient could fall in both training and test folds within a replicate (doc 49 §4).
- The analysis was not prespecified and is not adjusted for multiplicity.

**Multiplicity (EM6b).** Applied post hoc to the seven EM6 comparisons: Bonferroni (99.29 % CI), Holm and Benjamini–Hochberg.

**Cohort B, D3 and post hoc analyses.**
- 5,000 patient bootstrap resamples, seed 20261221, percentile 95 % CI.
- The patient is the resampling unit, and each pair contributes one unit.

**Multiplicity in the descriptive analyses.** The D3 and Cohort B protocols state in advance that all analyses are descriptive, with no multiplicity adjustment. No p-value was used for any decision.

## Prespecified versus post hoc

| Analysis | Status |
|---|---|
| PX04 prompts and ens_embed choice | Plan frozen before scoring |
| EM6 AUROCs and paired differences | Exploratory. No comparison prespecified |
| EM6b multiplicity correction | Post hoc |
| EM6 incremental out-of-fold models | Exploratory. Not prespecified; outside the EM6b family; unadjusted (doc 49) |
| EM7 operating point (90th percentile of development report-negatives) | Fixed before the pairs were examined |
| Cohort B (EM12) | Protocol frozen before download. No changes after freezing |
| Cohort B by report label | Post hoc (Phase 5 review) |
| EM21 coverage manifest | Frozen before segmentation |
| D3 (EM24) | Protocol frozen with hashes. Three disclosed deviations |
| D3 classifier table by manufacturer | Computed after analysis (deviation) |
| Comparison of D3 placement change with Cohort B reconstruction change | Post hoc, descriptive only, across different cohorts |
| PX05–PX08 generative probes | Plans and decision rules frozen before running |

## Physician assessment

`[PENDING: physician pilot — Stage A blinded reading (form emphysema_fleischner_v1_1) of 14 + 2 pilot pages; Stage C only after Stage A is locked; readers described as reader 1 and reader 2; adjudication rules not yet set (docs 08, 23, 38). Not distributed as of 2026-12-22.]`

The pilot analysis plan (doc 44) covers inter-reader agreement and usability only. It does not compare physician assessments with report-derived labels, QCT or model outputs, so the pilot cannot independently answer RQ4.

`[PENDING: separate clinical validation study — independent physician reference assessments of Cohort A or another cohort, with its own frozen analysis plan for agreement with QCT and model outputs (concept: docs/emphysema/50_clinical_validation_concept.md).]`

`[PENDING: external dataset with visual grades (e.g., COPDGene), subject to access approval (doc 36).]`
