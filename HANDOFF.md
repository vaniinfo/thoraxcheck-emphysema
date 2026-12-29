# Handoff — ThoraxCheck Emphysema

For the next person or agent who picks up this repository. Read `CLAUDE.md` (rules), then this file,
then `STATUS.md`, `DECISIONS.md` and `NEXT_STEPS.md`.

## What this repository is

The emphysema and quantitative-parenchyma research workstream, taken out of the lung_ct (ThoraxCheck)
repository on 2026-12-25. The extraction was a local copy: lung_ct and its results were not changed,
and lung_ct stays the archive of the historical run outputs. **The migration is complete and accepted (2026-12-26, D16).** Its baseline is the first local commit `f567a73`
(`docs/migration/MIGRATION_REPORT.md` §14). Work from here on is research, not restructuring; the open engineering items are listed in
`STATUS.md` and block nothing locally. The current plan is `docs/parenchyma/59_backlog_and_decisions.md`; it follows the clinical feedback recorded in `49` (proposed criterion now 5 %, not 15 %). Research workstreams R01–R06 are described
in `RESEARCH_TOPICS.md`. They are research questions, not committed publications.

## Where things are

| What | Where |
|---|---|
| Python package (name kept as `lung_ct`, decision D2) | `src/lung_ct/` |
| Scripts (flat, D3) and the component index | `scripts/`, `scripts/INDEX.md` |
| Configs used by the code | `configs/` |
| Local paths (git-ignored) and the safe example | `config/paths.local.toml`, `config/paths.example.toml` |
| Research documents, including negative findings and limitations | `docs/emphysema/`, `docs/parenchyma/`, `docs/manuscript_emphysema/`, `docs/prompt_tests/` |
| Drafts of the proposed studies P01 and P02, literature record of 2026-12-27 | `docs/studies/` |
| Pilot SC2 (other programs draw the lung): feasibility, protocol, results, page | `docs/parenchyma/91`–`94`; code `scripts/sc2_*.py`, `scripts/build_sc2_viewer.py`, `src/lung_ct/qct/segcompare.py`; local run `runs/SC2_independent_segmentation_20261229`. The models run in external environments; paths are given on the command line |
| lung_ct history needed for context (verbatim extracts) | `docs/history/` |
| Migration record (id-masked) | `docs/migration/` |
| Migration and isolation tools | `tools/migration/` |
| Tests (unit, integration, synthetic DICOM, isolation) | `tests/` |

## Setting up on this machine

1. `config/paths.local.toml` already exists. On another machine, copy `config/paths.example.toml` to
   it and fill in the paths.
2. `python scripts/link_external_data.py` creates read-only Windows directory junctions:
   `data/derived`, `data/raw/ct_rate` and the selected `runs/<name>` folders from the lung_ct archive.
   Folders whose names contain "cohortC", and the archive's `runs/test_logs`, are never linked.
3. Environment: this repository's own `.venv/` (Python 3.11.8, approved in DECISIONS D8 / O-1). To create it:
   ```
   python -m venv .venv
   .venv/Scripts/python.exe -m pip install wheel
   .venv/Scripts/python.exe -m pip install --no-build-isolation -e .[test]
   .venv/Scripts/python.exe -m pytest -q
   ```
   Do not set `PYTHONPATH` or `THORAXCHECK_INTERIM_SITE_PACKAGES`; nothing is borrowed from the lung_ct
   environment any more. `tests/isolation/` checks this and all 4 tests must pass.
   VS Code uses this interpreter through `.vscode/settings.json`.
4. To prove a script runs only this repository's code:
   `.venv/Scripts/python.exe tools/migration/run_guarded.py <report.json> scripts/<script>.py <args>`.
   It exits with 3 if any module was loaded from the lung_ct source tree.

5. Case labels, the restricted case-id map and what each experiment needs: `docs/SETUP_AND_DATA_REQUIREMENTS.md`.
   `python scripts/check_setup.py` reports what can run here.

## Frozen items (do not edit; rebuild checks compare hashes)

- QCT engine 1.0.0 (`src/lung_ct/qct/`) and its regression check `scripts/qct_engine_regression.py`.
- Viewer page type v1.15 (`scripts/parenchyma_viewer_assets_v1_15.py`) and its measurement definitions
  (freeze record: archive run `PV9_…/FREEZE_v1.15.json`). Earlier page versions v1.10–v1.14 have their own
  frozen asset files.
- The historical QCT computation in `src/lung_ct/emphysema/densitometry.py` (the 33-scan analysis).
- The blinded physician viewer chain: `scripts/viewer_v8.py` and the builder. The frozen builder
  `build_blinded_viewer.py` is in the restricted local archive. Git has the code-identical successor
  `scripts/build_blinded_viewer_v2s1.py` (`docs/BLINDED_VIEWER_VERSIONS.md`).
- If a rebuild differs, report the difference. Never edit a frozen file to make a comparison pass.

## Two analyses that must stay separate

- **33-scan analysis:** archive run `PQ2_parenchyma_existing_masks_20261225_074000`.
- **5-scan addendum:** archive run `PQ3A_addendum_20261225_144650`, made after the exclusion review
  `PQ3_exclusion_review_20261225_142435`.
Do not pool them in a table or a statistic unless a document states that it is pooled and why.

## Unresolved historical documentation references (not implemented; do not invent them)

Earlier documents refer to these files. None of them is in the lung_ct working tree or anywhere in its Git history (checked 2026-12-25):

| Referenced file | Status |
|---|---|
| `scripts/emphysema_cohortC_eval.py` | missing; Cohort C evaluation is protected and not run |
| `src/lung_ct/parenchyma/dicom_series.py` | missing; the DICOM loader is at `src/lung_ct/ingest/dicom_series.py` (the reference is probably to this file, but that is not confirmed) |
| `src/lung_ct/emphysema/evidence.py` | missing; no implementation found |

## Restrictions (summary; full text in CLAUDE.md)

No Cohort C access; no downloads without approval; no new segmentation, inference, training or experiments
without approval; no CT images, masks or reports sent to any online service; nothing sent to physicians;
the GitHub repository is public (D19), so push only under the standing authorization in `CLAUDE.md` ("Review workflow", D41) or when the lead asks. Before each commit: stage files by name, not with
`git add .`, and run `python scripts/privacy_audit.py` (0 errors). Reader names never go in
repository files.

## Read first after the reviews of 2026-12-26

- **`docs/studies/91_checkpoint_2026-12-27b_studies.md`: planning only; work is paused.** The study plans P01 and P02 are drafts, version 0.2. Quote version 0.2 only: version 0.1 had a wrong formula, a wrong statement on exposure and a conflict on shared patients. `90` in the same folder is history. No entry of their registries may be run without its own approval. Their identifiers (P1-RQ, P1-E, P2-RQ, P2-E, P2-S) are new and do not replace R01–R06, RQ1–RQ5 or EM/PX run names.
- **`docs/parenchyma/90_checkpoint_2026-12-27.md`: viewer v1.18 waits for human review.** Only the rule for failed technical checks is accepted (D56, `90` §4, with known limits: an empty structure mask gives no warning). Then `87`, `85` (corrected wording and open decisions), `80`, `72` and `71`.
- NiBabel clears the scaling in the header of a loaded image. Read `img.dataobj.slope` and `.inter`, or the file header with `scripts/nifti_scaling_provenance.py` (`86`).
- Unused bits in DICOM pixel cells may hold anything. Never judge them (`86`).
- **Documents `73` and `76`–`80` carry amendments at the top. Quote the amended wording.**
- `src/lung_ct/prospective/` holds designs that no engine, viewer or measurement script may import; a test checks this. `configs/high_hu_qc_design_v1.json`, `high_hu_audit_v1.json`, `ct_encoding_design_v2.json` and `nifti_scaling_recheck_v1.json` are closed; a change needs version 2. **The 21 refused scans stay refused.**
- **Viewer v1.18 is the proposed candidate** (`88`). `scripts/build_parenchyma_viewer_v1_18.py` converts finished v1.17 pages and measures nothing; do not edit v1.17. Tests: `scripts/test_parenchyma_v118.py`, `scripts/run_parenchyma_v118_suites.py`. Its 5 % comparison is descriptive: "criterion not applied for interpretation" must stay.
- Viewer v1.17 (`73`) is built by `scripts/build_parenchyma_viewer_v1_17.py` as a list of replacements over v1.16, which is a list over v1.15. Do not edit v1.15 or v1.16. Tests: `scripts/test_parenchyma_v117.py` and `scripts/run_parenchyma_v117_suites.py`.
- `configs/kernel_exclusion_pairs_v1.json`, `borderline_feasibility_v1.json` and `phantom_size_check_v1.json` were run and are closed. **The Cohort B exception (D43) is used up.**
- The phantom is in `<datasets>/tcia_lung_phantom` (127.5 MB, CC BY 3.0, `SOURCE.md` beside it).
- `configs/edge_experiment_v1.json` and `configs/software_comparison_v1.json` were run and are closed. A change needs version 2.
- 3D Slicer and CIP are outside the repository and are never imported by project code. `software_comparison.py run` needs `--tools <folder>`.
- Reviewer tasks arrive in `NEXT_STEPS.md` on the branch `research-validation-handoff`. They do not relax `CLAUDE.md`. The full round, from reading the tasks to the push and the stop for review, is in `CLAUDE.md`, "Review workflow". Never change that branch.

## Read before touching the 5 % criterion

- `docs/parenchyma/55` and `configs/criterion_5pct_analysis_v1.json` are frozen. A change needs version 2 with a reason. The analysis was run once on 2026-12-26 (`docs/parenchyma/60`).
- Viewer v1.15 and engine 1.0.0 still say 15 %. Do not edit them. The 5 % criterion is in v1.16 / engine 1.1.0 (`configs/research_criterion_v1.json`) and, with stricter checks, in v1.17 / engine 1.2.0 (`configs/research_criterion_v2.json`). v1.18 shows it for comparison only (`configs/viewer_reference_display_v1.json`).
- Do not run it on Cohort B (kernel pairs) under this protocol.

## Real DICOM test data

- `<datasets>/idc_dicom_validation` (1.6 GB, public, outside Git). Series identifiers: `local/dicom_plan/inventory_v1.json`.
- Repeat: `scripts/dicom_validation_download.py`, then `scripts/dicom_reference_reader.py`, then `scripts/dicom_validation_compare.py`. The reference reader must never import `lung_ct` or `pydicom`.
- Lossless JPEG needs `pip install -e .[dicom-lossless]`.

## Pending human work

- Anatomical QA: 38 rows PENDING (`docs/parenchyma/45`). Usability checklist: 31 items NOT TESTED (`docs/parenchyma/46`).
  Record answers in `local/human_review/`. The archive copies are part of the v1.15 freeze record and are never written.
- Physician demonstration package (archive run `PD4_…`) is NOT SENT.
