# Research topics: workstreams R01–R05

*Organisation of the existing research, made during the extraction (2026-12-25). These are **workstreams, not committed publications**. Everything below is taken from the existing records (paths given). Nothing new was measured to write it. Where a source doc is listed in `.gitignore` (D4: it contains scan identifiers), it is in the local working tree only.*

**Research questions (protocol v0.4, `docs/emphysema/07`).**
- RQ1 (primary): does a 3D vision-language model add emphysema detection information beyond quantitative CT densitometry?
- RQ2 (primary): are VLM assessments more stable across reconstruction differences while keeping acceptable physician-referenced accuracy?
- RQ3 (secondary): can quantitative and VLM evidence identify disagreements that need physician review?
- RQ4 (exploratory): can regional quantitative analysis characterise subtle emphysema that whole-lung LAA-950 represents poorly?
- RQ5 (exploratory): what limitations do current generative medical LVLMs show for emphysema?

Status of the evidence per question: `docs/emphysema/07` (evidence table), `docs/emphysema/28a` (Phase 4 executive summary).

---

## R01: Volumetric quantitative emphysema assessment

| Item | Where |
|---|---|
| Measurement definitions | LAA-950 (strict <), LAV-950, Perc15, mean / median / SD, regional values; QIBA cross-check: `docs/emphysema/05`, `05b`, `docs/parenchyma/01`, `23` |
| Historical engine (EM1, frozen definitions) | `src/lung_ct/emphysema/densitometry.py`, `scripts/emphysema_quant.py`, `configs/emphysema_quant_v1.json`; audit `docs/emphysema/13` |
| QCT engine 1.0.0 | `src/lung_ct/qct/engine.py`, `configs/qct_engine_v1.json`, `docs/parenchyma/23`; regression `scripts/qct_engine_regression.py` |
| **Original 33-scan analysis** (PQ2) | `docs/parenchyma/10`, `18`, `21`; run (archive) `runs/PQ2_parenchyma_existing_masks_20261225_074000` |
| **Five-scan addendum** (PQ3A, separate) | `docs/parenchyma/25`; run (archive) `runs/PQ3A_addendum_20261225_144650` |
| Ten regions (whole, right, left, upper = RUL + LUL, lower = RLL + LLL, 5 lobes; RML in neither upper nor lower) | `docs/parenchyma/43` §3 |
| Native HU precision, components | `docs/parenchyma/11`, `13` |

**Findings and limitations recorded:**
- The legacy 6 % rule was retired as a decision rule (`docs/emphysema/12`).
- The **15 % whole-lung LAA-950** value is a *proposed research criterion*:
  - not validated;
  - whole lung only;
  - which method (A–D) it is meant for is **undecided**.
- No method removes all vessels or airways (R02).

## R02: Pulmonary vessel and airway exclusion

| Item | Where |
|---|---|
| Methods A–D (whole lung; edge-trimmed; minus segmented vessels and airways; both) | `src/lung_ct/parenchyma/methods.py`, `docs/parenchyma/03`, `10` |
| Segmentation inventory (TotalSegmentator `total` and `lung_vessels`; NV-Segment-CT) | `docs/parenchyma/02`, `05` |
| Reference datasets for vessel / airway segmentation quality | `docs/parenchyma/37` (inventory only; nothing downloaded) |

**Recorded limitations:**
- Only *segmented* vessels and airways are removed; smaller ones remain in every method.
- No installed model gives a validated "all vessels" mask (`docs/parenchyma/02`).
- The pulmonary artery trunk, the central veins and the SVC were not saved.
- Segmentation anatomical QA is **pending** (38 rows, `docs/parenchyma/33`).

## R03: Reconstruction kernel and acquisition sensitivity

| Item | Where |
|---|---|
| Reconstruction pairs (EM4), robustness (EM7), Cohort B 60 sharp / soft pairs (EM11 / EM12) | `docs/emphysema/16`, `20`, `24`, `33` |
| Model texture response, preprocessing experiments (EM17 / EM18), D3 | `docs/emphysema/29`, `32`, `35`, `40` |
| Geometry defects, coverage | `docs/emphysema/30`, `34`, `39` |
| Image noise method, acquisition requirements | `docs/parenchyma/22`, `38`, `04` |

**Findings recorded (`docs/emphysema/28a`):**
- LAA-950 is higher on the sharp kernel in 60 / 60 same-acquisition pairs, by +9.1 points on average. The gap persists with a common lung mask.
- COLIPRI responds to edge-enhancing sharpening. CT-CLIP's changes stayed within ±0.16 SD; this is not proof of insensitivity.
- Most Cohort B pairs are report-negative (48 / 60).

## R04: VLM-based emphysema assessment and quantitative evidence

| Item | Where |
|---|---|
| Model selection, overlap, disposition | `docs/emphysema/06`, `06b`, `27` |
| CLIP-type scores (PX04), LVLM probes (PX05–PX08), prompt tests (PT01 / PT02) | `docs/prompt_tests/` |
| Statistics (EM6, multiplicity), complementarity audit | `docs/emphysema/19`, `49` |
| Evidence stage | `src/lung_ct/emphysema/active.py`, `src/lung_ct/agent/evidence.py` (see the unresolved references in HANDOFF) |

**Negative findings recorded:**
- MedGemma was removed from the primary pipeline after the PX07 failure analysis.
- NV-Reason-CT did not follow the structured format (PX08), and its severity grade is uninformative. Its severity answer contradicts its own presence answer in 46–48 of 60 scans per reconstruction, so it is used for presence only.
- COLIPRI and CT-CLIP lose a large part of the lung on some scans (coverage audit, EM16).
- Lung-aware preprocessing changes scores even when no lung was missing.
- NLST is not independent of COLIPRI or NV-Reason-CT.

**Limitations:**
- The reference is report labels or nothing; consistency is not correctness.
- The models overlap with CT-RATE and NLST training data, so there is no external validation.
- All results are on development data; they are descriptive and unadjusted where stated.

## R05: Physician assessment and validation

| Item | Where |
|---|---|
| Physician review protocol, reader instructions, pilot readiness, staged reading, analysis plan (draft) | `docs/emphysema/08`, `23`, `38`, `43`, `44`, `pilot_materials/` |
| Clinical validation concept, QCT demonstration, institutional data requirements | `docs/emphysema/50`, `51`, `52` |
| Clinical viewer history (v1.10–v1.15), control parity, physician README draft | `docs/parenchyma/14`, `19`, `20`, `35`, `39`, `41`, `42`, `43` |
| Visual QA plan, usability checklist | `docs/parenchyma/26`, `27`, `33`, `34` |
| Earlier clinical feedback (interactive 3D removed after physician feedback) | `docs/parenchyma/41` §1, §3, §4; `docs/history/lung_ct_STATUS_extract.md` (local) |

**Status:**
- Viewer v1.15 is frozen as the final demonstration candidate.
- No pilot or demonstration material has been sent.
- Visual QA: 38 rows PENDING. Usability: 31 items NOT TESTED.
- Physician feedback is awaited. No physician-referenced accuracy exists yet.

---

## Cross-cutting: DICOM ingestion and padding

| Item | Status |
|---|---|
| DICOM series loader (`src/lung_ct/ingest/dicom_series.py`) | 25 synthetic tests (`tests/test_dicom_series.py`); **no real DICOM read yet** |
| Padding safeguards | Loader: only tagged pixel padding is replaced, and untagged very low values are reported, not changed (`docs/parenchyma/24`). Viewer ROI: stored values below −1500 HU are excluded and counted. In CT-RATE NIfTI, padding was already converted to −1024 (`docs/parenchyma/35`) |
| Real-DICOM validation | Plan and candidate public datasets in `docs/parenchyma/36`. **No download.** It resumes only after the lead approves a specific dataset selection |

## Literature

`docs/emphysema/01`, `01b`, `02` (evidence register), `02b` (model and dataset register), `03a` (Fleischner definitions); manuscript drafts in `docs/manuscript_emphysema/`.
