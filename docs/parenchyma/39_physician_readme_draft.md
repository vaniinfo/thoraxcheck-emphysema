# 39. Physician demonstration package: README draft (for the lead's review; not sent)

*2026-12-25. Proposed text of `README_for_physicians_DRAFT.md` in the local package `<archive>\runs\PD4_physician_demo_package_v115_20261225\` (viewer v1.15). The package is local and has not been distributed. Delivery needs, first:*
- *visual QA of the three scans (`33`);*
- *the usability checklist (`34`);*
- *the lead's approval of this text;*
- *the lead's confirmed permission to show the embedded CT images to the named physicians.*

*The text between the lines below is the full proposed README.*

---

# Lung density measurement on CT: demonstration (research software)

**Research use only. Not a diagnosis. Not validated for clinical use.** The values are research measurements. Low attenuation on CT is not by itself a diagnosis of emphysema.

## What is in this folder

Three chest CT scans from a public, de-identified research dataset (CT-RATE). Each is a single file that opens in your web browser (Chrome or Edge): **double-click it**. Nothing is installed and nothing is uploaded. The scan and the software stay on your computer. A file is large (about 50–105 MB) and takes a few seconds to open.

| File | Why this scan was chosen |
|---|---|
| DEMO-A `PQ-05_clinical.html` | Soft (smooth) reconstruction kernel; the most low-attenuation lung among the technically suitable soft-kernel scans |
| DEMO-B `PQ-52_clinical.html` | Of the remaining suitable scans, the largest change when segmented vessels and airway wall are excluded. The change is small on every suitable scan (less than 0.2 percentage points). Sharp (lung) reconstruction kernel |
| DEMO-C `PQ-74_clinical.html` | Soft kernel; a typical scan with little low-attenuation lung |

"Technically suitable":
- no automated quality flag;
- head-to-foot spacing of 1.5 mm or less;
- dose (CTDIvol) of at least 3 mGy.

The scans were chosen by a rule written before the choice, for image quality and to show the measurement methods. **They were not chosen because a value is above or below any threshold.**

## The measurement panel (right side)

At the top: the **whole-lung LAA-950**, the share of measured lung with CT density below −950 HU. Below it, the **measured lung volume** and the **low-attenuation volume** (the volume below −950 HU).

**Which lung is measured.** Choose one of four definitions in the **Measured lung** list. The number in brackets is the research identifier used in our reports.

| Name in the viewer | What is removed before measuring |
|---|---|
| **Whole lung** (A) | nothing: every voxel of the five automatically segmented lobes |
| **Edge-trimmed lung** (B) | a one-voxel rim at the lung's outer surface (boundary erosion), where lung meets chest wall, mediastinum and diaphragm and the density is mixed; and the segmented airway lumen. This is our earlier, frozen research method |
| **Lung minus segmented vessels and airways** (C) | the airway lumen, airway wall, pulmonary arteries and pulmonary veins **that the automatic segmentation found**. No edge trimming |
| **Edge-trimmed lung minus segmented vessels and airways** (D) | both of the above |

**Important:** only the vessels and airways that the automatic segmentation found are removed. Smaller vessels and airways that it did not find stay in the measurement. **No method removes all pulmonary vessels or airways.** No voxel is removed because of its density value.

**Regions.** The table lists ten regions: whole lung, right lung, left lung, upper lobes, lower lobes and the five lobes. For each: measured volume, LAA-950, low-attenuation volume (LAV-950), the 15th percentile (Perc15) and the median HU.
- Upper lobes = right upper + left upper lobe. Lower lobes = right lower + left lower lobe. **The right middle lobe is in neither group**; it counts in the right lung and the whole lung.
- Every combined region is measured from its own voxels. Percentages, medians and percentiles are never averaged across lobes.
- **Click a row** to highlight that region in blue on the CT (native images) and to show its histogram and all its values. **Clear selection** returns to the whole lung and removes the highlight.

Further down, in sections you can open and close:
- the **histogram** of lung density for the selected region (the amber part is below −950 HU);
- a comparison of the four definitions;
- **Scan information**: scanner, reconstruction kernel, image spacing, dose (CTDIvol) and image noise where they were recorded. Items not recorded say "not available"; nothing is guessed. These factors change the measured density;
- **Export**: **Download measurements (CSV)** saves a table of the values to your computer. It contains the research code, the method, the ten regions, your circle measurement if one is drawn, the scan information, units and definitions. No patient identifier, no image. Nothing is sent anywhere.

**A− / A+** at the top of the panel change the text size.

**The 15 % value.** The panel shows a *proposed research criterion*: whole-lung LAA-950 above 15 %. It is not a validated diagnostic threshold. It applies to the whole lung only, never to a single lobe or a measured circle. Which of the four definitions it is meant for has not yet been decided.

## Looking at the CT

- A bar shows the progress while the page loads.
- The CT opens as an **Average 2.5 mm** image (several thin images averaged), fitted to the window. The **Display** list changes this. The label at the bottom left of the image always says what you are looking at, including how many images were combined. Other display choices:
  - **Native slice**: the original thin images;
  - **Average 3 mm** and **Average 5 mm**;
  - **MIP 10 mm**: the highest value through 10 mm, so vessels stand out;
  - **MinIP 10 mm**: the lowest value through 10 mm, so low-attenuation areas and airways stand out. MinIP also picks up image noise, so it makes low attenuation look more extensive than on a single image, especially on sharp-kernel scans. Use it for viewing, not for judging extent.
- None of these display choices, and no smoothing, changes the numbers.
- **Axial / Coronal / Sagittal / 3 views** change the view. Scroll with the mouse wheel, the arrow keys or the slider under the image; the image number is shown next to it.
- **+ / − / Fit**; drag the image to move it. **Reset** returns to the opening display.
- **Brightness and contrast:** **Lung / Mediastinum** presets, or type the level (L) and width (W). Or **drag with the right mouse button** (or Shift + drag): right = wider window, down = darker.
- **Cross-hair:** click a point to place it. In **3 views** the same point is shown in all three. **✛ Cross-hair** (or the X key) shows or hides it. The HU at that point is shown under the image.
- **Scale bar** at the bottom right of each view: its length in mm is written next to it and stays correct when you zoom or resize.
- **Outlines ▾** opens the list of coloured outlines. **Clear all overlays** hides every outline and the region highlight in one click.
- **Full screen** enlarges the CT; **Exit full screen** or the Esc key returns. **Hide measurements** gives the CT more room. **Drag the bar between the image and the panel** to change their widths; double-click it to return to the default.
- Turning on a coloured outline (for example **Below −950 HU (measured)**), a region highlight, or the circle tool, switches to **Native slice**, with a short message, because outlines and measurements belong to the thin images.

## Measuring a circle (ROI)

Press **◯ Measure ROI**, then press and drag on the image to draw a yellow circle:
- drag inside the circle to move it;
- drag its edge or a handle to resize it;
- **Clear ROI** removes it;
- **Exit ROI** (or Esc) returns to normal viewing;
- drag with the middle mouse button to move the image while measuring; right-drag still changes the brightness.

The box shows, for the voxels inside the circle on that one image:
- mean, median, minimum and maximum, and SD, in HU;
- 15th percentile (Perc15);
- area in mm²;
- number of voxels;
- the percentage below −950 HU.

It shows them twice: once for all voxels and once for the voxels in the selected measured lung.

It also says **where the circle is**: "entirely inside the segmented right upper lobe", for example. If the circle covers more than one lobe, it lists each lobe with its share of the circle, and the share outside the segmented lung. It does not give one lobe name when the circle covers several. The values come from the original CT numbers, not the screen brightness. This is a **local, two-dimensional** measurement. It does not change the whole-lung or lobe numbers and is not comparable with them. The 15 % research criterion does not apply to it.

## What we would like from you

1. Does the CT display let you judge the lungs (sharpness, contrast, size)?
2. Are the measurement names and the panel clear? Is anything misleading?
3. Is the circle (ROI) tool usable?
4. Anything confusing, missing or too much?

Please do not forward the files or upload them anywhere, including online services and AI chat tools.

---

## Notes for the lead (not part of the README)

- 2026-12-25: updated for v1.15 (`43`): ten regions with row highlight, Measured lung and Display lists, right-drag window, cross-hair, scale bar, Clear all overlays, divider, text size, loading bar, ROI location, scan information, CSV export. The package moved to PD4. PD2 and PD3 are kept unchanged.
- Shift + drag in ROI mode now changes the brightness (as in the original demonstration), so moving the image in ROI mode is the middle-button drag. Laptops without a middle button can exit ROI mode, move the image, and re-enter.

- The DEMO-B description was corrected from "the largest change" (PD1 draft) to "of the remaining suitable scans, the largest change". The frozen rule picks DEMO-B after DEMO-A; PQ-05's D − B (0.174 points) is larger than PQ-52's (0.116).
- PQ-52 is a sharp-kernel scan. The README says so, because sharp kernels raise LAA-950 (`22`).
- File sizes: from the v1.13 build manifest (`35` §4); unchanged in v1.14.
- 2026-12-25: updated for v1.14 (MIP / MinIP, `42`); the package moved to PD3. PD2 (v1.13) is kept unchanged.
