# EM17 and EM18 results (plan: doc 29, frozen before encoding)

**Status:** development patients only. Descriptive feasibility results; no strategy chosen, nothing replaces the original preprocessing (interim brief §1, §5). No Cohort C scan was used.

**Units.** Margin = cosine similarity to the positive text minus similarity to the negative text (PX04 prompts, ens_embed, target emphysema). Changes are given in **development SD units**: the between-patient SD of the margin over the 278 EM6 development scans (A, original preprocessing; ddof = 1): COLIPRI 0.1807, CT-CLIP 0.2614 (`dev_margin_*.json`). A change of 1.0 SD equals the typical difference between two development patients.

## EM18: lung-aware preprocessing feasibility

**Run:** `runs/EM18_preproc_feasibility_20261221/` (`selection.csv`, `selection_manifest.json`, `jobs.json`, `encode_colipri.json`, `encode_ctclip.json`, `results.csv`).

### What ran

| | Planned | Ran | Note |
|---|---|---|---|
| Scans | 12 (score-blind selection, seed 2026122103) | 12 | |
| Strategy A + identity repeat | 12 × 2 models | 12 × 2 | repeat margin identical to A on all 24 (max abs difference 0.000 SD) |
| Strategy B (lung-centred crop) | 12 | **11** | case059_a_2 skipped by rule: its lung mask failed the reliability screen (extent 540 mm, doc 30), so no lung box can be trusted |
| Strategy C (lung-fit) | 12 | **11** | same skip |
| Failures | | 0 | |
| Coverage measured | all inputs | all 92 | |

**Feasibility criterion (doc 29):** B and C run without failure on ≥ 11 of 12 and coverage is measured on all. **Met** (11 of 12; the 12th was excluded by the pre-set mask rule, not by a failure).

### Coverage

| Scan | Model | A whole lung (min lobe) | B | C |
|---|---|---|---|---|
| *1 individual-scan row(s) withheld (D5)* |
| | CT-CLIP | 14.1 % (0 %) | 100 % (100 %) | 100 % (100 %) |
| *1 individual-scan row(s) withheld (D5)* |
| | CT-CLIP | 87.2 % (77.2 %) — estimate unreliable | not run | not run |
| other 10 scans | both | 100 % (100 %) | 100 % | 100 % |

case052_a_1 (lung on the first image) is 100 % of the **imaged** lung.

### Score change from A (development SD units)

Ten scans where A already covers the whole lung (case004_a_2 and case059_a_2 excluded), so any change comes from the strategy itself, not from recovered lung:

| Model | Strategy | n | Median change | Median absolute change | Range |
|---|---|---|---|---|---|
| COLIPRI | B | 10 | −0.10 | 0.10 | −0.88 to +0.05 |
| COLIPRI | C | 10 | −0.29 | 0.30 | −0.74 to +0.26 |
| CT-CLIP | B | 10 | −0.10 | 0.18 | −0.64 to +0.84 |
| CT-CLIP | C | 10 | **+0.65** | 0.65 | +0.03 to +1.16 (all 10 up) |

case004_a_2 (the one scan where coverage changes):

| Model | A margin (score) | B margin (score), change | C margin (score), change |
|---|---|---|---|
| COLIPRI | 0.113 (0.833) | 0.188 (0.936), +0.41 SD | 0.270 (0.979), +0.87 SD |
| CT-CLIP | −0.134 (0.408) | 0.172 (0.617), +1.17 SD | 0.371 (0.737), +1.93 SD |

### Reading

- **Observed:** both alternatives are technically feasible and restore full lung coverage on the one long scan where A loses three-quarters of the lung.
- **Observed:** on scans already fully covered, B is not neutral. The same lung, re-centred, moves COLIPRI by up to 0.88 SD and CT-CLIP by up to 0.84 SD. The context around the lung (abdomen, neck, table) affects the margin.
- **Observed:** C shifts CT-CLIP upward on all 10 fully covered scans (median +0.65 SD). This is the expected distribution shift of a changed voxel size and it is not a coverage effect. C must never be pooled with A or B (plan rule).
- **Not supported:** that B or C gives a more accurate emphysema signal. On case004_a_2 both alternatives **raise** the margin; one scan cannot say whether that is recovered information or a shift.
- **Not tested:** accuracy against any reference. No AUROC was computed on 12 scans.

### Proposed next step (not run; waits for the lead)

Expanded paired comparison A vs B (and C as a separate, labelled shift arm) on the 278 EM6 development scans:
- needs full lung masks for the development scans that do not have one (part of the ~300-scan segmentation proposal, 8–9 GPU h) plus about 1 GPU h of encoding;
- outputs: paired AUROC difference against report labels (development only, descriptive), coverage before and after, change distribution on fully covered scans;
- no strategy chosen on Cohort C; no threshold fitted.

## EM17: fine-texture sensitivity

**Run:** `runs/EM17_texture_20261221/` (`selection.json`, `jobs.json` with per-pair σ_diff / a₁ / σ₁ / shift, `encode_*.json`, `results.csv`, `texture_metrics.csv`, `em17_margin_vs_texture.png`). Scripts: `scripts/emphysema_preproc_experiments.py` (`prepare-em17`, `encode`, `analyse`, `texture`); figure `runs/test_logs/em17_figure.py`.

### What ran

- 6 development pairs (seed 2026122104): case028, case018, case001 (YA/B); case065, case053 (Br60f/Br40f); case041 (Bl56f/Br40f). Selection read no model score. 78 inputs per model, 156 encodes, **0 failures**.
- Per-pair parameters (from `jobs.json`): σ_diff 56.6–106.5 HU; unsharp a₁ 1.31–2.89; blur σ₁ 0.58–0.81 voxel; global shift −2.1 to −18.1 HU.
- Identity repeat: margin change **0.000** on all 6 pairs for both models (deterministic floor).

### Texture that reaches the model (median over 6 pairs, relative to the unchanged soft scan)

Fine-texture SD = SD of (x − Gaussian(x, σ = 1 voxel)) inside the valid lung, measured on each grid. The ratio is comparable **within** a grid; absolute values are not comparable across grids, because σ = 1 voxel means a different physical scale on each grid. Model grids are approximated by linear resampling to the model spacing (no crop, no clamp).

| Input | Fine-SD ratio: original / COLIPRI 2 mm / CT-CLIP grid | LAA-950 change (points): original / COLIPRI / CT-CLIP | Mean lung HU change |
|---|---|---|---|
| N 0.5 / 1 / 2 | 1.35 / 1.02 / 1.09 · 2.02 / 1.09 / 1.30 · 3.27 / 1.25 / 1.78 | +3.0 / +0.6 / +0.6 · +10.8 / +3.0 / +3.0 · +21.3 / +7.2 / +7.7 | 0 / +0.4 / +6.9 |
| U 0.5 / 1 / 2 | 1.63 / 1.33 / 1.51 · 2.23 / 1.66 / 2.01 · 3.31 / 2.24 / 2.87 | +4.7 / +2.6 / +2.7 · +12.8 / +9.1 / +9.1 · +24.7 / +19.0 / +19.2 | −4.4 / −7.1 / −5.8 |
| G | 1.00 / 1.00 / 1.00 | +0.2 / +0.1 / +0.1 | −4.5 |
| **Real sharp reconstruction** | **2.29 / 1.39 / 1.94** | **+12.4 / +4.8 / +4.8** | −4.6 |
| Bsharp 0.5 / 1 / 2 | 2.03 / 1.34 / 1.74 · 1.00 / 1.05 / 1.02 · 0.40 / 0.71 / 0.53 | +12.1 / +4.3 / +4.4 · +0.6 / 0.0 / 0.0 · −0.3 / −0.2 / −0.2 | −4.2 / −2.4 / +3.2 |

**Observed:** COLIPRI's 2 mm resampling removes most of the fine-texture difference between the two reconstructions (ratio 2.29 → 1.39), and the LAA-950 gap on that grid falls from 12.4 to 4.8 points. The CT-CLIP grid keeps more of it (1.94).

### Margin change (development SD units; median, range over 6 pairs; vs the unchanged soft scan)

| Input | COLIPRI | CT-CLIP |
|---|---|---|
| I repeat | 0.000 (0.000 to 0.000) | 0.000 (0.000 to 0.000) |
| G (broad shift only) | +0.02 (0.00 to +0.09) | +0.03 (−0.04 to +0.09) |
| N 0.5 / 1 / 2 | +0.00 / +0.03 / −0.00 (range −0.32 to +0.22) | +0.03 / +0.13 / +0.09 (range −0.15 to +0.42) |
| U 0.5 / 1 / 2 | **+0.09 / +0.22 / +0.57** (range −0.15 to +0.94) | −0.02 / −0.06 / −0.16 (range −0.40 to +0.10) |
| **Real sharp reconstruction** | **+0.15** (−0.45 to +0.52) | **−0.06** (−0.10 to +0.45) |
| Bsharp 0.5 / 1 / 2 | +0.15 / +0.03 / +0.00 (range −0.49 to +0.53) | −0.02 / +0.07 / +0.04 (range −0.23 to +0.61) |

### Reading (within the plan's fixed limits)

- **Observed, COLIPRI:** a monotone dose-response to unsharp masking (median +0.09, +0.22, +0.57 SD), well above the identity floor (0.000) and the broad-shift control G (+0.02). Added white noise of the same fine-SD size gives no consistent change. Blurring the sharp scan back to the soft scan's texture (Bsharp 1) brings the median change from +0.15 to +0.03.
- **Observed, CT-CLIP:** all median changes are within ±0.16 SD. Unsharp masking gives a small monotone **decrease**; noise a small, non-monotone increase.
- **Supported:** COLIPRI's margin responds to edge-enhancing high-frequency change, not to added noise. That fits the earlier observation (EM12) that COLIPRI moves more than CT-CLIP between real reconstructions (median +0.22 vs +0.01 SD on 60 pairs).
- **Not supported:** that either model is "texture-insensitive". CT-CLIP's small changes are not monotone across all transformations, and the plan's rule needs a monotone dose-response compared with the floor and G.
- **Per-patient spread is large:** the real sharp change runs from −0.45 to +0.52 SD for COLIPRI. The median hides one pair (case041) where sharpening lowers the margin.
- **Plan limits apply:** artificial noise, sharpening and blur do not reproduce a reconstruction kernel; 6 patients; descriptive only, no p-values; nothing here bears on diagnostic accuracy.
- **Deviation:** the model-grid texture values are an approximation (linear resampling only, no crop or clamp), stated above. Second deviation, found during package verification: σ_diff used the aorta eroded **2** voxels, while the plan refers to the EM12 factor, which erodes **3** voxels (whole aorta if < 200 voxels remain). This changes only the N-transformation strength; it was not corrected after the results were seen.

## Phase 5 note on EM17 (brief §12; results unchanged, not rerun)

- **Wording to use:** under the tested conditions, the EM17 perturbations produced relatively small median changes in CT-CLIP's margin (within ±0.16 development SD). This does not show that CT-CLIP ignores texture.
- **Disclosed:**
  - model-grid texture was approximated by linear resampling, with no crop or clamp;
  - σ_diff used a 2-voxel aorta erosion instead of EM12's 3 voxels.

  Both are deviations, kept as run.
- **Status:** EM17 is preserved as run. There is no rerun.
