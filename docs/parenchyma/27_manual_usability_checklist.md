# 27. Manual usability checklist for the v1.12 viewer (to be completed by a person)

*2026-12-25, Phase 3 section 6. Applies to page type v1.12 (`20`). The blinded physician viewer is a different, frozen page and is not part of this test. **No item in the "Person" column has been done.** Automated browser checks are listed only to show what a person does not need to re-measure. They are not usability evidence.*

## How to test

- Tester: a study-team member first; then, if the lead agrees, one physician. Record the tester's role, not the name.
- Pages: `<archive>\runs\PV4_parenchyma_viewer_v112_20261225_141211\clinical\PQ-05_clinical.html` (soft kernel), `...\PQ-21_clinical.html` (noisy, large), `...\PQ-71_clinical.html` (3 mm spacing) and one QC page (`...\qc\PQ-71_qc.html`).
- Devices: (1) a laptop at 1366 × 768 or 1920 × 1080 at 125–150 % scaling; (2) a desktop at 1920 × 1080 or larger; (3) a high-DPI screen (pixel ratio ≥ 1.5) if available. Browser: Chrome or Edge, current version. Note the browser zoom.
- Result per item: **pass / problem / not tested**, with a one-line note. Fill in `runs\PV4_parenchyma_viewer_v112_20261225_141211\usability_checklist.csv`.

## Checklist

| # | Task (what the person does) | Pass if | Automated evidence (headless, not usability) | Person |
|---|---|---|---|---|
| U1 | Open the page by double-clicking the file | Loads with no error; loading message disappears; time noted | Page opens, no page error (4 pages) | pending |
| U2 | Enlarge the CT with the **Full screen** button (no keyboard) | The real browser full screen opens; the CT fills the screen | Only the in-page fallback could be tested headless; the real full-screen API was **not** tested | pending |
| U3 | Leave full screen with the button, then with Esc | The page returns to its previous layout; image still centred | Exit restores the width (fallback mode) | pending |
| U4 | Hide and show the side panel | The image grows and shrinks, stays centred, not stretched | Buffer = box, centred, Fit fills (4 pages) | pending |
| U5 | Zoom with the + / − buttons, then Ctrl + wheel, then Fit and 1:1 | Zoom feels controllable; Fit fits; 1:1 is sharp | Zoom kept across thickness change; Fit = 100 % | pending |
| U6 | Pan by dragging | The image follows the mouse | — | pending |
| U7 | Axial, coronal, sagittal: step through slices with the slider and the mouse wheel | Smooth enough; slice number updates | — | pending |
| U8 | Three views: click a point | Crosshair moves in all three views to the same anatomy | Layout checks in 3-view mode | pending |
| U9 | Display thickness: native → 2.5 → 3 → 5 mm → native | The badge always names the active thickness; the image changes as expected | Slab plan = physical rule; drawn values = exact mean (4 pages) | pending |
| U10 | On a clinical page (opens on 2.5 mm), tick an outline | Switches to native images and a short message says why; the outline appears | Overlay on a slab → native + message | pending |
| U11 | With outlines on, choose a slab | Outlines hide with a message | Slab with overlays → off + message | pending |
| U12 | Smoothing off / on | Off = sharp squares; on = smooth; no shift | Toggle works | pending |
| U13 | Window: Lung, Mediastinum, then type a level / width | Image contrast changes; Reset returns to defaults | Reset → mode defaults | pending |
| U14 | Method A → B → C → D | Numbers and highlighted region change together | Tables unchanged by display changes; overlay counts = independent counts (38-check suite) | pending |
| U15 | Histogram | Bars match the selected method and region; −950 line visible | Histogram counts checked against the run (38-check suite) | pending |
| U16 | Image and mask alignment | Outlines lie on the anatomy in all three views | Overlay voxel counts exact; alignment not judged | pending |
| U17 | Orientation letters | Letters sit on the image edges and match the anatomy | Letters inside the drawn image in every tested state | pending |
| U18 | Laptop screen (U1–U17 on the laptop) | Everything reachable without scrolling the toolbar off-screen | 1366 × 768 layout checks | pending |
| U19 | Desktop screen | As U18 | 1920 × 1080 layout checks | pending |
| U20 | High-DPI screen | Image sharp at 1:1; letters and badge readable | Pixel ratio 1.25 / 1.5 layout checks | pending |
| U21 | **A physician enlarges the CT without keyboard shortcuts** | Done in under 30 s without help | Not testable automatically | pending |
| U22 | Overall: anything confusing, slow or missing | Free text | — | pending |

## Automated results (for reference)

v1.12 display suite (`scripts/test_parenchyma_viewer_display.py`, headless Edge): PQ-05, PQ-21 and PQ-71 clinical pages 26 / 26 checks each; PQ-71 QC page 25 / 25. The 38-check regression suite (`scripts/test_parenchyma_viewer.py`) results are in `20`.

## Not claimed

- Real browser full-screen behaviour, visual quality, speed on a physician's laptop, and ease of use are **not established** until this checklist is completed.
- Headless results show that the page logic and layout geometry are correct. They do not show that a person finds the page usable.
