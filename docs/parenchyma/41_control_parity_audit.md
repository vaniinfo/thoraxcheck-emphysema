# 41. Control parity audit: the original QCT demonstration pages vs viewer v1.13

*2026-12-25. Audit only. Nothing was changed by the audit itself. **Follow-up the same day:** the lead asked for MIP 10 mm to be restored and MinIP 10 mm added; both were implemented as page type v1.14 (`42`). **Second follow-up (same day):** the lead approved control parity; the missing controls were restored, with CSV export and the layout corrections, as page type v1.15 (`43`, parity matrix in §2 there). Bone window and 3D stay out. The tables below are kept as the audit record.*

## Method and sources

**Original:**
- `runs/QD1_qct_demo_20261224_095709/DEMO-1.html` and `DEMO-2.html`. These are the only copies in the repository, and both match the sha256 recorded in the run manifest.
- The run's `NOT_SENT_README.txt` says nothing was sent from the repository. Any sharing with the physician happened outside it, and this audit assumes those copies are these files.
- DEMO-1 and DEMO-2 carry **identical code**. A diff of the extracted HTML/JS, with the image data removed, differs only in title, banner text, case data and the number of data chunks.
- Build: `qct_demo_v1_viewer_v8_mesh3d_hist` (viewer_v8 2D canvas + 4 panel tabs + WebGL 3D).

**v1.13:** `scripts/parenchyma_viewer_assets.py` and `build_parenchyma_viewer.py`, as embedded in `runs/PV7_parenchyma_viewer_v113_20261225_171655/clinical/*.html`.

**Inspection:** the HTML and JavaScript of both pages (button markup, event handlers, keyboard maps, overlay lists, read-out code). The run data were checked only for which regions exist. No page was opened by a person for this audit.

## 1. The 16 requested points

| # | Control | Original DEMO-1/2 | v1.13 clinical | Status |
|---|---|---|---|---|
| 1 | Axial / coronal / sagittal / 3 views | Axial, Coronal, Sagittal, "3 planes" linked by a cross-hair | Axial, Coronal, Sagittal, "3 views" linked by a cross-hair | **retained** (renamed "3 views") |
| 2a | Slice slider | **none** | slider in the status row | **new** |
| 2b | Mouse wheel | next / previous image; Ctrl + wheel zoom | same; Shift + wheel = 5 images | **retained, improved** |
| 2c | Keyboard | ↑ ↓ PageUp PageDown, only when the canvas has focus | ↑ ↓ PageUp PageDown; + − 0 zoom; F full screen; a / c / s views; R reset; Esc, Delete (ROI); page-wide | **improved** |
| 3a | Window presets | Lung (−1350…150), Soft tissue (−160…240), Bone (−500…1300) | Lung (L −600, W 1500), Mediastinum (L 50, W 350) | **renamed** (Soft tissue → Mediastinum); **Bone removed** |
| 3b | Adjustable width / level | right-drag or Shift + drag on the image; W / L shown as text | numeric L and W boxes; **no drag-to-window** | **changed**: numeric entry added, **drag-to-window missing** |
| 4a | Zoom | − / + buttons, Fit, "1:1 pixels", Ctrl + wheel, double-click = fit | Zoom out / Zoom in (large), Fit, 1:1 (device pixel), Ctrl + wheel, double-click = fit | **retained, improved** |
| 4b | Pan | drag | drag (Shift + drag while measuring an ROI) | **retained** |
| 4c | Reset | none apart from Fit | "Reset display" (R): the mode's defaults | **new** |
| 4d | Full screen | **none** | Full screen / red "Exit full screen" (and Esc); in-page fallback | **new** |
| 5 | Individual lobe selection and highlighting | clicking a table row selects the region for the histogram and highlights that lobe in **3D**; the "Lung lobes" overlay colours all five lobes; no single-lobe highlight on the CT | clicking a table row selects the region for the histogram only; "Lobe boundaries" outlines all lobes; hover text names the lobe; **no single-lobe highlight anywhere** | **partly missing** (the highlight lived only in the 3D view) |
| 6 | Right and left lung selection | table and histogram rows: whole lung, **right lung, left lung, upper lobes, lower lobes**, then the 5 lobes | whole lung and the 5 lobes only. The PQ2 run has no right / left / upper / lower regions | **missing** |
| 7 | Whole-lung and regional histograms | histogram tab with a region selector (10 regions); one measured-lung definition | histogram for the selected method and region (6 regions), % axis, below −950 share on the plot | **improved, but fewer regions** (see 6) |
| 8 | Overlays | Below −950 HU (measured lung), Lung lobes (filled), Trachea, Airways. **No vessels, no lung outline** | Below −950 HU (measured), Measured parenchyma, Airways (lumen + wall), Vessels (arteries + veins), Lung outline; under "More outlines": Lobe boundaries, Pulmonary arteries, Pulmonary veins, Airway lumen, Airway wall, Trachea / aorta / heart, Not measured by this method, Not measured and below −950 HU | **improved**; "Lung lobes" changed from filled lobes to **boundary lines** (no lobe colour fill) |
| 8b | Several overlays at once | **one at a time** | any combination | **improved** |
| 9 | Overlay opacity | **fixed** (0.55) | Opacity slider 10–90 % (outline lines stay opaque) | **new** |
| 10 | One-click removal of all overlays | clicking the active outline turns it off (there was only ever one) | no "all off" button; each box is unticked separately; on clinical pages "Reset display" (and any slab) hides them | **missing** as a single control |
| 11 | Native HU under the mouse | **no hover read-out**: HU at the cross-hair after a click, in the status line (slab mean when a slab is shown) | **hover read-out**: native HU, slab mean (when a slab is shown), lobe, structure labels, measured / not measured for the method, RAS mm | **improved** |
| 12 | Circular ROI: draw, move, resize, clear | "Circle" on / off, drag to draw, "Clear"; **no move, no resize**; cyan; refused on the MIP; works on 2.5 mm slabs (statistics of the slab means) | "◯ Measure ROI" / "Clear ROI" / "Exit measurement mode"; draw, **move, resize** with handles; yellow; native images only | **improved** |
| 13a | ROI statistics | mean, SD, min, max, area (cm²) and pixel count; **lobe share** of the circle ("RUL 80 %, outside the lungs 20 %") with the whole lobe's mean and median for comparison | mean, median, min, max, SD, Perc15, area (mm²), voxels, % below −950, in two columns (all valid voxels; measured lung of the selected method); padding excluded | **improved**; **lobe-share line missing** |
| 13b | ROI export | **none** | **none** | neither (not a lost control) |
| 14 | Measurement export; annotated screenshot | **none** (no download, no image export; the page refuses downloads by design) | **none** | neither |
| 15a | Orientation markers | letters on the 2D image edges; letters in 3D | letters on the edges of the drawn image (kept inside the box) | **retained, improved** |
| 15b | Physical scale indicator | **no scale bar**; status line: zoom % and "1 image pixel = n screen pixels"; 3D: z of the current axial image in mm | **no scale bar**; per-view text: zoom % and screen px per image px; hover RAS mm | neither has a scale bar |
| 16 | Interactive 3D | "3D lungs" tab: WebGL lobe surfaces and below −950 points; Front / Back / Right / Left / From feet; drag to rotate, wheel zoom; below −950 on / off; colour by lobe; current axial plane; lung opacity; per-lobe show / hide | **not included** | **intentionally removed** (physician feedback; not to be restored by default) |

## 2. Other controls found in the original

| Original control | v1.13 | Status |
|---|---|---|
| Display: "Axial 2.5 mm" (default) / "MIP 10 mm" / "Details" → "Show native thin slices" (axial only) | Native / 2.5 / 3 / 5 mm in **all three views**; display badge on every view; "Smooth display" toggle | **improved**; MIP 10 mm was missing in v1.13 → **restored in v1.14** (all three views), with **MinIP 10 mm added** (`42`) |
| "Smooth" toggle | "Smooth display: on / off" | retained (renamed) |
| "Cross-hair" show / hide toggle; the cross-hair is visible in single views too | cross-hair drawn in "3 views" only; a click still moves the shared point; no toggle | **missing** (single-view cross-hair and its toggle) |
| "Text size" A− / A+ for the panel (remembered in the browser) | larger fixed fonts; the browser's own zoom | **removed** (partly replaced) |
| Drag bar between scan and panel (25–75 %, remembered) | "Hide measurements" / "Show measurements"; panel 27 % of width | **replaced** (no free resizing) |
| "Lobe values" box: per lobe, whole-lobe volume, mean / median / SD HU, and core-lobe mean, LAA-950, Perc15 | lobar table per method (volume, LAA-950, LAV-950, Perc15, mean HU) + method comparison | **replaced**; median and SD are in the data but not shown |
| Table columns: Volume, LAA-950, LAV-950, Perc15, Mean HU, **Median HU** | Measured volume, LAA-950, LAV-950, Perc15, Mean HU | **Median HU column missing** (value present in the page data) |
| "Method & quality" tab: definitions, exclusions, scan quality (slice spacing / pixel, noise SD, contrast, scanner), checks | method definitions, exclusion matrix, "Not measured, by reason", "About these numbers"; **no scan acquisition facts** | **acquisition / quality facts missing** |
| "Segmentation models (predictions; one at a time)" bar: TotalSegmentator lobes, trachea, airways from two task outputs | all outlines from the same saved TotalSegmentator masks, grouped as main / more outlines | **reorganised** |
| Rows that jump to an outline target (`tr.jump`) | — | not used on the demo pages (inherited code) |
| Status line: image n of N, HU at the cross-hair, window, zoom, pixel scale; usage hint line | per-view label (image n / N, zoom, px ratio, smoothing); status line (hover read-out); display badge; toast messages | **improved** |
| Loading progress bar; "The measurements can be read while the scan loads" | "Loading CT… / Loading outlines…" text; the panel renders after decoding | **minor regression** (no progress bar; panel waits for the decode) |
| Research banners (role of the case) | top-bar badges "research use only — not a diagnosis", research code, dataset | retained, shorter |

## 3. Summary by category

- **Retained:**
  - axial, coronal, sagittal and 3-view navigation;
  - mouse wheel; zoom buttons, Fit, 1:1, double-click fit; drag to pan;
  - Lung preset; smoothing toggle;
  - orientation letters;
  - below −950 overlay; airways and trachea outlines;
  - circle ROI draw and clear;
  - whole-lung and lobar table and histogram.
- **Improved:**
  - keyboard (page-wide, more keys);
  - slab display (3 views, more thicknesses, badge);
  - overlays (vessels, lung outline, method exclusions, several at once);
  - hover HU read-out with lobe, structure and RAS mm;
  - ROI (move, resize, median, Perc15, % below −950, method column, padding rule);
  - histogram (% axis, share on the plot);
  - method names, headline, four methods.
- **Renamed:** 3 planes → 3 views; Soft tissue → Mediastinum (different window); Smooth → Smooth display; Circle / Clear → Measure ROI / Clear ROI; Lung lobes (fill) → Lobe boundaries (lines).
- **New:**
  - full screen with exit; slice slider; numeric L / W; opacity slider; Reset display;
  - Exit measurement mode; Hide / Show measurements;
  - methods A–D selector; comparison and "not measured" tables; display-change messages.
- **Missing (possibly lost in the redesign):**
  - right / left lung and upper / lower zone regions;
  - single-lobe highlighting;
  - drag-to-window (right-drag / Shift + drag);
  - one-click "all outlines off";
  - single-view cross-hair and its toggle;
  - ROI lobe-share line;
  - Median HU column;
  - scan acquisition / quality facts;
  - filled lobe colours;
  - panel text-size buttons;
  - resizable split;
  - Bone preset;
  - MIP 10 mm (since restored in v1.14);
  - load progress bar.
- **Intentionally removed:** interactive 3D (physician feedback); the one-at-a-time outline rule (v1.11 / v1.12 display decisions). MIP was absent from v1.11–v1.13 and is restored in v1.14.
- **In neither:** ROI export, measurement export, annotated screenshot, physical scale bar.

## 4. Recommendations (for review; nothing implemented)

| Priority | Missing control | Recommendation | Notes |
|---|---|---|---|
| **High** | Right / left lung (and upper / lower lobe zones) in the table and histogram | **restore** | Distribution is clinically meaningful: side asymmetry; upper-lobe predominance in centrilobular emphysema. Volume, LAA-950, LAV-950 and mean are exact sums of the existing lobe counts, and histograms add up exactly. **Perc15 and median need a measurement on the voxels** (engine 1.0.0 on the existing masks; no new segmentation). It would be a new measurement record; the PQ2 run stays untouched |
| **High** | Single-lobe highlight on the CT (click a lobe row → only that lobe outlined or tinted) | **restore, 2D only** | Shows where a lobar number comes from, without 3D |
| **High** | Drag-to-window (right-drag) | **restore** | Standard PACS habit. Use right-drag only, because Shift + drag now pans in ROI mode |
| **High** | One-click "All outlines off" | **add** | Trivial; avoids unticking 13 boxes on QC pages |
| Medium | Single-view cross-hair with a show / hide toggle | restore | Helps relate a clicked point across views; off by default on clinical pages |
| Medium | ROI lobe-share line ("RUL 85 %, outside the lungs 15 %") | restore | Context for a local value; it reads the existing label data |
| Medium | Median HU column in the lobar table | restore | Already in the page data; one column |
| Medium | Scan acquisition facts (kernel, slice spacing and pixel size, CTDIvol, contrast, scanner) | restore as a short "Scan" box | Supports the noise and kernel interpretation (`22`). Use only metadata already held for the scan; no identifiers |
| Medium | Physical scale bar (e.g. 10 / 50 mm, follows zoom) | add (new in both) | Common on clinical viewers; display only |
| Low | Filled lobe colours (alternative to boundary lines) | optional | Lines were chosen for QC; a fill could be a second style |
| Low | Panel text-size buttons; resizable split | optional | v1.13 fonts are larger; the browser zoom and Hide measurements cover most needs |
| Low | Load progress bar; panel readable while the CT decodes | optional | Matters on slow laptops (the usability test will show) |
| Not needed | Bone preset | leave out | Not relevant to lung density; L / W boxes allow it |
| Done (v1.14) | MIP 10 mm; MinIP 10 mm (new) | restored / added at the lead's request | Display only; projections of the native HU before windowing; return to native for overlays and ROI (`42`) |
| Not needed | Interactive 3D | **do not restore** | Deprioritised after physician feedback |
| Decision for the lead | Measurement export (CSV of the panel numbers) | possible, local download only | Numbers only, research code only. Note: the pages currently never create files |
| Decision for the lead | ROI export | possible with the above | — |
| Not recommended now | Annotated screenshot export | leave out | Creates CT image files that are easy to e-mail or upload; conflicts with the no-external-sharing rule unless the lead sets a policy |

**Protected items:** measurements, the historical viewer versions (v1.10–v1.12, the QD1 demo pages, the blinded physician viewer, viewer v8) and the protected cohorts are untouched by this audit.
