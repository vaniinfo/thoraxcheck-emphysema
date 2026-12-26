# 77. Does leaving out vessels and airways reduce the effect of the kernel?

*2026-12-26. Approved as a single exception for Cohort B (D43). Design and program were committed before any result was calculated (`0aee691`, `configs/kernel_exclusion_pairs_v1.json`). Exploratory; reused development pairs; masks not reviewed by a person.*

> **Amendment of 2026-12-26 (Q05, D49). It replaces the wording below where they differ. The numbers are unchanged.**
> - **Scope:** exploratory, reused development pairs, 45 of 60 complete. Read "No" in section 1 as: *exclusion did not reduce the measured gap in the patients studied.* It says nothing about all scanners or disease severities, about cause, or about which method is clinically better.
> - **Main result:** the median of the *contrast within each patient*, (C sharp − C soft) − (A sharp − A soft), is +0.29 points (95 % interval 0.21 to 0.42; larger in 42 of 45). The median gaps, 7.97 (A) and 8.28 (C), are separate summaries. Their difference is not the main result.
> - **Missing pairs:** 24 images of 15 patients were refused, 14 patients from Siemens and 1 from Philips. Of 22 kernel-only pairs, 8 remained. The other 37 pairs also differ in slice geometry.
> - **96 and 90 images:** the control with the earlier study covers 96 single images. The 45 complete pairs use 90 of them; 6 belong to incomplete pairs.
> - **Section 4, "the effect comes from the image intensities, not from the masks", is too strong.** Correct: in the 8 pairs with identical grids the effect persisted with the same masks for both images. This is *consistent with* a contribution from image intensity. It does not prove that masks play no part. That both images come from one acquisition is probable, not confirmed.
> - **Intervals** hold for the measured patients and these unreviewed masks. They are not a measure of clinical accuracy. The secondary rows are not corrected for their number.

## 1. Answer

**No. In these pairs it made the difference slightly larger.** With Method A, a sharp image gave a median of 7.97 points more LAA-950 than a soft image of the same patient. Leaving out the segmented vessels and airways (Method C) added a median of **0.29 points** to that difference (95 % interval 0.21 to 0.42; larger in 42 of 45 pairs).

The added part is small beside the kernel effect itself. Choosing another method does not make sharp images usable.

## 2. What was compared

- 60 patients, each with a sharp and a soft image. Existing CT and masks only.
- The question in one formula: (C sharp − C soft) − (A sharp − A soft), in percentage points, at or below −950 HU.
- **Positive = the gap between the two images is larger with Method C.** It does not mean better or worse for a patient.
- Same acquisition is recorded as *probable*, not confirmed.

| | Pairs |
|---|---:|
| Available | 60 |
| Excluded: highest HU above 4095 in one or both images (24 images) | 15 |
| **Used** | **45** |
| – only the kernel differs (Siemens) | 8 |
| – kernel and slice geometry differ (Philips) | 37 |

Control: Method B, counted below −950 HU, gave the values of the earlier study in 96 of 96 images.

## 3. Results

**Gap between sharp and soft, in points (45 pairs)**

| Method | Soft, median LAA-950 | Sharp, median LAA-950 | Gap, median (95 % interval) | Gap, mean |
|---|---:|---:|---|---:|
| A whole lung | 0.12 | 8.04 | 7.97 (5.86–12.45) | 9.30 |
| B edge and airway lumen left out | 0.10 | 8.05 | 8.03 (5.35–12.71) | 9.35 |
| C vessels and airways left out | 0.11 | 8.30 | 8.28 (6.07–13.03) | 9.63 |
| D all left out | 0.11 | 8.42 | 8.40 (5.70–13.34) | 9.71 |

The sharp image was higher in 45 of 45 pairs with every method.

**Difference between methods in that gap**

| Contrast | Median (95 % interval) | Mean (95 % interval) | Larger / smaller |
|---|---|---|---|
| **C − A (main question)** | **0.29 (0.21 to 0.42)** | 0.33 (0.25 to 0.40) | 42 / 3 |
| B − A | 0.06 (0.00 to 0.16) | 0.05 (−0.02 to 0.12) | 27 / 18 |
| D − A | 0.37 (0.26 to 0.55) | 0.41 (0.29 to 0.53) | 40 / 5 |
| D − B | 0.34 (0.22 to 0.41) | 0.36 (0.29 to 0.43) | 45 / 0 |
| D − C | 0.11 (0.04 to 0.20) | 0.08 (0.01 to 0.15) | 36 / 9 |

Only C − A was the main question. The other rows are descriptive and not corrected for the number of comparisons. The lower limit of the B − A median is −0.004.

**Checks of the main result**

| Subset | Pairs | Median (95 % interval) |
|---|---:|---|
| Counted below −950 HU | 45 | 0.28 (0.20 to 0.41) |
| Without the pair with a known quality concern | 44 | 0.30 (0.21 to 0.43) |
| Only the kernel differs | 8 | 0.31 (0.07 to 0.43) |
| Kernel and geometry differ | 37 | 0.29 (0.17 to 0.44) |
| Same soft masks used for both images | 8 | 0.33 (0.08 to 0.43) |
| Same sharp masks used for both images | 8 | 0.35 (0.07 to 0.45) |

## 4. Where the change comes from

Exact split of the main result (medians, in points):

- **Smaller lung volume to divide by: +0.55.** Vessels are mostly dense. Without them, the same number of dark voxels is a larger share.
- **Dark voxels removed with the airways and vessels: −0.32.** In sharp images, more of the removed voxels are dark.

The first part was expected from arithmetic before the run and written into the design. The two parts add up exactly in each pair; medians need not.

**Do the masks change with the kernel?** A little. On sharp images the vessel masks were smaller (median −8.1 mL arteries, −8.4 mL veins). In the 8 pairs with identical grids, using one mask set for both images changed the result by a median of only 0.002 points. **In those 8 pairs the effect comes from the image intensities, not from the masks.** For the Philips pairs this could not be tested, because the grids differ.

## 5. What this does not show

- Whether a value is correct, or whether any patient has emphysema. There is no reference.
- Which method is better.
- The cause in the Philips pairs, where slice geometry differs as well.
- Anything about scans with much emphysema: soft-image values were mostly near zero.

## 6. Limits

- **15 of 60 pairs were lost, 14 of the 22 Siemens pairs.** The kernel-only group is now 8 pairs, and its intervals are rough. The refusal rule was fixed in advance and was not relaxed.
- One hospital source; the pairs had been used before (`docs/emphysema/33`).
- Automatic masks, no human review.
- The intervals describe uncertainty between patients only, not mask errors.

## 7. Record

| Item | Value |
|---|---|
| Engine | 1.0.0 (frozen); methods and masks unchanged |
| Interval | 10,000 resamples of patients, seed 20261226, all valid |
| Computing | 6,971 s of processing added over all pairs, 7 at a time; no graphics card |
| Program | `scripts/kernel_exclusion_pairs.py`, `src/lung_ct/qct/paired.py`, `tests/test_qct_paired.py` |
| Data read | CT, masks, kernel and geometry records, earlier Method B values. No reports, labels or reader data |
| Results per patient | local only |

Cohort B is closed again. Any further use needs a new approval.
