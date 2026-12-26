# Local segmentation QA workflow (study team)

*Phase 2, 2026-12-25 (brief section 3). **Visual QA has NOT been performed.** No person has inspected these images yet, and the AI assistant did not view any CT image or screenshot: viewing would send CT images to an external model service. Automated QA and visual QA are recorded separately.*

## 1. What exists

| Item | Where (local only) | Status |
|---|---|---|
| QC page per measured scan, page type v1.10 in `qc` mode | `runs/PV1_parenchyma_viewer_20261225_084500/qc/PQ-xx_qc.html` | built; **not inspected** |
| Automated QA, one row per scan | `runs/PQ2_parenchyma_existing_masks_20261225_074000/qa/automated_qa.csv` | filled by script |
| Visual QA register, one row per scan | `runs/PQ2_parenchyma_existing_masks_20261225_074000/qa/visual_qa_register.csv` | every row `PENDING - not inspected` |
| Instructions and checklist | `runs/PQ2_parenchyma_existing_masks_20261225_074000/qa/README.md` (same text as §3 below) | — |

The QC pages contain CT images of CT-RATE development scans, but no scan id. They stay on the study workstation: never e-mailed, uploaded or pasted into any online service, including AI chat services.

## 2. What the QC page shows

All views are synchronised: clicking a point moves the crosshair in all three views.

| Need (brief) | Control on the page |
|---|---|
| Synchronised axial, coronal and sagittal views | **3 views** button (default in `qc` mode); click = move the crosshair in all three views |
| Original CT | always underneath; Lung / Mediastinum window |
| Lung and lobe boundaries | "Lung outline" (white), "Lobe boundaries" (yellow); both on by default |
| Pulmonary artery and vein masks | "Pulmonary arteries" (red), "Pulmonary veins" (blue); on by default |
| Airway lumen and airway wall masks | "Airway lumen" (green, on), "Airway wall" (lime) |
| Combined excluded structures | "Not measured by this method" (magenta), for the selected method A–D |
| Remaining measured parenchyma | "Measured parenchyma" (cyan), for the selected method |
| Removed voxels below −950 HU | "Not measured and below −950 HU" (pink), for the selected method |
| Below −950 HU in the measured parenchyma | "Below −950 HU (measured)" (amber) |
| HU under the cursor | status line: HU, lobe, structure masks at that voxel, measured or not, RAS position in mm |

Each overlay is computed in the page from the stored label volume, using exactly the voxel sets of the measurement. The browser test compares overlay voxel counts with counts computed independently from the original files (`14`).

## 3. Review checklist (about 5 minutes per scan)

1. Open the QC page in Chrome or Edge on the study workstation. Use **3 views**; step from apex to base.
2. Answer each item yes / no / unsure in the register:
   - **lung_boundary**: the lung outline follows the pleura in all three views, with no chest wall, mediastinum or bowel inside and no large lung region outside.
   - **lobes**: lobe boundaries are plausible (fissures where visible; no left / right lobe swap).
   - **arteries_veins**: artery and vein masks lie on vessels (central and segmental), and no large vessel is obviously missing.
   - **vessel_leak**: vessel masks do not spread into normal or low-attenuation parenchyma.
   - **airways**: the lumen mask is inside the airways and the wall mask on the bronchial wall, with no leak into parenchyma.
   - **mediastinal**: trachea, aorta and heart masks do not enter the lung beyond partial-volume edges.
   - **below950**: the amber overlay marks low-attenuation lung, not artefact, airway lumen or outside air.
   - **removed950**: for methods C and D, the pink voxels are mostly airway lumen or boundary, not emphysematous lung.
   - **image_quality**: there is no motion, streak or metal artefact that would invalidate densitometry.
3. Record the overall outcome (acceptable / minor issues / major issues / cannot assess), your initials, the date, and status `DONE`.

**Do not**:
- judge all remaining voxels above −500 HU to be missed vessels: they may be genuine lung tissue, disease or partial volume;
- propose removing suspected vessels by an HU threshold;
- mark a row done without looking at the images.

## 4. Automated QA (filled; descriptive only)

Per scan in `automated_qa.csv`:
- method B identical to the frozen engine;
- masks on the CT grid;
- lung-mask plausibility;
- HU minimum and floor clipping;
- median HU and % below −950 of the artery and vein masks inside the lung;
- airway–vessel overlap;
- dense residual (method C parenchyma above −500 HU, description only);
- trachea, heart and aorta inside the lung;
- a short list of automated flags.

The aggregate is in `10` §6. These checks cannot show that a mask is correct; they only flag scans to look at first.

## 5. Suggested order of review

1. Scans with automated flags.
2. Scans whose classification or rank changes most between methods.
3. A random 20 % of the rest.

This order is a suggestion; the lead decides the QA sample (`17` Q-P2-3).
