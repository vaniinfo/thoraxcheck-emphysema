# Protocol amendment A1: physician page interface (study UI v2, viewer v10.1)

*Status: interface APPROVED by the project lead on 2026-12-24 (brief "ThoraxCheck — Final Physician Interface Approval"). The page
version and hash manifest (doc 10) becomes the approved record only after the lead's final approval of the built pack. Nothing
has been sent.*

This amendment changes how the questions are presented and how answers are stored. It does not change any clinical question,
answer option, conditional rule, definition, consistency check, required field, CSV column, case, CT image or reading id.
Check: the response-logic source (`cond`, `warnings`, `missing`, `csv`, `unlock`) is byte-identical to the frozen pages. For 150 random
answer sets, the frozen and new pages give the same results (missing items, warning ids, CSV rows); details in doc 08 §6 and doc 10.

## A1.1 Question order (section order approved; documented here as the amendment)

The 18 stage A items are grouped into six numbered sections. The items within each section are in this order:

| Section | Items (form keys) |
|---|---|
| 1 Presence | emphysema_presence, visibility |
| 2 Subtype | subtype_mix, dominant_subtype, bullae |
| 3 Severity (Fleischner grading) | cle_grade, pse_grade, ple (rules 1-4 shown at the top of the section) |
| 4 Distribution | distribution_lobes, predominance, extent_pattern, representative_regions |
| 5 Image quality and assessment limitations | reconstruction_limits, image_quality |
| 6 Alternatives and confidence | alternatives, alternatives_text, confidence, comment |

Stage C (paired pages EMC01 and EMC02) keeps its seven paired-comparison items in one section, in the frozen order.
The frozen order placed bullae after the grades. Moving it earlier changes only the reading sequence. Analysis (doc 44 v2)
uses field keys, not positions, so it is unaffected. Any order effect is a known limitation of this pilot and is not estimated.

## A1.2 Definitions

The Fleischner grading definitions (CLE, PSE and PLE grades) are expanded by default in section 3. Other help texts stay
collapsed and open with one click. The wording of every definition is unchanged.

## A1.3 Answer storage (version-, reader- and case-aware)

- Answers are stored in the browser only, under the key `thoraxcheck_ui2_<form id>_<stage>_<reading id>__<reader>`. The frozen
  pages used `lungct_study_<form id>_<reading id>`. The new pages never read, write or delete that key, so answers made in an older
  page version cannot appear in the new one.
- Before answering, the page asks **"Who is reading?"** (initials or study role, not a full name). Until a reader is chosen,
  answering, marking and export are blocked.
- The active reader is remembered per browser tab (sessionStorage). A reload resumes the same reader's work. A new tab asks
  again, and lists the assessments already started for that case on that computer ("Continue as …"); readers are asked to
  choose only their own.
- **Switch reader** keeps the current record unchanged. A new reader starts with an empty form. No control deletes another
  reader's record. "Clear form" (under *Other actions*) clears only the current reader's answers, after a confirmation, and only before that reader's first export, as in v1.
- Corrections work as in v1: *Change answers* unlocks, and each export increments `__save_no` and records
  `__changed_after_save_utc`. Every exported file is kept; intake archives every file and analyses the latest save per reader
  and reading (doc 44 v2, unchanged).
- The `reader_role` CSV column now holds the chosen reader name. Before, it held a free-text field typed before export. The
  column name and position are unchanged.
- Physicians never need to clear browser data.

## A1.4 Optional usability feedback record

- Form id `usability_feedback_v1`: 6 ratings (1-5) and 4 free-text items, in a collapsed section at the end of each page.
- It is optional and never required for export. It is exported with its own button to a **separate** CSV
  (`reading_id, reader_role, feedback_form_id, item, value, saved_utc, page_sha256, viewer_build`). File names contain
  `usability_feedback`. No feedback item appears in the clinical CSV (tested).
- Intake of feedback files is not automated. The study team stores them apart from the clinical archive. They are not
  part of the doc 44 analysis.
- Proposed rule for doc 44 §5 (NOT applied; doc 44 is unchanged): if the feedback is analysed, report each rating item per page
  as a count per value, with no pooling across readers and no inferential test.

## A1.5 Study contact

Done 2026-12-24: the lead gave the study contact address. It is written in the built pages and START_HERE (final build,
doc 10), not in this public document. It appears in:

1. START_HERE.pdf, step 6 (`scripts/build_b0_delivery.py --contact`).
2. Every page: the footer sentence under *Save & Export Assessment* (`#savenote`).
3. Every page: the confirmation shown after export (`RETURN`, in the lock card).
4. Older drafts not used in the v2 delivery: `02_quick_start_guide.md` ("Contact [study contact]"),
   `04_response_submission_guide.md` ("[study contact email]") and `01_invitation_email_DRAFT.md` ("[Contact email]").

Items 2 and 3 are inside the pages. The pack was therefore rebuilt with `scripts/emphysema_pilot_pack_v4.py --contact …`, which gave new page hashes
(doc 10); cases, CT and questions are the same. Item 4 is not part of the delivery.

## A1.6 Viewer presentation (no change to the images)

The default view is still the axial slab of about 2.5 mm (2 thin slices: 2.5 mm at 1.25 mm spacing, 3.0 mm at 1.5 mm spacing),
lung window W 1500 / L -600. A coloured label on the image always states the view: amber `AXIAL · n MM SLAB · mean of k thin
slices`, green `THIN SLICE · x mm apart`, purple for MIP. The axial button names the slab the scan actually gets ("Axial 3 mm" for 1.5 mm slices; viewer v10.2). **Thin slices (x mm)** in the toolbar, or the **T** key, switches to the
native thin slices. The mark display defect of v9.1 (U5: marks stored but not drawn) is fixed on every page.
