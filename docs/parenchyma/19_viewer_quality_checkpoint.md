# 19. Viewer quality checkpoint: grainy image and layout (v1.10 → v1.11)

*2026-12-25. Brief: "Urgent clinical viewer image quality and layout investigation". Run `runs/PV3_viewer_quality_20261225_134512` (script `scripts/parenchyma_viewer_quality.py`). Display only; no measurement was recomputed or changed. **Stopped at this checkpoint.***

## 1. Answer in brief

**The grain has two causes:**
1. **The source is noisy.** PQ-21 is a low-dose scan with a sharp kernel and small pixels on a 1024² matrix.
   - In the eroded aorta, which should be uniform, native HU vary with an SD of 114. In the lung window that is about 19 grey levels.
   - For comparison, the PQ-05 source (soft kernel, larger pixels) has an aorta SD of 22.5 HU.
2. **v1.10 enlarged it without smoothing.** v1.10 drew each native thin image with nearest-neighbour scaling (`imageSmoothingEnabled = false`) at a non-integer scale.
   - At 1.19 screen pixels per CT pixel, about 16 % of screen rows and columns are exact copies of their neighbour, in a regular pattern. That is the "fine patterned texture".
   - The previous viewer (v8, the QD1 demonstration pages) opened on a 2.5 mm mean slab (aorta SD 88.5 HU for PQ-21) with smoothing on, so the same scan looked smoother there.

**What is not the cause, checked exactly:**
- **Decoding.** Decoded page HU equal the original NIfTI's native HU voxel for voxel, read through an independent path (`nibabel.as_closest_canonical`), in all 3 scans.
- **Window and grey mapping.** The v1.10 canvas equals a Python nearest-neighbour simulation of the reference grey image in 100 % of interior pixels. The v1.11 drawn values and unscaled grey layer equal the Python reference in all 18 scan × variant combinations.
- **Crop coordinates and orientation.** The old viewer finds the identical stored image without any flip.
- **Device pixel ratio.** The canvas buffer is sized in device pixels in both versions.
- **Repeated resizing.** There is a single drawImage from the native-resolution grey image.

**Layout:**
- **Off-centre image: not reproduced.** I could not reproduce the image sitting to the right. In 120 measured states (2 versions × 6 screen sizes / pixel ratios × 10 states), the image centre was within 1.5 px of the canvas centre.
- **Real defect, now fixed.** In v1.10, after every first load the canvas buffer was 2–6 % shorter than its box (e.g. 781 vs 806 px at 1920 × 1080), so the image was stretched vertically until the window was next resized. The cause: the loading message was hidden after the canvas was sized, and the page only listened for window resizes.
- **Open.** If the image still appears off-centre on your screen in v1.11, please note the screen size, browser zoom and the view used.

**Measurements are unchanged.** The data block and both lossless payloads of the v1.11 pages are byte-identical to v1.10. The builder re-verified every method's voxel counts against the PQ2 run. No number on the page is computed from the displayed image.

## 2. Image comparison (same image, lung window L −600 / W 1500, 1920 × 1080, Fit, overlays off)

**Metrics:**
- **Dup** = % of identical neighbouring screen columns in the image centre (rows are the same within 0.3 points).
- **RMSE** = grey-level difference from the ideal Lanczos (antialiased) enlargement of the same source image, inside the lung.
- **Texture** = SD of the image minus its Gaussian blur (σ = 1 px) inside the lung, with the ideal's value in brackets.

| Scan | Display | Screen px per CT px | Dup % | RMSE | Texture (ideal) |
|---|---|---|---|---|---|
| PQ-21 | v1.10 native, nearest | 1.19 | 15.9 | 6.59 | 8.21 (7.38) |
| PQ-21 | v1.11 native, smooth (default) | 1.35 | 0 | 2.34 | 5.36 (6.17) |
| PQ-21 | v1.11 native, smoothing off | 1.35 | 26.0 | 6.57 | 7.56 (6.17) |
| PQ-21 | v1.11 2.5 mm slab, smooth | 1.32 | 0 | 1.64 | 4.41 (5.06) |
| PQ-21 | v1.11 5 mm slab, smooth | 1.32 | 0 | 1.41 | 3.73 (4.28) |
| PQ-21 | v1.11 1:1 | 1.02 | 0 | 5.10 | 7.89 (9.02) |
| PQ-21 | previous viewer v8 (2.5 mm slab, smooth) | 1.12 | 0 | n/r | 6.02 (6.39) |
| PQ-71 | v1.10 native, nearest | 1.21 | 17.5 | 5.76 | 4.63 (3.90) |
| PQ-71 | v1.11 native, smooth | 1.37 | 0 | 1.76 | 2.82 (3.29) |
| PQ-05 | v1.10 native, nearest | 2.44 | 59.1 | 5.89 | 4.56 (1.62) |
| PQ-05 | v1.11 native, smooth | 2.77 | 0 | 1.43 | 1.11 (1.30) |

**Notes on the table:**
- **Slab availability.** PQ-71 images are 3 mm apart, so its 2.5 and 3 mm views average nothing and say so; the 5 mm view uses 2 images. PQ-21's 2.5 and 3 mm views both use 2 images (1.5 mm spacing).
- **Previous viewer v8.**
  - Its grey image equals the reference exactly with its own half-up rounding, from the same images as the v1.11 slab rule (checked for PQ-21 and PQ-71). It differs from v1.11 grey by at most 1 level, at exact .5 ties.
  - Its RMSE is not reported (n/r): the image rectangle inside its pane could only be estimated, which inflates the RMSE.
- **Full field.** At 1920 × 1080 the full-field PQ-21 page is reduced (0.79 screen px per CT px in v1.10). Nearest-neighbour reduction drops pixels instead of averaging them: RMSE 6.0 in v1.10 vs 2.35 in v1.11 (computed over the whole image).
- **Source noise** (aorta SD, HU; native / 2.5 / 5 mm):
  - PQ-21: 114 / 88.5 / 75.0;
  - PQ-71: 49.5 / n = 1 / 39.3;
  - PQ-05: 22.5 / 18.4 / 16.1.

  These are upper bounds on noise, because blood is not perfectly uniform.

**Interpretation:**
- Smoothing removes the duplication pattern and brings the drawn image 2.8–4.1× closer to the ideal (RMSE).
- Its texture is slightly below the ideal: the browser's filter is a little softer than Lanczos.
- Smoothing does not remove source noise. Only a slab does, at the price of through-plane blur.
- PQ-21 will stay visibly noisier than a soft-kernel scan in any correct display.

## 3. Changes made (page type v1.11; v1.10 code frozen and reproducible)

| Request | Change |
|---|---|
| Native thin-slice viewing | Default. The label states the spacing |
| 2.5 / 3 / 5 mm slabs | Mean slab along the viewing direction (viewer v6 rule).<br>The label states the images used and mm, or that nothing could be averaged.<br>Outlines and the −950 overlay are off on slabs.<br>The status line shows the native HU and the slab mean |
| Interpolation for enlargement | "Smooth display" on by default (browser high-quality filter). Off = sharp squares (the v1.10 behaviour) |
| Native 1:1 | One CT pixel per device pixel (v1.10: per CSS pixel) |
| Window | Lung / Mediastinum presets plus free level and width |
| Reset | "Reset display" (R): native, smooth, lung window, Fit |
| Overlays | A separate nearest-neighbour layer on the CT. Colours composited exactly as before |
| Centring and Fit | Unchanged rule (largest image, physical proportions kept), now on whole device pixels.<br>Canvases follow their box via a ResizeObserver: panel, full screen, loading message, toolbar wrap.<br>The device pixel ratio is watched |
| Unused space | Title bar 44 → 34 px, toolbar compacted, slice slider moved into the status line.<br>Image area at 1920 × 1080: 74.6 → 84.6 % of the window height; at 1366 × 768: 64.3 → 70.6 %.<br>Remaining black space comes from the scan's aspect ratio (Fit is height-limited on wide screens) |
| Orientation letters | Placed on the edges of the drawn image (inside it in every tested state), not of the box |

**Measurements:** all computed at build time from native HU on the native grid (PQ2 run). Smoothing, slabs and display resampling never enter a number, and LAA-950 is never computed in the browser.

## 4. Validation

**Pages** (`runs/PV3_viewer_quality_20261225_134512/pages/`):
- the three demonstration pages and the PQ-21 full field;
- builder checks: numbers equal the run and the round trip is lossless.

**Browser regression suite** (38 checks: layout at 4 sizes, controls, numbers, overlay counts vs an independent path, histogram):
- 38 / 0 for PQ-05, PQ-21 and PQ-71 in Edge;
- 38 / 0 for PQ-71 in Chrome.

**Layout** (`layout_summary.json`, PQ-21; 10 states each: load, panel hidden / shown, full screen / exit, coronal, sagittal, 3 views; 6 sizes including 1.25 and 1.5 pixel ratios and 3440 × 1440):

| | Stale buffer | Off-centre | Fit not using the full width or height | Letters outside the image |
|---|---|---|---|---|
| v1.11 | 0 | 0 | 0 | 0 |
| v1.10 | 1 per size (first load) | 0 | 0 | (not measured) |

**Tolerance:** a buffer within 1 px of box × pixel ratio. Half-pixel CSS widths round differently in JavaScript and Python.

**Local images for human review** (`_local_screens/`, CT images, local only, never sent):
- `<code>_side_by_side.png`:
  - top: each display scaled to one height;
  - bottom: a central detail with each viewer's actual screen pixels enlarged ×1.5, nearest neighbour.
- Single captures and full-window screenshots per variant.

The AI assistant did not view any of these images.

## 5. Limitations and open points

- **Test conditions.** Headless Edge / Chrome on one workstation. Real browser full screen, high-DPI laptops and integrated graphics are untested; a person's visual review is pending.
- **"Ideal" reference.** It is a Lanczos enlargement. Other reasonable filters give slightly different values; the conclusions (pattern present / absent, relative RMSE) do not depend on that choice.
- **Default display.** Native images with smoothing are the default. Whether the clinical demonstration should open on a 2.5 mm slab, as v8 did, is the lead's decision.
- **QC pages.** The 33 QC pages and the earlier PV1 demonstration pages remain v1.10. Rebuild them as v1.11 only on request.
