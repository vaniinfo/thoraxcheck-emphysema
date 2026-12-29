# 94. Page for comparing two lung masks (proposal, version 0.1)

*2026-12-29. Task SC2-05. **Study team only. Not approved for distribution. No person has reviewed it.** A new, separate page type. It is not a version of the clinical viewer (v1.15–v1.18) or of the blinded viewer, shares no code with them and changes neither.*

## 1. Purpose

A qualified reader can see where two programs draw the lung differently, on the same CT. The page does not say which is right.

## 2. What it shows

- **Three linked panels:** baseline, compared mask, difference. The compared mask can be switched.
- **Axial, coronal, sagittal, or all planes.** Slice, crosshair, zoom, position and window are the same in every panel.
- Original CT voxels, one slice at a time. No slab, no projection. The masks are not smoothed.
- **Difference:** orange = only in the baseline, blue = only in the compared mask.
- Volume, LAA-950 with both counting rules, signed difference, and the side of the 5 % reference with the note "criterion not applied for interpretation".
- What each program means by "lung", and automatic warnings.
- A checklist with eight points, empty at the start: outer boundary, fissures, heart and mediastinum, diaphragm, pleura and dense lung, missed lung, tissue outside the lung, uncertain. It is saved only when the reader presses "Save", as a file on the same computer.

**Safety**
- The page counts all voxels again. If a count differs from the stored result, the values are hidden.
- A missing or refused mask is named with its reason. It is never replaced by zero.
- The page cannot connect to the network.
- The images are cut to all masks plus 30 mm; the page says so.

## 3. How to open it

Local file `runs/SC2_independent_segmentation_20261229/local/viewer/index.html`. The pages contain CT images: never copy, send, upload or commit them.

## 4. Tests

`scripts/test_sc2_viewer.py`: 39 checks with drawn data in Edge and Chrome (identical, shifted, missing and empty masks; other storage order; wrong stored value; damaged data; keys, wheel, window, side of the body, screen sizes from 1366 × 768 to 2560 × 1440; no network), and 11 checks on each of the ten real pages in Edge. **These are technical tests. They do not replace a test by people or a check of the anatomy.**

## 5. Known limits

- A page is up to about 300 MB and needs a modern browser.
- Not tested: tablets, touch, printing, Firefox, Safari.
- The checklist does not record who filled it in. Add R1 or R2 in the comment, never a name.

## 6. Files

`scripts/sc2_viewer_assets.py` (page), `scripts/build_sc2_viewer.py` (builder), `scripts/test_sc2_viewer.py` (tests).
