# 43. Viewer v1.15: final physician controls (control parity + layout corrections)

> **FROZEN 2026-12-25 (lead):** final physician demonstration candidate. No further features unless a human usability test identifies a problem. Freeze record: `runs/PV9_parenchyma_viewer_v115_20261225_203656/FREEZE_v1.15.json`; frozen code `scripts/parenchyma_viewer_assets_v1_15.py` (rebuild byte-identical). Decision: `32`.

*2026-12-25. Implements the lead's "Final Physician Viewer — Control Parity Approval" (v1.14 accepted as the baseline) and the "Additional Viewer Layout Corrections" based on the v1.14 screenshot. This is the **last feature revision before human usability testing**. **No person has used v1.15 yet.** Every result below comes from automated checks in headless Edge. No new segmentation, inference, download, protected cohort, distribution, commit or push.*

## 1. Checkpoint

| Item | Status |
|---|---|
| Page type | `quantitative_parenchyma_viewer_v1`, format **v1.15** (current); v1.14 frozen in `scripts/parenchyma_viewer_assets_v1_14.py` |
| Pages | `runs\PV9_parenchyma_viewer_v115_20261225_203656\` (3 clinical, 2 demo_extra, 33 qc, 5 qc_addendum = 43) |
| Demonstration package (local, **NOT SENT**) | `runs\PD4_physician_demo_package_v115_20261225\` |
| Measurements | unchanged: whole lung and lobes equal the PQ2 / PQ3A runs in every field on all 43 pages; combined regions computed from native voxels and cross-checked independently |
| QA statuses | all **PENDING** (segmentation QA `33`, usability `34`) |
| Human checks | not done: usability checklist (`34`, now 31 items), visual QA (`33`) |

## 2. Control parity matrix (original QCT demo QD1 DEMO-1/2 → v1.14 → v1.15)

Status: **restored** = present in the original, missing in v1.14, back in v1.15; **new** = in neither earlier version; **kept** = unchanged in behaviour.

| # | Control | Original demo | v1.14 | v1.15 | Status |
|---|---|---|---|---|---|
| 1 | Regions | whole, right, left, upper, lower, 5 lobes | whole + 5 lobes | all 10 regions, all four methods | **restored** |
| 2 | Regional values | Volume, LAA-950, LAV-950, Perc15, mean, median | no median; no right / left / upper / lower | table: measured mL, LAA-950, LAV-950, Perc15, median; "All values" section: all 17 fields per region (incl. mean, SD, LAA-910, removed volumes) | **restored + extended** |
| 3 | Regional histograms | 10 regions | 6 regions | 10 regions; follows the selected row | **restored** |
| 4 | Row click → highlight | 3D lobe highlight only | none | 2D highlight of the region's lobes (blue fill + outline) on native images in all views; histogram and values follow; **Clear selection** | **restored (2D only)** |
| 5 | Drag window | right-drag or Shift + drag | numeric L / W only | right-drag or Shift + drag (right = wider, down = darker, the original rule); L / W boxes kept | **restored** |
| 6 | Cross-hair | single and 3 views, on / off | 3 views only, no toggle | single and 3 views, synchronised; **✛ Cross-hair** button and X key; HU at the point | **restored** |
| 7 | All overlays off | one overlay at a time | untick each box | **Clear all overlays** (outlines, −950 overlay, region highlight) | **restored / new** |
| 8 | Scale bar | none | none | physical bar per view (1–500 mm steps), recomputed on zoom and resize | **new** |
| 9 | Orientation letters | yes | yes | yes | kept |
| 10 | Display modes | 2.5 mm, MIP 10, native | Native, Average 2.5 / 3 / 5, MIP 10, MinIP 10 (6 buttons) | the same six in one **Display** list | kept (regrouped) |
| 11 | Measured-lung method | one definition | 4 buttons | one **Measured lung** list; definitions in a collapsible section | kept (regrouped) |
| 12 | ROI lobe identification | "RUL 80 %, outside the lungs 20 %" | none | "entirely inside the segmented X", or each lobe with its share + outside the segmented lung + padding | **restored** |
| 13 | ROI draw / move / resize / clear, native HU, local-2D note, padding safeguard | draw / clear | yes | yes (unchanged) | kept |
| 14 | Pan in ROI mode | — | Shift + drag | middle-button drag (Shift + drag is now the window, as in the original) | **changed** |
| 15 | Scan information | spacing, noise SD, contrast, scanner | none | collapsible **Scan information** section (§4) | **restored** |
| 16 | Text size | A− / A+ | none | A− / A+ (80–160 %, remembered) | **restored** |
| 17 | Resizable split | drag bar 25–75 % | Hide measurements only | drag bar (image 40–85 %, panel ≥ 300 px), double-click = default 67 %, remembered; Hide measurements kept | **restored** |
| 18 | Loading progress | progress bar | text only | progress bar with stage text (CT, outlines). The panel table still appears after decoding; only the scan information appears earlier | **restored (partly)** |
| 19 | CSV export | none | none | local download (§5) | **new** (approved by the lead) |
| 20 | Full screen, Hide measurements, zoom, pan, Fit, 1:1, Reset | partial | yes | yes | kept |
| 21 | Fit on load | — | could open below fit (see §6) | always opens fitted | **fixed** |
| 22 | Slice slider + number | none | small | prominent slider, ◀ ▶, "Axial image n / N" | improved |
| 23 | Toolbar grouping | — | flat | View / Display / Window / Zoom / Tools / Overlays / Screen | improved |
| 24 | Interactive 3D | yes | no | no | not restored (lead's decision) |
| 25 | Bone window | yes | no | no | not restored (lead's decision) |
| 26 | ROI export, annotated screenshot | none | none | ROI values are in the CSV when a circle exists; **no screenshots** | as approved |

## 3. Regions: definitions and checks

- **Grouping** (the frozen `densitometry.GROUPS`, also used by the original demonstration `DEMO_GROUPS`):
  - upper lobes = RUL + LUL;
  - lower lobes = RLL + LLL;
  - right lung = RUL + RML + RLL;
  - left lung = LUL + LLL;
  - **RML is in neither upper nor lower**; it counts in the right lung and the whole lung.
  - This matches the PQ1 frozen definitions ("RML is reported alone and is in neither 'upper' nor 'lower'"). The page shows this as a note under the table.
- **Computation:**
  - every region and method is computed at build time from the native voxels in the union of the region's lobe masks and the method mask;
  - the same `densitometry._stats` function as the runs (LAA strictly below −950; Perc15 = `np.percentile` 15, linear; population SD);
  - percentages, medians and percentiles are **never averaged** across lobes.
- **Builder checks (every page; the build stops on any failure):**
  - whole lung and 5 lobes equal the run in every field (all four methods);
  - for the 16 combined region × method pairs:
    - voxel counts and counts below −950 / −910 equal the sums over lobes;
    - volume is equal;
    - the mean equals the voxel-weighted lobe mean (within 0.0101 HU, two rounding steps);
    - the histogram equals the sum of the lobe histograms;
    - Perc15 and the median lie within the range of the lobes' values.
- **Independent check:** `scripts/test_parenchyma_regions.py` recomputes all 10 regions × 4 methods × 16 values from the original NIfTI files, in their original orientation (no page code, no reorientation, `methods.method_masks` + numpy). Tolerances: 0.005 HU / mL and 0.0005 %.

## 4. Scan information: sources and gaps

Only recorded metadata is shown. Nothing is inferred from the image. Missing items say "not available".

| Item | Source | Availability |
|---|---|---|
| Manufacturer, model, kernel, CTDIvol, tube current, exposure, reconstruction diameter | CT-RATE `validation_metadata.csv` (already on disk) | 38 / 38 scans |
| Exposure modulation | same | 32 / 38 (not available on 6) |
| Kernel group (soft / sharp) | project rule (`configs/parenchyma_feasibility_v1.json`), labelled as such | all |
| Slice spacing, pixel spacing | stored image grid (plus the CT-RATE value) | all |
| **Slice thickness** | not in the CT-RATE metadata | **not available** on every page (the spacing is labelled as not being the thickness) |
| **Contrast** | not recorded | **not available** on every page |
| **kVp** | not recorded | **not available** on every page |
| **Reconstruction algorithm** (iterative / FBP) | not recorded | **not available** on every page |
| **Noise** | existing measurements only; definition shown next to the value | 4 of 38 scans: PQ-05, PQ-21, PQ-71 (SD of HU in the aorta eroded by 2 voxels, PV3 quality run; an upper bound, since blood variation adds to it) and PQ-47 (robust SD, 1.4826 × MAD, aorta eroded by 3 voxels, EM1 run); **not available** on the other 34 |

No new noise value was computed.

## 5. CSV export

- **Download measurements (CSV)** in the Export section.
- The file is made in the browser (Blob) and saved by the browser. There is no network request, upload or cloud storage.
- File name: `ThoraxCheck_<research code>_measurements_v1.15.csv` (UTF-8 with BOM, so Excel shows "−" correctly).
- Columns: section, method, method_name, region, measure, value, unit, definition. Sections:
  - case: code, page version, build, source run;
  - regions: 4 methods × 10 regions × 17 values;
  - definitions;
  - ROI values and location (only when a circle exists);
  - acquisition (the scan information rows).
- No patient identifier, scan id, source file name, image or pixel data. The test checks this (§7).

## 6. Layout corrections

- **Cause of "64 % of fit" in the v1.14 screenshot:**
  - the v1.14 keyboard handler did not ignore modifier keys, so **Ctrl + − (browser zoom out) also zoomed the CT out by 1 / 1.25**;
  - two presses give 0.8 × 0.8 = 0.64;
  - v1.15 ignores keys pressed with Ctrl, Alt or Meta, and always opens fitted. A test presses Ctrl + − and checks that the CT zoom is unchanged.
- **Space for the CT:**
  - image 67 % of the width by default (panel 33 %, at least 300 px); draggable divider;
  - the toolbar wraps into at most 2–3 rows, with group labels hidden on narrow viewers;
  - no horizontal page overflow; the panel scrolls vertically and wraps long words.
- **Panel:**
  - the headline (LAA-950, measured volume, LAV-950) is at the top;
  - **Measured lung** list; definitions, histogram (open by default), method comparison, "not measured", scan information, export and "about" are collapsible;
  - panel fonts 15 px × text size.
- **Image size at the same window, v1.14 → v1.15 (PQ-74, CSS px):**
  - 1920 × 1080: 1073 × 818 → 1171 × 892;
  - 1366 × 768: 596 × 454 → 770 × 587.

## 7. Automated tests

Logs: `runs\PV9_parenchyma_viewer_v115_20261225_203656\test_logs\`. Headless Edge through the DevTools protocol, with real mouse and keyboard events (right, middle and Shift-drags, row clicks, divider drags, Ctrl + −).

**New suites:**
- `scripts/test_parenchyma_v115.py`:
  - functional part (48 checks):
    - loading progress and fit on load;
    - regions: values against the page data and the run, real row clicks, highlight pixels equal to the decoded lobe labels **and** to the original lobe NIfTI files, slab → native message, Clear selection;
    - cross-hair aligned in 3 views, with the HU readout;
    - window by right-drag, Shift-drag, and in ROI mode (middle-drag pans);
    - scale bar length against the physical mm, at several zooms and sizes;
    - ROI location for 3 circles against an independent RAS reference;
    - CSV: real download, parsed; values, units, no identifiers or file names;
    - Display list including MIP / MinIP against numpy;
    - divider drag and double-click, text size, full screen and zoom, Ctrl + − leaves the CT zoom unchanged, Clear all overlays, outline list, data integrity after everything;
  - responsive part (65 checks): 13 window / scaling / zoom combinations, from 911 × 512 @ 1.5 (1366 × 768 at 150 %) to 3440 × 1440, including 90 % and 110 % browser zoom. Checked at each: no horizontal overflow, toolbar controls inside the viewer and not overlapping, no panel table or section clipped (all sections open), image 65–70 % of the width (or the panel at its 300 px minimum), image fitted on load, slider, image number and headline visible.
- `scripts/test_parenchyma_regions.py`: the independent region recomputation (§3).

| Suite | Pages | Result |
|---|---|---|
| region cross-check | **all 43 pages** (38 PQ2 + 5 PQ3A) | 43 / 43 pages, 640 values each, 0 differences |
| builder checks (lung / lobes = run; 16 combined checks; lossless) | all 43 | 43 / 43 |
| v1.15 functional + responsive | PQ-74, PQ-05, PQ-52 clinical (demo pages) | 113 / 113 each |
| v1.15 functional | PQ-21 clinical (largest page, 201 MB) | 48 / 48 |
| v1.15 functional | PQ-71 QC, PQ-75 QC (addendum) | 45 / 47 on the first run → **test defect** (below); after the fix 47 / 47 each (one check applies to slab-opening pages only); PQ-74 rerun with the fixed test 48 / 48 |
| ROI (synthetic page + 4 real pages) | PQ-05, PQ-52, PQ-74 clinical; PQ-71 QC | 68 / 68 |
| projection (synthetic + 7 real pages) | PQ-05, PQ-21, PQ-71, PQ-52, PQ-74 clinical; PQ-71, PQ-75 QC | 75 / 75 |
| viewer regression | the same 7 pages | 38 / 38 each |
| display | PQ-05, PQ-52, PQ-74 clinical; PQ-71 QC; PQ-21 at 1366 × 768, 1536 × 864 @ 1.25, 1920 × 1080, 2560 × 1440, 3440 × 1440 | 26 / 26 each (QC 25 / 25) |
| pytest | — | 615 passed, 4 xfailed |

**Test defect found and fixed (not a page defect).**
- QC pages open with six outlines on. The highlight check read the whole overlay layer, so it counted those outlines as highlight.
- The test now clears the other overlays before comparing. The page code was not changed, and the pages were not rebuilt.

**Defects found and fixed in the page during development** (all on trial pages, before the PV9 build):
- the content of the closed outline list counted as overflow;
- the smallest size had clipped panel tables and long words overflowing;
- the toolbar used 5 rows at the smallest size (now 3).

## 8. Preserved

- v1.10–v1.14 page code frozen. A `--page-version v1.14` rebuild of PQ-74 is byte-identical to the PV8 page.
- The historical files were re-hashed against their own manifests: 95 / 95 unchanged (43 v1.14 PV8 pages, 43 v1.13 PV7 pages, 3 QD1 pages, 3 PD2 and 3 PD3 package pages). The v1.10–v1.13 asset files are also unchanged. Details: `runs\PV9_parenchyma_viewer_v115_20261225_203656\version_manifest.json`.
- The blinded physician viewer, viewer v8, the PQ2 / PQ3A measurement runs, the PD1–PD3 packages and the protected cohorts are untouched. Cohort C was not accessed.
- The DICOM validation task stays independent and was not touched.

## 9. Not claimed

- Real mouse, touchpad and screen behaviour; readability; physician understanding.
- That right-drag works on every laptop touchpad (the Shift + drag alternative exists).
- Usefulness of the region highlight or the scale bar in reading.
- These are for the usability checklist (`34`, items 21–31 new).

**Stop: awaiting human QA and clinical feedback.**
