# 35. Viewer v1.13: physician-facing wording, headline, histogram and the ROI tool

*2026-12-25. A narrowly scoped revision, made under the lead's Phase 3 approval (section 2) and the "Restore Circular ROI Measurement Tool" request in the same message. No new visualisation was added. **No person has used or looked at these pages yet.** Everything below was checked automatically, in headless Edge.*

## 1. Was it already implemented? (review before the change)

| Requested | In v1.12? | v1.13 |
|---|---|---|
| Meaningful method names instead of A/B/C/D-only labels | no: buttons "A"–"D"; the view label said "Method B: frozen method (…)" | names: **Whole lung** (A), **Edge-trimmed lung** (B), **Lung minus segmented vessels and airways** (C), **Edge-trimmed lung minus segmented vessels and airways** (D) |
| Identifiers kept in descriptions and research exports | — | view label "Edge-trimmed lung (method B)"; panel buttons show "method B"; definitions, comparison table and all run files keep A–D |
| Boundary erosion and airway and vessel exclusions described clearly | partly (definitions present, technical wording) | the definitions say what the one-voxel boundary erosion removes, and that only segmented structures are removed |
| Whole-lung LAA-950 prominent above the table | no (row in the table) | headline box at the top of the panel |
| Measured lung volume and low-attenuation volume prominent | no (table columns) | in the headline, plus the segmented volume before exclusions |
| Larger panel font | 13–14 px | 15 px panel, 14 px tables, 34 px headline value |
| Larger, easier histogram | 170 px, y axis "voxels", no units | 270 px; y axis "% of measured voxels" with gridlines; x axis "CT density (HU)"; the below −950 range shaded; "Below −950 HU: x % of measured voxels" written on the plot |
| Lobar measurements kept | yes | unchanged |
| 2.5 mm clinical default, native QC default | yes | unchanged |
| No implication that all vessels or airways were removed | wording said "vessels and airways out" | "segmented" everywhere; a note under the method buttons: "no method removes all pulmonary vessels or airways" |
| Circular ROI tool | **no** (only viewer_v8 and the QCT demo had a cyan "Measure HU" circle) | restored and extended (§3) |

## 2. What did not change

- **Measurements.** Every number on the page is copied from the PQ2 run (33 scans) or the PQ3A run (5 addendum scans), as before. All 43 v1.13 pages passed the builder's checks: lossless round trip of the CT and label data, and numbers recomputed from the page's own voxels equal to the run.
- **Historical viewers.**
  - The v1.12 page code is frozen in `scripts/parenchyma_viewer_assets_v1_12.py`, and a `--page-version v1.12` rebuild of PQ-05 was byte-identical to the PV4 page.
  - All 43 historical v1.12 pages (PV4, PV6, PD1) were re-hashed: unchanged.
  - The blinded physician viewer and the demonstration viewer v8 are also unchanged (hashes checked in `version_manifest.json`).
- **Display rules.**
  - Slab rule, smoothing, window presets, overlays, full screen.
  - The v1.13 data block adds `method_name`, `roi` and new definition texts on v1.13 pages only.

## 3. The ROI tool

| Aspect | Implementation |
|---|---|
| Controls | **◯ Measure ROI**, **Clear ROI**, **Exit measurement mode** in the toolbar; Esc leaves the mode; Delete clears the circle |
| Drawing | press and drag on the image: the centre is where you press and the radius is the drag distance (physical mm). Drag inside to move; drag the rim or one of the four square handles to resize. Shift + drag pans the image while in the mode |
| Look | yellow (#ffff00) 2-pixel outline over a dark 4-pixel halo; transparent interior. The lobe boundary outline is also yellow-ish (#facc15) but drawn as 1-voxel lines; it is off on clinical pages and on by default on QC pages |
| Views | axial, coronal, sagittal. An ROI belongs to one image of one view; away from that image the box says where it is |
| Native only | turning the tool on switches to native images (message); choosing a slab closes the ROI (message) |
| Sampling | voxels of that image whose **centre** lies within the circle, with in-plane distance in **physical mm** from each axis's own pixel spacing (anisotropic spacing handled). Values are the stored HU of the voxels, never the displayed grey values |
| Padding | stored values **below −1500 HU** are treated as padding and excluded, and their count is shown. Limitation: in the CT-RATE NIfTI files, padding outside the reconstruction circle has already been converted to −1024 HU (checked on 11 scans: minimum −1024 in 9; PQ-66 −1141 (extended range); PQ-95 −1999, an excluded scan). So it cannot be told apart from air, and an ROI placed outside the body reads about −1024 HU |
| Statistics | mean, median, min, max, SD (sample, n − 1; "—" for one voxel), Perc15 (linear interpolation, as numpy and the QCT engine), area = voxels × pixel area (mm²; the circle's nominal area is shown as well), voxel count, % strictly below −950 HU |
| Two columns | all valid voxels in the ROI; the voxels in the selected measurement's mask (changes with the method) |
| Wording | "ROI — local 2D measurement on one native image". The box says the value is not comparable with the whole-lung LAA-950 and that the research criterion does not apply to an ROI |
| Integrity | the ROI code only reads data; no panel number, histogram or embedded data is recomputed |

## 4. Pages

| Folder (`<archive>\runs\PV7_parenchyma_viewer_v113_20261225_171655\`) | Pages |
|---|---|
| `clinical\` | PQ-05, PQ-21, PQ-71 (2.5 mm slab default) |
| `demo_extra\` | PQ-52, PQ-74 (clinical; for the demonstration package) |
| `qc\` | 33 measured scans (native default, outlines on) |
| `qc_addendum\` | PQ-46, PQ-61, PQ-66, PQ-75, PQ-94 (from the PQ3A run) |
| `version_manifest.json` | v1.10–v1.13 page code hashes, the 43 v1.13 page hashes, unchanged-viewer checks |

Page sizes are as before (payload unchanged): PQ-05 79.8 MB, PQ-52 104.3 MB, PQ-74 49.6 MB.

**Build note:** the first batch stopped at the first excluded scan, because its ID list was the full reconciliation list rather than the 33 measured scans. The missing 18 QC pages were built in a second batch from the run's case list. No page was built twice and none is missing.

## 5. Automated checks (headless Edge; technical, not usability)

| Suite | Pages | Result |
|---|---|---|
| ROI, synthetic page (`scripts/test_parenchyma_roi.py`): 26 ROIs in all 3 views on a 0.7 × 0.9 × 2.5 mm volume compared with an independent reference (voxel centres in RAS mm from the affine, numpy statistics), both columns; padding excluded and counted; one-voxel SD; area = voxels × pixel area; fractional HU (n = 1–1000) vs numpy; empty ROI; clear | synthetic | 8 / 8 per run |
| ROI, real pages: real mouse events to draw, move and resize; mouse ROI equal to the programmatic ROI; yellow outline found at 16 / 16 rim points after drawing, 2× zoom, Shift-drag pan, panel hidden, full screen, restore and fit; statistics unchanged by zoom and layout; method change alters only the method column; wording; Esc; coronal and sagittal ROIs; slab closes the ROI; **headline, lobar table, comparison, removed table, criterion, histogram shares and the embedded data byte-identical before and after all ROI actions** | PQ-05, PQ-21, PQ-71 clinical; PQ-71 QC; PQ-75 QC (addendum) | 83 / 83 (8 synthetic + 15 per page) |
| ROI core statistic, Node.js vs numpy (`tests/test_parenchyma_roi_core.py`) | — | 3 / 3 |
| Viewer regression (38 checks, including the new headline numbers against the run for A–D) | PQ-05, PQ-21, PQ-71 clinical; PQ-71 QC; PQ-75 QC | 38 / 38 each |
| Display suite | PQ-21 clinical at 1920 × 1080, 1366 × 768, 1536 × 864 @ 1.25, 1280 × 720 @ 1.5, 2560 × 1440; PQ-05 and PQ-71 clinical; PQ-71 QC | 26 / 26 each (QC 25 / 25) |
| Viewer regression and ROI on the other two demonstration pages | PQ-52, PQ-74 clinical | 38 / 38 each; ROI 38 / 38 (8 synthetic + 15 per page) |
| Full pytest suite | — | 615 passed, 4 xfailed |

The regression test was changed in one place: it now accepts the v1.13 view label "(method B)" as well as the old "Method B:" label, and it checks the headline numbers.

## 6. Not claimed

- Real full-screen behaviour on a physical screen (the headless test uses the in-page fallback).
- The visual quality of the yellow outline.
- Readability of the larger fonts.
- Whether physicians understand the names and the ROI box.

All of these need the manual checklist (`34`).
