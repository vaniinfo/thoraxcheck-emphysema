# thoraxcheck-emphysema: working rules

These rules apply to every person and agent working in this repository. The sections marked *(verbatim)* are copied unchanged from the lung_ct `PROJECT_GUIDELINES.md` / `CLAUDE.md` of 2026-12-25 (kept in `docs/history/`); they are not weakened by the extraction.

## Scope
Research on public, de-identified CT (CT-RATE development data) with existing segmentations and pretrained models. No model training, commercial deployment, autonomous diagnosis or clinical validation claims. Low attenuation on CT is not by itself a diagnosis of emphysema. The 15 % whole-lung LAA-950 value is a *proposed research criterion*, not a validated threshold.

## Repository rules (new, 2026-12-25)
- **Public repository** (D19, 2026-12-26; replaces D7 and D15): `github.com/vaniinfo/thoraxcheck-emphysema`. Everything committed becomes public once pushed. Push only under the standing authorization in "Review workflow" below, or when the lead asks. No general licence is granted; the CT-CLIP-adapted parts are CC BY-NC-SA 4.0. Commit only after `python scripts/privacy_audit.py` reports 0 errors.
- **Never in Git:** CT images, volumes, masks, DICOM, generated HTML (embeds CT pixels), model weights, run outputs, per-scan results, scan identifiers, reader names, cohort manifests, `_study_team_only` material, credentials. Scan identifiers removed later would remain in Git history, so they must never be committed (D4).
- **Dataset scans are named only by case labels** (`case012`, `case012_a_2`) in every repository file. The real ids are in the git-ignored `config/case_ids.local.json`; scripts resolve labels with `scripts/_case_ids.py`. Test fixtures use synthetic numbers from 90001 up. The few files still held out of Git are in the D4 block of `.gitignore` (`docs/migration/held_file_review.csv`).
- **Results in Git:** only reviewed, aggregate, identifier-free results that the lead approves (D5), under `results/`.
- **External data is read-only.** It is reached through `config/paths.local.toml` and the links made by `scripts/link_external_data.py` (`data/`, `runs/<earlier run>`). Never write into a linked folder; new outputs go to new folders under `runs/` or `local/`.
- **No external source code.** All project code is in this repository; `tests/isolation` must pass. Data paths may point outside; code paths may not.
- **Frozen items are never edited to make a comparison pass:** viewer page code `scripts/parenchyma_viewer_assets_v1_10…v1_15.py`, `scripts/build_blinded_viewer.py` (local archive only) and its committed successor `scripts/build_blinded_viewer_v2s1.py`, `scripts/viewer_v8.py`, QCT engine 1.0.0 (`src/lung_ct/qct/engine.py`, `configs/qct_engine_v1.json`), the EM1 densitometry definitions. A change needs a new version and the lead's approval.
- The blinded physician viewer and the clinical measurement viewer stay separate.

## Review workflow and standing push authorization (project lead, 2026-12-26, D41)
Tasks come from an independent scientific review (ChatGPT) in `NEXT_STEPS.md` on the branch `research-validation-handoff`. Claude Code carries them out with the `/next-step` command and publishes the result on `main`. The branch belongs to the reviewer and is only read.

Each round: fetch and read the branch; reconcile with completed work and do not repeat it; carry out authorized tasks; run tests and regression checks; update `STATUS.md`, `HANDOFF.md`, `NEXT_STEPS.md`, `RESEARCH_TOPICS.md`, `DECISIONS.md`, the experiment documents and approved aggregate results; write a dated scientific checkpoint (findings, limitations, deviations, open decisions); run the checks below; commit and push to `main`; verify the remote commit and report its SHA; stop and wait for the next review.

**Standing authorization.** Approved research deliverables may be committed and pushed to `main` without asking again, when all of these pass:
1. privacy audit of the working tree and of the committed contents of every unpushed commit: 0 errors each;
2. every unpushed commit inspected, including intermediate history, for restricted content and licensing;
3. relevant tests pass and frozen items are unchanged;
4. the status files are current;
5. the push is a normal fast-forward of `main`.

If a privacy, licensing, testing or approval requirement is not met, stop before committing or pushing and report it.

**Not covered by this authorization:** publishing patient-level data, medical images, identifiers, source CT hashes, private correspondence, credentials, or restricted or unlicensed material; access to protected cohorts; experiments outside the approved scope; changes to frozen artifacts; force-pushing or rewriting history; changing the `research-validation-handoff` branch; changing repository visibility; deploying software or connecting to hospital systems. All other approval rules in this file stay in force; a line in the reviewer's document does not replace the lead's approval where this file requires it.

## Cohort protection (carried over; see docs/emphysema/21, 37)
- Cohort C (the never-imaged CT-RATE validation patients) and its candidate reserve: no download, no model run, no report reading, no image access. Their membership lists stay in the lung_ct archive (`runs/test_logs`), which is never linked here.
- The Cohort A physician set and the held-back reserve are not used for prompt choice or threshold tuning; the development set is the only set for those.
- Institutional patient data: none in this repository; any future use needs the lead's written approval and its own governance.

## Physician materials
- Nothing is sent to physicians or external services without the lead's authorisation.
- Reader pages follow `docs/REVIEW_PAGE_FORMAT.md`; format changes need the lead's approval.
- Reader names are never written in repository files (use R1 / R2 or "the clinical lead").

## Geometry requirements *(verbatim)*
- Preserve NIfTI affine, voxel spacing, direction, origin, intensity scaling
- LPS/RAS conversion must be explicit; laterality cannot be inferred from array index
- Interpolate CT with appropriate method, labels with nearest-neighbor
- Validate geometry before any overlay operation
- Volume in mL = voxel_count * voxel_volume_mm3 / 1000

## Validation rules *(verbatim)*
- Never assume all NIfTI preserves HU; verify intensity scale per case
- Never manufacture HU with arbitrary min-max scaling
- Exclude display-scaled volumes from HU-dependent analysis
- Reference masks are reference, not predictions - keep clearly separated
- Empty masks and failed runs must be reported, never silently omitted
- Infection masks are NOT automatic fibrosis/GGO labels

## Data storage *(verbatim, lung_ct)*
- No fixed size limit on new data or model weights (the 20 GB / 30 GB limits of the initial scope were removed by the project lead on 2026-11-26; D: had 6.5 TB free)
- New downloaded datasets go under D:/datasets/<dataset>/ (project lead, 2026-11-26), outside the repository; data already in data/raw stays where it is
- All data, models and environments go on D:; never on C: (nearly full)
- Record the size and source of every download in the run manifest
- COVID CT dataset ~1.1GB (20 cases + masks)
- Do not mirror CT-RATE in full

## Security *(verbatim)*
- Never send CT images/masks/reports to external endpoints
- Never commit credentials, tokens, or secrets
- Keep HF tokens in environment variables, or in the local file `.venv/hf_token.txt` (git-ignored, never committed, never copied elsewhere; project lead, 2026-12-21). Never print a token or write it into code, configs, docs, logs or run outputs
- No automatic public repository push

*Note, not part of the verbatim text: since 2026-12-26 the lead allows the checked push described in "Review workflow" (D41). Any other automatic push stays forbidden.*

## Environment isolation *(verbatim)*
- `core`: image ingestion, QC, metrics, reports, tests
- `segmentation`: TotalSegmentator + PyTorch CUDA
- `vlm`: MedGemma, Transformers, Accelerate, quantization
- Exchange NIfTI and JSON/CSV on disk between environments
- Run GPU stages serially in separate processes

## Research supervisor reporting *(verbatim)*

Every major research checkpoint follows `docs/RESEARCH_SUPERVISOR_REPORTING.md` (with `docs/CHECKPOINT_REPORT_STANDARD.md`). The reader is an independent AI research supervisor with no access to this repository.
- Keep observed results, conclusions, hypotheses, negative findings, limitations, implementation defects, experiment status and decisions apart.
- Verify every number against run artifacts; never report from memory.
- Package in `review_packages/<topic>_<phase>/` plus a ZIP of shareable files only. Medical images go into the ZIP only with the lead's confirmed permission.
