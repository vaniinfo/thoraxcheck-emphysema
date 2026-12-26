# Next steps — ThoraxCheck Emphysema

*Updated 2026-12-26 after the second review round. State and decisions: `docs/parenchyma/80_checkpoint_2026-12-26b.md`. Full backlog: `docs/parenchyma/59_backlog_and_decisions.md`.*

**Work has stopped for review. Nothing below starts without its approval.** The next tasks are expected from the reviewer on the branch `research-validation-handoff` (`CLAUDE.md`, "Review workflow").

## Research, in order

1. **Human review of PQ-05** (`docs/parenchyma/74`): start with `local/human_review/START_HERE_side_by_side.html`. Then the other 37 scans. This limits every further conclusion.
2. **Clinical answers** (`75`): region, scars and bullae, acquisition, and the difference that matters.
3. **Viewer v1.17:** freeze only after 1 and 2 (`73` §5).
4. **Source with more emphysema:** decide on COPDGene; needs a faculty sponsor (`76` §6, `79`).
5. **Benchmark:** a named person sends the inquiry to RSNA (`79`).
6. **Scans with HU above 4095:** decide whether a separate, tested rule is wanted. The present rule cost 21 of 100 scans and 15 of 60 pairs (`76`, `77`).
7. **Student project:** ethics, data agreement and storage first (`57`).

## Engineering, in parallel; blocks nothing local

Licence for the project code (O-4); pinned NiiVue file; manual cleanup; which aggregate results enter `results/` (O-3).

## Not to do without a new instruction

Cohorts A, B, C and the reserves; new segmentation; VLM inference; training; any further use of Cohort B; downloads or registration; a second phantom measurement; lung-edge stage 2; a GE padding option; physician distribution; changes to v1.15, v1.16, engine 1.0.0 or 1.1.0; a new measurement method; any PACS connection; a push outside the standing authorization (D41).
