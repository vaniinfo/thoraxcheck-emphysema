# ThoraxCheck emphysema (research repository)

**Research use only. Not a diagnosis. Not validated for clinical use. No general licence is granted for this repository (see `DECISIONS.md`, D19).**

Parts of four scripts are adapted from [CT-CLIP](https://github.com/ibrahimethemhamamci/CT-CLIP) (I. E. Hamamci et al.) and are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): attribution, non-commercial use, share-alike. The parts and the changes made are listed in `THIRD_PARTY.md`, section 5. No CT images, masks, model weights or scan identifiers are included.

This repository holds the ThoraxCheck emphysema research line, extracted on 2026-12-25 from the earlier `lung_ct` working repository (which stays unchanged as the archive of record):
- quantitative CT densitometry (the historical EM1 engine and the versioned QCT engine 1.0.0);
- parenchymal measurement methods A–D, measured on 10 regions;
- vision-language model experiments: CT-CLIP, COLIPRI, NV-Reason-CT, MedGemma;
- reconstruction-sensitivity studies;
- physician pilot preparation;
- the clinical / QC measurement viewer (page type v1.15, frozen);
- the frozen blinded physician viewer.

Start with:

| File | What it is |
|---|---|
| `HANDOFF.md` | How to set up and run each component; where the data lives; frozen items |
| `STATUS.md` | Current state |
| `RESEARCH_TOPICS.md` | Workstreams R01–R05, questions, findings (including negative ones), limitations |
| `DECISIONS.md` | Decision history, including this repository's extraction decisions |
| `NEXT_STEPS.md` | What is pending (nothing new is started without approval) |
| `CLAUDE.md` | Working rules for agents and people (data, privacy, cohorts, page format) |
| `docs/studies/README.md` | Drafts of two proposed studies (planning only) |
| `scripts/INDEX.md` | Scripts grouped by component |
| `THIRD_PARTY.md` | Licence inventory of models, datasets and Python packages |
| `docs/migration/` | Extraction record and validation results |

## Setup (short; details in HANDOFF.md)

1. Python 3.11. Create `.venv` in this folder. Install the pinned core packages from `pyproject.toml`.
2. Copy `config/paths.example.toml` to `config/paths.local.toml` and set the read-only data locations.
3. Run `python scripts/link_external_data.py`. It creates the data links `data/derived`, `data/raw/ct_rate` and `runs/<earlier run>`.
4. Run `python -m pytest tests`. All tests must pass, including `tests/isolation`.
5. Before any commit, `python scripts/privacy_audit.py` must report 0 errors.

## What is never in Git

CT images, volumes, masks, generated HTML pages (they embed CT pixels), model weights, run outputs, per-scan results, scan identifiers, reader names, cohort manifests, credentials. See `.gitignore` and `CLAUDE.md`.
