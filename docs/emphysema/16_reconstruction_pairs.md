# EM4: sharp versus soft reconstructions of the same acquisition (2026-12-21)

**Runs:**
- Quantification: `runs/EM1_quant_recon_pairs15_20261221_120456` (30/30 scans measured).
- Comparison: `runs/EM4_recon_compare_20261221_124811` (`pairs.csv`). Script: `scripts/emphysema_recon_compare.py`.
- Case list: `runs/test_logs/cases_em_recon_pairs15.json`.

**Status:** descriptive. With n = 15 pairs there are no hypothesis tests. Agreement between reconstructions is
consistency, not correctness. A value that does not change with the kernel can still be wrong.

## 1. Pairs

All 15 pairs share every acquisition field in the CT-RATE metadata (same patient, same scan session, same contrast
phase, same coverage).

| Pair type | n | Sharp | Soft | Geometry |
|---|---|---|---|---|
| Kernel only | 4 | Siemens Bl56f | Br40f | same: 1.5 mm inferred, z 1.25 mm |
| Kernel + geometry | 11 | Philips "YA" (HRCT) | "B" | sharp z 1.5 mm, pixel 0.34 mm; soft z 0.75 mm, pixel 0.68 mm |

In the 11 Philips pairs the **sharp** series has the **thicker** slices, so kernel and thickness push in opposite
directions. Their effects cannot be separated from these pairs.

Report-positive pairs: 3 of 15.

## 2. Densitometry

| Measure (sharp minus soft) | Median | Range |
|---|---|---|
| LAA-950, points | +8.6 | +1.5 to +27.0; positive in 15/15 |
| — kernel only | +8.8 | +6.7 to +27.0 |
| — kernel + geometry | +7.0 | +1.5 to +16.7 |
| LAA-910, points | +17.1 | — |
| Perc15, HU | −46 | −30 to −67 |
| Lung volume | ≤ 0.4 % | except case005: −6.4 % |
| Noise (aorta SD) | sharp 46–123 HU; soft 12–19 HU | — |

**Soft-reconstruction LAA-950:**
- 13 of 15 are below 0.2 %.
- Exceptions: one report-positive pair above 25 % and one report-negative pair below 1 %.
- The other two report-positive pairs have soft values below 0.2 %.

**Sharp-reconstruction LAA-950:**
- Every scan exceeds 1.6 %.
- 9 of the 12 report-negative pairs are above 3 %, with a maximum of 27.8 %.

At −950 the sharp series behaves mostly as a noise measurement. This is the reason QIBA requires a smooth kernel.

**Regional agreement:**
- Most-affected lobe agrees in 7/15 pairs.
- The sign of upper-minus-lower LAA-950 agrees in 10/15.
- In the soft series the upper-minus-lower differences are mostly within ±0.03 points, so the sign carries little information.

## 3. Consequences for the pipeline

- **A kernel flag is required, not optional.** Without it, a sharp report-negative scan reads higher than most soft report-positive scans. The EM1 engine already sets `sharp_kernel` / `kernel_unknown`. This needs keeping in any reader-facing output.
- **Pool kernels only after stratification.** No sharp-to-soft correction is proposed: 15 pairs from two vendors are not enough to fit one.
- **The EM3 cohort is 55 soft / 5 sharp**, so the sharp-kernel finding will be thinly represented in physician grading.

## 4. Model outputs on the pairs

- **CLIP scores (PX04, ens_embed "emphysema"):** run `runs/EM4_recon_compare_20261221_131512` (columns `<model>_<target>_sharp/soft/diff`). The scale is the spread (SD) of scores across development scans.

  | Model | Median \|sharp − soft\| | Max | Median as a share of the development SD | Sharp higher |
  |---|---|---|---|---|
  | COLIPRI | 0.0016 | 0.0029 | 0.51 SD | 12/15 |
  | CT-CLIP | 0.018 | 0.081 | 0.10 SD | 8/15 |

  **What this shows:**
  - Relative to how much scores vary between patients, CT-CLIP moves least between reconstructions. COLIPRI's score range is very narrow, so its small shifts are half a between-patient SD.
  - Neither model shows the large one-way shift of LAA-950, where sharp reconstructions read well above every soft one.
  - This is consistency only. Both models were trained on CT-RATE reconstructions of both types, which could explain it.
- **LVLM answers (PX05, NV-Reason-CT):** run `runs/EM4_recon_compare_20261221_151243`.
  - Sharp and soft agree on P0 mention, P2 yes/no, P4 subtype and P5 distribution in 15/15 pairs.
  - The P7 grade agrees in 14/15.
  - P2 is "yes" for 2 of the 3 report-positive pairs and "no" for the third.
  - Details are in the PX05 RESULT, section 4.

Superseded for the robustness analysis by `20_reconstruction_robustness.md` (EM7, 2026-12-21): same-acquisition check, Bland–Altman, standardised model comparison, preprocessing inspection, Cohort B.
