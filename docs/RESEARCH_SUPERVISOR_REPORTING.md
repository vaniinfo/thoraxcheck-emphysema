# Research supervisor reporting standard

Set by the project lead on 2026-12-21. It applies to **every major research checkpoint**. It extends `docs/CHECKPOINT_REPORT_STANDARD.md` (deliverables A/B/C and the 11 required content sections), which stays in force.

**Reader of the package:** an independent AI research supervisor (currently ChatGPT). It has **no access** to the repository, source code, run artifacts or Claude Code sessions. Everything it needs to understand, check and challenge the work must be in the package itself. The aim is independent review, not presenting the work as a success.

## 1. Every checkpoint keeps these categories apart

1. Directly observed results.
2. Supported scientific conclusions.
3. Possible explanations and hypotheses.
4. Negative and inconclusive findings.
5. Methodological limitations.
6. Implementation defects (including our own bugs and how they were found and fixed).
7. Completed, running and proposed experiments.
8. Decisions requiring the lead's approval.

## 2. Numbers

- Every number is copied from a run artifact while the report is written, never from memory.
- Denominators are stated with every rate.
- Every number that also appeared in an earlier checkpoint is checked against that checkpoint, and differences are explained.
- Earlier statements that turned out wrong are listed as corrections.
- Values that are unavailable are reported as missing, never reconstructed.

## 3. Package layout

The package lives in `review_packages/<topic>_<phase>/` (local, git-ignored):

| File / folder | Content |
|---|---|
| `01_EXECUTIVE_CHECKPOINT.md` | self-contained: objectives, completed work, key numbers, negative results, method issues, corrections, blockers, decisions, next steps with rationale |
| `02_SCIENTIFIC_CHECKPOINT.md` | per experiment: question, data and cohort, patients / scans / positives / negatives, reference, model versions and configuration, preprocessing, controls, metrics, complete results with CIs, statistical method, deviations, missing data and exclusions, interpretation and limitations, local artifact paths |
| `03_DECISIONS_REQUIRED.md` | per decision: options, recommendation, evidence, implications, risks, effort, GPU hours, dependencies |
| `04_DATA_DICTIONARY.md` | every CSV column: meaning, unit, missing-value convention, how to read scores |
| `05_PACKAGE_MANIFEST.md` | every file, its source artifact, whether it is in the shareable ZIP, and why anything is excluded |
| `results/` | CSV results copied or flattened from run files |
| `figures/` | charts and figure captions; figure files with patient images only if sharing is permitted (see §4) |
| `model_responses/` | exact prompt, model and configuration, image selection, raw response, parsed response, reference if shareable, discrepancy |
| `physician_review/` | questionnaire, instructions, page-format description, blinding verification, QA, pilot selection, open concerns |
| `local_only/` | material that must not leave the machine (CT images, screenshots, case-id keys); never in the ZIP |

A ZIP of the shareable files sits next to the folder. The original documents and run folders stay where they are and remain the source of truth.

## 4. What may be shared

- No PHI, credentials, restricted patient data or raw clinical report text.
- **De-identification alone is not permission.** CT images, overlays, reader-page screenshots and other medical images go into the ZIP only after the lead confirms that the data-use terms and institutional policy permit sharing them with an external AI service. Until then, they stay in `local_only/` and the package carries a non-sensitive caption instead.
- Each figure caption states:
  - what is shown;
  - why the case was chosen;
  - the relevant measurements;
  - what the figure shows;
  - what cannot be concluded from it.
- Failures and discordant cases are included, not only successes.
- Readers appear by role only.
- The lead does the sharing. Nothing is sent by the pipeline or by Claude Code.

**Revised policy (Phase 5 brief §11, 2026-12-21).** The CT-RATE terms forbid redistribution of any portion of the dataset and require confidentiality for derived-data sharing (`docs/DATA_SHARING_PERMISSIONS.md`). De-identified or public case ids do not by themselves authorise sharing linked clinical information. For every external AI review package:
- **Research codes.**
  - Replace original dataset case ids by randomly assigned research codes. Patient and reconstruction linkage is kept through the codes.
  - The mapping stays only in `local_only/`.
  - Original ids are removed from file names, document text, CSV fields, paths and raw-response file names; a scan of the ZIP verifies this.
- **Never included:**
  - original CT images, overlays, DICOM / NIfTI files and clinical reports;
  - physician-page screenshots that contain clinical images. Screenshots of the interface on a synthetic image or an empty viewer are allowed.
- **Model-generated text** is reviewed for sensitive information.
- **Patient-level data.** Patient-level derived measurements and report-derived labels are included only after sharing permission is established. Until then the package gives aggregate results plus summaries of verification run locally (e.g. "the reviewer's calculation X was reproduced locally: values …").
- **Attribution.** Each package carries the dataset attribution and the applicable sharing restrictions.
- **No legal claim.** This policy is a project rule, not legal authorisation.

## 5. Final verification before presenting

- Numbers checked against run files.
- Counts and denominators checked.
- Consistency with earlier checkpoints checked.
- Corrections listed.
- Each figure checked against the correct case.
- Completed work kept apart from proposed work.
- Missing evidence listed.
- ZIP contents checked against §4.

## 6. Scope

- Reporting never authorises new experiments, Cohort C inference, fine-tuning, downloads, changes to frozen protocols, distribution to physicians, external transfers, or git commits.
- Do not delay the science for presentation. Accuracy matters more than polish.
