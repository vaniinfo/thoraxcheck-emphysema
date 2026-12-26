# 71. Amendments after the independent scientific review

*2026-12-26 (D36). Every number was checked again in the saved local results. **Earlier dated texts are not rewritten;** short amendment notes in `60`, `61` and `RESEARCH_TOPICS.md` point here. Where this document and an older one differ, this one applies.*

## 1. What the two analyses are

The 5 % analysis (`60`) and the DICOM tests (`61`) are accepted as **technical verification**: the files are read correctly, and the arithmetic is right. They are **not anatomical validation** (no person has checked the masks) and **not clinical validation** (there is no physician reference).

## 2. Statements to use

| Topic | Say | Do not say |
|---|---|---|
| No crossing between methods A–D | "No scan changed side in this sample, which had no scan near 5 %" | that the methods are equivalent, or that the choice does not matter |
| The three scans at or above 5 % | "All three used a sharp kernel, which can raise LAA-950. Their true status is unknown" | that they are false positives |
| Vessel and airway exclusion | "An established step; we document its effect" | that the exclusion itself is new |
| The 5 % value | "A proposed research criterion from published work" | that it is universal, or validated for Methods B, C or D |
| Agreement with other software | "The same input gave the same numbers" | that the result is accurate, or that programs are interchangeable. That needs limits justified in advance |

## 3. Numbers checked and made precise

**a) The gap around 5 %.** `60` states "no scan between 4.2 and 10.5 %". This is right for the inclusive rule only.

| Whole lung, 33 scans | A | B | C | D |
|---|---:|---:|---:|---:|
| Highest below 5 %, at or below −950 HU | 3.801 | 3.973 | 3.950 | 4.127 |
| Lowest above 5 %, at or below −950 HU | 11.229 | 10.550 | 11.719 | 11.070 |
| Highest below 5 %, below −950 HU | 3.695 | 3.861 | 3.839 | 4.011 |
| Lowest above 5 %, below −950 HU | 10.912 | **10.221** | 11.420 | 10.724 |

**No value under any method or rule lies between 4.13 and 10.22 %.** Behaviour near 5 % cannot be inferred from this sample.

**b) Kernel.** 33 scans: 24 soft, 9 sharp. Three sharp-kernel scans are at or above 5 %. The highest soft-kernel value under any method or rule is 3.01 % (Method D, at or below −950 HU; 2.90 % with Method A). Kernel and level are therefore fully mixed at the upper end, and the sample cannot separate them.

**c) From Method B to Method D (removing vessels and airway walls).** Two older counts look different, but only the rounding differs:

| 33 scans, below −950 HU | Up | Down | Same |
|---|---:|---:|---:|
| **Exact counts** | **28** | **0** | **5** |
| rounded to 3 decimals (`10`, `RESEARCH_TOPICS.md`) | 24 | 0 | 9 |
| rounded to 2 decimals | 20 | 0 | 13 |

In the 5 unchanged scans there is no low-density voxel at all, so nothing could change. Addendum, 5 scans: 5 up with exact counts; 4 up and 1 same when rounded to 3 decimals. **Use 28 / 0 / 5.**

**d) DICOM measurements.** 11 series loaded and 9 refused. The 22 comparisons were:
- **18 with the full engine** (9 series, 2 masks each);
- **4 with the statistics function only** (V06 and V07). The engine refused these scans because of untagged GE padding.

"22 of 22" is correct for the arithmetic and must not be read as 22 full engine runs.

## 4. Conclusions that stay

- Counts, volumes and densities are calculated correctly from a given mask.
- Method choice changed whole-lung LAA-950 by up to 0.74 points against Method A, and by up to 1.21 points between any two methods (C against B), in the 33 scans. The effect near 5 % is not known.
- Nothing here supports a diagnosis.
