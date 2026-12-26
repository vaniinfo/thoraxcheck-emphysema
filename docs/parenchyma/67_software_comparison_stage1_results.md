# 67. Results: same CT, same mask, independent software

*2026-12-26. Stage 1 of `63`; installation approved (D33). Design `configs/software_comparison_v1.json`, committed before any value was compared (`0c10cea`). Local run `SC1_software_comparison_20261226`. **This checks arithmetic, file reading and geometry. The masks are ours, so it says nothing about anatomy or clinical accuracy.***

## 1. Answer

**All 14 cases gave the expected result:** 4 synthetic scans with known counts, and 10 development scans with Methods A–D (44 comparisons). No case failed.

| Quantity | Compared with | Largest difference |
|---|---|---|
| Voxel count | Slicer Segment Statistics, VTK | 0 |
| Voxels below −950 HU | CIP, VTK | 0 |
| Voxels at or below −950 HU | VTK | 0 |
| LAA-950 (below −950 HU) | CIP | below 10⁻¹⁴ points |
| Lung volume | Slicer, CIP | 5 × 10⁻⁸ relative (rounding of the stored voxel size) |
| Low-attenuation volume | VTK count × Slicer voxel volume | below 10⁻⁷ mL |
| Perc15; mean HU | CIP; Slicer and CIP | 0 |
| Histogram, 10 HU steps | VTK | identical |
| Position of the scan corners and mask centre | Slicer | 10⁻⁶ mm |

## 2. Two differences, both explained

| Quantity | Difference | Cause |
|---|---|---|
| **Median HU, Slicer** | exactly 1 HU lower in 42 of 44; 0.01 HU in the other two | Slicer takes the median from a histogram. In a test with nine voxels all equal to 5, its library returned 4. CIP's median equals ours |
| **Standard deviation, Slicer** | up to 0.002 HU | Slicer divides by n − 1, we divide by n. After conversion, the difference is below 10⁻¹¹ HU |

The frozen design had no limit for these two, so they are reported here and not counted as passed. Neither quantity enters LAA-950. Our method was not changed.

## 3. Not available in the other software

| Measure | Situation |
|---|---|
| LAA-950 with "at or below −950 HU" | CIP offers only "below". The inclusive count was checked with the VTK histogram |
| Low-attenuation volume | CIP does not report it; calculated from Slicer's parts |
| Perc15 | not in Slicer Segment Statistics; taken from CIP |
| **SlicerCIP as an extension** | **no build exists for this Slicer version.** CIP's official Python source was run inside Slicer instead. The SlicerCIP user interface was therefore not tested |

## 4. Selection

33 development scans were eligible. By the rule fixed in advance, the first five with a soft and the first five with a sharp kernel were taken, in the order of their research code. No LAA-950 value, label or method difference was used. No new segmentation was made, and nothing left the computer.

## 5. What is independent, and what is not

- **Independent:** file reading (Slicer's own reader against nibabel), geometry, voxel counting, histogram, volume.
- **Shared:** the CT files and masks are ours. CIP uses the same numerical library (numpy) as we do for percentiles and sums.
- **Adaptations supplied from outside; CIP's files were not changed:**
  1. a table function that newer pandas versions removed;
  2. the list of region codes, generated with CIP's own template;
  3. reading of CIP's colour table (display only).

## 6. Faults in our own scripts

Three attempts were needed. The first two stopped **before any value was produced**: a CIP folder was missing from our partial copy, and one VTK call had the wrong name. Both were corrected in our script. The frozen design was not changed.

## 7. Software used

| Software | Version | Licence |
|---|---|---|
| 3D Slicer | 5.12.4, revision 34645; 268,839,640 bytes; SHA-512 checked | Slicer licence (BSD-style; research use statement) |
| Chest Imaging Platform, Python source | commit `c73ca30` | CIP licence (BSD-style) |

Both are on the D: drive outside the repository, without system installation. **Nothing from them is in Git.**

## 8. What this does not show

- That the masks are right.
- That Method A equals the region used by any commercial product.
- Agreement when each program makes its own mask. That is stage 2 of `63`, not approved.
