# 43 Physician pilot: staged reading plan and initial two-case usability batch

Phase 6 brief §5. **Status: plan, NOT distributed.** Nothing has been sent to any reader.
- Pages: the frozen EM19 build `runs/EM19_pilot_pack_v3_20261222_001025/` (14 stage A + 2 stage C; page format v1.6; form `emphysema_fleischner_v1_1`). No page is rebuilt, no case is added, removed or re-drawn, and the reading ids are unchanged.
- Staged folders: `runs/EM25_pilot_staging_*/` (made by `scripts/emphysema_pilot_staging.py`; files are hard links to the EM19 pages, hash-checked).
- Reader materials: `docs/emphysema/pilot_materials/` (01 invitation, 02 quick start, 03 full instructions v1.7 PROPOSED, 04 submission guide, 05 usability feedback form, 06 lead checklist).
- Response archive: `scripts/pilot_response_intake.py` (tests: `tests/test_pilot_response_intake.py`).
- The pilot remains part of the existing physician characterisation work. It is not a clinical accuracy experiment, and it cannot estimate prevalence, sensitivity, specificity or predictive values.

## 1. Stages

| Step | Content | Send when | Reader task |
|---|---|---|---|
| B0 usability | 2 stage A pages (§2) | after the lead checklist part A | read, save, feedback form |
| B1 | EMR02, EMR04, EMR05, EMR06 | after the usability review (§3) and any version decision (§4) | read, save |
| B2 | EMR07, EMR08, EMR09, EMR10 | with B1 or after it (reader's choice) | read, save |
| B3 | EMR11, EMR12, EMR13, EMR14 | with B2 or after it | read, save |
| S2 stage C | EMC01, EMC02 | only after all 14 stage A CSVs of that reader are archived and verified | optional paired comparison |

The batches keep the frozen reading order with B0's two pages removed. The two reconstructions shown in stage C stay at least four reading positions apart (EMR02 in B1, EMR08 in B2), as in EM19.

## 2. Initial usability batch (B0)

**Selection rule (label-independent).** The first two stage A reading ids in the frozen order that are **not** shown again in stage C: **EMR01 and EMR03**.
- The reading order is the seeded random order of EM19 (seed 2026122102).
- Stage C membership is study design information, not a label or a model output.
- Excluding the stage C reconstructions keeps a possible form change after B0 from touching the paired comparison.
- Alternative: the first two ids, EMR01 + EMR02. EMR02 is one of the two stage C reconstructions, so a form change after B0 would also require a stage C decision. The lead chooses (checklist A).
- No new patient is selected, and the pilot cohort is unchanged.

**What the readers assess** (feedback form 05): opening the viewer; image quality and scrolling; window presets; region marking; clarity of the questions; saving and CSV export; approximate reading time; missing or unnecessary questions; whether the "Please check" reminder helped.

**What the readers do not see:** AI outputs, report labels, quantitative measurements, earlier annotations, selection reasons, or which pages show the same patient. These are already absent from the pages (EM19 disclosure audit: 0 findings).

**Status of B0 answers.** The two readings are part of the pilot dataset under form v1.1. They are archived on arrival and are not inspected beyond completeness until the usability review is written.

## 3. Usability review (after B0, before B1)

1. Archive every file with the intake tool (§5).
2. Tabulate the feedback by item, reader and rating. Record the reported reading times.
3. Classify each requested change:
   - **none**;
   - **instructions-only** (wording in docs 02–05): no effect on comparability;
   - **form or page change** (a question, an option, a required flag, a rule or viewer behaviour): a new version (§4).
4. Write `docs/emphysema/46_pilot_usability_review.md` (aggregate feedback; no reader names) and give it to the lead for a decision before B1.

## 4. Version changes and rereads

- Any form or page change gets a new form id (e.g. `emphysema_fleischner_v1_2`), a new page build in a new run folder, a change-log entry in `docs/REVIEW_PAGE_FORMAT.md`, and the lead's approval.
- The intake tool rejects a CSV whose form id or page hash differs from the frozen manifest for that pack, so responses from different versions can never be merged silently. A new build needs its own pack manifest.
- **Reread decision for B0** (lead, recorded in doc 46):
  - instructions-only changes → no reread; B0 kept;
  - a field changed or added that B0 lacks → either reread B0 on the new version (preferred when the field is analysed) or analyse B0 only for unchanged fields, with the difference listed as a protocol deviation;
  - a changed answer scale for an analysed field → reread required; the original B0 files are kept but reported separately.
- A reread must not be done on the same day as the first reading. The reread is flagged in the analysis, because the reader has seen the case.

## 5. Responses as immutable records

The browser lock is a convenience, not the record. The record is the archive:
- `scripts/pilot_response_intake.py intake` checks each CSV against the manifest (reading id, stage, form id, page hash, save number). It stores the exact bytes read-only and appends a row to `ledger.csv` (SHA-256, reader code, batch, save number, warnings, missing fields).
- Files are never overwritten. A second save is a new file next to the first. Rejected files are kept in `rejected/` with the reason.
- `verify` re-hashes every archived file. Run it before stage C, before any analysis, and before any export.
- Any later correction is a new reader save. Study-team annotations go in a separate file with an explanation and never edit a reader CSV.
- The archive (`runs/EM26_pilot_responses/`, git-ignored) contains physician responses. It is never shared outside the study team without permission; the external reviewer receives aggregates only.

## 6. Stage C gate

- Required: all 14 stage A readings for that reader are archived and accepted, and `verify` passes. `status` reports `stage_C_gate_condition_met`.
- Then the lead releases S2 for that reader. The pages also require the reader to confirm that session 1 is saved; that confirmation is a second, browser-level check, not the primary one.

## 7. Reading time

The 10–15 min per scan figure is an **unmeasured estimate**. B0 measures reading time by reader report (form 05 item 7) and by save times (the interval between consecutive `saved_utc` values is only a rough upper bound when pages are read in one sitting, because the page opening time is not recorded). The instructions say plainly that the time is unmeasured.

## 8. Not done

Nothing was sent. No reader has seen any page. No pilot response exists.
