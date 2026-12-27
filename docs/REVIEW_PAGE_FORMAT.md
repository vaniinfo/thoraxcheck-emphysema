# ThoraxCheck review page format (standard for every page sent to a reader)

Status: **fixed 2026-11-27** by the project lead. Every review page is built with `scripts/build_viewer_page.py`
(through `scripts/build_policy_pack.py` for packs) and must look and behave as described here.
Reference page: pack M14 (`runs/M14_policy_v3_11_two_segmentations_20261126`), viewer build
`checklist_viewer_v7_canvas2d_axial25_mip10_two_segmentations`, grading form `grades_v2`.

**Rule:** a change to anything in this file needs the project lead's approval first, then a new version line in
"Change log" below, then the change in code. A new viewer build may add features; it may not move, rename or remove
what is listed here without that approval. One-off page builders that bypass `build_viewer_page.py` are not allowed for
pages that go to readers.

## 1. Layout

- One self-contained HTML file per scan, opened from a folder with `file://` (no internet, nothing sent anywhere).
- **Scan on the left, panel on the right.** The bar between them can be dragged (25 % to 75 % of the width);
  double-click returns to half and half; the choice is remembered in that browser.
- The panel scrolls on its own; the scan stays in view.

## 2. Scan viewer (left)

- Top bar, in this order: **Window** Lung / Soft tissue / Bone with the current W / L shown; **View** Axial / Coronal /
  Sagittal / 3 planes; **Zoom** - / + / Fit / 1:1 pixels / Smooth; **Cross-hair**; **Text size** A- / % / A+.
- Window is also adjustable by right-drag or Shift+drag (right = wider, down = darker).
- Second bar: **View** Axial 2.5 mm (opening view) / MIP 10 mm / Details (native slices).
- Line under the bars: slab description (mean of n slices, image range, centre); "Outlines: native slices only (Details)".
- Opens on Axial 2.5 mm, lung window, no outline switched on.
- Status line at the bottom: image number, value at the cross-hair, window, zoom, position in mm.
- Mouse: wheel or arrow keys = next / previous image; click = move cross-hair; drag = move image; Ctrl+wheel = zoom.
- Orientation letters on the image (R / L / A / P ...); patient's right is on the image left.

## 3. Panel (right), top to bottom

1. **Title**: `<scan> — ThoraxCheck condition checklist` (pages built before 2026-11-27 read `<scan> — condition checklist`); grey line: research use only, scan type, checklist version, report source,
   "patient's right is on the image left", viewer build, form version.
2. **Answer policy box** (blue): which checklist version the page shows and what its rules mean, in plain words.
3. **How to read this page** (yellow): where-first, regions are HU-selected, Numbers buttons, Measurement panel,
   blue "Show in scan" buttons; button "Open measurement panel".
4. **Your grades** box: Reviewer name field, **Save grades (CSV)** (green), **Clear**; "n of N graded (autosaved in this browser)";
   overall comment box; a note on which checklist version the grades are recorded against.
5. **Checklist table**, button "Show what it means / why" above it. Columns:
   | condition | agent answer and location | CT-RATE report label | Your grade and location |
   - *condition*: name; blue **Show in scan** button where an outline exists.
   - *agent answer and location*: status chip (e.g. "none measured", "cannot tell", "suggested by segmentation",
     "present"), **Numbers** button; below a dotted line: "AI reader NV-Reason-CT: present / absent (shown only, not counted)"
     or, where the checklist lets the reader decide, that basis.
   - *CT-RATE report label*: "mentioned" / "not mentioned" / "no label for this item", with a chip comparing it with the tool
     ("same as tool", "tool undecided", ...). Header note: "not mentioned" is not "absent".
   - *Your grade and location*: segmented buttons **Present / Absent / Can't tell**; **severity** and **confidence** drop-downs;
     **Where:** lobe chips RUL RML RLL LUL LLL (Right / Left for side-only findings), Indeterminate, Not assessed;
     "Location does not apply to an absent finding" note; **comment** field; agreement chip ("agrees with agent", "open").
6. Collapsible sections, in this order:
   - **Radiologist report (CT-RATE), not shown to the agent** (with the licence line: keep within the research group);
   - **Earlier review of this case** (only when earlier grades exist);
   - **Measurement panel** (numbers behind the answers, E-numbers);
   - **Report** (the tool's rule-based report: confirmed / not detected by measurement / suggested by segmentation / below the
     reporting limit), always open;
   - **AI reader report (NV-Reason-CT)**, shown only, not counted.
7. Viewer v7 adds the **Segmentation models** bar (TotalSegmentator / NV-Segment-CT label maps), display only.
8. Viewer v8 adds the **Measure HU** bar below the outline bars (Circle, Clear, Lobe values) and the outline "Below -950 HU (inner lung)", off at start; display and measurement only.

## 4. Staged (blinded) variant

Used when a reader must answer before seeing any machine output (`build_viewer_page.py --blinded`).

- Same layout, viewer, panel order and grading controls as above.
- Step 1: the scan and the **Your grade and location** column only. The reader locks step 1.
- Step 2 (after locking): the agent answer column, AI reader lines, Measurement panel, Report and AI reader report appear in
  their usual places. Step-1 grades are kept as locked; any change is stored next to them.
- The CT-RATE report and its labels are not in staged pages.
- The hidden content is inside the file: this is a reading procedure, not a security barrier.

## 4a. Study reading page (blinded research form)

Used for the emphysema physician study (`build_viewer_page.py --study-form <form> --reading-id <RID> --ct-file <ct> --stage A|M`).
Approved in the Phase 3 brief (review form changes, region marking, pilot of 10–12 cases).

- Same layout as section 1 (scan left, panel right, draggable bar). Scan viewer as section 2, viewer build
  `study_viewer_v9_canvas2d_axial25_mip10_marks` (v6 base): adds an **Emphysema** window button (W 700 / L -750,
  i.e. -1100 to -400 HU) and a **Mark region** bar (Mark, Delete last, Clear all; up to 5 circles; no HU numbers shown).
  Marks are placed on Axial 2.5 mm or Details, not on MIP.
- Panel: title `<reading id> — ThoraxCheck emphysema reading` (no scan id); blinded policy box; tip; rules; reader role field;
  **Save answers (CSV)**, **Clear**; the questions of the form (stage A = all questions of `fields`; stage M = the minimal-case
  follow-up questions only).
- Nothing else is on the page: no tool answer, measurement, outline, segmentation, radiology report, report label or AI output.
  The build deletes the page if any forbidden string (scan id, report words) is found in it.
- CSV: one row per answer and per marked region; columns reading_id, reader_role, form_id, stage, field, value, saved_utc,
  page_sha256, viewer_build. The key from reading id to scan stays with the study team, outside the reader folder.
- Tested by `scripts/test_study_page.py` (blinding, HU geometry, marks, form logic, CSV, reload).

## 5. Grades CSV

One row per checklist item; columns of form `grades_v2` (case, reviewer, item, grade, severity, confidence, location,
comment, checklist version, viewer build, timestamp). The file name carries case, reviewer and time.

## 6. Reader names

Reader names are typed by the reader or passed on the command line. They are never written into code, configs or docs
in the repository (public); pages live in `runs/` (not in the repository).

## Change log

- 2026-11-27 v1: written from pack M14 after a one-off page (RS01 reading pages v1, `scripts/build_reading_pages.py`)
  departed from this format; those pages are withdrawn and not to be sent.
- 2026-11-27 v1.1 (approved with checklist_v3_12): the policy box and the pack index describe the v3_12 rule (two sources for 'present';
  no 'suggested by segmentation'); the AI reader line reads "used for this answer" where the two-source rule used it. Layout, viewer,
  columns and grading form unchanged.
- 2026-11-27 v1.2 (project lead): public name ThoraxCheck in the page title and the pack index title. Nothing else changed. Packs built earlier keep their old titles.
- 2026-12-20 v1.3 (project lead): viewer v8 (`checklist_viewer_v8_canvas2d_axial25_mip10_two_segmentations_roi`) may be used: adds the Measure HU bar (circle region: mean, SD, min, max, area, lobe share; Lobe values box) and one outline, off at start. Nothing moved, renamed or removed; the page opens as before. Answers, columns and grading form unchanged.
- 2026-12-21 v1.4 (Phase 3 brief, project lead: "prepare the physician review form", region-marking subset, 10–12 case pilot): new section 4a, the study reading page (viewer v9 with Emphysema window and Mark region bar, form `emphysema_fleischner_v1_draft`, stages A and M). Checklist pages (sections 1–5) are unchanged except that pages built with checklist_v3_14 carry one more policy sentence: the emphysema measurement is shown for information and does not decide the answer. Study pages are not sent until the lead approves.
- 2026-12-21 v1.5 **PROPOSED, awaiting the lead's approval** (Phase 4 brief §1, §4, §5): study pages built with form `emphysema_fleischner_v1_1`.
  - Stage C (`--stage C --pair-with <RID>`) is the optional paired comparison of the two reconstructions. Its banner names the partner page; it asks the 7 `paired_fields` and keeps the viewer and Mark region bar unchanged.
  - Stage M is retired; the builder refuses it for forms without minimal-case fields.
  - Stage A pages are unchanged apart from the form version.
  - The pilot pack EM10 is built with these pages and has not been sent. Section 4a is to be updated once approved.
- 2026-12-22 v1.6 **PROPOSED, awaiting the lead's approval** (Phase 5 brief §8, pilot readiness). Applies to study pages (section 4a) only; checklist pages unchanged.
  - **Lock after save:** saving the CSV locks the answers, reader role and marks. **Clear** is unavailable after the first save. **Change answers** unlocks after a confirm, and the next CSV records the save number and the unlock times.
  - **Stage C gate:** the reader confirms that every first-session page is saved before the comparison questions appear. The time is recorded in the CSV.
  - **Consistency check:** a warning only, never blocking; "indeterminate" never triggers it. Example: emphysema absent with a graded subtype. Warning ids go to the CSV.
  - **Hidden answers:** conditional answers whose condition no longer holds, including through a hidden parent question, are neither required nor saved.
  - **Viewer v9.1** (`study_viewer_v9_1_canvas2d_axial25_mip10_marks`): marks survive a page reload, and the Mark region bar is read-only while the page is locked or gated. Display, presets and the mark record are unchanged.
  - **CSV:** columns unchanged; meta rows `__save_no`, `__changed_after_save_utc`, `__consistency_warnings`, `__missing_required` (and, for stage C, `__session1_saved_confirmed_utc`).
  - **Tests:** `scripts/test_study_page.py` (19 checks on stage A pages, 18 on stage C).
  - Pilot pack EM19 is built with these pages and has not been sent.
- 2026-12-24 v1.7 **PROPOSED, awaiting the lead's approval** (physician-experience brief). Applies to study pages (section 4a) only, as a separately versioned build. The frozen v1.6 pages (pack EM19) are unchanged and remain the pages of record until the lead decides.
  - Built with `build_viewer_page.py --study-form … --study-ui v2` (`scripts/study_page_v2.py`, viewer v10 `study_viewer_v10_pacs_canvas2d_axial25_mip10_marks`, `scripts/viewer_v10.py`). The default `--study-ui v1` still builds the frozen page.
  - **Viewer (presentation only):**
    - one toolbar: Window Lung / Emphysema, Plane, Axial 2.5 mm / Thin slices, Zoom, Mark region, More, Help;
    - Soft tissue, Bone, MIP 10 mm, slab details, 1:1 pixels, Smooth, Cross-hair, text size and Delete last / Clear all are under More;
    - PACS-style text on the image; a short status line;
    - an obvious marking mode (frame, hint chip, Esc ends it);
    - split 64 / 36 and panel text 100 %, both under new browser keys.
    - It still opens on Axial 2.5 mm in the lung window.
  - **Defect fix:** in v9 / v9.1 a placed mark was not drawn after release. The record was correct. v10 draws it.
  - **Panel (presentation only):**
    - six clinical sections;
    - definitions in expandable boxes and option tooltips;
    - grading rules 1–4 at the head of section 3, rule 5 in the instruction line;
    - one row per region with Pattern, Visibility, Go to and Delete;
    - progress bar, list of open questions;
    - a sticky **Save & Export Assessment** footer and an export confirmation naming the file;
    - software and form identifiers moved into Help.
  - **Unchanged:**
    - form `emphysema_fleischner_v1_1` (labels, options, definitions, conditions, required rules);
    - `cond`, `warnings`, `missing`, `csv`, `unlock` (same source text);
    - CSV columns, rows and meta rows; lock, unlock and correction history; the answer storage key.
  - **Changes needing the lead's decision:** question order (sections); definitions collapsed by default; the optional in-page usability feedback, which is a separate record `usability_feedback_v0_PROPOSED` with its own CSV.
  - **Tests:** `scripts/test_study_page_v2.py` (v2 against the frozen page) and `scripts/test_study_page.py --expect-build study_viewer_v10_…`.
  - Built in run EM31, not sent. See `docs/emphysema/pilot_materials/08_usability_build_v2_PROPOSED.md`.
- 2026-12-24 v1.8 **interface APPROVED by the lead** (brief "Final Physician Interface Approval"); the built pages become the pages of record only after the lead's final approval of pack v4 (hashes: `docs/emphysema/pilot_materials/10_page_version_manifest.md`). v1.6 pages (pack EM19) are preserved unchanged.
  - Viewer v10.1 (`study_viewer_v10_1_pacs_canvas2d_axial25_mip10_marks`):
    - a coloured label on the image states the displayed view (amber slab, green thin slice, purple MIP);
    - the Thin slices button names the slice spacing; the **T** key switches slab ↔ thin slices.
  - Study UI v2:
    - section order as protocol amendment A1 (doc 09);
    - Fleischner grade definitions open by default;
    - optional feedback record `usability_feedback_v1`, separate CSV.
  - **Answer storage replaced (approved):**
    - key `thoraxcheck_ui2_<form>_<stage>_<reading id>__<reader>`;
    - "Who is reading?" before answering; the active reader is kept per browser tab;
    - Switch reader never deletes a record; the old v1 key is never read or written.
  - The `reader_role` CSV column is filled from the chosen reader; the CSV columns are unchanged.
  - Tests: `scripts/test_study_page_v2.py` (36 checks, including reader storage), `scripts/test_study_page.py`, `scripts/run_pack_v4_matrix.py` (all 16 pages), `scripts/test_b0_workflow.py` (end-to-end on the extracted delivery ZIP).
  - Built as pack v4 (run EM32) and B0 ZIP (run EM33); not sent.
- 2026-12-24 v1.8 addendum: final build (pack `runs/EM32_pilot_pack_v4_ui2_20261224_085227`).
  - Viewer v10.2: the axial slab button names the slab the scan gets ("Axial 3 mm" at 1.5 mm spacing).
  - The study contact address replaces the placeholder in the pages and START_HERE.
  - Hashes: `docs/emphysema/pilot_materials/10_page_version_manifest.md`, pending final approval.
- 2026-12-24 v1.9 **PROPOSED, awaiting the lead's approval**: new page type "clinical demonstration" (never a reading page).
  - Built only by `scripts/build_qct_demo.py`.
  - Contents: viewer v8 unchanged, opening on thin slices; a results panel with Measurements (saved QCT values), HU histogram, 3D lungs (WebGL lobe surfaces + below −950 HU points + current-slice plane) and Method & quality.
  - No reading id, no form, no export.
  - Cases must lie outside the physician pilot and every reserved cohort (checked by the builder).
  - See `docs/emphysema/51_qct_clinical_demonstration.md`.
- 2026-12-24 v1.8 **final build APPROVED** by the lead (hashes final in `docs/emphysema/pilot_materials/10_page_version_manifest.md`, checked against the delivery ZIP). v1.9 demonstration page type **APPROVED** by the lead (same brief). The cleanup of demonstration-page wording is in `docs/emphysema/51_qct_clinical_demonstration.md` §8.
- 2026-12-25 v1.10 **new page type "quantitative parenchyma viewer"**, built under the lead's Phase 2 authorisation (brief "Parenchymal Assessment Phase 2 Authorization", Q-D6 approved). Separate from the frozen physician assessment viewer (v1.8, untouched) and from the v1.9 demonstration page (untouched). Never a reading page.
  - Built only by `scripts/build_parenchyma_viewer.py` (CSS / JS in `scripts/parenchyma_viewer_assets.py`); browser checks `scripts/test_parenchyma_viewer.py`.
  - Two modes of the same page: `clinical` (opens with only the below −950 HU overlay) and `qc` (study-team segmentation QC: lung, lobe, artery, vein, airway lumen / wall overlays on).
  - Layout: 2D canvas CT viewer about 75 % of the window width; large Zoom out / Zoom in / Fit / 1:1 buttons; Full screen with a red "Exit full screen" control; Hide measurements; axial / coronal / sagittal / 3 synchronised views; mouse wheel = image, Ctrl + wheel = zoom, drag = pan.
  - Panel (collapsible): method selector A–D with the exact definition and an "excluded structures" table; whole-lung and lobar measurements copied from the PQ2 run; research criterion LAA-950 > 15 % labelled as a research criterion; HU histogram; 3D not included.
  - Data: native HU (int16) and a uint16 label volume, losslessly reordered to RAS+ and cropped to the lungs + 20 mm; lossless shuffle (± z-delta) + gzip; the builder stops unless the cropped arrays reproduce every method's voxel counts and the payload decodes bit-identically.
  - No scan id, no reading id, no form, no export. Local research pages; not sent. See `docs/parenchyma/14_quantitative_viewer.md`.
- 2026-12-25 v1.11 **quantitative parenchyma viewer: display quality and layout**, under the lead's brief "Urgent clinical viewer image quality and layout investigation" (which asked for these display controls). Same page type, same data block and payload as v1.10 (checked identical); v1.10 page code frozen in `scripts/parenchyma_viewer_assets_v1_10.py` (`--page-version v1.10` rebuilds the earlier pages byte-identically).
  - Image: CT drawn with the browser's high-quality smoothing by default ("Smooth display: on"); off = sharp squares (the v1.10 behaviour, nearest neighbour). Overlays are a separate layer, always nearest neighbour, on native images only.
  - Image thickness: Native (default) or a 2.5 / 3 / 5 mm mean slab along the viewing direction (viewer v6 rule, display only); outlines and the −950 overlay are switched off on slabs; the label states images used and mm, or that nothing could be averaged.
  - Window: Lung / Mediastinum presets plus free level and width; "Reset display" (R) = native, smoothing on, lung window, Fit. 1:1 = one CT pixel per device pixel.
  - Layout: canvases follow their box (ResizeObserver, device-pixel-ratio watch); image centred on whole device pixels; orientation letters on the edges of the drawn image; title bar and toolbar compacted; slice slider moved into the status line.
  - Numbers, histograms and the research-criterion wording are unchanged; no number is computed from the displayed (smoothed, averaged or resampled) image. See `docs/parenchyma/19_viewer_quality_checkpoint.md`.
- 2026-12-25 v1.12 **quantitative parenchyma viewer: display defaults by mode**, under the lead's decisions in the brief "Viewer Quality Checkpoint Approval and Phase 3 Continuation" (part A). Same page type, same data block and payload as v1.10 / v1.11; v1.11 page code frozen in `scripts/parenchyma_viewer_assets_v1_11.py` (`--page-version v1.11`). v1.10 pages (`runs/PV1_parenchyma_viewer_20261225_084500`) and the frozen blinded physician viewer are unchanged.
  - Default display thickness: `clinical` = 2.5 mm mean slab; `qc` = native images. Smoothing on in both, with an off option. A clinical page therefore opens with no overlay drawn.
  - The active thickness is always shown on each view ("Display: 2.5 mm mean slab (n images, x mm[, shortened at the scan edge]) — display only" or "native").
  - Ticking an outline or overlay while a slab is shown switches to native images with a short on-screen message; choosing a slab while outlines are on hides them with a message.
  - Options kept: native, 2.5, 3, 5 mm; full-field comparison (builder `--crop full`). "Reset display" = the mode's defaults.
  - Slab rule unchanged (physical spacing along the viewing direction; centred; shortened, never shifted or padded, at the edge of the stored volume). Measurements independent of every display setting.
  - Pages: `runs/PV4_parenchyma_viewer_v112_20261225_141211` (3 clinical + 33 qc) with `version_manifest.json`. See `docs/parenchyma/20_viewer_v112_checkpoint.md`.
- 2026-12-25 v1.13 **quantitative parenchyma viewer: physician-facing wording and the ROI tool**. Built under the lead's brief "Parenchyma Phase 3 Approval — Final Clinical Readiness Tasks" (section 2, plus the "Restore Circular ROI Measurement Tool" request in the same message), which asked for these changes. Same page type and payload as v1.10–v1.12. The data block gains `method_name`, a v1.13 `method_definition` and `roi`, and **only v1.13 pages carry them**: a `--page-version v1.12` rebuild was verified byte-identical to the PV4 page. The v1.12 page code is frozen in `scripts/parenchyma_viewer_assets_v1_12.py`. v1.10–v1.12 pages, the blinded physician viewer and the demonstration viewer v8 are unchanged. No new visualisation.
  - Method names replace A–D-only labels: Whole lung (A); Edge-trimmed lung (B); Lung minus segmented vessels and airways (C); Edge-trimmed lung minus segmented vessels and airways (D). The letters stay in descriptions, the view label, the comparison table and all research exports. The definitions describe the boundary erosion and state that only segmented vessels and airways are removed.
  - Panel headline above the detailed table: whole-lung LAA-950, measured lung volume, low-attenuation volume (LAV-950), and segmented lung volume before exclusions. The panel font is larger. The histogram is larger, with a "% of measured voxels" axis, the below −950 HU range shaded and its share written on the plot. The detailed lobar table is kept.
  - Circular ROI ("◯ Measure ROI", "Clear ROI", "Exit measurement mode"; Esc and Delete keys): yellow outline with four handles and a transparent interior; draw, move, resize; axial, coronal and sagittal. Turning it on switches to native images, and choosing a slab closes the ROI, each with a message.
  - ROI statistics come from the stored HU of the voxels whose centre lies within the circle, with distance in physical mm using the per-axis pixel spacing. Reported: mean, median, min, max, SD (n − 1), Perc15 (linear interpolation), area (voxels × pixel area) and voxel count, plus the share strictly below −950 HU. They are given for all valid voxels and for the voxels in the selected measurement's mask. Values below −1500 HU are treated as padding: excluded and counted.
  - The ROI box is labelled as a local 2D measurement, and the research criterion does not apply to it. No page number changes with an ROI.
  - Defaults unchanged: clinical = 2.5 mm slab, qc = native. See `docs/parenchyma/35_viewer_v113_checkpoint.md`.
- 2026-12-25 v1.14 **quantitative parenchyma viewer: MIP and MinIP display modes**, requested by the lead during the control parity audit (`docs/parenchyma/41`, `42`). The display options are now: Native slice, Average 2.5 / 3 / 5 mm, MIP 10 mm (restored from the QCT demonstration viewer, which had it in the axial view only) and MinIP 10 mm (new). All three views use the existing slab plan. Projections are made from the stored HU before windowing. The badge names the mode, the images used and the thickness. Overlays and the ROI tool return to native slices. No measurement uses a projection. Same data block as v1.13. The v1.13 page code is frozen in `scripts/parenchyma_viewer_assets_v1_13.py`, and a v1.13 rebuild was verified byte-identical.
- 2026-12-25 v1.15 **quantitative parenchyma viewer: final physician controls**, approved by the lead ("Final Physician Viewer — Control Parity Approval" and the layout corrections; `docs/parenchyma/43`). Ten regions (whole, right, left, upper = RUL + LUL, lower = RLL + LLL, five lobes; RML in neither upper nor lower), computed at build time from native voxels with the frozen statistics and checked against the run and independently; all values incl. median; row click highlights the region's lobes in 2D on native images and switches the histogram; Clear selection. Right-drag or Shift + drag window (original demo rule); middle-drag pans; single-view cross-hair with toggle; Clear all overlays; physical scale bar; ROI location (lobe shares, outside the segmented lung, padding). Collapsible Scan information (recorded metadata only; missing = not available). Local CSV export (Blob download; research code; no identifiers, file names or pixel data; no network). Layout: opens fitted; image 67 % / panel 33 % with a draggable divider (remembered); grouped toolbar; Display and Measured lung selects; prominent slice slider; text size A− / A+; loading progress bar; collapsible panel sections. Keyboard zoom ignores Ctrl / Alt / Meta (browser zoom had zoomed the CT in v1.14). Bone window and 3D stay out. The v1.14 page code is frozen in `scripts/parenchyma_viewer_assets_v1_14.py`, and a v1.14 rebuild was verified byte-identical. **Frozen 2026-12-25** as the final physician demonstration candidate (frozen code `scripts/parenchyma_viewer_assets_v1_15.py`; freeze record in the PV9 run; changes only for a documented usability-test problem).
- 2026-12-26 v1.16 and v1.17 **candidates, not accepted**: records in `docs/parenchyma/65` and `73`.
- 2026-12-27 v1.18 **proposed candidate, not accepted, not frozen, no approval to distribute** (D52; `docs/parenchyma/88`). Only the box below the method selector, the last column and the note of "Compare the four measurements", one sentence in "About these numbers" and new CSV rows differ from v1.17. The box compares Methods A–D with the proposed 5 % research reference, whole lung only, always with the acquisition state and the notice "Criterion not applied for interpretation" unless every acquisition item is confirmed. Image area, controls and all measured values equal v1.17.
