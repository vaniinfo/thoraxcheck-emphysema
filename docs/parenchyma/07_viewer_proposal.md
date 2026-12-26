# Parenchyma workstream: proposed simpler clinical quantitative viewer

Status: **PROPOSAL ONLY, 2026-12-24. Nothing was built or changed.** The frozen blinded physician viewer (v10.2 / UI v2, packs EM32 and EM33) and the QD1 demonstration are untouched. A new page type needs the project lead's approval under `docs/REVIEW_PAGE_FORMAT.md` before any build (Q-D6).

## 1. What the clinical lead reported about QD1, and why

| Feedback | Cause in the current QD1 page |
|---|---|
| Files difficult to download | Each page is **one self-contained HTML file of 91–128 MB** (DEMO-1 91.4 MB, DEMO-2 128.3 MB, DEMO-3 98.0 MB). The CT is embedded as gzip-compressed int16 in base64 (+33 % size), together with label maps, 3D surfaces and points. |
| CT images too small, hard to enlarge | The page splits the screen between tabs and the viewer. The image is not sized to the window and there is no visible zoom, fit or full-screen control. |
| Whole-lung and lobar measurements useful | keep |
| Interactive 3D not clinically useful now | remove from the default |
| Measure across the full 3D volume, every voxel | already the case (`01_volumetric_measurement_audit.md`); the page should say so plainly |

## 2. Proposed layout (one case per page)

```
+--------------------------------------------------------------------------------+
| Case PQ-xx   Showing: METHOD B - frozen (lung eroded 1 voxel, airway lumen out) |
| [Axial] [Coronal] [Sagittal]   [-] [+] [Fit] [1:1] [Full screen] [Hide panel]   |
| Window: [Lung] [Mediastinum]   Overlays: [ ]Lung [ ]Airways [ ]Vessels          |
|          [ ]Measured parenchyma [x]Below -950 HU   opacity ---o---              |
+--------------------------------------------------------+-----------------------+
|                                                        | Measurements (method) |
|                                                        | Region  Vol LAA LAV   |
|          CT image: largest possible, fit to window     | Whole   ..  ..  ..    |
|          wheel = slice, Ctrl+wheel = zoom, drag = pan  | RUL ... LLL           |
|          slice n / N, position in mm                   | Perc15, mean, median  |
|                                                        | Research criterion:   |
|                                                        | LAA-950 > 15 % ->     |
|                                                        | "above / not above"   |
|                                                        | (research, not a      |
|                                                        |  diagnosis)           |
|                                                        | [HU histogram, -950   |
|                                                        |  line, selected row]  |
+--------------------------------------------------------+-----------------------+
| Method: [A whole lung] [B frozen] [C vessels+airways out] [D = B + vessels out] |
+--------------------------------------------------------------------------------+
```

| Element | Proposal |
|---|---|
| Default size | CT viewport about 70–75 % of the width and full height, fit to the window on load. The measurement panel is on the right and collapsible. |
| Zoom controls | Visible buttons: **−, +, Fit, 1:1, Full screen** (browser Fullscreen API), **Hide panel / Show panel**. Keyboard: + − 0 F. Ctrl+wheel zooms, drag pans, wheel changes slice. |
| Views | Axial (default), coronal and sagittal, one large view at a time; optional 3-up. Physical aspect ratio from the voxel spacing; orientation letters from the affine. |
| Windows | Lung (W1500 / L−600) and Mediastinum (W350 / L50) presets. Display only; HU values are never changed. |
| Overlays | Lung outline; airways (lumen + wall); vessels (arteries / veins); measured parenchyma of the displayed method; below −950 HU within that method's mask; one opacity slider. **Default: only "below −950 HU" on**, keeping the plain axial image the clinical lead preferred earlier one click away. |
| Method identity | A **fixed banner on the image and above the table** names the method. Switching the method updates the table, the histogram and the overlays together, so every number and colour refers to the same voxels. |
| Table | Whole lung + 5 lobes: measured volume, LAA-950, LAV-950, Perc15, mean, median; removed volume by category |
| Histogram | Selected region and method; −950 line; counts from all measured voxels |
| Research criterion | Labelled "research criterion LAA-950 > 15 % (clinical lead's proposal; not a validated diagnostic threshold)", with which method it was computed on |
| 3D | **Not in the default page.** Optional and loaded on demand, if kept at all. |
| Text | Short. A "Method & quality" note links to the definitions. |

## 3. Reducing delivery size without changing HU, results or resolution

**Excluded options:** lossy compression, 8-bit or windowed storage, and in-plane or slice downsampling. These change HU or clinically relevant resolution.

**Where the size of a QD1 page goes** (DEMO-1, 91.4 MB, measured 2026-12-25):
- 14 viewer data blocks (CT, overlays, label maps; gzip + base64): 87.9 MB;
- 3D mesh and point data: 3.4 MB;
- page code: 0.1 MB.

So **removing 3D alone saves only about 4 %**. Almost all of the size is the CT and the mask overlays.

**Lossless CT encodings, measured on one 512 × 512 × 363 feasibility CT** (PQ-05, gzip level 6; round trip checked exact). Sizes are compressed bytes before any base64.

| Encoding | Size (MB) | vs. plain gzip |
|---|---|---|
| raw int16, body crop | 152.8 | — |
| gzip, body crop (current approach) | 96.3; about 128 after base64 | — |
| byte-shuffle + gzip, body crop | 78.8 | −18 % |
| z-delta + byte-shuffle + gzip, body crop | 78.5 | −18 % |
| z-delta + byte-shuffle + gzip, **lung crop** (lungs + 10 voxels) | **47.1** | −51 % |

Combined with a binary data file instead of base64, the CT payload of this scan would fall from about 128 MB to about 47 MB (−63 %), with identical HU and identical resolution.

**Caveats:**
- One scan only.
- A 1024² scan is about 4× larger before any compression.
- The overlays come on top of the CT.
- Browser decoding of shuffle or delta needs a few lines of JavaScript after the built-in gzip decompression. It is not implemented.

| Option | Effect | Changes HU / results / resolution? |
|---|---|---|
| Drop 3D surfaces and points from the default page | about −4 % (3.4 of 91.4 MB in DEMO-1) | no |
| Better lossless CT encoding (byte shuffle, z-delta, then gzip; decoded in the browser with the built-in `DecompressionStream`) | see the table | no (exact round trip) |
| Masks as 1-bit or label-coded arrays, gzip | small | no |
| Crop to the lungs plus a margin, instead of the whole body | fewer voxels | no for measurements (they come from the full volume), but the displayed field of view is smaller; needs clinical agreement |
| Binary data file beside the HTML instead of base64 inside it | −25 % of the encoded data | no; delivery becomes a small folder or ZIP instead of one file |
| Deliver through an institution-approved file share, not e-mail | download reliability | no |
