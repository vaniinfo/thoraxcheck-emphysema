# External AI review: data-sharing permissions that need confirmation

Written 2026-12-21 (Phase 5 brief §11). This is a working summary for the research lead. **It is not legal advice and does not authorise any sharing.** The dataset provider and the lead's institution decide.

## 1. CT-RATE access conditions (quoted from the Hugging Face dataset page, checked 2026-12-21)

- "This repository is publicly accessible, but you have to accept the conditions to access its files and content."
- "The dataset is intended solely for academic, research, and educational purposes."
- "Acknowledge the presence of sensitive information within the dataset and commit to maintaining data confidentiality."
- "Direct attempts to re-identify individuals from the dataset are prohibited."
- "Ensure compliance with data protection laws such as GDPR and HIPAA."
- "Redistribution of the dataset or any portion thereof is not allowed."
- "Sharing derived data must respect the privacy and confidentiality terms set forth."
- "Cite the dataset and acknowledge the providers in any publications resulting from its use."
- Licence: CC BY-NC-SA ("for non-commercial research purposes"; derivatives "under similar terms").
- "The terms and conditions may be updated at any time."

Source: https://huggingface.co/datasets/ibrahimhamamci/CT-RATE (the gated-access page; it must be re-checked before each sharing decision).

## 2. What our packages could contain, and what is unclear

| Content | Example | Clearly not allowed | Needs confirmation |
|---|---|---|---|
| CT images, NIfTI / DICOM, overlays, screenshots with CT | F1–F9, v1.5 screenshots | redistribution of "any portion" of the dataset | — (treated as not allowed) |
| Report text | Findings passages | yes (portion of the dataset) | — |
| Original case ids (case004_a_2) linked to labels or measurements | Phase 4 CSVs | — | whether linking ids to derived values is "sharing derived data" within the confidentiality terms |
| Report-derived labels per patient | `report_label_TEAM_ONLY` | — | whether these are "a portion" of the dataset (they are distributed with it) |
| Patient-level derived measurements (LAA-950, coverage, model scores) | EM12 / EM16 CSVs | — | whether a third-party AI service counts as sharing derived data; the service's own retention and training terms |
| Aggregate statistics | medians, CIs, counts | — | normally publishable with citation; confirm for an AI service |
| Model-generated text about a scan | NV-Reason-CT, MedGemma raw responses | — | it describes dataset images; confirm whether it is derived data |

## 3. Questions for the dataset provider or the institution

1. Does submitting patient-level derived data (measurements, model outputs, report-derived labels) under random research codes to an external AI service (ChatGPT) count as permitted "sharing derived data"? Under which conditions (retention, training opt-out, account type)?
2. Are report-derived labels treated as "a portion of the dataset"?
3. Is sharing aggregate statistics with an external AI service acceptable without further approval?
4. Does the institution require a data-protection assessment before research data are sent to a commercial AI service, even if de-identified?
5. Do the AI service's terms (data retention, use for training) satisfy the confidentiality condition? Which account settings are required?

## 4. Phase 4 package: status under the revised policy

The Phase 4 shareable ZIP (`review_packages/emphysema_phase4_shareable_20261221.zip`), which the lead has shared with ChatGPT, did **not** meet the revised policy:
- it contained original CT-RATE case ids, patient-level report-derived labels and per-scan derived measurements;
- it contained model-generated raw text whose file names carried the original case ids.

It contained no CT images, report text or NIfTI files.

This is reported for the lead's assessment. Nothing further was shared by Claude Code.

## 5. Policy applied from Phase 5 on

See `docs/RESEARCH_SUPERVISOR_REPORTING.md` §4.
