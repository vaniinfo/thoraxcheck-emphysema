# Supervisor checkpoint, 2026-12-27: planning of studies P01 and P02

> **STOP FOR SCIENTIFIC/FACULTY REVIEW — PLANNING ONLY / NO RESEARCH EXECUTION AUTHORIZED.**

*For the scientific reviewer and the project lead. Handoff commit `470fb46`, tasks S01–S06. No scan was opened, no program measured anything, and no model was run in this round.*

## 1. Summary

- Two separate study plans exist as drafts. Neither is frozen or registered.
- **P01 (region and reconstruction):** worth taking to a feasibility stage with a narrower question. Leaving out vessels and airways is already standard. A controlled "with versus without" comparison on the same mask was not identified in our search.
- **P02 (QCT plus VLM):** keep as a plan with a gate. A preprint of 2026-12-04 (S34) already compares several of our candidate models with radiologist labels. Our own data did not show a gain over the best single model.
- **Neither study can start.** Missing for both: faculty sponsor, permission, new patients, reviewed masks, blinded readers.

## 2. Task states

| Task | State | Result |
|---|---|---|
| S01 Study folders | Done | Index, two folders with 7 files each, identifiers mapped to R01–R06 and RQ1–RQ5 |
| S02 Literature | Done as a targeted search, one screener | [Record](00_literature_search_2026-12-27.md) with 45 numbered entries |
| S03 P01 draft | Done, not frozen | [Folder](P01_anatomical_exclusion_reconstruction/README.md) |
| S04 P02 draft | Done, not frozen | [Folder](P02_qct_vlm_complementarity/README.md) |
| S05 Shared rules, faculty note | Done, **not sent** | [Validation and cohorts](02_shared_validation_and_cohort_separation.md), [readers](01_shared_reader_reference_plan.md), [note](03_faculty_discussion_note.md) |
| S06 Records and checkpoint | Done | This file; project records updated |

## 3. Literature: what was read

| Level | Sources |
|---|---|
| Full text | S06, S07, S11, S35, S40 |
| Open preprint page, relevant parts, table values checked | S34 |
| Automatic extraction, **not** checked line by line | S43, S44 |
| Read in an earlier round | S04, S32, definitions of S02 |
| Abstract and bibliographic data only | All others |
| Full text not reachable | S01, S10, S33 |

## 4. Observed facts, conclusions and hypotheses

**Observed earlier, cited from released summaries (no new results)**
- C minus A: median −0.009 points in 33 development scans.
- Exclusion changed the sharp–soft gap by a median of +0.29 points (95 % interval 0.21 to 0.42) in 45 of 60 pairs.
- Adding LAA-950 to COLIPRI: +0.007 AUROC (−0.012 to 0.046) against report labels, 278 patients, 32 positive.

**Conclusions from the search and from arithmetic**
- With 5–6 % of the lung excluded and no low voxel removed, only scans between about 4.7 and 5 % can cross 5 % upward.
- The suggested P01 precision (half-width 0.35 points) is too wide near 5 %, because the largest possible increase there is about 0.3 points.
- 80–100 positive patients are probably too few for P02 to show a gain of 0.05 in AUROC.

**Hypotheses, not tested**
- Most of the C minus A change follows the simple prediction *A ÷ (1 − f)*.
- A VLM score adds evidence in patients with visible disease and low LAA-950.

## 5. Contradictions and negative evidence

1. Our +0.29 result speaks **against** the idea that exclusion reduces the kernel effect.
2. The gain of the combination over COLIPRI alone was not shown. Its interval is also affected by copies of one patient in several folds.
3. In S34, against radiologist labels, COLIPRI reached 0.711 and CT-CLIP 0.545. Our values on report labels were 0.827 and 0.751. The populations differ, but the direction is a warning.
4. In S34, other models scored higher than COLIPRI. Its place as leading candidate must be checked again before a freeze.
5. The only published LAA-plus-image combination for emphysema that we found (S40) defines its label from LAA. It is not evidence for P02.
6. An early search result suggested that S07 had tested vessel exclusion. The full text did not support this; it is recorded as a correction.
7. The handoff illustration for P02 (80–100 positives) and the earlier concept [50](../emphysema/50_clinical_validation_concept.md) (150–250) disagree. Both are shown; the lead decides.

## 6. Overlaps, and claims that still need checking

| Claim | State |
|---|---|
| No study isolates C minus A for LAA-950 | Search result only. Needs a second screener and full text of S10, S13 and S20 |
| No study combines a VLM with QCT against blinded physicians | Search result only. S34 and the unread preprints must be read in full |
| COPDGene releases both reconstructions | **Not verified** |
| COPDGene was not used to train CT-CLIP or COLIPRI | **Unknown.** Not reported in what we read |
| Visual grades of COPDGene can be obtained | **Not verified** |

Overlap between the studies: masks, checks, readers, perhaps patients. Rules: [02](02_shared_validation_and_cohort_separation.md) §4. P01 selects by LAA-950, so its patients are unsuitable for the P02 test.

## 7. Feasibility and resources

| | P01 | P02 |
|---|---|---|
| Programs | Present, frozen | Scores present; combination would be new work |
| New patients | 120–200, plus 50–100 pairs | 115–180 for feasibility and development, 200–300 test, plus 50–100 pairs |
| Reader hours (assumed 12 minutes per reading, two readers) | about 56 for 140 patients | about 180 for 450 patients |
| Data access | Months, uncertain | Months, uncertain, plus exposure audit |
| Computing | One graphics card for new masks | Same, plus model runs |
| Main risk | Small, predictable effect | No gain; competitor; too few positives |
| Maturity | Higher | Lower |

## 8. Decisions requested

**To freeze P01** ([list](P01_anatomical_exclusion_reconstruction/06_decision_gates.md)): region; important difference; "trace" rule; scar, consolidation and bullae; slice thickness; strata near 5 %; target weights; source and pairs; readers; form of publication.

**To freeze P02, independently** ([list](P02_qct_vlm_complementarity/06_decision_gates.md)): go on at all; smallest relevant gain; "trace" rule; test source with exposure status; number of positives; QCT region; VLM candidate; supervised comparator; readers; overlap with P01.

**Recommended next step:** discuss the [faculty note](03_faculty_discussion_note.md), and do the pending anatomical review. No calculation is needed for either.

## 9. Limits of this round

- One AI-assisted screener; no Embase or Scopus; mostly abstracts.
- Values from earlier work were checked against released documents, not against run files, as the handoff requires.
- Planning numbers rest on hypothetical inputs. No statistician has reviewed them.
- No physician or faculty member has seen or approved these drafts.

## 10. Not done

No new measurement, segmentation, inference, fitting or test on real scans. No access to protected cohorts, institutional or outside data. No download of a dataset or model. No contact, application or message. Engines, viewers, the 4095 HU limit and the reviewer's branch are unchanged. Viewer v1.18 is still a candidate. The 38 anatomical rows and 31 usability items are still open.

## 11. Checks

Links inside `docs/studies/` and all planning numbers were checked with a small local script. Results of the test suite, the privacy audit and the frozen-item check are in [STATUS.md](../../STATUS.md).

## 12. Documents for the next review

1. [Faculty note](03_faculty_discussion_note.md), 2. [P01 novelty](P01_anatomical_exclusion_reconstruction/01_novelty_matrix.md) and [P02 novelty](P02_qct_vlm_complementarity/01_novelty_matrix.md), 3. both protocols and statistical plans, 4. [literature record](00_literature_search_2026-12-27.md).

> **STOP FOR SCIENTIFIC/FACULTY REVIEW — PLANNING ONLY / NO RESEARCH EXECUTION AUTHORIZED.**
