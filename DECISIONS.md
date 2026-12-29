# Decisions register — ThoraxCheck Emphysema

The project lead decides; this file records it. Each entry gives the decision, its date and source, and
what was done. Open items say exactly what is being asked, and what interim state the repository is in
until it is answered. Nothing here is irreversible until it is decided.

## Decided (project lead, 2026-12-25, "Phase 0 Approval and Repository Extraction")

| # | Decision | What was done |
|---|---|---|
| D1 | Destination `<repo>` approved | Local extraction done here |
| D2 | Keep the Python package name `lung_ct` | `src/lung_ct/` copied unchanged; frozen file hashes stay valid |
| D3 | Flat `scripts/` with a component index | `scripts/INDEX.md` groups every script by component |
| D4 | Do not commit scan identifiers or restricted scan-specific references without reviewing their permitted use; do not rely on removing ids before a later push (they stay in Git history); keep the scan-specific mappings in ignored local manifests or approved external archives | 77 files that contain scan ids or reader names are listed in the `D4` block of `.gitignore`. They stay in the working tree for local use and are not committable until reviewed (see O-5) |
| D5 | Only reviewed aggregate results in Git; individual-level results and restricted cohort manifests stay outside | No results copied into the repository. `runs/`, `data/`, `local/` are git-ignored |
| D6 | Reference existing run outputs in place through configurable read-only paths; do not duplicate the 37.1 GB | `config/paths.local.toml` + `scripts/link_external_data.py` (Windows directory junctions; Cohort C runs and `runs/test_logs` are never linked) |
| D7 | Repository stays private; no open-source licence yet; complete the code ownership and third-party licence inventory first | No LICENSE file; `THIRD_PARTY.md` holds the inventory (first version) |

## Decided (project lead, 2026-12-25, "New Repository Session Initialization")

These answer the questions in the two tables below, which are kept as the record of what was asked and
of the interim state at that time.

| # | Decision |
|---|---|
| D8 | Independent `.venv` inside this repository |
| D9 | Preserve the frozen blinded physician viewer, separately |
| D10 | Fresh Git history; the lung_ct history is not imported. The final inventory needs the lead's approval before any commit |
| D11 | The original lung_ct repository stays unchanged |
| O-1 | Install the pinned Python dependencies from PyPI: approved |
| O-2 | Real-DICOM downloads deferred until a specific validation dataset selection is approved |
| O-3 | Aggregate research results are reviewed before they enter Git |
| O-4 | Code licensing deferred until the ownership and third-party licence review |
| O-5 | All 77 held-out files stay excluded from Git pending individual review |
| O-5a | (Final Migration Remediation) The held files are reviewed one by one: ids replaced by labels, originals kept locally. Result: `docs/migration/held_file_review.csv` |
| O-6 | The v1.10–v1.14 rebuild differences are accepted and documented (`docs/migration/MIGRATION_REPORT.md` §8). The frozen builder and archived pages are not modified |

## Decided (project lead, 2026-12-25, "Final Git Approval")

| # | Decision | What was done |
|---|---|---|
| D12 | Extraction, independent environment, privacy remediation and clean clone accepted; first local commit approved after the final checks. No remote, no push | `docs/migration/MIGRATION_REPORT.md` §14 |
| D13 | Limited, non-identifying individual-scan examples may stay in research documents. Not allowed: scan ids, patient-level tables, individual physician responses, restricted report content, identifying mappings, detailed attribute combinations | Documents and configs reviewed; originals in local provenance |
| D14 | Sanitised successor of the frozen blinded viewer builder | `docs/BLINDED_VIEWER_VERSIONS.md` |
| D15 | No open-source licence; CT-CLIP provenance reviewed before the commit; no remote distribution until licensing is resolved | `THIRD_PARTY.md` section 5 |

## Decided (project lead, 2026-12-26, "Transition from Migration to Research")

| # | Decision | What was done |
|---|---|---|
| D16 | Migration accepted and complete; baseline `f567a73`. No further restructuring. All emphysema work continues here | `STATUS.md`, `HANDOFF.md` |
| D17 | GitHub setup, licensing, a pinned NiiVue file and manual cleanup are separate engineering items and do not block local research | listed in `STATUS.md` |
| D18 | R01–R05 stay distinct workstreams; the project is not only a VLM comparison | `RESEARCH_TOPICS.md` |
| D19 | The repository may be public; commit and push to `github.com/vaniinfo/thoraxcheck-emphysema` approved. Replaces the private-only and no-distribution parts of D7, D12 and D15. No general licence has been chosen (O-4 stays open) | CT-CLIP notice in `README.md`; `THIRD_PARTY.md` section 5; privacy audit of the files and of the first commit |

## Recorded from the project lead's instruction of 2026-12-26 ("Clinical Feedback, Quantification Validation and PACS Research Readiness")

| # | Decision | What was done |
|---|---|---|
| D20 | Proposed research criterion is now whole-lung LAA-950 of 5 %, from the clinical lead's feedback. The 15 % value stays as history. Neither is validated; no scan is called normal or abnormal from it | `docs/parenchyma/49`, `55` |
| D21 | The 5 % analysis is designed and frozen before it is run | `configs/criterion_5pct_analysis_v1.json`; run later the same day (D25) |
| D22 | DICOM loader corrections continue within their approval | two gaps corrected, 14 synthetic tests; no real files |
| D23 | PACS work is an architecture proposal only; no connection, no patient records | `docs/parenchyma/58` |
| D24 | Viewer v1.15 and engine 1.0.0 stay frozen, although their text still names 15 % | no change |

## Recorded from the project lead's instruction of 2026-12-26 ("Phase 2: Quantitative Validation Execution")

| # | Decision | What was done |
|---|---|---|
| D25 | Run the frozen 5 % analysis, 33 and 5 scans kept apart | `docs/parenchyma/60` |
| D26 | Download the 20 public DICOM series and validate the loader | `docs/parenchyma/61`; data outside Git |
| D27 | A pinned lossless decoder may be added; no lossy measurement | python-gdcm 3.2.6, optional extra `dicom-lossless` |
| D28 | The next viewer and the lung-edge experiment are specified only | `docs/parenchyma/62`, `64` |
| D29 | The 1.2-point value of Kirby 2020 is not our tolerance | `docs/parenchyma/63` |
| D30 | Local commits as vaniinfo; no push | see `git log` |

## Recorded from the reviewer hand-off of 2026-12-26 (branch `research-validation-handoff`, commit `deae2cb`)

D31 and D33 were also confirmed by the project lead directly in the working session, because `CLAUDE.md` requires it.

| # | Decision | What was done |
|---|---|---|
| D31 | Build viewer v1.16 with engine 1.1.0. v1.15 and engine 1.0.0 stay frozen | candidate; human QA pending; `docs/parenchyma/65` |
| D32 | Lung-edge experiment, stage 1, synthetic only. **No erosion is adopted if the targeted method fails** | it failed 2 of 5 criteria; nothing adopted; `66` |
| D33 | Install 3D Slicer and CIP on D:, outside Git; compare on at most 10 development scans with existing masks | 14 of 14 cases as expected; `67` |
| D34 | Scans near 5 %: protocol only | `69` |
| D35 | QIBA / Kirby benchmark: discovery only, no registration or download | `70` |
| D36 | Review amendments; dated records are kept | `71` |
| D37 | PACS roadmap extended, on paper only | `58` §11 |
| D38 | GE scans with untagged padding stay refused; no general option | `68` |
| D39 | Local commits for approved work; no push without explicit approval | `git log`; replaced by D40 and D41 |

## Recorded from the project lead's instructions of 2026-12-26 (publication and review workflow)

| # | Decision | What was done |
|---|---|---|
| D40 | Push the eight local commits (`cd96b52` to `c1d505e`) to public `main` after privacy, licensing, regression and currency checks | all checks passed; pushed together with the commit that records D41 |
| D41 | Permanent review workflow, with standing authorization to commit and push approved deliverables when all checks pass. Exclusions are listed in the rule | `CLAUDE.md`, "Review workflow and standing push authorization" |

## Recorded from the reviewer hand-off of 2026-12-26 (branch `research-validation-handoff`, commit `1173c90`, tasks P01–P08)

D42 to D45 were also confirmed by the project lead directly in the working session, because `CLAUDE.md` requires it.

| # | Decision | What was done |
|---|---|---|
| D42 | Build a new candidate viewer and engine version after v1.16 / 1.1.0 with stricter acquisition checks. All earlier versions stay unchanged; no freeze, no distribution | `docs/parenchyma/73` |
| D43 | **Single exception for Cohort B:** one new exploratory analysis of the 60 existing pairs, Methods A–D, saved CTs and masks only. No reports, labels, downloads or new segmentation. All other protection stays | design frozen first: `configs/kernel_exclusion_pairs_v1.json`; `docs/parenchyma/77` |
| D44 | Download one public phantom series if licence and exact reference sizes are confirmed first | `docs/parenchyma/78` |
| D45 | Group-level results of P04, P05 and P06 may be published after all checks. No value for a single patient | totals, medians and intervals only, in `docs/parenchyma/76`–`78` |
| D46 | Human-review material, clinical question list, existing-data audit and inquiry drafts. Nothing is sent | `docs/parenchyma/74`, `75`, `76`, `79` |

## Recorded from the reviewer hand-off of 2026-12-26 (branch `research-validation-handoff`, commit `a662c75`, tasks Q01–Q06)

| # | Decision | What was done |
|---|---|---|
| D47 | Third round approved, tasks Q01–Q06 only: design of a check for very high HU with synthetic tests, audit of the 21 refused scans, meeting material, faculty and access drafts, corrected wording, publication under D41. No production rule, no rescoring, nothing sent | `docs/parenchyma/81`–`85` |
| D48 | Totals of the audit may be published: numbers of scans per class and medians only. No minimum, maximum or other value of a single scan. Confirmed by the project lead in the working session | `docs/parenchyma/82` |
| D49 | Correct the wording of the last round by dated amendments; keep the original text and all numbers | `docs/parenchyma/73`, `76`–`80`, claim registry C38, C39, C43, C44 |

## Recorded from the reviewer hand-off of 2026-12-26 (branch `research-validation-handoff`, commit `27ae265`, tasks R01–R04)

| # | Decision | What was done |
|---|---|---|
| D50 | Correction round only: successor to the prospective bit rule, check of NIfTI scaling with a header-only recheck of the same 21 scans, corrections, publication under D41 | `docs/parenchyma/86`, `87` |
| D51 | **Then pause.** No further research work until people have reviewed and the lead gives a new authorization | `docs/parenchyma/87` §6 |

## Recorded from the reviewer hand-off of 2026-12-27 (branch `research-validation-handoff`, commit `8bb4cf3`, tasks V01–V03)

| # | Decision | What was done |
|---|---|---|
| D52 | Display-only viewer v1.18: show the 5 % research reference for every valid whole-lung measurement, Methods A–D, also with incomplete or unsuitable scan information, always marked "for comparison only". Replaces, for this display, the rule of D49 that the value is never used with incomplete scan information. The acquisition check, engines, measurements and earlier viewers stay unchanged. Proposed candidate: no freeze, no distribution. Confirmed by the project lead in the working session | `docs/parenchyma/88`, `89` |
| D53 | **Pause again.** No further features or research work without a new authorization. The header recheck of the 584 files (`86` §4) is not authorized | `docs/parenchyma/90` |

## Recorded from the reviewer hand-off of 2026-12-27 (branch `research-validation-handoff`, commit `470fb46`, tasks S01–S06)

| # | Decision | What was done |
|---|---|---|
| D54 | **Plan two separate studies, documents and literature check only.** P01: lung region and reconstruction. P02: quantitative CT plus a 3D vision-language model. This approves the planning, not the experiments, any data access or any clinical use | `docs/studies/`: drafts, not frozen and not registered. New identifiers are mapped to R01–R06 and RQ1–RQ5, which stay |
| D55 | **Stop for scientific and faculty review.** Each study is frozen separately. Every experiment needs a later approval. Viewer v1.18 stays a proposed candidate | `docs/studies/90_checkpoint_2026-12-27_studies.md` §8 |

## Recorded from the reviewer hand-off of 2026-12-27 (branch `research-validation-handoff`, commit `bf4d011`, tasks S07–S12)

| # | Decision | What was done |
|---|---|---|
| D56 | **Viewer v1.18, one behavior accepted as built:** no comparison with the 5 % research reference after a failed critical technical check. No replacement by zero; a refusal is never overridden. Incomplete or unsuitable scan information alone keeps the comparison "for comparison only". **This accepts nothing else:** v1.18 stays a candidate, not frozen, not released, not sent | Record only, no code or page changed. Situations and limits of the implementation: `docs/parenchyma/90` §4 |
| D57 | **Revise the drafts of P01 and P02 (version 0.2) and stop again.** Planning only. No faculty decision is approved by this, and no experiment, model use, data access or contact | `docs/studies/91_checkpoint_2026-12-27b_studies.md` |

## Recorded from the reviewer hand-off of 2026-12-29 (branch `research-validation-handoff`, commit `62221ef`, tasks SC2-01 to SC2-07)

| # | Decision | What was done |
|---|---|---|
| D58 | **One pilot with other lung segmentation programs** on the ten scans of SC1, with a protocol frozen before the first run. The lead approved in the working session the download of LungMask 0.2.22, its R231 weights (124 MB) and helper packages to drive D | `docs/parenchyma/91`, `92`; configuration `independent_segmentation_v1` |
| D59 | The lead approved in the working session the publication of the **group results** (medians, quartiles, counts). Values of single scans, extremes, means, codes and images stay local | `docs/parenchyma/93` |
| D60 | **Stop again after the pilot.** No 33 scans, no start of P01 or P02, no change of v1.18 or of a measurement method. The comparison page is a proposal for the study team only | `docs/parenchyma/93` §9, `94` |

Requested now: the decisions in `docs/parenchyma/93` §9.

Requested first since 2026-12-27: the decisions in checkpoint `docs/studies/91` §7 (it replaces `90` §8). The earlier requests below stay open.

Decisions now requested: `docs/parenchyma/87_checkpoint_2026-12-26d.md` §4 and §6, then `85` §8 (without number 6), `72` §9 and `docs/parenchyma/59_backlog_and_decisions.md` §3–4 (replaces `48` §7 where they overlap).

## Outstanding — questions as asked (answered above)

| # | Exact question | Recommendation (Phase 0) | Interim state now (reversible) |
|---|---|---|---|
| D8 | May the new core virtual environment live on D: inside the repository folder (`.venv/`, git-ignored)? | yes | A `.venv/` was created there (Python 3.11.8, standard library only). It can be deleted without loss |
| D9 | Include the blinded physician viewer (RS01 general-findings chain: `build_blinded_viewer.py`, `viewer_v8.py` and helpers) in this repository as a separate frozen component? | include, frozen, separate | The files were copied (hashes equal the recorded ones) and are listed under "Frozen blinded viewer chain" in `scripts/INDEX.md`. Removing them is a file delete; nothing depends on them outside that chain |
| D10 | Git history: start a fresh repository with a provenance manifest (source path + sha256 for every copied file), or try to extract lung_ct history? | fresh + provenance manifest | **No `git init` has been run.** The provenance manifest exists locally (`local/migration/copy_outcomes*.csv`) and an id-masked copy is in `docs/migration/` |
| D11 | What happens to lung_ct afterwards: leave it unchanged, with only a STATUS line pointing to this repository? | leave it as it is; one STATUS line, with approval | **lung_ct has not been changed.** No STATUS line was added |

## Raised during the extraction — questions as asked (answered above)

| # | Exact question | Why it is needed |
|---|---|---|
| O-1 | Approve a PyPI download into this repository's `.venv`: numpy 2.4.6, scipy 1.17.1, nibabel 5.4.2, SimpleITK 2.5.7, pydicom 3.0.2, scikit-image 0.26.0, pandas 3.1.1, matplotlib 3.11.2, pillow 13.0.0, pytest 9.2.0, plus `wheel` (needed for the editable install with setuptools 65). The browser tests need no package: they drive the installed Microsoft Edge through the standard library (`scripts/test_canvas_viewer.py`) | Until then, third-party packages are borrowed read-only from the lung_ct environment through `PYTHONPATH` (an interim, documented arrangement). `tests/isolation/test_no_borrowed_third_party_packages` fails on purpose while this lasts |
| O-2 | Approve the dataset selection for real-DICOM validation (local LIDC data, which is PAUSED; or a download of about 15 public series, doc `docs/parenchyma/36`) | DICOM loader has only synthetic tests. No download made |
| O-3 | Which aggregate, id-free results may enter `results/` (D5 list) | `results/` not created |
| O-4 | Licence for the repository code when D7 is revisited | Inventory first (`THIRD_PARTY.md`; open item: provenance of the CT-CLIP model-loading code) |
| O-6 | Earlier viewer versions v1.10–v1.14 no longer rebuild byte-identically (with this builder or with lung_ct's): the shared builder now wraps toolbar labels in `<span class="lng">` (added with v1.15). Should the builder keep the earlier toolbar text per version? The builder is frozen (v1.15 freeze record), so this needs your decision. Alternative: record the gap and leave everything unchanged | The archived historical pages are unchanged and stay the reference; after unwrapping the spans, the rebuilds are byte-identical (`docs/migration/MIGRATION_REPORT.md` §8). v1.15 rebuilds are byte-identical |
| O-5 | Review of the 77 D4-listed files (68 initially + 9 supplement configs): for each, keep out of Git permanently, keep only in an approved external archive, or make a research-code copy | They cannot be in the first commit until reviewed |

## Rules that are not decisions (carried from lung_ct)

Frozen items stay frozen: QCT engine 1.0.0, viewer page type v1.15 and its measurement definitions
(no features unless an actual human usability test finds a problem), earlier viewer versions v1.10–v1.14,
the blinded viewer. Human QA (38 anatomical rows) and usability (31 items) stay PENDING until real
review. The whole-lung LAA-950 criterion (15 % until 2026-12-26, now 5 %, D20) is a proposed research criterion only.
