# Research lead checklist — staged physician pilot

Study-team document. Tick each item; nothing is sent automatically. Plan: `docs/emphysema/43_pilot_staged_reading_plan.md`.
Reader names are never written in the repository; use R1 / R2 in every file.

## A. Before anything is sent (once)

- [ ] Local visual inspection of the staged pages in the final delivery package `runs/EM28_pilot_delivery_final_*/` (open EMR01 and EMR03 in Edge and Chrome; scroll, presets, marks, save, lock, unlock).
- [ ] Approve page format v1.6 (approved in principle by the supervisor in Phase 7, subject to this inspection; inspection list: `07_lead_inspection_EMR01_EMR03.md`) and record the approval in the `docs/REVIEW_PAGE_FORMAT.md` change log.
- [ ] Approve the reader materials: invitation (01), quick start (02), full instructions v1.7 (03), submission guide (04), feedback form (05). Decide whether to keep the ◆ sentence of the invitation.
- [x] Usability cases: B0 = EMR01 + EMR03 (approved in principle by the supervisor, Phase 7).
- [ ] **Sharing confirmation for the embedded CT images.** Do not assume that the CT-RATE licence (CC BY-NC-SA 4.0) alone authorises distributing pages with embedded CT images to the readers. Obtain (a) the institution's confirmation (e.g. research office / data protection) that sending these pages to the named readers by the chosen channel is allowed, and (b) dataset-sharing confirmation (the CT-RATE terms of use accepted on the dataset page, and, if unclear, the dataset owners' confirmation). Record both, with dates, in `runs/EM26_pilot_responses/authorisations/` (local). Pages are 60–160 MB each, ~1.5 GB in total. This checklist is not legal authorisation.
- [ ] Assign reader codes (R1, R2) and keep the code ↔ name key outside the repository.
- [ ] Create the response archive folder: `runs/EM26_pilot_responses/` (local; never shared without permission).

## B. Batch B0 (usability)

**Simplified (lead request, 2026-12-22):** B0 is sent as ONE flat ZIP — `runs/EM29_physician_usability_zip_20261222_060151/ThoraxCheck_emphysema_reading_pilot_2cases.zip` (START_HERE.pdf, Case_01.html = EMR01, Case_02.html = EMR03; pages byte-identical to the frozen build). It replaces sending the `B0_usability/` folder. Verified after extraction in Edge and Chrome (runs/V15_physician_zip_test_*; runs/V14_study_test_Case_0*). Rebuild with `--contact "…"` to fill the contact line.


- [ ] Send the invitation (01). Wait for agreement.
- [ ] Send `B0_usability/` (2 pages + quick start + instructions + submission guide + feedback form). Never send `_study_team_only/`.
- [ ] On receipt: run `python scripts/pilot_response_intake.py intake --pack runs/EM19_pilot_pack_v3_20261222_001025 --archive runs/EM26_pilot_responses --reader R1 --batch B0_usability <files>`; check that everything is ACCEPTED. Store the feedback form beside the CSVs (`runs/EM26_pilot_responses/feedback/R1_B0.*`).
- [ ] Do **not** look at the B0 answers for anything except completeness, until the usability review is written.
- [ ] Usability review (plan §3): list every feedback item; decide "no change", "instructions-only change" or "form/page change".
- [ ] If any form/page change: new form id and page build, version change record, reread decision for B0 (plan §4). Never mix incompatible responses.

## C. Batches B1–B3 (remaining 12 stage A pages)

- [ ] Send `B1/`, `B2/`, `B3/` (all at once or one by one — the reader's preference).
- [ ] Intake each batch as it arrives; `status` shows what is missing.
- [ ] Remind gently after [N] weeks; never chase for particular answers.

## D. Stage C (session 2)

- [ ] `status` shows `stage_C_gate_condition_met: true` for that reader (all 14 stage A pages archived).
- [ ] `verify` passes (all archived files unchanged).
- [ ] Only then send `S2_stageC/`.
- [ ] Intake stage C files; run `verify` again.

## E. After all responses

- [ ] Freeze the archive: copy `ledger.csv` hash into the analysis run manifest.
- [ ] Run the analysis plan (doc 44) only after the plan is approved and frozen.
- [ ] No model, threshold or prompt is tuned on pilot responses without separate authorisation.
- [ ] No reader answers, images or patient-level results go to the external AI reviewer; aggregates only.
