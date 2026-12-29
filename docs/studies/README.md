# Proposed research studies P01 and P02

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Planning only (2026-12-27). No experiment, data access, model run or reader work starts from these documents.

These are plans for two **original research studies**. They are not literature reviews, not finished manuscripts, and not a promise that either study can be published.

| | Study | Main question | Folder |
|---|---|---|---|
| **P01** | Impact of Anatomical Exclusion and CT Reconstruction on Quantitative Emphysema Assessment | How much does LAA-950 change in a patient when segmented airways and vessels are left out, and how much of it comes from mistakes in the masks? | [P01](P01_anatomical_exclusion_reconstruction/README.md) |
| **P02** | Complementary Assessment of Emphysema Using 3D Vision-Language Models and Quantitative Chest CT | Does combining quantitative CT with a 3D vision-language model agree better with physicians than the best single method tested? | [P02](P02_qct_vlm_complementarity/README.md) |

*LAA-950: the percentage of the measured lung at or below −950 HU. QCT: quantitative CT. VLM: vision-language model.*

## Recommendation after the literature search

- **P01: continue to a feasibility stage, with a narrower question.** Leaving out vessels and airways is standard, and a smaller denominator raises a percentage by arithmetic. The open part is how often masks are wrong, what this does to a single patient, and confirmed image pairs. **If the change is small and harmless, write a technical note.**
- **P02: plan only, with a gate; postponing is reasonable.** A preprint of December 2026 is close, a supervised model with public weights exists, and our own data did not show a gain. **Start only with an independent, exposure-checked test source and physician readers.**
- Freeze each study on its own. P01 does not wait for P02.

*Version 0.2 of 2026-12-27 (handoff `bf4d011`, S07–S12). Changes: [checkpoint 91](91_checkpoint_2026-12-27b_studies.md).*

## Documents

| Shared | Content |
|---|---|
| [00 Literature search](00_literature_search_2026-12-27.md) | Queries, 45 numbered sources, access level, what each one leaves open |
| [01 Reader and reference plan](01_shared_reader_reference_plan.md) | Readers, blinding, form content, adjudication |
| [02 Validation and cohort separation](02_shared_validation_and_cohort_separation.md) | Diagrams, shared infrastructure, overlap rules |
| [03 Faculty discussion note](03_faculty_discussion_note.md) | Both studies in plain words, with medical and AI background, ten decisions, likely questions and a word list |
| [04 Literature update](04_literature_update_2026-12-27.md) | S46–S53, exact queries, corrections |
| [05](05_concept_sheet_P01.md) and [06](06_concept_sheet_P02.md) Concept sheets | One page per study |
| [91 Checkpoint, second round](91_checkpoint_2026-12-27b_studies.md) | **Current state and open decisions** |
| [90 Checkpoint, first round](90_checkpoint_2026-12-27_studies.md) | Historical; unchanged |

| Per study | Content |
|---|---|
| `README.md` | Motivation, evidence, limits, feasibility |
| `01_novelty_matrix.md` | What is established, incremental, uncertain or contradicted |
| `02_protocol_DRAFT.md` | Questions, methods, population |
| `03_statistical_analysis_plan_DRAFT.md` | Estimands, tests, sample size |
| `04_experiment_registry.md` | Proposed experiments with start and stop rules |
| `05_dataset_reference_plan.md` | Candidate data and reference |
| `06_decision_gates.md` | Decisions needed before each stage |

## Relation to earlier work

The workstreams R01–R06 ([RESEARCH_TOPICS.md](../../RESEARCH_TOPICS.md)) and questions RQ1–RQ5 of [protocol v0.4](../emphysema/07_experimental_protocol.md) stay as they are. The new identifiers point to them; they do not replace them.

| New question | Short form | Workstream | Original question |
|---|---|---|---|
| P1-RQ1, RQ1b | Change in LAA-950, C minus A: mean and single patient | R02 | none (R02 had no question in v0.4) |
| P1-RQ2 | Crossings of the 5 % reference | R01, R02 | none |
| P1-RQ3 | Does exclusion change the kernel effect? | R02, R03 | QCT side of RQ2 |
| P1-RQ4 | Relation to independent visual assessment | R01, R05 | supports RQ4 |
| P1-RQ5 | Lobes, sides, components (exploratory) | R01, R02 | RQ4 |
| P1-RQ6 | Effect of mask errors | R02, R05 | none |
| P2-RQ1 | Combined model versus best single method | R04 | RQ1 |
| P2-RQ2 | VLM evidence when LAA-950 is low | R04 | RQ1 |
| P2-RQ3 | QCT evidence when the VLM score is low | R04 | RQ1 |
| P2-RQ4 | Stability **and** accuracy across reconstructions | R03, R04 | RQ2 |
| P2-RQ5 | Regions, subtypes, discordant cases (exploratory) | R04, R05 | RQ3, RQ4 |
| Not carried forward | Limits of generative models | R04 | RQ5 (stays with the earlier work) |

R05 (physician assessment) supplies the [shared reader plan](01_shared_reader_reference_plan.md). R06 (student project) can supply the possible 15-case feasibility exercise of P01.

## Existing work and new proposals

**Everything in the left column has been seen already. It can guide the design; it can never serve as independent validation.**

| Existing, exposed development work | Role from now on | New proposed experiment |
|---|---|---|
| 33 scans, Methods A–D, and a separate 5-scan addendum ([10](../parenchyma/10_phase2_existing_mask_evaluation.md), [60](../parenchyma/60_criterion_5pct_results.md)) | Pilot values for planning P01 | P1-E05, P1-E07 on new patients |
| 60 sharp/soft pairs (Cohort B), of which 45 could be used for the exclusion comparison ([33](../emphysema/33_cohortB_results.md), [77](../parenchyma/77_kernel_exclusion_pairs.md)) | Pilot values; no further use | P1-E08 and P2-E8 on new confirmed pairs |
| 100 patients attempted near 5 %, 79 measured ([76](../parenchyma/76_borderline_feasibility.md)) | Shows that this source has few such cases | P1-E05 screening of a new source |
| Same-mask software comparison, DICOM checks, phantom ([67](../parenchyma/67_software_comparison_stage1_results.md), [61](../parenchyma/61_dicom_and_numerical_validation.md), [78](../parenchyma/78_phantom_size_check.md)) | Computational verification only | P1-E06 anatomical validity |
| 278 scans with model scores and report labels ([19](../emphysema/19_statistical_audit.md), [49](../emphysema/49_cv_complementarity_audit.md)) | Exploratory signal | P2-E1 to P2-E6 with physician labels |
| Generative model tests ([PX05–PX08](../prompt_tests/PX07_medgemma_conditioning_RESULT.md)) | Negative evidence | None proposed |
| Cohorts A and C, reserves | **Protected. Not part of either plan** | None proposed |

## Still waiting for people

- 38 anatomical review rows and 31 usability items: **not done**.
- Clinical questions ([75](../parenchyma/75_clinical_questions.md)) and a faculty sponsor: **open**.
- Viewer v1.18 is a proposed candidate. The lead accepted one narrow behavior (D56: no 5 % comparison after a failed technical check). The viewer as a whole is not accepted, frozen or released.
