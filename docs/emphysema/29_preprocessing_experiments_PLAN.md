# EM17 / EM18: model preprocessing experiments, PLAN (frozen before execution)

**Authorised by:** Phase 4 interim brief §5 (lung-aware preprocessing comparison) and §7 (fine-texture sensitivity), 2026-12-21.

**Scope:** development patients only. Exploratory, mechanism-oriented. **Not** a clinical accuracy study, and not a choice of the final preprocessing. No Cohort C patient is used. The original preprocessing code, scores and AUROCs stay unchanged; every new input strategy is a separate, named variant.

**Status:** plan frozen 2026-12-21, before any encoding. Changes after this point are listed at the end, each with its reason.

## Common to both experiments

| Item | Setting |
|---|---|
| Models | COLIPRI `microsoft/colipri@892e42ec` (weights sha256 97d66586…); CT-CLIP (the `scripts/run_ctclip.py` checkpoint) |
| Text side | unchanged: the PX04 prompt config `configs/emphysema_clip_prompts_v1.json` (sha256 ddf050ef…). Text embeddings are recomputed with the same code and checked equal to `runs/PX04_*/text_embeddings.npz` |
| Scoring | `scripts/emphysema_clip_scores.py` `score_all` conventions: COLIPRI softmax(logits / 0.07), CT-CLIP × exp(t), target "emphysema", `ens_embed` |
| Recorded per input | raw positive and negative cosine similarity, margin (pos − neg), score, input shape and spacing, lung and lobe coverage of the input (`lung_ct.emphysema.coverage`), seconds, any QA failure |
| Units for change | margin change ÷ SD of the margin over the 278-scan development set (from the existing PX04 runs; descriptive scale only) |
| Lung masks | TotalSegmentator full model (the Phase 2 pipeline), screened by `coverage.mask_reliability`. A scan whose mask fails the screen is reported and **not** used for strategies B/C |
| Identity control | every scan is encoded twice with the original preprocessing (A and A-repeat). Their difference is the numerical noise floor |

## EM18: lung-aware preprocessing comparison (brief §5)

### Strategies

| | Name | What changes | What stays |
|---|---|---|---|
| A | original | nothing: the models' own code | — |
| B | lung-centred crop | Before the model's own preprocessing, the source array is **cut by index** so that its centre lies at the centre of the lung bounding box on every axis (the far side is trimmed; no interpolation, no padding added by us). The model's centred crop is then centred on the lung | model input size, spacing, interpolation, clipping, normalisation, padding rule |
| C | lung-fit | Source cut by index to the lung bounding box + 10 mm margin. Then the model's own resampling is run with **one parameter changed**: the target spacing becomes isotropic `s = max(bbox extent mm) / input size`. For COLIPRI this is `get_processor(spacing=s)`; for CT-CLIP the 0.75 / 1.5 mm targets are scaled by the same factor | interpolation method, clipping, normalisation, input size |

**Documented consequences of C:**
- The physical voxel size differs from training. It is usually finer than 2 mm (zoom in) when the lung is smaller than the field of view, and coarser for very large lungs.
- Effective texture resolution changes with it.
- Anatomical context outside the lung + 10 mm is removed (chest wall, mediastinum edges, abdomen).
- C is a distribution shift and is reported separately. It is never pooled with A or B.

**B does not guarantee whole-lung coverage.** A lung taller than the field of view still loses lung. Coverage is measured for every input.

### Feasibility set (12 scans; selection score-blind and reproducible)

Selection is from `runs/EM3_cohort_20261221_130429/development_set.csv` with seed 2026122103, using only metadata, report labels (development use is allowed) and header geometry. **No model score is read before selection.**
1. **Long:** every development scan with head-foot extent > 500 mm (header screen: case004_a_2, case059_a_2). Then development scans with extent 384–500 mm, drawn by seeded shuffle until 4 long scans are selected.
2. **Standard:** development scans with extent ≤ 360 mm, by seeded shuffle, filling the cells report-positive × soft, positive × sharp, negative × soft, negative × sharp with 2 each (8 scans).

The selected list, with the reason for each scan, is written to the run folder before encoding.

### Outputs and decision

- Per scan and strategy: the recorded items above.
- Summary: coverage before and after; margin change in development-SD units; agreement of B and C with A on standard scans, where A already covers the lung (a stability check of the variant); processing time; failures.
- **Feasibility is established** if B and C run without failure on ≥ 11 of 12 scans and coverage is measured on all.
- If so, the next step is **proposed, not run**: an expanded paired comparison on the 278 development scans. It waits for the lead's review.
- No strategy is chosen on these 12 scans, and none is chosen on Cohort C.

## EM17: fine-texture sensitivity (brief §7; doc 20 §4.6)

### Cases

6 Cohort B development pairs (soft and sharp of the same probable acquisition), from the EM11 sample with completed segmentation. The draw uses seed 2026122104 and is stratified by kernel pair: YA/B × 3, Br60f/Br40f × 2, Bl56f/Br40f × 1. The perturbations are applied to the **soft** scan; the sharp scan provides the real comparison.

### Transformations (applied in HU to the full volume, before the model's own preprocessing; output rounded to int16, clipped to [−1024, 3071])

| Code | Transformation | Strengths |
|---|---|---|
| I | identity (re-encode the unchanged soft scan) | — |
| N | add Gaussian white noise, SD = k × σ_diff, where σ_diff = √(σ²_sharp − σ²_soft) of the noise SD measured in the eroded aorta (EM12 factor) | k = 0.5, 1, 2 |
| U | unsharp mask in 3D, x + a·(x − G_σ x) with σ = 1 voxel. The amount a₁ is the one that makes the in-lung fine-texture SD ratio (definition in doc 20 §4.2) equal to the patient's sharp/soft ratio; it is solved on the soft scan alone | a = 0.5·a₁, a₁, 2·a₁ |
| B | Gaussian blur of the **sharp** scan, σ chosen the same way to match the soft scan's fine-texture SD | 0.5·σ₁, σ₁, 2·σ₁ |
| G | global control, same mean shift: add a constant equal to the lung mean-HU difference (sharp − soft) | 1 |

G separates broad intensity-distribution change from high-frequency change.

### Measured per input

1. Fine-texture SD in lung:
   - on the original grid,
   - after the transformation,
   - after each model's own resampling (2 mm grid; CT-CLIP grid).
2. Lung mean HU and LAA-950 on the same grids, to separate high-frequency change from broad intensity change.
3. Margin and score for COLIPRI and CT-CLIP.

### Comparison

For each model and patient:
- Margin change of each transformation (vs I), compared with the real change (sharp − soft).
- All in development-SD units.
- Plotted against the fine-texture change that survives preprocessing.

### Interpretation limits (fixed in advance)

- Artificial noise, sharpening and blur do not reproduce a reconstruction kernel: kernels change the noise power spectrum, edge response and HU distribution together. A match or mismatch with the real kernel change is suggestive only.
- Stable scores under one transformation do not show that a model ignores texture. A claim about texture insensitivity needs a monotone dose-response across strengths, compared with the identity floor and with G.
- With 6 patients, results are descriptive, so no p-values.
- Nothing here bears on diagnostic accuracy.

## Order and resources

1. Both experiments run after the Cohort B segmentation finishes, one GPU process at a time.
2. EM18 starts with the full segmentation of any feasibility scan without lobe masks (about 2 min per scan).
3. Expected GPU time: about 30 min in total.

## Changes after freezing

None.
