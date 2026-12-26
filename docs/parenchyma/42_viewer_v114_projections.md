# 42. Viewer v1.14: MIP 10 mm restored, MinIP 10 mm added (display only)

*2026-12-25. This change was requested by the lead during the control parity audit (`41`). Nothing else in the viewer was changed. **No person has looked at the new modes yet.** All results below are automated checks in headless Edge.*

## 1. What the original had

The QCT demonstration pages (`runs/QD1_qct_demo_20261224_095709/DEMO-1.html`, `DEMO-2.html`) use viewer v6/v8 code (`scripts/viewer_v6.py` `slabData`), which offers:
- "Axial 2.5 mm" (mean), as the default;
- "MIP 10 mm" (maximum);
- "Details" → "Show native thin slices";
- axial view only.

The MIP is the maximum of the stored HU through the slab, taken before windowing. The slab plan is n = max(1, floor(10 / spacing + 0.5)), centred with (n − 1) // 2 images below, and shortened at the volume edge. v1.13 had no MIP: it was missing.

## 2. v1.14 display options

| Button | Values drawn | Slab |
|---|---|---|
| **Native slice** | stored HU of one image | — |
| **Average 2.5 mm / 3 mm / 5 mm** | mean of the stored HU, rounded half up (unchanged from v1.12) | n = max(1, floor(T / spacing + 0.5)) |
| **MIP 10 mm** | maximum stored HU through the slab (vessels and dense structures stand out) | same rule, T = 10 mm |
| **MinIP 10 mm** (new) | minimum stored HU through the slab (low-attenuation areas and airways stand out) | same rule, T = 10 mm |

- **Same slab plan as before, reused for all modes.** Physical spacing along the viewing direction; centred (with an even n, the extra image is on the + side); shortened at the edge of the stored volume (lungs + 20 mm); never shifted or padded.
- Available in **axial, coronal and sagittal** views, like the averages since v1.11. The original MIP was axial only.
- Windowing is applied after the projection, to the projected HU.
- **Badge** on every view, for example:
  - "Display: MinIP 10 mm — lowest of 7 images, 10.5 mm — display only";
  - at the volume edge: "…, shortened at the scan edge";
  - where the spacing is 10 mm or more: "native slice — MIP 10 mm not possible here".
- The hover read-out shows the native HU and the projected value, labelled "(display only)".
- **Return to native slices:**
  - ticking any outline or overlay switches to Native slice, with a message;
  - "Measure ROI" switches to Native slice, with a message;
  - choosing a projection or average while an ROI exists closes the ROI, with a message.
- **Measurements:** nothing on the page is computed from a projection. The panel numbers, histogram, masks and LAA-950 come from the stored native voxels at build time (PQ2 / PQ3A runs), exactly as before.
- Defaults unchanged: clinical pages open on Average 2.5 mm, QC pages on Native slice.

**Interpretation caution (for the README and training).** MinIP makes any low-HU voxel in a 10 mm slab visible, including noise, so it exaggerates low attenuation compared with a single image. This is stronger on noisy sharp-kernel or low-dose scans. It is a viewing aid, not a measure of extent. LAA-950 remains the quantitative value.

## 3. Versions

- The v1.13 page code is frozen in `scripts/parenchyma_viewer_assets_v1_13.py`. A `--page-version v1.13` rebuild of PQ-74 was **byte-identical** to the PV7 page.
- v1.10–v1.13 pages, the QD1 demonstration pages, the blinded physician viewer and viewer v8 are unchanged.
- The v1.13 data block is reused, so v1.14 adds no new data fields.
- v1.14 pages: `<archive>\runs\PV8_parenchyma_viewer_v114_20261225_181804\` (3 clinical, 2 demo_extra, 33 qc, 5 qc_addendum). All 43 are lossless, with numbers equal to the runs; `version_manifest.json` also re-hashes 46 historical pages (v1.13 and QD1), all unchanged. Demonstration package: `runs\PD3_physician_demo_package_v114_20261225` (PD2 unchanged).

## 4. Tests

| Suite | What | Result (PQ-74 clinical v1.14 page + synthetic page) |
|---|---|---|
| `scripts/test_parenchyma_projection.py` (new) | every displayed plane (the HU the page windows) equal to an independent numpy reference in 3 views × Average 2.5 / 3 / 5, MIP 10, MinIP 10, on first, second, middle, last-but-one, last and random images; synthetic 0.7 × 0.9 × 2.5 mm volume and the real page's own decoded volume. Also: badge wording (mode, images, mm, shortened edge); Native = stored HU; overlay → native; ROI → native; projection closes the ROI; toolbar buttons; headline, tables, histogram shares, overlay voxel counts and embedded data identical after all display changes | 15 / 15 |
| viewer regression (38 checks) | unchanged suite | 38 / 38 |
| display suite | one check updated to accept the v1.14 badge wording ("Average 2.5 mm") as well as v1.12's | 26 / 26 |
| ROI suite | unchanged | 23 / 23 |

**On the rebuilt v1.14 set (PV8):**

| Suite | Pages | Result |
|---|---|---|
| projection | 7 pages (PQ-05, PQ-21, PQ-71, PQ-52, PQ-74 clinical; PQ-71 QC; PQ-75 QC) + synthetic | 74 / 75 on the first run. The one failure was in the test: Python formatted 2.25 mm as "2.2", while JavaScript shows "2.3". Fixed in the test (JavaScript `toFixed` rounding); PQ-75 rerun 15 / 15. Every displayed plane matched the reference on all pages |
| viewer regression | the same 7 pages | 38 / 38 each |
| ROI | PQ-05, PQ-52, PQ-74 clinical; PQ-71 QC | 68 / 68 |
| display | PQ-21 at 5 window sizes; PQ-05, PQ-52, PQ-74 clinical; PQ-71 QC | 26 / 26 each (QC 25 / 25) |
| pytest | — | 615 passed, 4 xfailed |

## 5. Not claimed

- How MIP and MinIP look on a real screen.
- Whether MinIP helps physicians see emphysema.

These are for the usability check (`34`, items to be added: MIP / MinIP buttons and badge).
