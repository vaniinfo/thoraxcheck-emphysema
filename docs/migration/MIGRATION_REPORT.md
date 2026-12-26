# Migration report — lung_ct → thoraxcheck-emphysema (local extraction, 2026-12-25)

Record of the extraction approved by the project lead on 2026-12-25 ("Phase 0 Approval and Repository
Extraction"; decisions D1–D7). Numbers are taken from the run artifacts named in each section.
Patient-level files and paths stay in the git-ignored `local/` folder. This report has no scan
identifiers and no reader names.

## 1. Location and structure

`<repo>` (the folder existed and was empty before the
extraction). It is not a Git repository yet (D10 open).

| Folder | Content | In Git (once D10 allows) |
|---|---|---|
| `src/lung_ct/` | package, name unchanged (D2) | yes, except files in the D4 block |
| `scripts/` + `scripts/INDEX.md` | flat scripts, component index (D3) | yes, except D4 block |
| `configs/` | configs read by the code | yes, except D4 block |
| `config/` | `paths.example.toml` (safe), `paths.local.toml` (ignored), `reader_name_hashes.local.txt` (ignored) | example only |
| `docs/` | research docs, `history/` extracts, `migration/` | yes, except D4 block |
| `tests/` | unit, integration, synthetic DICOM, isolation | yes, except D4 block |
| `tools/migration/` | copy, isolation, guarded runner, snapshot, run comparison | yes |
| `data/`, `runs/` | read-only junctions into the lung_ct archive + new outputs | no (ignored) |
| `local/` | migration logs, validation outputs, privacy report, rebuilt pages | no (ignored) |
| `.venv/` | Python 3.11.8 | no (ignored) |

## 2. Copy outcomes (`docs/migration/migration_outcomes.csv`, id-masked; full version `local/migration/`)

| Outcome | Files |
|---|---|
| Copied from the working tree, sha256 identical to the Phase 0 manifest | 372 |
| Copied as a supplement (configs read by copied code, missed by the Phase 0 static scan because their paths are built from parts), sha256-verified | 17 |
| Changed in lung_ct after the Phase 0 manifest | 0 among the copied files (only lung_ct `docs/STATUS.md` changed, and it was not copied) |
| Not copied | 224 rows (see below) |

Not copied, with the reason:

| Reason | Rows |
|---|---|
| Run outputs: referenced in place (D6); aggregate texts are candidates for `results/` after O-3 | 93 + 1 |
| Run outputs with scan ids, study-team files or per-scan results (D4/D5) | 72 |
| HTML pages with embedded CT pixels | 30 |
| Images, volumes, archives | 4 |
| Environments (D8: a new venv is created instead) | 7 |
| Unrelated workstreams (airway, pleural / RS01 apart from the blinded-viewer chain, thymus, LIDC, hiatal hernia, dense lung, COVID baseline, reporting, `Claude outputs/`) | 7 |
| Data and models referenced through configured paths (CT-RATE raw, derived masks, model weights) | 4 |
| Credential (HF token file) | 1 |
| Replaced by adapted or new files (STATUS → `docs/history/lung_ct_STATUS_extract.md`, pyproject, setup text, framework page) | 4 |
| Superseded historical run preserved in place | 1 |

Re-check at the end of validation: all 389 lung_ct source files that were copied still have the
recorded hash. lung_ct HEAD is still `a6addd8`, and nothing was staged there.

## 3. Adapted files

- 13 scripts read the CT-RATE / PatchChestCT dataset roots from `config/paths.local.toml` instead of a
  hard-coded `<datasets>/...` path. Two lines were inserted after the imports; docstrings, comments
  and line endings were kept. The scripts: cohortC_exposure_audit, emphysema_audit, emphysema_clip_scores,
  emphysema_cohort, emphysema_cohortB_manifest, emphysema_d3, emphysema_lvlm_phase3, emphysema_pilot_pack,
  emphysema_pilot_pack_v2, emphysema_preproc_experiments, emphysema_recon_robustness, model_input_windows,
  parenchyma_hu_cast_audit. The 14th hard-coded path in the Phase 0 count is a comment in
  `segment_totalseg.py`, left unchanged.
- No frozen file was modified. All 22 files in the v1.15 freeze record have the recorded hashes.
  `build_blinded_viewer.py` (aef0b0c5…) and `viewer_v8.py` (f41a2761…) are unchanged.

New files: `scripts/_paths.py`, `scripts/link_external_data.py`, `scripts/privacy_audit.py`,
`tools/migration/*`, `tests/isolation/test_isolation.py`, `config/paths.example.toml`, `pyproject.toml`,
`.gitignore`, README, CLAUDE, STATUS, HANDOFF, NEXT_STEPS, RESEARCH_TOPICS, DECISIONS, THIRD_PARTY,
`scripts/INDEX.md`, this report.

## 4. Data access (read-only, D6)

`scripts/link_external_data.py` makes Windows directory junctions from `config/paths.local.toml`:
- `data/derived` and `data/raw/ct_rate`;
- 252 run folders, chosen by name pattern (EM, PQ, PV, PD, QD, PX04–08, PT01–02, P3_colipri, P1_qc).
- **Never linked:** 1 Cohort C run folder and the archive's `runs/test_logs` (it holds the Cohort C
  pool list).
- The `P1_qc_` pattern was added during validation. The addendum reads the QC run manifests, and
  without them one scan was wrongly excluded. That first addendum attempt is kept apart, labelled invalid.

**Read-only proof** (`tools/migration/archive_snapshot.py`, size + modification time of every file in
the linked archive folders, before vs after all validation):
- 0 files changed, 0 removed.
- 210 files were added to the snapshot. All of them belong to the QC run folders linked after the first
  snapshot (pre-existing files, newest dated 2026-12-22). They are a change of scope, not a write.

## 5. Environment and isolation

- `.venv`: Python 3.11.8 from the system install (pip 24.0, setuptools 65.5.0). The lung_ct `.venv`
  was not copied.
- This repository's source is on the path through `.venv/Lib/site-packages/thoraxcheck_emphysema_src.pth`.
  The editable install (`pip install -e .`) needs the `wheel` package, which requires a download
  (DECISIONS O-1).
- **Interim:** third-party packages (numpy 2.4.6, scipy 1.17.1, nibabel 5.4.2, SimpleITK 2.5.7,
  pydicom 3.0.2, scikit-image 0.26.0, pandas 3.1.1, matplotlib 3.11.2, pillow 13.0.0, pytest 9.2.0)
  are borrowed read-only from the lung_ct environment through `PYTHONPATH`. PYTHONPATH does not
  process `.pth` files, so lung_ct's editable link to its own source is never activated.
- **Permitted vs prohibited external paths:**
  - permitted: data and run outputs through the junctions, and (interim) third-party packages;
  - prohibited: any module from the lung_ct source tree (`src/`, `scripts/`).
  `tools/migration/isolation.py` classifies every loaded module by its real path.
  `tools/migration/run_guarded.py` exits with an error if a prohibited module loads.
- **Isolation test results** (`tests/isolation/`):
  - 3 of 4 pass: no lung_ct source on any path, no editable install or `.pth` pointing to lung_ct;
    every `lung_ct` module loads from this repository; viewer and QCT code import from this repository.
  - The 4th (`no borrowed third-party packages`) fails on purpose while the interim arrangement lasts.
- **Guarded runs:** QCT regression, addendum, 10 viewer rebuilds and the browser suites all had
  0 violations and 0 path problems.
  - The guard inspects the main process. Worker processes start from the same interpreter and paths,
    but were not inspected separately.

## 6. Tests

`pytest` with the interim environment: **372 passed, 1 failed**. The failure is the intended isolation
test above. Included: unit, integration and the synthetic DICOM tests (loader, padding safeguards).
Real DICOM data was not used (O-2).

## 7. Measurement reproduction (from this repository, into new run folders)

| Check | Result |
|---|---|
| 33-scan analysis: `scripts/qct_engine_regression.py` (QCT engine 1.0.0 vs the 33-scan reference run) | 33 / 33 scans with 0 differences; 16,764 fields compared; deterministic. Compared with the archived regression run: 66 of 67 files byte-identical; `regression.json` identical apart from start / finish times and durations |
| 5-scan addendum: `scripts/parenchyma_phase3_addendum.py` with the archived exclusion review | 5 / 5 scans measured. Compared with the archived addendum run: 5 case files and the exclusion audit byte-identical; 5 code tables array-identical; the summary and the run manifest identical apart from durations, timestamps and the run folder name. The study-team inputs file differs only in the CT path (same file, now read through the junction) |

The 33-scan analysis and the 5-scan addendum were run and compared separately. They were not pooled.

## 8. Viewer rebuilds

| Page version | Pages rebuilt from this repository | Result |
|---|---|---|
| v1.15 (frozen) | 5 clinical pages (PQ-05, PQ-21, PQ-71, PQ-52, PQ-74) | **5 / 5 byte-identical** to the archived v1.15 pages; the 3 pages in the demonstration package are also identical (PQ-74 sha256 5f6237cafe7a…, as in the freeze record) |
| v1.10, v1.11, v1.12, v1.13, v1.14 | PQ-05 clinical, one per version | **not byte-identical**: 25 bytes (v1.10–v1.12) or 50 bytes (v1.13–v1.14) longer. After removing the `<span class="lng">…</span>` wrappers (1 or 2 per page), each rebuilt page is byte-identical to its archived page, CT data included |

Cause of the v1.10–v1.14 difference: the toolbar HTML for every version lives in the shared builder
(`scripts/build_parenchyma_viewer.py`, constants `TB_V110`, `TB_V111`, …), not in the frozen per-version
asset files. During the v1.15 layout work, `<span class="lng">` wrappers (labels hidden on narrow
screens) were added to those shared constants. The builder here is byte-identical to the lung_ct
working file (freeze-record hash b562…), so lung_ct would produce the same pages today.
- This is a **pre-existing** reproducibility gap. The migration did not cause it.
- The archived historical pages are unchanged.
- Nothing was edited to make the comparison pass.
- A fix (keeping the earlier toolbar text per version) would change the builder, which is frozen.
  It needs the lead's decision (DECISIONS O-6).

## 9. Browser regression tests

The suites ran on the v1.15 pages rebuilt from this repository, in headless Microsoft Edge, through the
guarded runner (0 violations in every suite). Logs are in `local/validation/browser/`; the ROI,
projection, display and regression suites write into this repository's own `runs/` (git-ignored).

| Suite | Pages | Result | Archived v1.15 run |
|---|---|---|---|
| v1.15 controls, all parts (`test_parenchyma_v115.py`) | PQ-74, PQ-05 | 113 / 113 passed on each | 113 / 113 on the same pages |
| ROI (`test_parenchyma_roi.py`), synthetic + real pages | PQ-05, PQ-52 | 38 / 38 | 68 / 68 (more pages; same checks per page) |
| Projections MIP / MinIP (`test_parenchyma_projection.py`) | PQ-05, PQ-52 | 25 / 25 | 75 / 75 (more pages) |
| Independent region recomputation (`test_parenchyma_regions.py`) | 5 clinical pages | 5 / 5 pages agree (640 values each, 0 differences) | 5 / 5 |
| Display (`test_parenchyma_viewer_display.py`) | PQ-05 | 26 / 26 | 26 / 26 |
| Viewer regression (`test_parenchyma_viewer.py`) | PQ-21 | 38 / 38 | 38 / 38 |

These are technical checks. They are not the human usability test, which stays NOT TESTED (31 items).

The frozen blinded viewer (D9): the source files are unchanged (hashes in §3). Its pages contain CT
images and were not rebuilt; rebuilding them is not needed to preserve the files.

## 10. Privacy and licensing audit

`scripts/privacy_audit.py` checks every file that would be a commit candidate (git-ignore rules applied):
- scan ids in content and file names;
- study-team / local-only paths;
- image, volume and archive extensions;
- files over 2 MB; gzip, DICOM and NIfTI signatures; embedded base64 image data;
- e-mail addresses, HF tokens, private keys;
- reader names (compared as hashes; the names themselves are not stored in the repository).

Latest result: **0 errors** (336 candidate files). The 35 warnings are absolute local paths in documents and docstrings; no
paths to patient files. **77 files** are held in the D4 block of `.gitignore`:
- 68 found initially;
- 9 configs among the 17 supplement configs;
- each contains scan ids or reader names.
They stay usable locally and wait for review (O-5). HTML pages, NIfTI, PNG and archives are ignored by
extension.

Licensing: see `THIRD_PARTY.md`. No vendored third-party code was found. One item needs review: the
provenance of the CT-CLIP model-loading code. lung_ct has no licence, and no licence was added here (D7).

## 11. Proposed initial commit (after D10 and O-5)

Every file the privacy audit lists as a candidate at the time of staging (currently 336 files, 0 errors, 35 absolute-path warnings;
see `local/privacy_audit/report.json`). The 77 D4-listed files
are excluded until reviewed. Before staging, re-run `python scripts/privacy_audit.py`; it must report
0 errors.

## 12. Acceptance with the independent environment (2026-12-25, supersedes the interim parts of §5, §6, §10, §11)

- **Environment:** the pinned packages were installed from PyPI into this repository's `.venv`; `pip check` is clean.
  This repository is installed editable from its own `src/`. Nothing is borrowed; `PYTHONPATH` is not used.
- **pytest:** 373 passed, 0 failed, including 4 / 4 isolation tests.
- **QCT regression:** 33 / 33 scans with 0 differences, 16,764 fields. Against the archived regression run: 66 of 67
  files byte-identical, the last one with identical values and different timing metadata.
- **Viewer v1.15:** 5 / 5 pages byte-identical to the archive. The browser suites (§9) were not rerun, because the
  pages they tested are byte-identical. The five-scan addendum was not rerun; the §7 evidence stands.
- **Frozen files:** 22 / 22 hashes of the freeze record; both blinded-viewer files unchanged.

**Corrections to this report**
- §6 says that the synthetic DICOM tests were included. They were not: `tests/test_dicom_series.py` was never copied.
  Run against this repository's code from `local/`, it passes 25 / 25. `test_emphysema_quant.py` (18 / 18) and
  `test_v3_14.py` (13 / 13) also cover code that is here and were not copied. Adding the three awaits approval.
- §10 reports 0 privacy errors. The audit only matches full scan ids that stand alone. It misses patient-level ids and
  ids inside longer names. A stricter scan finds them in 24 candidate files, including `migration_outcomes.csv`,
  which is therefore not fully id-masked.
- A local Git commit was made before the final inventory was approved. It contains those files. It was not pushed.

## 13. Privacy remediation (2026-12-25; supersedes §10, §11 and the open points of §12)

- **Git history reset.** The only commit (856a012, local, never pushed) was removed because 24 of its files contained dataset
  ids. Checked first: own `.git`, one commit, no remote, worktree, submodule or stash; the GitHub repository was empty.
  The working files were byte-identical before and after.
- **Case labels.** Scan ids in documents, configs and scripts were replaced by labels; the map is local and restricted.
  All 22 changed configs and all 11 relocated code constants resolve back to the exact original values.
- **Review of 102 files:** the 77 held, the 24 found later (no overlap), and one more that named patients only by bare
  number. 98 are included and 4 stay out: `held_file_review.csv`.
- **Individual-scan rows** in nine result documents are marked as withheld (D5). Conclusions, aggregate results and
  limitations were not changed. Originals of every edited file, with sha256, are in local provenance.
- **Machine paths** in documents and comments became `<archive>`, `<datasets>` and `<repo>`. Two verbatim rule files keep a generic one.
- **Audit** rewritten with several detection methods and redacted output, and tested (`tests/test_privacy_audit.py`). It finds
  all 102 originals. A separate scanner that shares no code with it found no remaining id. Limit: a bare patient
  number can only be recognised with the local map.
- **Tests:** the three missing files were migrated (56 tests). `test_emphysema_quant.py` changed only in names and docstrings.
- **Clean clone** with only the candidate files and a new environment: installs from the documented steps; every script
  imports; the tests pass, with two skips for held or local data; synthetic v1.15 pages build and pass in Edge.
- **Frozen items:** 22 / 22 freeze-record hashes; both blinded viewer files unchanged.

## 14. Final checks before the first commit (2026-12-25, "Final Git Approval"; supersedes the open points of §13)

- **Individual-scan findings.** A second review of documents and configs removed or generalised what §13 had left:
  - scan-level report labels, individual reader grades, one quoted report finding, acquisition and dose combinations, and
    the remaining single-scan measurement tables;
  - a column of source CT hashes in the pilot page manifest, which could have been matched to the public dataset files.
  Failure modes, method examples and conclusions stay. Only explanatory text changed in the configs, no rule or threshold.
  The versions before this review are in `local/provenance/before_final_review_20261225/`.
- **Public COVID CT case names** were removed from three files; they were not needed.
- **Relocated text.** The demonstration roles and one historical reader statement are now in the restricted local map. They
  resolve to the original values. A manifest key that the §13 edit had changed slightly (`emphysema_pilot_pack_v2.py`) is
  corrected.
- **Blinded viewer builder:** sanitised successor included, pages identical (`docs/BLINDED_VIEWER_VERSIONS.md`).
- **CT-CLIP provenance:** reviewed, attribution added (`THIRD_PARTY.md` section 5).
- **Line endings:** `.gitattributes` stops Git from converting them, so the frozen hashes also hold in a clone.
- **Inventory:** 423 files: the 419 of §13, the successor builder, its test, its version record and `.gitattributes`.
- **Audit of the staged contents:** 0 errors, 2 warnings (a generic drive path in two verbatim rule files). The independent
  scanner found no identifier. No credentials, embedded images, binary content or ignored files.
- **Tests:** 485 passed in the repository. In a clean copy of the staged files with a new environment: 483 passed, 2 skipped
  (local data; frozen original), 120 / 120 scripts import, synthetic v1.15 pages pass in Edge (ROI 8 / 8, projections 5 / 5).
- **Frozen items:** 22 / 22 freeze-record hashes; both blinded viewer originals unchanged. lung_ct sources not written.
- **Not rerun:** the 33-scan regression and the v1.15 page rebuilds (§12, §13). No file they use was changed.
