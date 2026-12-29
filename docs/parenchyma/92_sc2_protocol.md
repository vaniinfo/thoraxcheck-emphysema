# 92. SC2 protocol: same CT, own lung mask

**FROZEN 2026-12-29, before any candidate model was run on a selected scan.** Machine-readable version: `configs/independent_segmentation_v1.json`; it decides if the two differ. Task SC2-02 of the hand-off `62221ef`.

*A development feasibility test on ten scans. It does not start study P01 or P02, and does not test accuracy.*

## 1. Question

How much do lung volume, low-attenuation volume and LAA-950 change when another program draws the lung? **No mask is the truth.** The program with the highest or lowest value, or the best agreement, is not thereby the right one.

## 2. Compared

- **Baseline:** saved TotalSegmentator mask, Method A.
- **Candidates:** NV-Segment-CT and LungMask R231 (`91`). Both were chosen before any output was seen. No replacement.

## 3. Scans

Exactly the ten scans of stage 1 (`67`): five soft and five sharp kernels, by research code, without looking at LAA-950 or labels. Ten patients. Checked again before the freeze: same CT file as for the baseline mask, same counts, native HU. **All ten are eligible.** Protected patients were removed when the 33-scan analysis was selected; no protected list was opened for this.

## 4. Method

1. Each model runs once with its published default settings. No tuning.
2. Labels return to the native CT grid with nearest neighbour. **HU are always counted on the original CT.**
3. No extra edge trimming.

**Main result:** LAA-950 of the candidate minus Method A, in percentage points, per patient (below −950 HU). The absolute difference is given beside it.

**Also reported:** the same with "at or below −950 HU"; volumes; Perc15, mean, median, SD; right and left lung; Dice and Jaccard; surface distances in mm; the voxels that only one mask contains, within 3 mm of the baseline surface or farther away; the 5 % reference.

**Extra comparison:** the same saved airway, vessel, trachea, aorta and heart masks are removed from every lung mask (as in Method C). This is not an independent vessel segmentation.

**5 % reference:** whole counts, "at or below −950 HU". For all ten scans it is **for comparison only and not applied for interpretation**: sharp kernels are unsuitable, and for the soft ones contrast and breath-hold are not recorded.

## 5. When a mask is not evaluated

- wrong grid, undocumented label, one lung empty, sides exchanged, volume outside 1,000–12,000 mL.

Then no value is given, never zero. Lower overlap (Dice below 0.90), a volume ratio outside 0.85–1.15, separate parts, much dense tissue, or a mask that reaches the first or last slice are **warnings for the human review**. They remove nothing. The limits are engineering choices, not validated.

## 6. Statistics

Median, quartiles, mean, median absolute difference; soft and sharp apart. One exploratory interval for the mean (10,000 resamples of patients). No p-values, no ranking, no statement of equivalence. Ten scans are too few for more.

## 7. Check with a drawn phantom, before the freeze

A drawn chest was stored in four different orders. A known pattern was sent through each model's resampling and back.

| | NV-Segment-CT | LungMask R231 |
|---|---|---|
| Pattern returns to its place (limit 0.97) | 0.99 | 0.99 |
| Right and left correct | yes | yes |
| Same input twice | identical | identical |
| Same phantom, other storage order: overlap of the results | **0.95–1.00** | 1.00 |
| Overlap with the drawn lungs, right / left | 0.79 / 0.93 | 0.99 / 0.97 |

**The rule was changed during this preparation, before the freeze:**
1. The first draft asked for an overlap above 0.80 with the drawn lungs. NV-Segment-CT failed: it hardly recognised a very simple phantom, and reached 0.79 on the right in a better one.
2. The limit was not lowered. A drawing cannot measure quality, so the check now asks for position, side and repeatability.
3. LungMask was for a moment judged by its overlap with the drawing and missed the limit (0.969). It now has the same direct position check as NV-Segment-CT.

**Finding:** the output of NV-Segment-CT depends slightly on how the file is stored.

## 8. Limits of the run

One attempt per scan; a second one only after a technical interruption, with the same settings, and recorded. One model at a time. No further inference afterwards. Expected: a few minutes in total, less than 16 GB of GPU memory.

## 9. Later changes

None so far. A change needs a dated entry here. A change made because of a result needs the lead's approval and cannot be called planned.
