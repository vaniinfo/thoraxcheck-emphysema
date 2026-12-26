# Emphysema manuscript planning (Phase 6)

**Status:** planning draft accepted by supervisor 2026-12-22; Phase 7 corrections applied. Not for submission or external circulation. All results are exploratory.

**Terminology (Phase 7).** "Report-label discrimination", not diagnostic accuracy or performance; "reconstruction stability under the evaluated conditions", not general robustness; "different or potentially complementary signals", not established clinical complementarity. American English throughout. The physician pilot cannot answer RQ4 (doc 44 makes no comparison with model outputs); RQ4 needs a separate clinical validation study.

This directory holds the planning documents for a possible manuscript on the ThoraxCheck emphysema work. The documents organize evidence that already exists in `docs/emphysema/` and `runs/`. They add no new experiment, and every number in them was re-read from a run artifact or is marked "doc only".

## Files

| File | Content |
|---|---|
| `00_README.md` | This file |
| `01_manuscript_outline.md` | Working title, section outline, and the evidence map for research questions RQ1–RQ4 |
| `02_methods_draft.md` | Draft Methods for completed experiments only, with `[PENDING: …]` placeholders |
| `03_results_draft.md` | Draft Results for completed experiments, with a `[src: …]` tag after each number (strip these before any submission) |
| `04_claim_evidence_registry.csv` | Claim-to-evidence registry, machine-readable |
| `04_claim_evidence_registry.md` | The same registry as a readable table |

## Rules that apply to every file here

- **Reference standard.** CT-RATE emphysema labels are *report-derived labels* (a RadBERT-based classifier applied to report text). They are not a reference standard, and a report-negative scan is not a disease-free scan. "Ground truth" is never used for them.
- **No independent physician assessment exists.** The pilot is prepared but has not been distributed. Every physician-dependent result is a placeholder.
- **No external validation exists, and Cohort C has not been evaluated.** These are placeholders as well.
- **Consistency, accuracy and usefulness are kept separate.** Stability across reconstructions or preprocessing is not accuracy.
- **No superiority claim.** Nothing here claims that vision-language models are better than quantitative CT, that any model is clinically accurate, that any model is robust in general, or that two preprocessing pipelines are equivalent.
- **Identifiers and names.** These files contain no original dataset identifiers, no patient-level tables and no names of people. Cases are described by role, readers as "reader 1" and "reader 2", and literature by evidence-register id (`docs/emphysema/02_evidence_register.csv`). Two source documents and several run folders have a case identifier in their file name. They are cited here by document number or experiment id only.
- **Sharing.** The aggregate-only external review policy applies (`docs/DATA_SHARING_PERMISSIONS.md`). These are internal working files.

## How to use

1. Before drafting text, check that a claim is in the registry (`04`) with status "supported". Phrase it no more strongly than the registry entry.
2. Before submission, re-run the number check against the artifacts named in the `[src: …]` tags. Then remove the tags.
3. Fill each `[PENDING: …]` placeholder only from approved, locked data.
