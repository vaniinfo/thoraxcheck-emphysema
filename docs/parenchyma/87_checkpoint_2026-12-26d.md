# 87. Fourth checkpoint 2026-12-26: hand-off R01–R04

> **WAITING FOR HUMAN REVIEW / NO FURTHER RESEARCH EXECUTION AUTHORIZED**

*For the independent reviewer and the project lead. It answers the hand-off on branch `research-validation-handoff`, commit `27ae265`. A small correction round, not an experiment.*

## 1. Summary

- Both points raised by the reviewer were correct.
- **Unused DICOM bits:** the rule in our proposed check was wrong and is corrected in a version 2. The existing decoder was right.
- **NIfTI scaling:** the earlier check could not fail. The proper recheck confirms identity scaling in 21 of 21 files.
- No measurement changed. All 21 scans stay refused, and the limit of 4095 HU stays.

Details, sources and test results: `86`.

## 2. Tasks

| Task | State |
|---|---|
| R01 Bit handling, version 2 of the design | done; 67 synthetic tests; not in force |
| R02 NIfTI scaling | done; 17 synthetic tests; 21 headers rechecked, 0 discrepancies |
| R03 Corrections | done: amendments in `13`, `81`, `82`, `85`; claim C48 extended, C49 new |
| R04 Records and publication | this document |

## 3. Withdrawn statements

| Where | Statement | Now |
|---|---|---|
| `81` §3 | dropping bits above Bits Stored is a "gap" | correct behaviour |
| `81` §4 | bits outside the documented range are refused | only decoded samples or HU out of range |
| `82` §3 | "16-bit without extra scaling" | true, but only tested now |
| `85` §7 and decision 6 | a fault; ask for a new loader version | withdrawn; no loader change needed |

## 4. New finding, open

The precision audit in `13` used the same ineffective scaling check on **584 files**. Its conclusion is probably right but untested. **Decision requested:** may a header-only recheck, as done for the 21 scans, be run on those files? Some belong to protected groups, so it needs the lead's explicit approval. *Recommendation: yes for the development scans, after the human review.*

## 5. Unchanged results and limits

- Kernel study (`77`): exploratory, 45 of 60 pairs, reused data.
- Lung-edge method (`66`): failed 2 of 5 criteria, not adopted.
- Phantom (`78`): 3 of 5 limits passed; cause of the failures unknown.
- Lung masks: no human review. No physician reference anywhere.

## 6. What people need to do next

| # | Step | Who | Material |
|---|---|---|---|
| 1 | Supervised review of PQ-05, after confirming that institution and dataset terms allow it | lead, student, clinician | `74`, `83`, `local/human_review/START_HERE_side_by_side.html` |
| 2 | Answer the seven questions, above all the lung definition and the difference that matters | clinical lead | `75` |
| 3 | Find a faculty sponsor; name a sender for the RSNA inquiry | lead | `84` |
| 4 | Decide on §4 | lead | `86` §4 |

**Human review status:** PQ-05 not done; anatomical checks 0 of 38; usability 0 of 31.

New work needs the lead's authorization and a new reviewer hand-off after this discussion.

## 7. Files and checks

| Commit | Content |
|---|---|
| `2f7cc14` | version 2 design, provenance script, tests and recheck plan, before the recheck |
| the commit that contains this file | results, corrections, records |

**New:** `configs/ct_encoding_design_v2.json`, `configs/nifti_scaling_recheck_v1.json`, `scripts/nifti_scaling_provenance.py`, `src/lung_ct/prospective/ct_encoding_v2.py`, `tests/test_ct_encoding_v2.py`, `tests/test_nifti_scaling_provenance.py`, `docs/parenchyma/86`, `87`.

**Changed:** `STATUS.md`, `HANDOFF.md`, `NEXT_STEPS.md`, `DECISIONS.md`, `RESEARCH_TOPICS.md`, `scripts/INDEX.md`, `docs/parenchyma/00_README.md`, `13`, `81`, `82`, `85`, claim registry (two files).

**Run:** full test suite, 765 passed, including isolation (681 earlier tests and 84 new); v1.15 freeze record 22 of 22; pages of PQ-05 in v1.15 and v1.17 rebuild byte for byte; privacy audit 0 errors. No frozen file differs from the last published state.

**Not run again:** the browser checks (no viewer change), the spatial audit, any measurement.

**Not done:** no download of data, no segmentation, model or training, no protected or institutional data, nothing sent.
