# EM7: reconstruction robustness (Phase 3 brief §7.1–7.3, Cohort B part of §8), 2026-12-21

**Status:** exploratory and descriptive. There are 15 pairs, one per patient.

- **Consistency is not correctness.** A value that stays the same across reconstructions can still be wrong.
- **A model that gives almost the same output for every scan would look perfectly "robust".** For that reason, each model's development discrimination is reported next to its robustness.
- **Physician paired reading (§7.4) has not happened.** When it does, readers may remember the first reconstruction when reading the second (recall bias). The randomised, separated reading order in 08 is meant to limit this.

**Run:** `runs/EM7_recon_robustness_20261221_163645`. Script: `scripts/emphysema_recon_robustness.py`, stages `regional`, `preproc` and `analyse`. CPU only, nothing downloaded.

**Inputs:**
- EM4 pairs (`runs/EM4_recon_compare_20261221_151243`) and EM1 measurements (`runs/EM1_quant_recon_pairs15_20261221_120456`).
- PX04 stored embeddings and PX05 reconstruction answers.
- CT-RATE `validation_metadata.csv`.
- EM3 development set (used for standardisation).

**Key outputs:**

| File | What it holds |
|---|---|
| `pair_records.csv` | everything recorded for each pair |
| `same_acquisition_check.csv` | the same-acquisition evidence for each pair |
| `stats.json` | all statistics |
| `bland_altman_*.png` | Bland–Altman plots |
| `preproc/` | the model-preprocessing reproduction |
| `cohort_B_candidates.csv` | Cohort B candidates |

## 1. Are the two images of each pair the same acquisition?

CT-RATE does not include Study, Series or Acquisition UIDs or acquisition times. So **no pair can be "Confirmed"**; the best grade available is **Probable**.

All 15 pairs are **Probable**. In every pair, both reconstructions have identical values for:
- study date and scanner model;
- exposure time, tube current, exposure, CTDIvol and table height;
- every other acquisition field recorded in both (12 of 12 Philips fields, 16 of 16 Siemens fields).

The craniocaudal slabs overlap by ≥ 0.998. In 5 of the Philips pairs the first slice is offset by 0.75 mm, because one reconstruction uses 1.5 mm slices and the other 0.75 mm.

Acquisition identifier: **not available** for any pair.

## 2. Quantitative robustness (§7.1); sharp minus soft, 15 pairs

| Measure | Soft median | Sharp median | Difference: median [IQR] | 95 % CI of the median | Sharp higher |
|---|---|---|---|---|---|
| LAA-950 (%) | 0.08 | 8.58 | +8.58 [4.11, 11.84] | 4.51 to 10.86 | 15/15 |
| LAA-910 (%) | 0.76 | 18.3 | +17.1 [8.6, 20.3] | 7.7 to 19.5 | 14/15 |
| Perc15 (HU) | −859 | −921 | −46 [−59, −43] | −56 to −43 | lower in 15/15 |
| Mean lung HU | −802 | −805 | −2.8 [−21.2, −1.7] | −20.7 to −2.0 | lower in 15/15 |
| Noise SD (HU, aorta) | 16.3 | 80.1 | +63.8 | 54.9 to 86.0 | 15/15 |

**Bland–Altman:**

| Measure | Bias | 95 % limits of agreement | Heteroscedasticity (Spearman of \|d − bias\| vs mean) |
|---|---|---|---|
| LAA-950 (%) | +9.2 | −4.0 to +22.3 | −0.15 |
| LAA-950, log10(x + 0.1) | +1.5 (about ×33) | +0.58 to +2.45 | 0.12 |
| LAA-910 (%) | +14.0 | −2.9 to +30.9 | 0.32 |
| Perc15 (HU) | −49 | −71 to −27 | −0.19 |
| Mean lung HU | −8.9 | −29 to +11 | 0.04 |

**Notes:**
- **On the log scale, one pair falls below the lower limit.** It is the only pair with high soft LAA-950, and its sharp − soft difference is small in log units although large in points. The kernel effect looks mostly additive (noise voxels pushed below −950 HU), so its relative size shrinks where real low attenuation is already high. With one such pair this is an observation, not an estimate.
- **Relative differences** are not meaningful for LAA-950: only 1 soft value is ≥ 1 %.
- **Lobar pattern:** the within-pair Spearman correlation of the five lobar LAA-950 values has a median of 0.63, ranging from −0.15 to 1.0.
- **By stratum, LAA-950 difference (median, 95 % CI of median):**
  - kernel-only (4 Siemens pairs, same geometry): +8.8 (6.7 to 27.0);
  - kernel + geometry (11 Philips pairs, where the sharp series has the thicker slices): +7.0 (3.7 to 12.8).
- **By stratum, Perc15 difference:** −65.5 HU (kernel-only) vs −44 HU (kernel + geometry).
- With 4 and 11 pairs, kernel and slice thickness cannot be separated.
- **Regional and cluster measures:** see section 6.

## 3. Model robustness on a common scale (§7.2)

Raw LAA-950 points and raw model scores are not on the same scale, so each measure is expressed relative to the 278-patient development set.

**Scales used:**
- **z:** (value − development mean) / development SD. LAA-950 is placed on a log10(x + 0.1) scale first.
- **Percentile rank:** the scan's rank among the 278 development scans.
- **Model value:** the image–text margin, cos(image, positive) − cos(image, negative), recomputed from the stored embeddings. It reproduces the stored scores to within 5e-7.

| | LAA-950 | COLIPRI margin | CT-CLIP margin |
|---|---|---|---|
| Development AUROC vs report label (95 % CI) | 0.704 (0.601–0.791) | 0.827 (0.748–0.900) | 0.751 (0.654–0.837) |
| Median \|Δz\| between reconstructions | 3.25 | 0.52 | 0.13 |
| Maximum \|Δz\| | 3.65 | 0.92 | 0.45 |
| Mean Δz (sharp − soft) | +2.87 | +0.43 | +0.03 |
| Median \|Δ percentile rank\| (points) | 55.4 | 7.9 | 4.0 |
| Sharp higher | 15/15 | 12/15 | 9/15 |
| Spearman, sharp vs soft, across the 15 | 0.64 | 0.97 | 0.97 |
| ICC(A,1) on z | 0.11 | 0.93 | 0.98 |
| Spread of the 30 scans (SD in development-SD units) | 1.72 | 1.36 | 1.06 |
| Positive at the operating point (sharp / soft) | 13 / 1 | 2 / 2 | 1 / 1 |
| Pairs agreeing at the operating point | 3/15 | 15/15 | 15/15 |

**The operating point** is the 90th percentile of development report-negatives, fixed before the pairs were examined.

**Reading the agreement row:**
- At this point few pairs are positive for either CLIP model, so their 15/15 agreement is mostly agreement on "negative". It is not strong evidence on its own. Rank and ICC are the more informative measures.

**Reading the LAA-950 standardisation:**
- The development LAA-950 values are the EM3 sampling proxy. These mix fast-mode masks for calib400 with full-mode masks, and are mostly soft-kernel.
- Sharp scans therefore fall far into the upper tail. That is the real finding: a sharp-kernel LAA-950 is not comparable with the development distribution.

**NV-Reason-CT** (PX05, direct question P2):
- The answer is identical on both reconstructions in 15/15 pairs.
- First-token P(yes) differs by a median of 0.00 (maximum 0.38).
- Only 3 of 30 values lie between 0.01 and 0.99, so its output is close to binary.
- Its development evidence is 8 scans only: yes on 3/4 report-positive and 0/4 report-negative. There is no development distribution to standardise against.

**The models are not constant:**
- The 30 reconstruction scans spread over 1.36 (COLIPRI) and 1.06 (CT-CLIP) development SDs.
- Both models discriminate the report label on development data, as shown in the table.
- Their stability across reconstructions is therefore not the trivial stability of a constant output.

## 4. Why are the model outputs stable? (§7.3)

### 4.1 What each model's preprocessing does (from the code and configs)

| Model | Intensity | Resampling | Input size / token size |
|---|---|---|---|
| CT-CLIP (`scripts/run_ctclip.py`) | clip −1000..1000 HU, ÷ 1000 | trilinear to 0.75 × 0.75 × 1.5 mm | crop/pad 480 × 480 × 240; patches 20 × 20 × 10 voxels ≈ 15 mm cubes |
| COLIPRI (`colipri/configs`) | clamp −1000..1000, rescale to −1..1 | RAS, linear to 2 mm isotropic, no antialiasing | crop/pad 192³ (384 mm); Primus patches 8³ ≈ 16 mm |
| NV-Reason-CT (`configs/nvreason_ct_v1.json`) | clip −1000..1000, ÷ 1000 | LPS, bilinear to 2 mm isotropic | crop 192³; 13,824 visual tokens = 24³ ≈ 16 mm |
| MedGemma 1.5 (`configs/medgemma_ct_v1.json`) | RGB windows [−1024, 1024], [−135, 215], [0, 80]. Lung lies only in the first window, so 8 HU per grey level | none; 85 axial slices, JPEG quality 75, resized to 896 × 896 (bilinear) | 256 tokens per slice (≈ 22 mm in-plane on a 512² image) |

### 4.2 How much reconstruction difference survives preprocessing

The preprocessing of 3 pairs was reproduced on CPU (scipy linear interpolation; no model weights):
- one kernel + geometry pair;
- two kernel-only pairs.

Every value is measured in lung, on the model's own grid.

| Pair | Representation | Fine-texture SD, sharp ÷ soft | LAA-950, sharp − soft (points) | Voxelwise RMS(sharp − soft) ÷ soft lung SD |
|---|---|---|---|---|
| *12 individual-scan row(s) withheld (D5)* |

**Definitions:**
- **Fine-texture SD:** the SD of (image − Gaussian blur with σ = 1 voxel of that grid) inside the lung.
- **Voxelwise RMS:** both reconstructions resampled onto the same model grid, then the RMS of their difference inside the lung.

**Caveats:**
- The voxel correlation between sharp and soft on the model grids is 0.93–0.94.
- Alignment of the two reconstructions on the common grid is approximate (better than half a voxel); no registration was done.

### 4.3 Hypotheses

| Hypothesis | Verdict | Evidence |
|---|---|---|
| Preprocessing removes the kernel difference | **Not supported** | Sharp inputs keep 1.4–2.0× the fine texture of soft inputs, LAA-950 on the 2 mm grid still differs by 2–17 points, and the voxelwise difference is about 0.5–0.6 of the lung SD |
| Intensity clipping or normalisation hides it | **Not supported** | The clip at −1000 HU leaves the −1000..−850 range intact; every model sees HU-linear values in lung (MedGemma with 8 HU steps) |
| Spatial downsampling reduces it | **Partly supported** | Downsampling lowers the texture ratio from about 2.3 to about 1.6 (2 mm) and 1.9 (CT-CLIP), but does not remove it. Model tokens cover about 15–22 mm, far larger than the kernel-noise scale |
| The models are insensitive to high-frequency texture | **Consistent with the data, not tested directly** | The inputs differ, yet the outputs barely move (ICC 0.93–0.98). The models respond mainly to larger-scale content. Testing this directly needs model weights (e.g. input perturbation); not done on CPU |
| Restricted score range | **Artefact found, not a model property** | Stored COLIPRI scores span 0.495–0.513 on development because `scripts/emphysema_clip_scores.py` computes sigmoid(margin × 0.07), while the COLIPRI package divides: softmax(logits / 0.07). With the package convention, development scores span 0.018–1.000. Ranks, AUROC and the margins used here are unchanged (monotone transform). ens_mean, the mean of sigmoids, would change slightly. CT-CLIP's convention (× exp(t) = 2.78) matches its published call |
| Constant or near-constant predictions | **Not supported** for COLIPRI and CT-CLIP margins; **partly** for NV-Reason-CT | The CLIP margins spread across patients and discriminate on development. NV-Reason-CT P(yes) is almost always 0 or 1 |
| Training characteristics | **Possible, not testable here** | CT-RATE ships most scans in both reconstructions, and all three CT-RATE-trained models saw both kinds. Invariance to kernel may have been learned. No training-time data were inspected |

**Conclusion:**
- The model outputs are stable even though their inputs keep clear reconstruction differences.
- This fits learned insensitivity to fine texture and noise. That insensitivity is useful for robustness, but it may also limit sensitivity to small, fine-scale lesions (compare EM5, the minimal case).
- Neither stability nor its cause says anything about correctness.

### 4.4 Full preprocessing table (Phase 4 brief §9)

Taken from the code that produced our scores (CT-CLIP: `scripts/run_ctclip.py`; COLIPRI: the package config `colipri/configs/processor/image_transform/default.yaml`; NV-Reason-CT: `configs/nvreason_ct_v1.json`).

| Step | CT-CLIP | COLIPRI | NV-Reason-CT |
|---|---|---|---|
| Orientation | none (array axes as stored) | torchio ToOrientation (RAS) | LPS from the affine |
| Resampling | trilinear, align_corners=False, to 0.75 × 0.75 × 1.5 mm | linear, no antialiasing, to 2 mm isotropic | bilinear, to 2 mm isotropic |
| Anti-aliasing before downsampling | none | none | none |
| Clipping | −1000..1000 HU, before resampling | −1000..1000 HU, after resampling | −1000..1000 HU, after cropping |
| Normalisation | ÷ 1000 → −1..1 | linear rescale → −1..1 | ÷ 1000 → −1..1 |
| Windowing (display window) | none | none | none |
| Input size | 480 × 480 × 240 voxels | 192³ voxels | 192³ voxels |
| Field of view | 360 × 360 × 360 mm | 384 × 384 × 384 mm | 384 × 384 × 384 mm |
| Cropping | centre of the array, all 3 axes | centre of the array, all 3 axes | centred in-plane; **centred on the detected lungs head-to-foot** |
| Padding | value −1 (= −1000 HU) | torchio padding mode (config) | −1000 HU |
| Patch / token size | 20 × 20 × 10 voxels ≈ 15 × 15 × 15 mm | 8³ voxels = 16 mm | 24³ tokens ≈ 16 mm |

### 4.5 Coverage: does the crop keep the whole lung? (EM14, first approximation; superseded by EM16 in §4.5b)

**Method.** `scripts/emphysema_model_coverage.py` rebuilds each model's crop window from the scan geometry. It then counts the share of TotalSegmentator lung voxels whose centres fall inside the window. No model weights or CT values are used. NV-Reason-CT's lung detector is modelled with our lung mask, which is an approximation.

**Masks.** 148 scans with lobe masks. Run `runs/EM14_model_coverage_20261221_193816/` (`coverage.csv`, `summary.json`).

| Model | Scans with any lung outside the window | Below 99 % | Lowest |
|---|---|---|---|
| CT-CLIP | 6 | 3 | 38.2 % (case039_a_2) |
| COLIPRI | 3 | 3 | 45.9 % (case039_a_2) |
| NV-Reason-CT | 1 | 1 | 46.8 % (case068_a_3; see note) |

- The 3 badly cut scans (case039_a_2, case068_a_3, case063_a_2) cover chest **and** abdomen: 664–785 mm head-to-foot. A centred 360–384 mm window then sits over the lower chest and upper abdomen. CT-CLIP and COLIPRI see well under half the lung.
- The other 3 CT-CLIP cuts lose 0.01–0.03 % of lung voxels, which is negligible.
- **Note on case068_a_3.** Its lung mask spans 644 mm head-to-foot, which is not plausible for a lung. Its segmentation is suspect, so its NV-Reason-CT value is not interpretable. Not yet inspected visually.

**Header screen.** This covers all 481 PX04 scans plus the 46 Cohort B downloads (`header_screen.csv`, `header_screen_summary.json`).

| Head-to-foot scan length | Scans |
|---|---|
| Median | 339 mm (90th percentile 383 mm) |
| Over 360 mm (CT-CLIP may cut) | 154 |
| Over 384 mm (COLIPRI may cut) | 47 |
| Over 500 mm (chest + abdomen; large cut expected) | 6, all in PX04: case063_a_2, case004_a_2, case068_a_3, case059_a_2, case027_a_2, case039_a_2 |

None of the 46 Cohort B downloads is over 500 mm.

**Effect on earlier results.**
- 2 of the 6 long scans (case004_a_2, case059_a_2) are in the EM6 development set of 278.
- Recomputing AUROC without them changes each method by ≤ 0.0015. For example, COLIPRI goes from 0.8267 to 0.8265 and LAA-950 from 0.7036 to 0.7026 (`em6_sensitivity_long_scans.json`). This is a data-quality sensitivity check, not a re-analysis; EM6 stays as reported.
- case039_a_2 and case063_a_2 are RS01 reader pages. Their classifier scores were computed on partial lung.

**Implications.**
- For CT-CLIP and COLIPRI, a centre crop is only safe when the scan is roughly chest-only.
- Before the frozen Cohort C evaluation, the protocol needs a stated rule. Options: (a) crop the volume to the lung extent before encoding, as NV-Reason-CT does; or (b) flag scans over 384 mm and report them separately. The lead decides; this is listed under open items, not applied.

### 4.5b Model input coverage audit with the models' own preprocessing code (EM16; interim brief §3, 2026-12-21)

EM16 replaces EM14's approximation. Each model's input window is taken from its own code and expressed in world coordinates:

| Model | How the window is obtained |
|---|---|
| COLIPRI | `colipri.get_processor()` torchio transform; affine of the output image |
| NV-Reason-CT | the snapshot's MONAI transforms plus its `AnatomySpatialCropd` methods on the real CT. MONAI's direct slicing does not update the affine, so the crop start is recomputed with the processor's own `_region_bounds` / `_axis_start` |
| CT-CLIP | the exact index arithmetic of `run_ctclip.py`, unit-tested |

**Validation of the NV-Reason-CT reconstruction:**
- Across 52 scans, the CT resampled through the reconstructed window was compared with the crop pictures saved by the real runs: correlation median **0.994**, min 0.969.
- The same window shifted 40 mm gives a median of 0.38, so the check can tell a wrong window apart (`runs/test_logs/em16/nvr_window_validation.json`).

**Method:**
- Lung, lobe, left/right and superior/inferior-half coverage counts the voxels of the TotalSegmentator lobe masks inside the window.
- A label-independent mask screen is applied (`coverage.mask_reliability`).
- An acquisition-cut check flags lung on the first or last image.
- The §6 flag is assigned (`coverage.coverage_flag`).
- Bands are exploratory: complete ≥ 99.9 %, near-complete 99–99.9 %, partial-minor 90–99 %, partial-major < 90 %.

**Run:** `runs/EM16_coverage_audit_20261221_220452/` (`coverage_audit.csv`, `coverage_audit.json`, `summary.json`).

| | COLIPRI | CT-CLIP | NV-Reason-CT |
|---|---|---|---|
| Scored scans audited | 527 | 527 | 527 |
| Unknown (no full lung mask) | 298 | 298 | 298 |
| Invalid mask (screen failed) | 2 | 2 | 2 |
| Lung cut by the original acquisition | 2 | 2 | 2 |
| **Partial** (whole lung or a lobe < 99 %) | **3** | **3** | **1** |
| Adequate | 222 | 222 | 224 |
| Whole-lung coverage, reliable masks (n = 227): median / 1st percentile / min | 100 / 62.0 / 22.8 % | 100 / 55.8 / 14.1 % | 100 / 100 / 94.7 % |

**Scans where a whole-lung reading of the model output would be misleading:**

| Scan (cohort) | Model | Whole lung | Superior half | Inferior half | Lobes LUL / LLL / RUL / RML / RLL | Excluded lung |
|---|---|---|---|---|---|---|
| *1 individual-scan row(s) withheld (D5)* |
| | CT-CLIP | 14.1 % | 0 % | 31.4 % | 0.4 / 30 / 0 / 10 / 37 % | 3,397 mL |
| | NV-Reason-CT | 94.7 % | 90.4 % | 100 % | 88 / 100 / 91 / 100 / 100 % | 209 mL |
| *1 individual-scan row(s) withheld (D5)* |
| | CT-CLIP | 38.6 % | 0 % | 84.3 % | 2 / 70 / 0 / 33 / 73 % | 2,245 mL |
| | NV-Reason-CT | 100 % | | | all 100 % | 0 |
| *1 individual-scan row(s) withheld (D5)* |
| | CT-CLIP | 40.3 % | 92.5 % | 0 % | 56 / 11 / 88 / 0.1 / 15 % | 1,323 mL |
| | NV-Reason-CT | 100 % | | | all 100 % | 0 |

**Reading the table:**
- **What is lost depends on the scan.** For case039_a_2 and case004_a_2, COLIPRI and CT-CLIP lose the **upper lobes**, where centrilobular emphysema is usually most marked. For case063_a_2 they lose the **lower lobes**.
- **NV-Reason-CT** centres on its own lung detection and keeps the whole lung in 224 of the 227 reliable scans. For case004_a_2 it keeps 94.7 %.
- **The other CT-CLIP cuts** of 0.01–0.03 % (case066 a_1/a_2, case021_a_1) stay "adequate".

**The three origins of missing lung are kept apart (brief §3):**
- **Lost in preprocessing:** the 3 partial scans above.
- **Already missing from the acquisition:** case052_a_1 (lung on the first image) and case061_a_1 (lung on the last image). Coverage there refers to the imaged lung only.
- **Unreliable estimate:**
  - case068_a_3: two acquisitions in one volume (doc 30);
  - case059_a_2: lung mask 540 mm, suspected head-foot spacing problem, unresolved (doc 30).

**Unknown is not adequate.**
- 298 scored scans have no full TotalSegmentator lung mask. Their coverage is **unknown**.
- The header screen (§4.5) is not a substitute: it bounds the head-foot risk but says nothing about lobes.
- Of the long scans (> 500 mm), case027_a_2 has no mask and stays unknown.
- Closing this gap needs full segmentation of about 300 scans: about 8–9 GPU hours. That is proposed, not run.

**Earlier results not changed:** PX04 scores, EM6 AUROCs and the sensitivity check (§4.5) are kept as reported. EM16 shows that 1 of the 278 EM6 development scans (case004_a_2) was scored by COLIPRI and CT-CLIP on under a quarter of its lung, and a second (case059_a_2) has an unreliable mask.

### 4.6 Proposed experiment (doc 29 EM17 executes it): is the models' stability due to texture insensitivity?

§4.3 left this hypothesis untested. A direct test needs model weights, so it is proposed here and not run.

**Design.** 6 soft scans from Cohort B development pairs. Each is encoded with COLIPRI and CT-CLIP under each of these perturbations, applied in HU before the model's own preprocessing:

- (a) Gaussian noise with SD matched to the sharp kernel's measured noise (aorta SD from EM12);
- (b) a 3D sharpening filter that matches the sharp scan's fine-texture SD ratio (§4.2);
- (c) a Gaussian blur of the sharp scan matching the soft scan's texture;
- (d) a control: the original scan re-encoded unchanged.

**Readout.** Margin change in development-SD units, compared with the real sharp − soft change of the same patient.

**Interpretation.**
- If (a)–(c) move the scores less than the real kernel change, texture alone does not explain the stability.
- If they move the scores as much, the real-kernel stability needs another explanation.
- Neither result says anything about accuracy.

**Cost.** About 10 GPU minutes. Uses development patients only.

**Status.** Needs the lead's approval (brief §9: "no causal claim without experiments").

## 5. Cohort B: reconstruction robustness cohort (§8)

**Existing 15 pairs:** 15 patients, one pair each, all Probable same acquisition.
- Kernel pairs: YA/B ×11, Bl56f/Br40f ×4.
- Report-positive: 3 of 15.
- Overlap with Cohort A: none. These patients were excluded from EM3 as "used in Phase 2".

**Candidate search:** CT-RATE validation metadata and report labels only; no model output was used, and nothing was downloaded.
- A candidate is a patient-scan with ≥ 1 soft and ≥ 1 non-soft kernel (the `ctrate_fetch` soft list), one scan per patient.
- The acquisition fields (date, scanner, CTDIvol, exposure, table height) must be identical.

| | Patients |
|---|---|
| With a sharp/soft pair | 1188 |
| Excluded: acquisition fields differ | 92 |
| Excluded: case047 | 1 |
| **Eligible** | **1095** (204 report-positive) |
| Both reconstructions on disk | 15 (the existing 15) |
| One reconstruction on disk | 353 |
| Neither on disk | 727 |
| Kernel pairs | YA/B 612 · Br60f/Br40f 193 · Bl56f/Br40f 133 · YB/B 64 · L/A 49 · Bl57d/Br36d 34 · EA/SA 10 |
| EM3 status | not in the EM3 pool 723 · development 218 · cohort A 48 · reserve 48 · reader-seen 39 · used in Phase 2 15 · QC failed 4 |

**Implications:**
- Every new Cohort B pair needs at least one more download, which requires authorised CT-RATE access (HF_TOKEN).
- Not every non-soft kernel is confirmed sharp: L, EA, D, E, UB and LungB are classed as non-soft by the fetch list only.
- **Keep Cohort C clean.** Drawing Cohort B from the 723 patients outside the EM3 pool would use up patients that could otherwise form the future held-out Cohort C. Drawing it from the EM3 development set (218 eligible) keeps them clean. **Proposed:** draw Cohort B from development patients first.
- Repeated observations: one pair per patient is kept. A patient with several eligible scans contributes only the first.

## 6. Regional and cluster measures

All 30 scans were computed with the EM5 functions (`regional/<scan>.json`), with no errors.

| Measure (sharp − soft) | Soft median | Sharp median | Difference: median [IQR] | Sharp higher |
|---|---|---|---|---|
| LAA-950 RUL / RML / RLL / LUL / LLL (%) | 0.01 / 0.09 / 0.01 / 0.01 / 0.02 | 8.5 / 12.0 / 7.0 / 10.1 / 6.2 | +8.5 / +9.5 / +6.3 / +10.0 / +6.2 | 15/15 for each lobe |
| Upper-thirds vs lower-thirds LAA-950 (%) | 0.002 vs 0.021 | 8.0 vs 7.0 | +8.0 vs +6.8 | 15/15 |
| LAV-950 (mL) | 3.8 | 290 | +289 [172, 573] | 15/15 |
| 20 mm block maximum LAA-950 (%) | 5.9 | 28.4 | +19.3 [11.4, 23.3] | 14/15 |
| Clusters < −950 HU, ≥ 3 mm, per litre | 2.2 | 133 | +133 [81, 223] | 13/15 |
| Clusters < −910 HU, ≥ 3 mm, per litre | 26.5 | 99.6 | +71 [−93, +176] | 9/15 |
| Largest cluster < −950 HU (mm, equivalent diameter) | 9.7 | 59 | +45 [20, 60] | 15/15 |

**What this shows:**
- On the sharp kernel, noise is counted as low-attenuation "clusters" (133 per litre against 2 on soft).
- The largest connected region below −950 HU grows from about 10 mm to about 59 mm. Cluster and block statistics are therefore **more** kernel-sensitive than whole-lung LAA-950, not less. Any regional or cluster selection rule (PX06 S2–S4) has to be stratified by kernel, or run on soft reconstructions only.
- **Side observation, not a finding:** several soft scans with whole-lung LAA-950 below 0.2 % contain a 20 mm block with a much higher local value:
  - four report-negative scans (9 to 25 %);
  - one report-positive scan (about 8 %).
- What these blocks contain (focal emphysema, bulla, cyst, unsegmented airway) is unverified. They are candidates for the region-mark review only, and they show that whole-lung values can hide local low attenuation in either label group.
