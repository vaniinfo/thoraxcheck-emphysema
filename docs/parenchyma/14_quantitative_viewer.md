# Quantitative parenchyma viewer (new page type v1.10)

*Phase 2, 2026-12-25 (brief section 5; Q-D6 approved). **The frozen physician assessment viewer (v1.8, packs EM32 / EM33) and the v1.9 demonstration pages (QD1) are unchanged.** The new pages are local research files; none was sent to anyone.*

## 1. What was built

| Item | File |
|---|---|
| Page builder (the only way to make this page type) | `scripts/build_parenchyma_viewer.py` |
| Page CSS and JavaScript (2D canvas; no WebGL, no external library) | `scripts/parenchyma_viewer_assets.py` |
| Browser checks (headless Edge / Chrome over the DevTools protocol; no screenshots) | `scripts/test_parenchyma_viewer.py` |
| Page-format register entry | `docs/REVIEW_PAGE_FORMAT.md` v1.10 |

## 2. How the clinical lead's feedback is addressed

| Feedback / brief item | Implementation |
|---|---|
| CT viewer about 70–80 % of the width by default | The measurement panel takes 25 % of the window (300–640 px), so the viewer gets about 75 %; measured in the browser at four screen sizes (§4) |
| Full-screen viewing with an obvious restore control | **⛶ Full screen** button (or the F key) uses the browser's full-screen mode. A red **✕ Exit full screen** button appears in the toolbar while full screen is on; Esc also works. Where the browser refuses full screen, the viewer fills the window instead, with the same Exit button. |
| Large, clearly labelled zoom controls | **− Zoom out**, **+ Zoom in**, **Fit**, **1:1** buttons, 34 px high, with text labels. Keys + − 0. Ctrl + mouse wheel zooms at the cursor; drag pans; double-click fits. |
| Mouse-wheel scrolling, intuitive navigation | Wheel = next / previous image (Shift = 5 images); ↑ ↓ PgUp PgDn; image slider; HU, lobe and structure under the cursor |
| Axial, coronal, sagittal | Buttons for each view (one large view) and **3 views** (synchronised; click moves the crosshair in all three) |
| Whole-lung and lobar measurements | Table: measured volume, LAA-950, LAV-950, Perc15, mean HU for the whole lung and five lobes; click a row to show its histogram |
| Measurement method selector | **A B C D** in the toolbar and in the panel. The method is named on every image ("Method B: frozen method …") and above the table. The table, histogram and overlays always refer to the same method. |
| Exact definition and excluded structures per method | A definition box for the selected method, plus a table "What each method leaves out" (outer boundary, airway lumen, lumen ring, airway wall, arteries, veins, trachea / aorta / heart, unsegmented small structures; ✓ / – / partly) |
| Lung, vessel, airway, parenchymal overlays; below −950 HU overlay | Main overlays: Below −950 HU (measured), Measured parenchyma, Airways, Vessels, Lung outline. "More outlines": lobe boundaries, arteries, veins, lumen, wall, trachea / aorta / heart, not-measured voxels, and not-measured voxels below −950 HU. One opacity slider. **Clinical mode opens with only "Below −950 HU" on**, so the plain image is one click away. |
| HU histogram | Selected method and region; 10 HU bins from −1100 to +200; −950 line; bins below −950 in amber; hover shows the bin count |
| 3D optional or hidden | Not included in this page type (it remains available in the v1.9 demonstration page) |
| Collapsible measurement panel | **Hide measurements / Show measurements** |
| 15 % criterion as a research criterion | "Research criterion (clinical lead proposal, not a validated diagnostic threshold): whole-lung LAA-950 > 15 %", with the result for the selected method, a note that the intended method is still to be confirmed, and a compare-methods table |

## 3. Data integrity built into every page

- The numbers are copied from the PQ2 run, not recomputed in the page.
- Before writing a page, the builder:
  - recomputes the voxel counts and below −950 counts of all four methods, whole lung and each lobe, **from the cropped arrays the page will contain**;
  - stops unless they equal the run;
  - decodes the payload again and stops unless it is bit-identical.
- Overlays are derived in the page from the same 7 mask-operation bits as the measurement.
- The page holds no scan id, no reading id, no form, no export and no external reference.

## 4. Browser test results

Pages: `runs/PV1_parenchyma_viewer_20261225_084500/` (3 clinical demonstration pages, 33 QC pages in `qc/`, 2 full-field comparison pages in `fullfield_comparison/`). Automated headless browser checks (CDP, no screenshots); results in `runs/PV1_test_<page>_<browser>_<timestamp>/result.json`.

| Page | Browser | Sizes tested | Checks passed / failed |
|---|---|---|---|
| PQ-21 clinical (1024²) | Edge | 1366×768, 1536×864, 1920×1080, 2560×1440 | 38 / 0 |
| PQ-71 clinical (1024²) | Edge | same 4 | 38 / 0 |
| PQ-71 clinical | Chrome | same 4 | 38 / 0 |
| PQ-05 clinical (512²) | Edge | same 4 | 38 / 0 |
| PQ-05 full field, gzip | Edge | 1920×1080 | 23 / 0 |
| PQ-21 full field, gzip | Edge | 1920×1080 | 23 / 0 |
| PQ-73 QC mode | Edge | 1920×1080 | 23 / 0 |

**What the checks cover:**
- **Offline:** no external reference.
- **Privacy:** no scan id in the page.
- **Separation:** no reading id, form or export.
- **Payload:** decoded checksum equals the builder's.
- **Layout per size:**
  - the viewer is 75 % of the window width (100 % with the panel hidden);
  - the image area is 64–84 % of the window height, depending on size;
  - every button is 34 px;
  - full screen fills the window, its exit button is visible, and restoring returns to 75 %.
- **Controls:** wheel scrolls slices, Ctrl+wheel zooms; the zoom, fit and view buttons work.
- **Numbers:**
  - the methods table equals the run within display rounding;
  - the histogram share below −950 equals LAA-950.
- **Overlays:** 24 overlay slice counts match an independent Python path.
- **Speed:** redraw time.

**Timing and memory:** see `15` §5. In brief:
- load 1.7–4.1 s for the cropped pages, 7.2 s for the 443 MB full-field page;
- redraw at most 34 ms for three views.

**Not tested:**
- no reader has used the pages;
- no laptop with integrated graphics, tablet, Firefox or Safari;
- the browser's own full-screen mode is replaced by a maximised in-page mode in headless runs (`fullscreen: false, maxed: true`). Real full screen needs a manual check.
