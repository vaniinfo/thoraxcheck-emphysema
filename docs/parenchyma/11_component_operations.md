# Phase 2: the separate effect of each mask operation (airway lumen, airway wall, vessels, boundary erosion)

*Same run and sample as `10` (n = 33). **Method B is unchanged.** All numbers are exact voxel counts. There is no sampling, and no voxel is chosen by its HU value. Per-scan values are in the run folder only.*

## 1. How the operations were separated

Each lung voxel gets a 7-bit code (`src/lung_ct/parenchyma/components.py`):

| Bit | Operation | Definition |
|---|---|---|
| E | outer-boundary erosion | lung voxel removed by `binary_erosion(lung, 1 iteration, 6-connected)` (frozen) |
| L | airway lumen | `lung_vessels/lung_airways` as segmented |
| R | frozen lumen dilation ring | `binary_dilation(lumen, 1)` minus the lumen (frozen) |
| W | airway wall | `lung_vessels/lung_airways_wall` as segmented |
| Ar | pulmonary arteries | as segmented |
| V | pulmonary veins | as segmented |
| M | trachea, aorta, heart | as segmented |

A set of operations keeps the lung voxels whose code shares no bit with the set. One count table per scan (code × lobe → voxels, voxels < −950, < −910, ≤ −950, ΣHU) then gives every comparison exactly. The table reproduces methods A–D exactly on all 33 scans; this was checked during the run.

## 2. Which structures each method excludes

| Structure | A | B (frozen) | C | D |
|---|---|---|---|---|
| Outer boundary, 1 voxel (E) | – | ✓ | – | ✓ |
| Airway lumen (L) | – | ✓ | ✓ | ✓ |
| Ring of 1 voxel around the lumen (R) | – | ✓ | – | ✓ |
| Airway wall (W) | – | **partly**: only where the wall lies inside the lumen ring | ✓ | ✓ |
| Pulmonary arteries (Ar) | – | – | ✓ | ✓ |
| Pulmonary veins (V) | – | – | ✓ | ✓ |
| Trachea / aorta / heart (M) | – | – | ✓ | ✓ |
| Unsegmented small vessels and airways | – | – | – | – |

The M masks never overlapped the lobe masks in any of the 33 scans, so M had no effect anywhere (§3).

## 3. Each operation alone, starting from the whole lung (method A); whole lung, n = 33

"Removed tissue LAA-950" is the share below −950 HU among the voxels the operation removes.
- If it is lower than the lung's LAA-950, removing that tissue raises the lung's LAA-950.
- If it is higher, removing it lowers the lung's LAA-950.

| Operation alone | Δ LAA-950 vs A, points: median (IQR) | Range | Up / down | Removed mL, median (range) | Removed below −950, mL, median (max) | Removed tissue LAA-950, median |
|---|---|---|---|---|---|---|
| Boundary erosion (E) | +0.001 (−0.002 to +0.016) | **−0.672 to +0.218** | 17 / 16 | 215 (101–342) | 0.17 (76.6) | 0.09 % |
| Airway lumen (L) | −0.024 (−0.056 to −0.010) | −0.129 to +0.001 | 3 / 30 | 15 (4–41) | 1.18 (9.6) | 7.6 % |
| Airway lumen, frozen dilated (L+R) | −0.023 (−0.042 to −0.010) | −0.106 to +0.005 | 3 / 30 | 35 (8–82) | 1.20 (10.5) | 3.3 % |
| Airway wall (W) | +0.003 (0.000 to +0.009) | 0.000 to +0.090 | 33 / 0 | 58 (18–121) | 0.002 (3.9) | 0.003 % |
| Airway lumen + wall (L+W) | −0.018 (−0.036 to −0.001) | −0.099 to +0.018 | 6 / 27 | 72 (22–162) | 1.29 (13.5) | 1.7 % |
| Arteries (Ar) | +0.008 (+0.001 to +0.020) | 0.000 to +0.228 | 33 / 0 | 120 (52–184) | 0.001 (3.6) | 0.001 % |
| Veins (V) | +0.008 (+0.001 to +0.020) | 0.000 to +0.264 | 33 / 0 | 126 (47–217) | 0.004 (4.8) | 0.003 % |
| Vessels (Ar+V) | +0.017 (+0.001 to +0.041) | 0.000 to +0.507 | 33 / 0 | 247 (99–401) | 0.004 (8.4) | 0.002 % |
| Trachea / aorta / heart (M) | 0 | 0 | 0 / 0 | 0 | 0 | — |
| Airway + vessels (= C) | −0.009 (−0.022 to +0.027) | −0.070 to +0.508 | 11 / 22 | 315 (120–534) | 1.32 (22.0) | 0.48 % |
| Erosion + vessels (no airway step) | +0.015 (0.000 to +0.058) | −0.217 to +0.746 | 23 / 10 | 446 (196–693) | 0.17 (83.6) | 0.04 % |
| B (= E+L+R) | −0.016 (−0.035 to 0.000) | −0.691 to +0.170 | 8 / 25 | 248 (109–388) | 1.59 (82.3) | 0.69 % |
| B + wall | −0.016 (−0.035 to +0.001) | −0.647 to +0.215 | 9 / 24 | 289 (122–433) | 1.59 (84.5) | 0.59 % |
| B + vessels | −0.009 (−0.022 to +0.021) | −0.238 to +0.673 | 10 / 23 | 476 (204–755) | 1.59 (89.3) | 0.33 % |
| D (all) | −0.009 (−0.022 to +0.024) | −0.188 to +0.724 | 12 / 21 | 515 (217–824) | 1.59 (91.4) | 0.31 % |

What this shows:
- **Vessels always raise LAA-950.** The vessel masks remove a median 247 mL (5–6 % of the lung), and almost none of it is below −950. The rise is proportional to the lung's own LAA-950, so it is tiny in lungs with very low LAA-950.
- **The airway lumen almost always lowers LAA-950**, because it contains air. The frozen method already removes it, dilated by one voxel.
- **The airway wall raises LAA-950 slightly** (dense tissue). The frozen method removes it only where it falls inside the lumen ring.
- **Erosion has no consistent direction.** It removes 101–342 mL of boundary voxels. Usually they are slightly denser than the lung (partial volume with chest wall and fissures). In one scan they held 77 mL below −950: the low-attenuation lung edge that also flips one lobe's classification (`10` §5). That scan is first in the visual-QA queue.

## 4. Order-independent contributions (Shapley values), whole lung

A sequential split depends on the order of the steps. The Shapley value averages each operation's marginal effect over **all orders**, so the contributions add up exactly to the total change. Units: percentage points of LAA-950. Mean (95 % CI) over 33 scans; in brackets, the median over the 7 scans with LAA-950 ≥ 1 % with method A.

| Decomposition | Erosion | Airway lumen (frozen dilated / exact) | Airway wall | Arteries | Veins | Mediastinal | Total |
|---|---|---|---|---|---|---|---|
| A → D | +0.006 (−0.043 to +0.055) [+0.079] | −0.034 (−0.045 to −0.022) [−0.048] | +0.010 (+0.003 to +0.017) [+0.030] | +0.034 (+0.010 to +0.058) [+0.071] | +0.036 (+0.009 to +0.063) [+0.081] | 0 | +0.052 (−0.016 to +0.120) [+0.201] |
| A → C | — | −0.037 (−0.050 to −0.024) [−0.061] | +0.013 (+0.004 to +0.021) [+0.035] | +0.033 (+0.009 to +0.057) [+0.069] | +0.035 (+0.009 to +0.062) [+0.079] | 0 | +0.044 (−0.010 to +0.098) [+0.144] |
| B → D | — | — | +0.008 (+0.003 to +0.013) [+0.024] | +0.034 (+0.010 to +0.058) [+0.074] | +0.036 (+0.009 to +0.063) [+0.081] | 0 | +0.077 (+0.021 to +0.133) [+0.174] |

From the frozen method to method D:
- **arteries and veins together account for about 90 % of the change** (43.6 % + 46.2 % of the mean);
- the airway wall accounts for about 10 %;
- mediastinal structures account for nothing.

From A to C, the lumen's negative contribution offsets most of the vessels' positive contribution in lungs with very low LAA-950.

## 5. Sequential paths (order-dependent; for orientation)

| Path | Step | Median change (points) | Up / down |
|---|---|---|---|
| Frozen first | 1 erosion | +0.001 | 17 / 16 |
| | 2 airway lumen dilated (= B) | −0.019 | 3 / 30 |
| | 3 airway wall | +0.002 | 28 / 0 |
| | 4 vessels | +0.015 | 28 / 0 |
| | 5 mediastinal (= D) | 0 | 0 / 0 |
| Parenchyma first | 1 airway lumen + wall | −0.018 | 6 / 27 |
| | 2 vessels | +0.015 | 28 / 0 |
| | 3 mediastinal (= C) | 0 | 0 / 0 |
| | 4 erosion + dilation ring (= D) | +0.002 | 24 / 4 |

## 6. What this means for the clinical lead's question

"Exclude trachea, mediastinal vessels, intrapulmonary vessels and airways":
- **Trachea and mediastinal vessels:** already outside the lobe masks in all 33 scans; excluding them changes nothing.
- **Intrapulmonary vessels:** excluding the segmented ones raises LAA-950 by a few percent of its value. Relative to B: median +5.6 %, range 3.9–6.6 % in scans ≥ 1 %.
- **Airways:** the lumen is already removed by the frozen method. Adding the wall is a small further rise.

At the 15 % criterion, this rise matters only for scans within about 0.6 points below 15 % (`10` §5). None was available in this sample. The proportional rise was observed only up to about 13 % whole-lung LAA-950; it is not extrapolated to more extensive emphysema.

## Correction note (2026-12-25, Phase 3)

Wording corrected on instruction of the project lead; no number changed. "Near-normal" was replaced by "predominantly low LAA-950 values": LAA-950 alone does not show that a lung is normal. Whole-lung classification agreement is now kept apart from lobar threshold crossings; the 15 % criterion is a proposed whole-lung research criterion and is not assumed to apply to single lobes. The lobar crossing in PQ-71 is described separately in `21`. Effects seen here are not extrapolated to more extensive emphysema.
