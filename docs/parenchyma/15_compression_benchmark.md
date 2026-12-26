# 15. Lossless CT delivery: size, decode time, memory and responsiveness

*Phase 2, brief section 6. Benchmark run `runs/PV2_compression_benchmark_20261225_080604` (script `scripts/parenchyma_compression_benchmark.py`). Browser runs `runs/PV1_test_*_20261225_08xxxx/09xxxx` (script `scripts/test_parenchyma_viewer.py`). All 33 measured PQ2 scans. Technical measurements only.*

## 1. What was compared

**Crop:**
- `full`: the whole CT field;
- `lung10`, `lung20`, `lung40`: the bounding box of the lung mask plus a 10, 20 or 40 mm margin, clipped to the image.

**Lossless int16 CT encodings:**

| Code | Encoding |
|---|---|
| `gzip` | gzip, as the frozen viewer does |
| `s` | byte-shuffle + gzip |
| `zds` | z-delta + byte-shuffle + gzip |
| `auto` | whichever of `s` and `zds` is smaller for that scan |

**Common to every variant:**
- Labels are uint16 with shuffle + gzip; pages are base64 inside a single HTML file.
- Every variant was decoded again and compared voxel by voxel with the source: **all 33 × 16 variants are lossless**.
- No resampling and no change of HU, spacing or orientation, apart from the documented, lossless reorientation to RAS+.
- The lung mask lies 100 % inside every crop.

## 2. Size (base64 page payload, MB; median [IQR], range over 33 scans)

| Variant | Payload | Reduction vs full/gzip | Voxels kept |
|---|---|---|---|
| full / gzip (baseline, same approach as the frozen viewer) | 186.2 [155.1–215.2], 81.8–443.3 | — | 100 % |
| full / auto | 147.3 [122.1–169.5], 66.2–354.3 | 20.5 % [19.6–21.2] | 100 % |
| lung40 / auto | 95.7 [66.7–127.8], 42.9–271.3 | 44.8 % [39.8–47.6] | 65.7 % (median) |
| **lung20 / auto (chosen)** | **69.5 [49.5–95.4], 30.2–201.4** | **60.5 % [54.1–62.9], 48.2–86.4** | 45.6 % (median) |
| lung10 / auto | 56.3 [41.5–77.6], 23.8–160.9 | 67.4 % [62.0–69.7] | 36.8 % (median) |

**By in-plane matrix (lung20/auto vs full/gzip, median MB):**

| Matrix | n | lung20/auto | full/gzip |
|---|---|---|---|
| 512² | 24 | 60.0 | 160.4 |
| 768² | 6 | 97.5 | 220.8 |
| 1024² | 3 | 167.4 | 433.0 |

**Other observations:**
- Byte-shuffle helps every scan; z-delta helps 23 of 33.
- On some sharp-kernel scans z-delta makes the file larger, hence `auto`.
- At lung20/auto, 2 of 33 pages exceed 150 MB, both 1024² sharp-kernel scans; at full/gzip, 25 of 33 do.
- For comparison, the source NIfTI.gz files have a median of 139.6 MB.

## 3. Context kept by the crop (% of each structure's voxels inside the crop; minimum over 33 scans)

| Crop | Trachea | Heart + aorta | Vessels + airways |
|---|---|---|---|
| lung10 | 86.9 | 94.6 | 99.35 |
| lung20 | 93.3 (median 100) | 95.4 (median 98.7) | 99.95 |
| lung40 | 100 | 96.5 | 100 |

**The crop is never silent:**
- The page states the crop, the margin and the kept extent in mm.
- The structures cut at the edge are outside the lung, and no measurement uses them: all measured voxels are inside the lung mask.

## 4. Measurements and alignment unchanged

- **Measurements.** For every page, before writing, the builder recomputes the voxel counts and the below −950 counts of all four methods, for the whole lung and each lobe, from the cropped arrays. It stops unless they equal the PQ2 run. All 33 QC pages, 3 demonstration pages and 2 full-field pages passed.
- **Coordinates.** The page keeps the voxel spacing and the crop origin in RAS+ mm.
- **Alignment.** In the browser, 24 overlay slice counts per tested page (3 planes × 8 overlay/method combinations) were compared with an independent Python path through `nibabel.as_closest_canonical`; all matched.

## 5. Decode time, memory and responsiveness: optimised vs original-style pages

**Python decode** (benchmark, s, median [range]):
- full/gzip 0.73 [0.32–1.51];
- lung20/auto 0.34 [0.17–0.67].

**Browser, headless Edge (Windows 11, RTX 3090 machine):**

| Page | Payload format | File MB | Load s | JS decode ms | Private memory MB | Redraw ms, 1 view / 3 views |
|---|---|---|---|---|---|---|
| PQ-05 (512²) | lung20 / auto | 79.8 | 3.2 | 909 | 769 | 2.0 / 9.7 |
| PQ-05 (512²) | full / gzip | 155.1 | 3.2 | 1,534 | 998 | 5.7 / 14.0 |
| PQ-21 (1024²) | lung20 / auto | 201.4 | 3.5 | 1,519 | 1,187 | 4.9 / 27.5 |
| PQ-21 (1024²) | full / gzip | 443.3 | 7.2 | 3,839 | 1,981 | 4.9 / 33.9 |
| PQ-71 (1024²) | lung20 / auto | 105.4 | 4.1 | 968 | 882 | 2.0 / 32.6 |
| PQ-71, Chrome | lung20 / auto | 105.4 | 1.7 | 926 | 731 | 1.4 / 20.3 |
| PQ-73 (512², QC mode) | lung20 / auto | 42.3 | 3.3 | 343 | 606 | 1.5 / 9.7 |

**Reading the table:**
- The lung crop roughly halves the file and decode time and saves about 230–800 MB of memory.
- Redraw stays well below one frame interval either way.
- Single runs on one machine. Times vary between runs; a typical hospital PC with less memory has not been tested.

## 6. Is a full-field option needed?

**Arguments against a full field by default:**
- Every measured voxel is inside the lung mask, so the lung crop loses nothing for the measurements.
- With a 20 mm margin, at least 93 % of the trachea and 95 % of heart + aorta remain visible.

**Arguments for a full field on request:**
- Reviewing the chest wall, the full mediastinum or findings outside the lung.
- Answering a reader who asks "what was cut off".

**Proposal (Q-P2-6):** lung20 by default and a separate full-field page only on request. Both were built and tested: the full-field pages for PQ-05 and PQ-21 pass all 23 checks run at 1920 × 1080. The clinical lead decides.

## 7. The Phase 1 "63 %" figure

**Phase 1 (`07`):** one 512² scan (PQ-05), lung crop + 10 voxels, z-delta + shuffle + gzip, and **binary instead of base64**: CT payload 128 → 47 MB (−63 %).

**What Phase 2 changes:**
- Pages here stay single HTML files with base64 (+33 % over binary), because a separate binary file needs a local web server or a file-access prompt.
- The comparable Phase 2 figures (base64 in both cases; against a full-field gzip baseline rather than a body crop) are:
  - median −60.5 % (range −48 % to −86 %) for lung20/auto;
  - median −67.4 % for lung10/auto.
- The reduction depends on how much of the field the lungs fill and on the kernel. It is smallest for large-lung, sharp-kernel scans.
- **The 63 % does not generalise as one number.** Report the range.

## 8. Limitations

- n = 33 CT-RATE scans from one dataset; 3 are 1024².
- Browser numbers come from 7 runs on 4 scans (6 page files) on one high-memory workstation, headless.
- Only Edge and Chrome were tested; no tablet, no Safari or Firefox.
- No reader has used the pages; responsiveness is measured, not judged.
- JPEG-LS-type or other lossless codecs that need a JavaScript decoder were not tested.
