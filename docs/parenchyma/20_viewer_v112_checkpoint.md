# 20. Viewer v1.12: final viewer quality checkpoint and version manifest

*2026-12-25, Phase 3 part A. Implements the lead's decisions after the viewer quality checkpoint (`19`). Display only: no measurement changed. **Real browser full-screen behaviour, visual quality and ease of use are not established** until a person completes the manual checklist (`27`).*

## 1. Decisions implemented

| # | Decision (brief part A) | Implementation | Checked automatically |
|---|---|---|---|
| 1 | 2.5 mm averaged slab default for the clinical demonstration viewer | `clinical` pages open on a 2.5 mm mean slab | yes |
| 2 | Native thin slices default for the segmentation QC viewer | `qc` pages open on native images | yes |
| 3 | Interpolation on by default in both, with an off option | Smoothing on; "Smooth display" toggle | yes |
| 4 | Active display thickness clearly identified | Badge on each view: "Display: 2.5 mm mean slab (n images, x mm[, shortened at the scan edge]) — display only", or native | yes |
| 5 | Overlay needing native slices → automatic switch with a concise message | Ticking an outline on a slab switches to native and shows "Switched to native images: …" for 6 s; choosing a slab with outlines on hides them with "Outlines hidden: …" | yes |
| 6 | Keep native, 2.5, 3, 5 mm | Kept | yes |
| 7 | Measurements independent of display settings | Tables identical before and after every display change; no number computed from the drawn image | yes |
| 8 | Native HU and physical geometry preserved | Payload lossless (round trip bit-identical) and HU checksum equal to the build record on every page | yes |
| 9 | v1.10 and historical pages unchanged | v1.10 code frozen (`parenchyma_viewer_assets_v1_10.py`; byte-identical rebuild verified earlier); v1.11 code frozen (`_v1_11.py`); PV1 and PV3 pages untouched | yes |
| 10 | Rebuild the 3 clinical + 33 QC pages; new version manifest | `runs/PV4_parenchyma_viewer_v112_20261225_141211` (36 pages) + `version_manifest.json` | yes |
| 11 | Full-field comparison option retained | Builder `--crop full` unchanged | — |

The frozen blinded physician viewer (`scripts/build_blinded_viewer.py`, last modified 2026-11-22) and the v8 demonstration viewer (`scripts/viewer_v8.py`, 2026-12-20) were not modified; their hashes are in the version manifest.

## 2. Slab averaging: physical spacing and edges

- Images averaged: n = max(1, floor(T / spacing + 0.5)), where spacing is the **physical** voxel spacing (mm) along the viewing direction from the affine: head–foot for axial, front–back for coronal, left–right for sagittal. It is not an image count.
- Centred on the current image: first image k0 = s − floor((n − 1) / 2), last k1 = k0 + n − 1. With an even n, the extra image is on the + side of the RAS+ axis (head, front, patient's right).
- **Edges:** at the first and last images of the volume stored in the page, the slab is **shortened**. Images outside the volume are left out; the slab is never shifted inward or padded. The badge then says "shortened at the scan edge" with the images and mm actually used. Example (PQ-05, 1 mm axial spacing, 5 mm slab at the first image): 3 images (0–2) used instead of 5.
- The stored volume is the lung crop plus 20 mm (or the full field in full-field pages). Lung images are at least 20 mm from a crop edge, except where the scan itself ends.
- Value drawn: mean of the native HU, rounded half up. When n = 1 (e.g. PQ-71's 3 mm spacing at 2.5 or 3 mm) nothing is averaged, and the badge says native.
- Checked in the browser: the plan equals this rule at the first, middle and last image of all three views at 2.5 / 3 / 5 mm. The drawn values equal the mean computed in Python from independently decoded native HU, including shortened edge slabs (4 pages).

## 3. Automated checks (headless; technical, not usability)

**v1.12 display suite** (`scripts/test_parenchyma_viewer_display.py`, Edge 159): defaults, slab rule, exact slab values, transitions (native ↔ slab, overlay auto-native, slab hides overlays), zoom kept, Fit, smoothing toggle, Reset → mode defaults, layout in 9 states (axial, panel hidden / shown, full screen fallback and exit, coronal, sagittal, 3 views, 3 views + slab), orientation letters inside the image, measurement tables unchanged, no page error.

| Page | Window | Result |
|---|---|---|
| PQ-05 clinical | 1920 × 1080 | 26 / 26 |
| PQ-21 clinical | 1920 × 1080; 1366 × 768; 1536 × 864 @ 1.25; 1280 × 720 @ 1.5; 2560 × 1440; 3440 × 1440 | 26 / 26 at each size |
| PQ-71 clinical | 1920 × 1080 | 26 / 26 |
| PQ-71 QC | 1920 × 1080 | 25 / 25 (no slab-opening check in QC mode) |

**38-check regression suite** (`scripts/test_parenchyma_viewer.py`: decode exactness, overlay voxel counts against independent counts, histograms, numbers, layout at 4 screen sizes, speed):

| Page | Browser | Result | Load s | JS decode ms | Private memory MB | Redraw ms, 1 / 3 views |
|---|---|---|---|---|---|---|
| PQ-05 clinical | Edge | 38 / 38 | 2.6 | 695 | 767 | 3.9 / 13.5 |
| PQ-21 clinical | Edge | 38 / 38 | 2.9 | 1,383 | 1,232 | 11.6 / 32.4 |
| PQ-71 clinical | Edge | 38 / 38 | 2.6 | 845 | 898 | 5.1 / 28.2 |
| PQ-71 QC | Edge | 38 / 38 | 2.4 | 871 | 904 | 6.7 / 34.6 |
| PQ-71 clinical | Chrome 159 | 38 / 38 | 1.6 | 833 | 724 | 6.8 / 30.2 |

Single runs on one workstation while other local jobs were running; times are indicative.

**Builds:** 36 / 36 pages with a lossless round trip and numbers equal to the PQ2 run.

## 4. Not established (needs a person)

- Real browser full screen (headless runs use the in-page fallback), visual quality on real screens, speed on a physician's laptop, and whether a physician can enlarge the CT without keyboard shortcuts. See `27`.

## 5. Paths (local; pages contain CT images; never sent)

- Clinical demonstration pages: `<archive>\runs\PV4_parenchyma_viewer_v112_20261225_141211\clinical\` (PQ-05, PQ-21, PQ-71)
- QC pages: `<archive>\runs\PV4_parenchyma_viewer_v112_20261225_141211\qc\` (33)
- Version manifest: `...\PV4_parenchyma_viewer_v112_20261225_141211\version_manifest.json`
