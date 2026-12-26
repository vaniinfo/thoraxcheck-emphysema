# Next steps — ThoraxCheck Emphysema

*Updated 2026-12-26 after the independent review. State and decisions: `docs/parenchyma/72_checkpoint_2026-12-26.md`. Full backlog: `docs/parenchyma/59_backlog_and_decisions.md`.*

**Work has stopped for review. Nothing below starts without its approval.** The next tasks are expected from the reviewer on the branch `research-validation-handoff` (`CLAUDE.md`, "Review workflow").

## Research, in order

1. **Human checks.** PQ-05 first (`docs/parenchyma/44`–`46`), then the other 37 scans. This limits every further conclusion. After PQ-05: one supervised demonstration with v1.15, once the lead authorises it.
2. **Viewer v1.16:** visual check of three pages, and a physician reads the new texts. Then freeze it (`65` §5).
3. **Clinical answers** on the measured region, including scars and consolidation at the lung edge (`54` §9, `66`).
4. **Scans near 5 %:** approve or change the protocol. First step: screen 100 patients (`69`).
5. **Benchmark:** ask RSNA whether the QIBA set is still available, and on what terms (`70`).
6. **Physical size check:** one small public phantom, 127.5 MB (`68` §4).
7. **Kernel and vessel exclusion together**, on the 60 existing pairs. Separate approval because Cohort B is protected.
8. **Student project:** ethics, data agreement and storage first (`57`).

## Engineering, in parallel; blocks nothing local

Licence for the project code (O-4); pinned NiiVue file; manual cleanup; which aggregate results enter `results/` (O-3).

## Not to do without a new instruction

Cohorts A, B, C and the reserves; new segmentation; VLM inference; training; downloads or registration; lung-edge stage 2; a GE padding option; physician distribution; changes to v1.15 or engine 1.0.0; a new measurement method; any PACS connection; a push outside the standing authorization (D41).
