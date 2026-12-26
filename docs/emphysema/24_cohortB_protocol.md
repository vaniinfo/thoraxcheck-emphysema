# 24 Cohort B: reconstruction robustness — eligibility, sampling and analysis plan (FROZEN 2026-12-21)

**Brief:** Phase 4 §6–9.
**Status:** frozen before any new pair was downloaded, measured or run through a model. Changes after freezing are listed at the end, each with a reason.
**Nature:** exploratory. 60 pairs is a provisional target, not a powered sample size. Agreement across reconstructions is consistency, not correctness.

## 1. Manifest and eligibility

**Run:** `runs/EM11_cohortB_manifest_20261221_191632`
- Files: `all_pairs.csv` (1,188 patients with a soft and a non-soft reconstruction of one scan), `sample.csv` (60), `download_volumes.json` (46).
- Script: `scripts/emphysema_cohortB_manifest.py`.
- **Inputs:** CT-RATE metadata, EM3 membership files, the Cohort C pool list and file lists only. No model output, measurement or report label was used for selection. The report label is copied into `sample.csv` after the sample is fixed (team-only column).

| Rule | Definition |
|---|---|
| E1 | One patient-scan id with ≥ 1 soft reconstruction (`SOFT_KERNELS`: B, A, Br36d, Br40f, Br44f, SB, SA) and ≥ 1 **confirmed sharp** lung kernel (YA, YB, Bl56f, Bl57d, Br60f, Bl64f). Other non-soft kernels (L, EA, D, E, UB, LungB …) are listed as "kernel class uncertain" and never pooled with confirmed pairs. |
| E2 | Acquisition equivalence is **probable** when every acquisition field recorded in both (16 fields: date, scanner, sex, age, exposure time, tube current, exposure, CTDIvol, table height, reconstruction diameter, pitch, collimation, rotation time, data-collection centre, modulation type) is identical. Otherwise it is **uncertain**: listed and analysed separately. CT-RATE has no Study/Series/Acquisition UID, so no pair can be "confirmed". |
| E3 | One pair per patient: the first scan letter, then the first sharp and the first soft volume by name. |
| E4 | Excluded: the Cohort C pool (726 never-imaged patients, including the 184 candidate evaluation patients); EM3 reserve patients; case047 (laterality not verified). |

**Sampling:**
- The existing 15 pairs, plus the **first 45 eligible pairs among EM3 development patients in ascending patient number** (consecutive).
- Development patients come first, so no new patient becomes image-exposed.
- Nothing was chosen for its quantitative difference.

**Counts:**
- Pairs: 1,188 patients; probable 1,042, uncertain 146; confirmed sharp 1,092, uncertain kernel 96.
- Eligible primary pairs: 384. Of these, 193 are new development patients.
- Sample: 60 pairs.
  - Kernel pairs: YA / B 35, Br60f / Br40f 13, Bl56f / Br40f 8, YB / B 3, Bl57d / Br36d 1.
  - Report-positive (team-only): 12.
- Downloads: 46 volumes to `<datasets>/ct_rate/cohortB`.

**Manifest fields:**

| Brief item | Field and source |
|---|---|
| Patient id | `patient_id` |
| Study id | `study_id` (patient-scan id) |
| Acquisition id | not available (stated in every row) |
| Kernel | `sharp_kernel` / `soft_kernel` |
| Slice thickness | not in the metadata; z spacing listed, thickness inferred at QC from SeriesDescription where stated |
| Voxel spacing | `*_xy_spacing_mm` / `*_z_spacing_mm` and matrix |
| Contrast | CT-RATE is distributed as non-contrast; aorta attenuation measured at QC (`anatomy_contrast_check.py`) |
| Lung coverage | measured at QC (EM1 coverage check) |
| HU | metadata rescale slope / intercept; voxel HU verified at QC |
| Prior research exposure | `prior_exposure` (EM3 role or Cohort C) |
| Physician annotations | `physician_annotations` (none in the sample) |

## 2. Processing (each scan on its own original grid)

1. Fetch the volumes, then the QC run: HU check, orientation, hashes.
2. TotalSegmentator: lobes, lung_vessels (airways), heart, liver, aorta.
3. `anatomy_contrast_check.py`: laterality and aorta HU. A failed laterality check excludes the scan; it is reported, never fixed.
4. EM1 densitometry engine (`configs/emphysema_quant_v1.json`) on the original grid of each reconstruction.
5. Models, using frozen settings only:
   - COLIPRI and CT-CLIP PX04 ens_embed (`configs/emphysema_clip_prompts_v1.json`);
   - the COLIPRI condition classifier (`agent_classify.py`, TR02 emphysema cut-off 0.9890 fitted on the TR02 fit half);
   - NV-Reason-CT PX05 prompts P2 and P7 with the frozen px05_reader_v3, read into the active presence schema (`lung_ct.emphysema.active.nvreason_presence`).

## 3. Segmentation-controlled densitometry (§7)

| Arm | Lung region used in each reconstruction |
|---|---|
| A | Its own independently generated mask (the pipeline as used) |
| B | One common mask: the SOFT reconstruction's valid-lung mask mapped into the sharp grid |
| C | Common valid region: the intersection of the soft mask and the sharp mask after mapping |

**Mapping:**
- Both reconstructions come from one probable acquisition in one scanner coordinate frame. Mapping therefore uses the two NIfTI affines only (no deformable registration), with nearest-neighbour label sampling.
- **Validation before use:**
  - Dice between the mapped soft mask and the independent sharp mask;
  - centroid offset in mm;
  - body-outline Dice (HU > −500) after the same mapping.
- A pair whose body-outline Dice is < 0.95 or centroid offset > 3 mm is reported as "mapping not validated" and excluded from arms B and C, never forced.

**Densitometry:**
- Always on the original image grid of each reconstruction.
- CT values are never interpolated; only labels are mapped.

**Factors recorded per pair:**
- lung volume difference (arm A);
- lobe Dice per lobe;
- airway-exclusion volume difference;
- noise (aorta SD);
- kernel;
- z spacing / inferred thickness;
- in-plane pixel size;
- share of lung voxels at the lowest stored value (HU clipping, ≤ −1024);
- partial volume: LAA-950 with the valid lung eroded by a further 2 mm vs not eroded.

**Question:** does the sharp − soft LAA-950 difference persist in arms B and C? A difference that persists with a common region is not explained by segmentation. It is attributed to the kernel only where the pairs share geometry (Siemens kernel-only pairs). Philips YA / B pairs differ in kernel and slice geometry together.

## 4. Metrics (§8)

**Quantitative:**
- Measures: LAA-950, LAA-910, Perc15, mean lung attenuation, lung volume, absolute LAV-950 (mL).
- For each: absolute paired differences, median paired difference with IQR and 95 % bootstrap CI (5,000 patient resamples, seed 20261221), Bland–Altman (bias, 95 % limits), direction of change (sharp higher: n / N).
- Threshold-sensitivity curves: share below each threshold from −1000 to −850 HU in 10 HU steps, sharp vs soft.
- Lobar differences: per lobe, arm A.

**COLIPRI and CT-CLIP:**
- Raw score difference; positive − negative similarity margin difference.
- Rank consistency (Spearman, sharp vs soft); ICC(A,1).
- Difference expressed in development between-patient SD units (as EM7).

**Classification agreement:**
- Only the COLIPRI condition classifier has a frozen development threshold (0.9890).
- PX04 COLIPRI / CT-CLIP scores have **no frozen threshold**, so classification agreement is not computed for them.
- Changed classifications are listed per pair.

**NV-Reason-CT:**
- Presence agreement (present / absent / indeterminate / invalid_response).
- Indeterminate count; raw P2-vs-P7 contradiction rate per reconstruction; parse failures.
- Severity is not analysed as an assessment.

**Comparability rule:** LAA-950 percentage-point differences are never compared directly with raw model-score differences. Cross-method comparison uses only standardised (development-SD) differences, rank consistency and ICC.

**Accuracy:**
- No physician annotation exists for the sample.
- Report-label discrimination per reconstruction (AUROC sharp vs soft, 12 report-positive) is descriptive only.

**Strata reported separately:**
- probable vs uncertain acquisition (uncertain: not in this sample);
- Siemens kernel-only vs Philips kernel + geometry;
- existing 15 vs new 45.

## 5. Not done in this plan

- No new prompts and no MedGemma.
- No threshold fitting on Cohort B.
- No Cohort C patient.
- No physician reading. Paired physician reading of Cohort B is a later step with its own approval.

## Changes after freezing

None.
