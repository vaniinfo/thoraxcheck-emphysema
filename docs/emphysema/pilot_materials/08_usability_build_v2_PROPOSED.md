# Proposed usability build of the two-case pilot pages (study UI v2, viewer v10)

*Update 2026-12-24 (brief "ThoraxCheck — Final Physician Interface Approval"): the interface is APPROVED by the lead, with changes:
default view kept with the displayed thickness stated on the image and a prominent Thin slices switch (viewer v10.1); section order
approved as protocol amendment A1 (doc 09); Fleischner definitions open by default; feedback kept separate and optional;
reader-aware answer storage. All 16 pages rebuilt as pack v4 (`runs/EM32_pilot_pack_v4_ui2_20261224_074207`), hashes in doc 10,
pending the lead's final approval. The text below describes the first proposal (EM31) and is kept as the record.*

*Original status: PROPOSED, awaiting the project lead's approval. Nothing has been sent. The frozen pages (pack EM19), the physician
ZIP EM29 and the analysis plan (doc 44 v2) are unchanged. Brief: "ThoraxCheck — Physician Experience and Usability Review"
(2026-12-24).*

Technical review only. No physician has used the proposed pages, so nothing here shows that physicians find them easier to use.

## 1. Usability problems in the current (frozen) pages

From a visual review of EMR01 and EMR03 in Edge, at 1366 × 768, 1920 × 1080 and 2560 × 1440. Screenshots are in the lead review folder (§8).

| # | Problem | Evidence |
|---|---|---|
| U1 | The image area is small. Four rows of controls (about 270 px) sit above the image. | Image area 682 × 422 px = 27 % of a 1366 × 768 screen (36 % at 1920 × 1080, 39 % at 2560 × 1440) |
| U2 | Too many controls, all equally prominent. 1:1 pixels, Smooth, Cross-hair and Text size sit next to the window and plane buttons. | 26 buttons visible on opening |
| U3 | Software identifiers are in the default view: viewer build string, form id, "stage A (blinded)". | panel header |
| U4 | Engineering wording. "Outlines: native slices only (Details)" appears on a page that has no outlines. The status line reads "zoom 100% of fit (1 image pixel = 0.91 screen pixels)". | toolbar, status line |
| U5 | **Defect: a placed region mark is not drawn.** The circle shows while dragging and disappears on release. Only the text list shows the mark. The saved record (image, centre, radius) is correct. | Pixel check: 0 cyan pixels after placing a 12 mm mark (test V17); also visible in the 2026-12-22 test screenshot `mark_axial25.png`. Cause: the paint code reads `rmm`, which only the circle being dragged has. Stored marks carry `radius_mm`. |
| U6 | Marking is hard to follow. Marking mode is shown only by the button colour. Pattern and visibility are chosen far down the panel, with no link to the image. Only Delete last or Clear all are possible. | — |
| U7 | On a laptop the first question is below the fold. The panel opens at 120 % text with the policy box, the tip and five rules first. The panel is about 2,150 px long and the Save button needs scrolling. | screenshots |
| U8 | The definitions under the grade options are always expanded, so the panel is long. Options are lower case. | — |
| U9 | Text size A− / A+ appears twice. The copy in the panel's tip box has the same element ids as the toolbar copy, so (by code inspection) it does nothing. | `study_page.py` tip box and `viewer_v4.py` toolbar share `tzin` / `tzout` |
| U10 | Completion is a single line, "n required answer(s) still open (marked red)". There are no sections and no way to jump to an open question. | — |
| U11 | After saving, the file name is not shown, and the page does not say where to send the file. Only START_HERE.pdf says so. | lock box text |

What works and is kept:
- geometry: HU at the cross-hair equals the file at the same coordinate;
- the presets;
- the 2.5 mm slab and MIP arithmetic;
- the conditional questions and the consistency check;
- lock / unlock and the correction history;
- offline use.

Load time was about 4.5 s headless on this workstation (§6). It is not a usability problem here, but a physician's laptop will be slower.

## 2. What was changed

### 2a. Viewer (viewer v10). Presentation only, plus the U5 defect fix

- **One toolbar:**
  - Window **Lung** / **Emphysema**, with a W / L read-out;
  - **Plane** Axial / Coronal / Sagittal / 3 planes;
  - **Axial images** Axial 2.5 mm / Thin slices;
  - **Zoom** − / + / Fit;
  - **Mark region**;
  - **More**;
  - **? Help**.
- **More** holds the controls that are used less often: Soft tissue and Bone windows, MIP 10 mm, slab details, 1:1 pixels, Smooth, Cross-hair, panel text size, Delete last mark and Clear all marks. Every v9.1 control is still present, with the same element id and the same behaviour (tested).
- **Text on the image, PACS style.** Top left: plane, slab ("slab 2.5 mm (2 slices)" / "thin slice"), "Image n / N". Top right: slice position in mm. Bottom: W / L and zoom. The orientation letters stay at the image edges. The status line is shortened.
- **Marking:**
  - the button reads "Stop marking" while marking;
  - a cyan frame and a hint chip appear, and **Esc** stops marking;
  - placed marks are drawn with a dark halo, their number and the chosen pattern tag (e.g. "#1 CLE");
  - new form hooks: Delete a given region, Go to a region (its plane, display mode and image, cross-hair on its centre).
- **Layout.** The scan / panel split opens at 64 / 36 (was 50 / 50) and the panel text at 100 % (was 120 %). Both use new browser keys, so a reader's earlier setting does not carry over.
- **Default view unchanged:** Axial 2.5 mm, lung window W 1500 / L −600, axial plane. The documented clinical reason is in REVIEW_PAGE_FORMAT §2: the clinician reviewer asked for a regular ~2.5 mm axial view. Thin slices are one click away. A thin-slice default is offered as decision D3 (§7).
- **Help popover.** It explains every control in clinical language and holds the page version line (build, UI version, form id), which is no longer in the default view.
- **Not changed:** decoding, checksums, geometry, the slab and MIP arithmetic, the window values, the mark limit (5) and the refusal on the MIP, the mark record, the CT value at the cross-hair. The CT payload is byte-identical to the frozen page's (tested).

### 2b. Assessment panel (study UI v2)

- **Header:** reading id and "Emphysema assessment"; one muted line ("CT images only: no report, measurement or computer result"); the embedded instruction *"Review the entire CT scan, complete the clinical assessment, mark representative regions if appropriate, and export your responses."* followed by form rule 5, verbatim, and a **Viewer help** link.
- **Six sections**, each with a status ("2 open" / "✓ complete"):

  | Section | Fields (form keys) |
  |---|---|
  | 1 Emphysema presence | emphysema_presence, visibility |
  | 2 Subtype characterization | subtype_mix, dominant_subtype, bullae |
  | 3 Visual severity: Fleischner grade for each subtype | cle_grade, pse_grade, ple, with grading rules 1–4 at the head of the section |
  | 4 Distribution and location | distribution_lobes, predominance, extent_pattern, representative_regions |
  | 5 Image quality and assessment limitations | reconstruction_limits, image_quality |
  | 6 Confidence and additional observations | alternatives, alternatives_text, confidence, comment |

- **Field content.** Labels, options, option values, definitions, conditions and required rules come from the unchanged form file. Option text is capitalised; v1 already showed underscores as spaces. Lobe chips have tooltips ("right upper lobe" …). Multi-choice fields say "Choose all that apply".
- **Definitions** are in an expandable "Definitions" box under each field, and in the tooltip of each option.
- **Regions (section 4):**
  - a "Mark region on the image" button;
  - one row per region: "#n Axial image i / N (Axial 2.5 mm) · radius r mm", Pattern, Visibility, **Go to**, **Delete**;
  - a new region is highlighted and scrolled into view;
  - a region without a pattern is shown in amber and listed as an advisory. It is not required, as in v1.
- **Sticky footer:**
  - progress bar, "n of N required answers given", and clickable links to the open questions;
  - the consistency reminder;
  - reader initials, one **Save & Export Assessment** button, and the sentence "One CSV file is saved to your Downloads folder and the page locks. Please email the file, unchanged, to [study contact]."
- **After export:**
  - a green box: "✓ Assessment exported and locked (save n, time UTC). File: *name* in your Downloads folder. Please email the file, unchanged, to …", with the **Change answers** button;
  - a short toast naming the file.
- **Clear all answers** is under "Other actions". It is disabled after the first save, as in v1.
- **Optional usability feedback.** This is a collapsed section after section 6, and a *separate record* (§4).

## 3. Clinical questions and response semantics

Unchanged and verified:
- **Form.** `configs/emphysema_review_form_v1_1.json` is used as it is (sha256 in the run manifest): the same 18 stage A fields, labels, options, definitions, conditional rules and required rules. The Fleischner definitions, the subtype-specific grades (centrilobular 6 grades, paraseptal 2, panlobular presence) and every indeterminate option are kept. No generic severity scale is added.
- **Response logic.** `cond()`, `shown()`, `warnings()`, `missing()`, `csv()`, `unlock()`, the gate, Clear and the reload of marks are the frozen page's own source text. The build asserts that the text is identical.
- **Behaviour.** For 150 random answer sets, plus two marks with patterns, the proposed page gives the same open-question list, the same warning ids and the same CSV as the frozen page in every column except `page_sha256` and `viewer_build`. This was checked in Edge and Chrome on both cases.
- **CSV.** Columns, rows (one per answer and one per mark), field names, values, the meta rows (`__save_no`, `__changed_after_save_utc`, `__consistency_warnings`, `__missing_required`) and the file name pattern are unchanged.
- **Lock, history and storage.** Lock after save, unlock with confirm, save numbering and unlock times are unchanged. The answer storage key (form id + reading id) is unchanged.

Not unchanged, and needing the lead's decision before any distribution:

| # | Change | Why it may matter |
|---|---|---|
| P1 | **Question order.** Frozen order: presence, visibility, the three subtype grades, subtype mix, dominant subtype, lobes, predominance, extent, bullae, alternatives, regions, reconstruction limits, image quality, confidence, comment. Proposed: by the six sections of the brief. Subtype mix, dominant subtype and bullae now come *before* the grades; "other explanations" comes after image quality. | Question order can influence answers. The analysis plan does not use the order. An alternative keeps the frozen order inside the sections, with section 2 after section 3. |
| P2 | **Definitions collapsed** (always visible in v1); option tooltips added. | A reader may grade without reading a definition. Alternative: open the definitions of section 3 by default. |
| P3 | **Rules moved.** Rules 1–4 moved from a card at the top to the head of section 3; rule 5 joined the instruction line. Text verbatim. | Placement only. |
| P4 | **Larger image, smaller panel text** (64 / 36, 100 %). | Presentation. Readers can still drag the split and change the text size. |
| P5 | **Marks are now visible on the image** (U5 fix). | It changes what the reader sees while marking. The frozen pages of batches B1–B3 still have the defect (see D2). |
| P6 | **Optional in-page usability feedback.** Items 1–9 and 11 of the draft feedback form 05, per page. It is a separate record: storage key `lungct_feedback_usability_feedback_v0_PROPOSED_<RID>`, its own CSV (`reading_id, reader_role, feedback_form_id, item, value, saved_utc, page_sha256, viewer_build`) and form id `usability_feedback_v0_PROPOSED`. | New fields, kept outside the clinical schema. Form 05 is still a draft and per batch; the in-page version is per page. Doc 44 §5 would need a one-line rule for combining per-page ratings (median per reader). The intake tool does not accept this file yet (different header), so it would be stored by hand under `feedback/`. |

## 4. Compatibility with the frozen analysis plan (doc 44 v2, `scripts/emphysema_pilot_analysis.py`)

- The analysis reads accepted CSVs by form id and field. Both are unchanged, so no analysis code or plan text changes.
- **Page hash.** The intake checks `page_sha256` against a pack manifest. Proposed pages have new hashes, so their CSVs are checked against the EM31 manifest. The same file is **rejected** against EM19 (tested), so answers from v1 and v2 pages cannot be mixed up.
- **One pack per analysis.** The analysis script takes one `--pack`. If only B0 used v2 pages and B1–B3 stayed on v1, two manifests would have to be merged, which is a code change. This leads to decision D2.
- **Storage key.** It is shared with the frozen page of the same reading id. On a computer where a frozen EMR01 page was opened, the proposed EMR01 page shows those answers. Readers have not received any pages, so this only matters on study-team test machines; clear the browser storage before a lead inspection.
- **Stage C.** The proposed build makes stage A pages only. Stage C (EMC01/02) stays on v1 unless rebuilt.

## 5. Blinding

The physician pages contain no:
- COLIPRI, CT-CLIP or NV-Reason-CT result;
- quantitative CT value;
- report label;
- pipeline poor-inflation flag;
- AI region;
- selection category;
- lead-only value.

This was checked at three levels:
- **Build.** The build refuses to write the page if any of these terms occurs anywhere outside the image payload, including hidden HTML, scripts and metadata: `valid_`, COLIPRI, CT-CLIP, NV-Reason, MedGemma, TotalSegmentator, LAA, Perc15, −950, report label, report_label, stratum, poor_inflation, poor inflation, proxy, classifier, pilot_category, calib400, plus the scan id.
- **Test.** The test repeats this scan, checks that the visible text holds no model, measurement or software-version wording, and checks that the file has no http(s) reference and that no network request is made.
- **Viewer data.** The page holds no overlay, outline or target (`META.overlays = []`, `vols = {}`, `targets = {}`).

The lead-only values sheet is in a separate ZIP and is never in the physician ZIP; the builder asserts this.

## 6. Test results

See §8 for paths. All runs use Edge and Chrome, headless with software rendering, on this workstation.

| Check | Result |
|---|---|
| `test_study_page_v2.py`, EMR01 and EMR03, Edge and Chrome | **27 / 27** each (V17_usability_v2_test_*_20261224_0706–0711) |
| frozen-page suite `test_study_page.py --expect-build v10` on the proposed pages, Edge and Chrome (geometry, presets, real-mouse mark, MIP refusal, form, CSV, reload, warnings, hidden answers, lock, unlock) | **19 / 19** each |
| same suite on Case_01 / Case_02 extracted from the proposed physician ZIP (Edge) | 19 / 19 each; ZIP = exactly 3 files, pages hash-identical to the manifest, PDF 1 page |
| CT payload and scan header identical to the frozen page | yes, both cases |
| response logic: 150 random answer sets + 2 marks, against the frozen page | 0 differences (107 sets with open questions, 82 with warnings) |
| real export: CSV arrives, header unchanged, ACCEPTED by intake against EM31; REJECTED against EM19 | yes |
| optional feedback: separate file, own header; no `fb_` item in the clinical CSV | yes |
| a placed 12 mm mark is drawn | v10: 276–282 cyan pixels; **frozen v9.1: 0** (U5 confirmed) |
| U9 (frozen page): the panel's A+ leaves the text size at 1.2; the toolbar's A+ changes it to 1.3 | confirmed in Edge |
| deleting region #2 of 3 keeps the patterns with the right regions; Go to; Esc ends marking | yes |
| offline: no request other than file / data / blob; no http(s) in the file | yes |
| time to show the next image (60 images, Axial 2.5 mm) | 16.5 ms v10 vs 16.5–16.7 ms frozen (one display frame: no slowdown) |
| layout at 1366 × 768 / 1920 × 1080 / 2560 × 1440: no toolbar overflow, page does not scroll, Save & Export visible | yes at all three |
| image area share of the screen | frozen 27 / 36 / 39 % → proposed 56 / 58 / 61 % (873 × 668 px at 1366 × 768) |
| buttons visible on opening | 26 → 18 |
| page load to viewer ready, 1366 × 768, 3 loads, Edge | EMR01 4.6 s (4.2–6.4) frozen → 5.1 s (4.6–5.1) proposed; EMR03 4.7 s (4.2–5.9) → 4.8 s (4.7–4.9) |
| same, Chrome, EMR01 | 3.2 s (2.0–3.3) frozen → 2.6 s (2.1–2.7) proposed |
| unit test suite | 538 passed, 4 xfailed |
| frozen EM19 pages (16), EM29 ZIP, form file | unchanged (hashes) |

Load times are headless, with software rendering, on this workstation, and the run-to-run spread is wider than the difference between the builds.

Not tested:
- a physician's own laptop or a hospital workstation;
- touch screens;
- browsers other than Edge and Chrome;
- 4K scaling (the device scale factor was 1);
- whether the interface is intuitive. That needs readers.

Observation: on EMR03 (slices 1.5 mm apart) the "Axial 2.5 mm" view is a 3.0 mm, 2-slice mean slab. This is the frozen v6 rule; the new on-image label now states "slab 3 mm (2 slices)".

## 7. Decisions for the lead

- **D1.** Approve the proposed build for B0, approve it with changes, or keep the frozen pages.
- **D2.** If it is approved: rebuild **all** 14 stage A pages (and the stage C pages, once v2 supports them) with v2, so that B0 tests the interface that B1–B3 will use and the analysis has one pack. Recommended. The alternative is v2 for B0 only, with a merged manifest.
  - In either case the frozen B1–B3 pages have the mark-display defect U5. Fixing it means rebuilding them.
- **D3.** Default axial display: keep Axial 2.5 mm (documented reviewer request; recommended), or open on thin slices.
- **D4.** Question order (P1): the sections of the brief, as built, or the frozen order inside sections.
- **D5.** Definitions (P2): collapsed, as built, or open by default in section 3.
- **D6.** Optional in-page feedback (P6): keep it as a separate record (approve `usability_feedback_v0_PROPOSED` and the doc 44 §5 combining rule), or remove it and keep the email feedback.
- **D7.** The contact line for START_HERE and the export confirmation (now "[study contact]").
- The usual conditions apply before sending anything: the lead's inspection, and institutional and dataset-sharing confirmation.

## 8. Files

Run `runs/EM31_usability_proposal_20261224_070559/`:
- proposed physician ZIP `PROPOSED_ThoraxCheck_emphysema_reading_pilot_2cases_v2.zip` (sha256 9a641be8…, 93,482,574 bytes);
- lead-only ZIP `LEAD_ONLY_NOT_FOR_PHYSICIANS_values_sheet_2cases.zip` (sha256 9ea15774…, 57,783 bytes);
- `pages/`, `run_manifest.json`;
- `lead_review_DO_NOT_SEND/BEFORE_AFTER.html` (shows CT images: study team only).

The earlier build `EM31_usability_proposal_20261224_065756` is SUPERSEDED: its feedback items used the class of the clinical questions.

Code:
- `scripts/viewer_v10.py`, `scripts/study_page_v2.py`;
- `scripts/build_viewer_page.py --study-ui v2`;
- `scripts/build_usability_proposal.py`, `scripts/capture_study_ui.py`, `scripts/build_before_after.py`;
- `scripts/test_study_page_v2.py`;
- `scripts/test_study_page.py --expect-build`.
