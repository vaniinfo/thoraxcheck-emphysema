# 33. START HERE: visual QA of the lung segmentation pages (study team)

*2026-12-25. For the study team only. Everything stays on the study workstation. **No review has happened yet; every row in the register is `PENDING - not inspected`.** This guide replaces the recording instructions in `26` §4. The selection of scans in `26` is unchanged.*

## 0. Rules before you start

- Open the pages **only on the study workstation**, in Chrome or Edge. Double-click the file. Nothing is uploaded.
- **Never** e-mail, upload, screenshot into chat tools, or paste images into any online service, including AI assistants.
- Do not change any measurement because of what you see. Record it; the lead decides.
- Do not mark a row done without having looked at the images of that scan.

## 1. Who does what

| Role | Who | Does | Does not |
|---|---|---|---|
| **Technical reviewer** | a trained student or research assistant | **Level 1** on all 38 scans: the page works, the masks sit on the right scan, nothing grossly wrong | judge anatomical accuracy (e.g. whether a fissure or an artery/vein label is correct) |
| **Qualified reader** | a radiologist or chest physician experienced in chest CT | **Level 2** (anatomical accuracy) on the 12 detailed-review scans, plus every scan the technical reviewer flags | — |

A technical PASS means "nothing obviously wrong to a trained non-physician". It is **not** an anatomical validation.

## 2. Files

| What | Path |
|---|---|
| QC pages, 33 scans (v1.15) | `<archive>\runs\PV9_parenchyma_viewer_v115_20261225_203656\qc\PQ-xx_qc.html` |
| QC pages, 5 addendum scans (v1.15) | `<archive>\runs\PV9_parenchyma_viewer_v115_20261225_203656\qc_addendum\PQ-xx_qc.html` |
| Register (record here) | `<archive>\runs\PQ2_parenchyma_existing_masks_20261225_074000\qa\visual_qa_register.csv` (column `qc_page_v115` = the page to open; earlier page columns kept) |
| Usability checklist, demonstration pages (separate) | `34` |

The QC pages open on **Native slice** (thin images) with these outlines on: below −950 HU, lung outline, lobe boundaries, pulmonary arteries, pulmonary veins, airway lumen. All outlines are in the **Outlines ▾** list above the image; more are under **"More outlines (segmentation check)"** inside it. **Clear all overlays** hides them in one click. Clicking a row in the Regions table highlights that region's lobes in blue (v1.15, `43`).

## 3. Ordered list of the 38 pages

Work down the list. **★ = detailed review (Level 2, 12 scans)**: the qualified reader also does §5 for these.

| # | Page | Level | Why ★ (frozen rule, `26` / `25`) |
|---|---|---|---|
| 1 | qc\PQ-01_qc.html | 1 | |
| 2 | qc\PQ-04_qc.html | ★ 1+2 | lowest whole-lung LAA-950 |
| 3 | qc\PQ-05_qc.html | ★ 1+2 | soft kernel, highest LAA-950 among soft-kernel scans (also demonstration case DEMO-A) |
| 4 | qc\PQ-11_qc.html | 1 | |
| 5 | qc\PQ-12_qc.html | 1 | |
| 6 | qc\PQ-13_qc.html | 1 | |
| 7 | qc\PQ-21_qc.html | ★ 1+2 | highest LAA-950; vessel mask possibly too large |
| 8 | qc\PQ-25_qc.html | 1 | |
| 9 | qc\PQ-36_qc.html | 1 | |
| 10 | qc\PQ-41_qc.html | ★ 1+2 | largest vessel share of the lung |
| 11 | qc\PQ-43_qc.html | 1 | |
| 12 | qc\PQ-47_qc.html | ★ 1+2 | smallest vessel share of the lung |
| 13 | qc\PQ-51_qc.html | 1 | |
| 14 | qc\PQ-52_qc.html | 1 | (demonstration case DEMO-B: see §7) |
| 15 | qc\PQ-54_qc.html | 1 | |
| 16 | qc\PQ-55_qc.html | 1 | |
| 17 | qc\PQ-57_qc.html | 1 | |
| 18 | qc\PQ-58_qc.html | 1 | |
| 19 | qc\PQ-63_qc.html | 1 | |
| 20 | qc\PQ-69_qc.html | 1 | |
| 21 | qc\PQ-70_qc.html | 1 | |
| 22 | qc\PQ-71_qc.html | ★ 1+2 | right middle lobe on different sides of 15 % between methods; thickest slices (3 mm) |
| 23 | qc\PQ-73_qc.html | ★ 1+2 | most dense lung left after exclusions (possible missed vessels, or dense lung) |
| 24 | qc\PQ-74_qc.html | 1 | (demonstration case DEMO-C: see §7) |
| 25 | qc\PQ-78_qc.html | 1 | |
| 26 | qc\PQ-80_qc.html | 1 | |
| 27 | qc\PQ-81_qc.html | 1 | |
| 28 | qc\PQ-83_qc.html | 1 | |
| 29 | qc\PQ-84_qc.html | 1 | |
| 30 | qc\PQ-86_qc.html | 1 | |
| 31 | qc\PQ-88_qc.html | ★ 1+2 | median LAA-950 |
| 32 | qc\PQ-91_qc.html | 1 | |
| 33 | qc\PQ-99_qc.html | 1 | |
| 34 | qc_addendum\PQ-46_qc.html | ★ 1+2 | metal within 50 mm of the lung |
| 35 | qc_addendum\PQ-61_qc.html | ★ 1+2 | metal within 50 mm of the lung |
| 36 | qc_addendum\PQ-66_qc.html | 1 | |
| 37 | qc_addendum\PQ-75_qc.html | ★ 1+2 | left/right check: heart near the midline |
| 38 | qc_addendum\PQ-94_qc.html | ★ 1+2 | metal within 50 mm of the lung |

## 4. Level 1: every scan (technical reviewer, about 2 minutes)

Leave the default outlines on and stay on **Native slice** (outlines are shown on native slices only; MIP / MinIP and averages are for viewing). Scroll through the axial images from top to bottom (mouse wheel), then press **Coronal** and **Sagittal** and look at a few images in each.

| Register column | Look at | PASS | CONCERN | FAIL |
|---|---|---|---|---|
| L1_coverage | first and last axial image | both lungs start and end inside the images (top of the lung and bottom near the diaphragm both visible) | a few mm of lung may be cut off | a clear part of a lung is missing from the scan |
| L1_orientation | letters on the image edges; heart, aortic arch, liver | heart and aortic arch on the side marked L; liver on the side marked R | unclear anatomy | the anatomy contradicts the letters |
| L1_alignment | white lung outline, coloured vessels | outlines follow the edges of the lungs and the vessels on every image you look at | slight offset on some images | outlines visibly shifted, mirrored, or belonging to another scan |
| L1_leakage | all outlines | no colour where it obviously does not belong | small spill (e.g. lung outline into a few mm of chest wall) | lung mask over the heart, liver, stomach or chest wall; vessel or airway colour over large areas of plain lung |
| L1_missing | lobe boundaries, red/blue vessels, green airways | five lobes, central vessels and central airways all coloured | a small segment uncoloured | a whole lobe, a whole lung, the central vessel tree or the main bronchi missing |

**Record each item as `PASS`, `CONCERN`, `FAIL` or `CANNOT_ASSESS`** (`CANNOT_ASSESS` = the page does not open, the image is unreadable, or you cannot tell). Any CONCERN, FAIL or CANNOT_ASSESS sends the scan to the qualified reader.

## 5. Level 2: the 12 ★ scans (qualified reader, about 10 minutes)

In the measurement panel, select **"Lung minus segmented vessels and airways"** (method C), then **"Edge-trimmed lung minus segmented vessels and airways"** (method D). Open **More outlines** and turn outlines on and off one at a time.

| Register column | Outline(s) to turn on | Inspect | Obvious problem (FAIL) |
|---|---|---|---|
| lung_boundary | Lung outline | lung edge against chest wall, mediastinum, diaphragm | the lung mask includes non-lung tissue, or leaves out lung over more than a small rim |
| lobes | Lobe boundaries | fissures; lobe labels in the hover text at the bottom | a boundary far from the visible fissure; a lobe labelled with the wrong name; a lobe on the wrong side |
| arteries_veins | Pulmonary arteries (red), Pulmonary veins (blue) | central and segmental vessels | arteries and veins swapped along a central vessel; a central vessel unlabelled |
| vessel_leak | Pulmonary arteries, Pulmonary veins | lung between vessels | vessel colour over areas of lung with no vessel visible |
| airways | Airway lumen, Airway wall | trachea, main and lobar bronchi | airway colour outside the airways; a main bronchus missing |
| mediastinal | Trachea / aorta / heart | where the lung touches the mediastinum | heart or aorta mask inside clearly aerated lung |
| below950 | Below −950 HU (measured) | where the amber voxels lie | amber clustered along a mask edge, in the trachea or in artifact rather than in lung |
| removed950 | Not measured and below −950 HU | voxels removed by the method that are below −950 HU | large amounts in normal lung (exclusions too wide) |
| image_quality | no outlines | noise, motion, streaks, metal | artifact over a large part of the lung |

Also, per scan:
- **PQ-71:** the right middle lobe edges and the fissures around it.
- **PQ-21, PQ-73:** whether the vessel masks are too large (PQ-21) or miss vessels (PQ-73).
- **PQ-46, PQ-61, PQ-94:** whether the metal streak reaches the lung, and how far.
- **PQ-75:** that left and right are correct (heart, aortic arch, liver, three-lobed right lung).

Use the same codes: `PASS`, `CONCERN`, `FAIL`, `CANNOT_ASSESS`.

## 6. How to record

In `visual_qa_register.csv`, on the scan's row:

1. Each Level 1 item (and, for ★ scans, each Level 2 item): `PASS`, `CONCERN`, `FAIL` or `CANNOT_ASSESS`.
2. `overall`: the worst item code. A FAIL anywhere gives overall `FAIL`.
3. `reviewer_role`: `technical` or `qualified reader`. `reviewer_initials`, `review_date` (YYYY-MM-DD).
4. `physician_review_needed`: `yes` if §6a applies, otherwise `no`.
5. `comments`: what you saw, with view and image number (shown at the bottom right of the image). Use the research code only; never a scan id or a patient detail.
6. `visual_qa_status`: `DONE - technical` after Level 1; `DONE - qualified reader` after Level 2. Never set DONE for a scan you did not look at.

### 6a. Findings that need physician (qualified reader) review

- Any `FAIL`, any `CONCERN` and any `CANNOT_ASSESS` from the technical reviewer.
- Any doubt about left and right.
- A lobe boundary clearly away from the fissure, or a lobe with the wrong name.
- Arteries and veins swapped along a central vessel.
- Vessel or airway masks covering lung with no visible vessel or airway.
- Metal or other artifact reaching the lung.
- Anything that looks like disease that could matter to the measurement (e.g. large consolidation, mass, bullae, pleural effusion). This is a measurement concern, not a diagnosis.

## 7. Demonstration scans

PQ-05 (★), PQ-52 and PQ-74 are the provisionally approved demonstration cases. Before any demonstration they need at least a Level 1 PASS. **Recommendation, not a rule change:** the qualified reader also looks at PQ-52 and PQ-74 with the §5 items. The usability test of the clinical demonstration pages is separate (`34`).

## 8. Scans that stay excluded: PQ-95 and PQ-98 (qualified reader)

They have no viewer page because they were not measured. Open the original CT locally in a desktop viewer, e.g. 3D Slicer if installed; nothing is uploaded. Answer in the register comments, or in a separate local note for the lead:

- **PQ-95:** does the metal streak artifact cover lung tissue? On how many images, and how much of the lung? Could the lung away from the artifact be measured reliably?
- **PQ-98:** do the images look continuous from top to bottom, or are there sudden jumps, repeated or missing images? Is the heart in the expected place?

The lead decides whether either scan can be included. Until then both stay excluded.
