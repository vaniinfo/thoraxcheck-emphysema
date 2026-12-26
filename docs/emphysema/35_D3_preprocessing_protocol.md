# 35 D3 protocol: original (A) vs lung-centred (B) model input, 278 development scans — FROZEN before running

Phase 5 brief §6 (D3 approved after a frozen protocol). This file is frozen: its SHA-256 is recorded in `runs/EM23_D3_protocol_freeze/frozen.json` before any D3 input file is made or encoded. Any later deviation is written in the result document as a deviation; this file is not edited.

## 1. Question (exploratory, development data)

When the input array is cut so that the lung is at its centre (B), how do the models' input coverage and their emphysema outputs change compared with the original input (A)? The models' own physical crop size stays unchanged.

- Models: COLIPRI and CT-CLIP.
- Not asked:
  - which preprocessing is better;
  - whether any model is accurate;
  - whether VLMs beat quantitative CT.
- No method is chosen from these results, and no threshold is optimised.
- NV-Reason-CT is not run: no new generative experiments, and it already crops around the lung.

## 2. Population and eligibility

- **Population:** the EM6 development set, `runs/EM3_cohort_20261221_130429/development_set.csv`: 278 scans from 278 patients.
- **No Cohort C or EM3-reserve scan is read.**
- **Exclusions,** applied in this order; the first failing rule is the reason. Every exclusion is listed with its reason.
  1. Geometry exclusion in `configs/scan_quality_flags_v2.json` (D4: case059_a_2).
  2. No full TotalSegmentator lobe masks in `data/derived/<scan>/segmentation/total`, or the segmentation failed. This includes the EM21 segmentation of the 194 development scans that had no masks.
  3. Mask fails the reliability screen (`lung_ct.emphysema.coverage.mask_reliability`): two lung sets more than 50 mm apart; extent > 400 mm; volume outside 1–10 L; missing lobes.
  4. Mask affine differs from the CT affine (tolerance 1e-3).
- Strategy B needs a lung box. A scan excluded under rules 2–4 is therefore reported, but it is in neither arm of the paired analysis.
- **Invalid-mask sensitivity** (§5.6) shows what the exclusion does to arm A.

## 3. Arms and configurations

| Arm | Input file | Then |
|---|---|---|
| A | the original CT file, unchanged | each model's own unchanged preprocessing |
| B | the original CT with the far side of each axis trimmed so that the array centre equals the lung-mask bounding-box centre (index space; voxel values and spacing unchanged; affine origin updated) — the EM18 strategy B code, unchanged | each model's own unchanged preprocessing, i.e. the same physical crop size (COLIPRI 192³ at 2 mm = 384 mm; CT-CLIP 480 × 480 × 240 at 0.75/0.75/1.5 mm = 360 mm) |

- No strategy C. Nothing else changes: no resampling target, window, crop size or prompt.
- **Arm A is re-encoded in this run** with the same code as arm B. It is compared with PX04 (identity check, §5.7). The PX04 values are not used as arm A.

### Configurations (SHA-256 recorded at freeze)

| Item | Setting |
|---|---|
| COLIPRI | revision 892e42ec, colipri 0.1.3, default processor (RAS, 2 mm, clamp −1000..1000, CropOrPad 192³) |
| CT-CLIP | the PX04 loader and preprocessing (`scripts/run_ctclip.py` via `emphysema_clip_scores.build_ctclip`) |
| Prompts | `configs/emphysema_clip_prompts_v1.json`, target `emphysema`, PX04 ens_embed (unit mean of positive and negative text embeddings); margin = sim_pos − sim_neg |
| COLIPRI condition classifier (TR02) | `configs/colipri_ct_v1.json` emphysema pair ("No emphysema present" / "Emphysema present"); `model.classify` on the same image embedding; frozen cut-off p ≥ 0.9890375 |

## 4. Fixed scales

- Development SD units, the fixed constants from Phase 4 (EM6 development scans, ddof 1): COLIPRI 0.1807, CT-CLIP 0.2614.
- No scale is re-estimated on this run.

## 5. Outputs and statistics

All analyses are descriptive. Bootstrap: 5,000 patient resamples, seed 20261221, percentile 95 % CI. No p-value is used for any decision, and there is no multiplicity adjustment.

1. **Coverage** per arm and model, from the model's actual input window recorded at encode time (EM16 functions):
   - whole lung, left, right, 5 lobes, superior and inferior half;
   - excluded lung mL.
   - **Coverage class under A:** *fully covered* = whole and every lobe ≥ 99.9 %; *partially covered* = otherwise.
   - Counts of scans moving between classes from A to B.
2. **Output change, B − A, in development SD units:**
   - signed and absolute;
   - median, IQR and bootstrap CI;
   - for all scans, fully covered and partially covered, separately per model.
3. **Report-label AUROC per arm,** with a paired bootstrap CI of B − A (same resamples).
   - Report labels are CT-RATE report-derived labels, not a reference standard. 32 positives in the full set.
4. **Classification changes at the existing threshold** (COLIPRI condition classifier, p ≥ 0.9890375):
   - a 2 × 2 table of A against B;
   - the same table split by report label.
   - The sign of the PX04 margin is shown only as a descriptive table; it is not a validated threshold.
   - Scans from the TR02 fit half (`pool_source` = "calib400 (fit)") are marked: the cut-off was fitted with their labels.
5. **By reconstruction:** items 2–4 by kernel class (sharp/soft, inferred included) and by manufacturer group (Philips; Siemens; other).
6. **Invalid-mask sensitivity:** arm A AUROC (from this run's A encodes plus PX04 for any excluded scan) on all 278 scans vs on the analysed subset.
7. **Identity check:** arm A margin vs PX04 margin per scan (max absolute difference); COLIPRI arm A classifier p vs the latest stored `classifier.json` p where one exists.
8. **Failures:** every encode or preparation failure is listed; never dropped.

## 6. Rendering of the actual model inputs (local only)

- **Which scans:** every scan partially covered under A, plus the 3 fully covered scans with the lowest scan-id sort order.
- **What is rendered,** for both arms and both models: the final tensor the model receives.
  - COLIPRI: the processed 192³ volume.
  - CT-CLIP: the 480 × 480 × 240 tensor.
- **Views:** mid axial, coronal and sagittal, with the lung mask resampled into the same grid as an outline.
- These images contain CT data. They stay in `local_only/` and are not shared.

## 7. Interpretation rules (fixed now)

- A change from A to B is an effect of input placement on the model output. It is not an accuracy gain or loss.
- An AUROC difference is reported with its CI and is not used to pick A or B. No threshold is tuned.
- Fully covered scans can still change, because the crop and padding positions move. Their change measures the sensitivity to placement alone.
- Partially covered scans show what missing lung does. They are few (EM16 found 1 development scan with < 99.9 % whole-lung coverage among scans with masks), so their results are case descriptions, not estimates.
- A model input that does not cover the whole lung is never described as whole-lung.
- **Limitations, stated in advance:**
  - development data, also used in earlier work;
  - report labels;
  - one dataset;
  - masks are TotalSegmentator predictions;
  - B's lung box comes from those masks.

## 8. Run plan

| Step | Env | Detail |
|---|---|---|
| prepare | core | B input files under `<datasets>/ct_rate/derived_d3/` (outside the repository); `jobs.json` |
| encode | colipri, then ct_clip (serial, one GPU job at a time) | A and B for every eligible scan; margins, TR02 p, input windows |
| analyse | core | the items in §5 |
| render | core | the items in §6 |

Expected size: about 277 scans × 2 arms × 2 models; the encode takes about 1 h of GPU time. It starts only after the EM21 segmentation has finished.
