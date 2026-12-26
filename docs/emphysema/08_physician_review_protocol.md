# Emphysema extension: physician review protocol (DRAFT v0.1, 2026-12-21)

Status: draft for the project lead and the readers. **Nothing is built or sent.**
- **Format change:** the form below is a change to `docs/REVIEW_PAGE_FORMAT.md` (new fields in place of the checklist grading form `grades_v2`), so it needs the lead's approval before any page is built.
- **Sending:** sending pages is the lead's decision.
- **Names:** readers are referred to by role.

## 1. Stage A: blinded reading (the reference, R1)

| Item | Rule |
|---|---|
| Scans | EM3 cohort: about 60 unique patients (`14_physician_cohort.md`). The reading list holds only reading ids `EMR01..EMR60` |
| Viewer | Existing canvas viewer (v8 build; `REVIEW_PAGE_FORMAT.md` v1.3). The **complete volume** is scrollable, with no algorithm-selected slices only. Presets: lung W1500 / L−600 and emphysema W700 / L−750 (the COPDGene reading window) |
| Hidden | Tool answers, measurements, overlays, lobe outlines, report text, report-derived labels, model outputs, sampling stratum, scan id, earlier grades. Checked in the page source, not only on screen |
| Form | `configs/emphysema_review_form_v0_draft.json` (Fleischner wording verified against the 2015 statement, `03a_fleischner_definitions.md`) |
| Region marks | Optional for every scan. **Requested** for the trace / minimal / discordant subset (section 3), with up to 3 circles drawn with the v8 circle tool. Each records the image number (head-first), the centre and radius in mm, and the pattern |
| Locking | Stage A answers are locked and exported (CSV, SHA-256 recorded) before Stage B is opened |
| Readers | Reader 1, plus reader 2 independently if available (R2). Adjudication is recorded separately and never overwrites either reader |

## 2. Form fields (summary)

| Field | Options |
|---|---|
| Emphysema | present / absent / indeterminate |
| Centrilobular (dominant grade) | absent / trace / mild / moderate / confluent / advanced destructive / indeterminate |
| Paraseptal | absent / mild / substantial / indeterminate |
| Panlobular | present / absent / indeterminate |
| Lobes involved (multi-select) | RUL / RML / RLL / LUL / LLL / uncertain |
| Predominance | upper-lobe / lower-lobe / diffuse or no clear predominance / indeterminate |
| Associated findings (multi-select) | bullae / cystic changes / mosaic attenuation / fibrotic changes / other (text) |
| Confidence | low / medium / high |
| Image quality limitations (multi-select) | none / noise / motion / incomplete inspiration / thick slices / sharp or unusual kernel / incomplete coverage / other |
| Comment; representative regions | free text; circles (section 1) |

Several subtypes may be present at once. Printed on the form:
- the "score the dominant pattern" rule;
- the apical exception;
- our lung-zone definition (upper, middle and lower thirds per lung).

## 3. Subset for region marks

Chosen **after** Stage A from the reader's own answers, so the reader is not steered:
- every scan graded trace or mild centrilobular, or mild paraseptal;
- every scan where the reader's presence answer differs from the report-derived label. The comparison is made by the study team; the reader is not told.

These scans get a short second blinded session asking only for region marks. This keeps the main reading unchanged. It
means one extra session per reader, which is a protocol choice for the lead.

## 4. Stage B: AI-assisted review (later, separate)

- **Opened only after Stage A is locked.** The page shows the locked Stage A answers beside:
  - the densitometry (whole-lung, lobar, LAA overlay);
  - CT-CLIP / COLIPRI scores, labelled as uncalibrated;
  - the generative-model text.
- **What is recorded:** for each field, any change, with a reason. Changes are stored next to the locked answers, never over them.
- **Purpose:** to measure how much each kind of evidence moves the reader (RQ5 / RQ6). It never replaces the R1 reference.

## 5. What the reading can and cannot support

- **Can:** agreement of densitometry and models with a blinded reader on an enriched set; descriptive subtype, grade and distribution comparisons; feasibility of region-level checks.
- **Cannot:** prevalence, population sensitivity or specificity, predictive values, or clinical validation. One or two readers from one group are not a consensus reference.
