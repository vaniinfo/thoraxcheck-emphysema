# 66. Results: lung-edge experiment, stage 1 (synthetic)

*2026-12-26. Approved as synthetic work only (D32). Design `configs/edge_experiment_v1.json`, committed before the run (`d0a3900`). Local run `EB1_edge_synthetic_20261226`. **Synthetic lungs only: no patient data, no reader, no anatomical or clinical validation.***

## 1. Answer

- **The targeted method (E3) failed two of its five acceptance criteria and is not proposed.**
- **No erosion method is adopted in its place.** Each one also has a measured cost (section 3).
- The main lesson is a trade-off. E3 removes the most non-lung tissue and keeps almost all edge emphysema, but **it deletes about two thirds of a dense scar at the lung edge**. HU alone cannot tell a scar from chest wall.
- Production methods A–D are unchanged. Stage 2 on real scans was not started.

## 2. Acceptance criteria (evaluation images, slices up to 1.5 mm, 216 images per method)

| # | Criterion | Result | |
|---|---|---|---|
| A1 | loses less low-density edge lung than E1, in all 24 comparisons | 24 of 24 | pass |
| A2 | removes at least as much non-lung tissue as E1, in all 18 comparisons | 18 of 18 | pass |
| A3 | largest LAA-950 bias at most 0.5 points and not above E1 | 0.486 (E1: 1.001) | pass, narrowly |
| A4 | largest bias from removing dense lung voxels at most 0.2 points | **0.274**; above the limit in 6 of 216 images | **fail** |
| A5 | at least 80 % of the scar kept in every image | **lowest 30.7 %, mean 32.2 %** | **fail** |

The limits 0.5, 0.2 and 80 % were engineering choices made before the run. They are not clinical limits.

## 3. The methods compared

Slices up to 1.5 mm; mean over 216 images per method. "Bias" is LAA-950 (at or below −950 HU) minus the value in the exactly known lung region of the same image.

| Method | Non-lung removed | Genuine lung removed | Low-density edge lung lost | Scar kept | Volume error | Bias, points: mean (lowest to highest) |
|---|---:|---:|---:|---:|---:|---|
| E0 unchanged | 0 % | 0 mL | 0 % | 100 % | +1.6 % | −0.05 (−0.76 to +0.35) |
| E1 one voxel (as Methods B, D) | 41.6 % | 11.8 mL | 1.52 % | 88.8 % | −3.6 % | −0.18 (−1.00 to +0.28) |
| E2, 0.5 mm | 0 % | 0 mL | 0 % | 100 % | +1.6 % | same as E0: 0.5 mm is less than one voxel |
| E2, 1.0 mm | 28.0 % | 9.6 mL | 1.02 % | 88.9 % | −2.5 % | −0.40 (−1.79 to +0.35) |
| E2, 1.5 mm | 56.2 % | 23.0 mL | 4.21 % | 75.0 % | −7.7 % | −1.43 (−4.28 to +0.48) |
| E3 targeted | **83.6 %** | **2.1 mL** | **0.05 %** | **32.2 %** | −0.7 % | +0.10 (0.00 to +0.49) |

The synthetic lungs are small (about 260–330 mL each), so the mL values are not those of a patient.

## 4. Slice thickness

| Method | | 0.75 mm | 1.0 mm | 1.5 mm | 3.0 mm | 5.0 mm |
|---|---|---:|---:|---:|---:|---:|
| E1 | low-density edge lung lost | 0.9 % | 1.2 % | 2.5 % | 8.4 % | **18.6 %** |
| | mean bias, points | −0.08 | −0.16 | −0.30 | −0.46 | −0.46 |
| E2, 1.0 mm | low-density edge lung lost | 1.4 % | 1.7 % | not corrected | not corrected | not corrected |
| | mean bias, points | −0.54 | −0.61 | −0.03 | −0.02 | −0.01 |
| E3 | low-density edge lung lost | 0.05 % | 0.05 % | 0.05 % | 0.16 % | 0.35 % |
| | mean bias, points | +0.11 | +0.10 | +0.08 | +0.07 | +0.06 |

- **One voxel is not a fixed distance.** The loss with E1, the rule inside Methods B and D, grows with slice thickness.
- **E2 jumps** where the slice becomes thicker than its distance, because it then corrects nothing.
- For the same object at the five slice thicknesses, the bias varied by 0.44 points for E1, 0.64 for E2 (1.0 mm) and 0.03 for E3 (median; largest 1.61, 1.82 and 0.21).

## 5. Bias from removing dense voxels

Trimming also removes genuine lung. If the removed lung is denser or less dense than the rest, LAA-950 shifts although nothing false was removed.

- E1: mean −0.15 points (−0.99 to +0.30). **The direction depends on the kernel:** +0.06 with the smooth one (dense lung removed) and −0.37 with the sharp one (more low-density voxels removed).
- E3: mean +0.06 points (0 to +0.27). It always shifts LAA-950 **up**, because it only removes dense voxels.
- **A method like E3 therefore pushes LAA-950 towards the 5 % criterion by construction.** This is why A4 was set.

## 6. Other findings

- **Low-density air outside the lung is not removed by E3** (2.6 mL left; mean bias +0.24 points in that scenario). E1 removes most of it.
- **The kernel matters more than the edge.** The simulated sharp kernel gave up to 20.3 % LAA-950 in a lung without emphysema; the smooth kernel at most 0.09 %. No edge method corrects this. The simulated sharp kernel is more severe than typical real ones.

## 7. Limits

- Simple shapes; no vessels, airways or fissures. Segmentation errors were planted, not made by a real model.
- Two evaluation lungs. The 216 images are combinations of the same two, **not independent samples**, so no confidence interval is given.
- E3 was tuned on 32 separate development images. Several chosen settings lie at the end of the tested range, so better ones may exist.
- The 0.7 mm slices of `64` were replaced by 0.75 mm.
- While the program was being written, a short trial on a throw-away object was seen before the design was committed. No limit was changed after it.

## 8. What this means for `64` stage 2

The rule in `64` §4 allowed E2 "with a separate edge report" if E3 failed. The later instruction of the project lead takes precedence: **no erosion method is adopted automatically.** Options are in `72` §9.
