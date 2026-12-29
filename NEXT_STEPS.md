# Next steps — ThoraxCheck Emphysema

> **STOP FOR REVIEW AFTER THE PILOT SC2. NO OTHER RESEARCH EXECUTION IS AUTHORIZED**

*Updated 2026-12-29 after the pilot SC2 (`docs/parenchyma/93_sc2_results_checkpoint_2026-12-29.md`). Study plans and decisions: `docs/studies/90_checkpoint_2026-12-27_studies.md`; viewer: `docs/parenchyma/90_checkpoint_2026-12-27.md`. Full backlog: `docs/parenchyma/59_backlog_and_decisions.md`.*

**Work has stopped for review. Nothing below starts without its approval.** The next tasks are expected from the reviewer on the branch `research-validation-handoff` (`CLAUDE.md`, "Review workflow").

## After the pilot SC2

1. **A qualified reader looks at the deviating scan, then at the other nine** (local page, `docs/parenchyma/94`). Before any further run.
2. **Clinical answer:** do dense lung and fluid belong to the measured lung? (with `docs/parenchyma/75`)
3. Then decide on a next comparison (`93` §9). Not recommended: the 33 scans, because they have the same weakness.

## Study plans P01 and P02 (drafts, version 0.2)

- **Discuss** `docs/studies/03_faculty_discussion_note.md` with the faculty lead. Ten decisions; not sent by the agent. One-page sheets: `docs/studies/05_concept_sheet_P01.md` and `06_concept_sheet_P02.md`.
- **P01** can be frozen after its 13 decisions (`docs/studies/P01_anatomical_exclusion_reconstruction/06_decision_gates.md`).
- **P02** has its own 12 decisions (`docs/studies/P02_qct_vlm_complementarity/06_decision_gates.md`), and the first is whether to go on. Recommendation: postpone.
- Every experiment in both registries is blocked. The list below keeps its order; items 1, 2 and 4 are also the first gates of both studies.

## Research, in order

1. **Human review of PQ-05** (`docs/parenchyma/89` and `74`, talking sheet `83`): start with `local/human_review/START_HERE_v1_18.html`. Then the other 37 scans. This limits every further conclusion.
2. **Clinical answers** (`75`): region, scars and bullae, acquisition, and the difference that matters.
3. **Viewer v1.18, proposed candidate:** accept, change or reject only after 1 and 2 (`88` §6). No further features before that.
4. **Source with more emphysema:** find a faculty sponsor, then decide on COPDGene (`84`).
5. **Benchmark:** a named person sends the inquiry to RSNA (`79` with the changes in `84` §3).
6. **Scans with HU above 4095:** a design exists (`81`, corrected in `86`), but the origin of the values is unknown (`82`). Next needed: original DICOM headers and a local look by a qualified person.
7. **Header-only recheck of the 584 files of `13`:** not authorized (D53); needs approval (`86` §4).
8. **Student project:** ethics, data agreement and storage first (`57`).

## Engineering, in parallel; blocks nothing local

Licence for the project code (O-4); pinned NiiVue file; manual cleanup; which aggregate results enter `results/` (O-3).

## Not to do without a new instruction

Cohorts A, B, C and the reserves; new segmentation (SC2 is closed); the 33 scans with other programs; VLM inference; training; any further use of Cohort B; downloads or registration; a second phantom measurement; lung-edge stage 2; a GE padding option; use of the high-HU design on real scans or any change of the 4095 HU limit; physician distribution; changes to v1.15, v1.16, v1.17, v1.18 or engines 1.0.0, 1.1.0, 1.2.0; a new measurement method; any PACS connection; a push outside the standing authorization (D41).
