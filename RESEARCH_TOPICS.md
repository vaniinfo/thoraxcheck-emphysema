# Research topics: workstreams R01–R06

*Organisation of the existing research, made during the extraction (2026-12-25); summaries per workstream added 2026-12-26. These are **workstreams, not committed publications**. Everything below is taken from the existing records (paths given). Nothing new was measured to write it. Where a source doc is listed in `.gitignore` (D4: it contains scan identifiers), it is in the local working tree only.*

**What the project studies.** How emphysema can be measured on chest CT, how far those measurements can be trusted, and what a physician needs in order to use them. Comparing vision-language models with quantitative CT is one of six workstreams (R04), not the project as a whole.

| | Workstream | State of the evidence (2026-12-26) |
|---|---|---|
| R01 | Volumetric quantitative assessment | arithmetic and file reading confirmed independently; borderline cases untested, and the scans measured so far do not fill the gap; clinical meaning not tested |
| R02 | Vessel and airway exclusion | effect measured on 33 scans; it did not reduce the kernel gap in 45 studied pairs; mask accuracy not reviewed |
| R03 | Reconstruction and acquisition sensitivity | strongest result: a large, consistent kernel effect in 60 pairs |
| R04 | Vision-language models | exploratory, against report labels only; several negative results |
| R05 | Physician assessment and validation | prepared; no physician evidence yet |
| R06 | Student project on institutional CT | workflow drafted; no data, no approval yet |

**Update 2026-12-26 (clinical feedback, `docs/parenchyma/49`).** The proposed research criterion is now whole-lung LAA-950 of **5 %**. Statements about 15 % below describe the earlier work and are kept as history.

**Update 2026-12-26 (independent review, `docs/parenchyma/71`).** The 5 % analysis and the DICOM tests are technical verification only. Excluding vessels and airways is an established method, not a novelty of this project.

**Update 2026-12-27 (`docs/parenchyma/88`).** Viewer v1.18 shows on which side of the 5 % research reference a scan lies, for comparison only. This is a display change and adds no evidence to any workstream.

**Update 2026-12-27 (`docs/studies/README.md`).** Two study plans were drafted. P01 draws on R01, R02, R03 and R05; P02 on R03, R04 and R05; R06 could supply a feasibility exercise. The workstreams, their order and RQ1–RQ5 are unchanged. A new literature search was made (`docs/studies/00_literature_search_2026-12-27.md`): it supports a narrower question for R02 and shows a close competitor for R04. It does not support any claim to be first.

**Update 2026-12-27, second round (`docs/studies/91_checkpoint_2026-12-27b_studies.md`).** The plans are now version 0.2. R02: the change of LAA-950 by a smaller denominator is arithmetic; the open question is the effect of mask errors. R04: a supervised emphysema model with public weights exists, so no claim against "the best available model" is possible without testing it. No new evidence was added to any workstream.

**Update 2026-12-29 (`docs/parenchyma/93`).** Pilot SC2 for R01 and R02: two other programs drew the lung in ten development scans. LAA-950 differed by less than 0.05 points in nine of ten; in one scan the handling of a dense region changed it through the volume. No physician reference, no scan near 5 %, so this gives no accuracy result and does not change the evidence for RQ1–RQ5.

**Words used below.** *Demonstrated* = observed in our own runs, under the stated conditions. *Hypothesis* = plausible, not tested. *Proposed* = an experiment that needs approval. No result here has a physician reference. No novelty is claimed: any such claim needs a new literature search first.

**Relation to the protocol.** The questions RQ1–RQ5 of protocol v0.4 (`docs/emphysema/07`) were written when the VLM comparison was the main line. They map to the workstreams as follows; the protocol itself is unchanged.
- RQ1 (primary): does a 3D vision-language model add emphysema detection information beyond quantitative CT densitometry? → R04
- RQ2 (primary): are VLM assessments more stable across reconstruction differences while keeping acceptable physician-referenced accuracy? → R03, R04
- RQ3 (secondary): can quantitative and VLM evidence identify disagreements that need physician review? → R04, R05
- RQ4 (exploratory): can regional quantitative analysis characterise subtle emphysema that whole-lung LAA-950 represents poorly? → R01
- RQ5 (exploratory): what limitations do current generative medical LVLMs show for emphysema? → R04

R02 has no question in that protocol. Status of the evidence per question: `docs/emphysema/07` (evidence table), `docs/emphysema/28a` (Phase 4 executive summary).

---

## R01: Volumetric quantitative emphysema assessment

| | |
|---|---|
| **Clinical motivation** | Visual grading of emphysema varies between readers. A volumetric density measure could describe extent and distribution in a repeatable way |
| **Question** | Can whole-lung and regional density measures describe emphysema extent consistently, and do regions show what the whole-lung value hides? |
| **Experiments so far** | 33-scan analysis; separate 5-scan addendum; engine regression; ten regions; ROI and histogram in viewer v1.15 |
| **Demonstrated** | QCT engine 1.0.0 reproduces all 33 + 5 archived measurements exactly. In the 33 scans, whole-lung LAA-950 (method B) has a median of 0.26 % and a maximum of 12.8 % |
| **Not demonstrated** | That any value identifies emphysema; that 15 % is a useful criterion; that regions help in subtle disease (one case only) |
| **Limitations** | Mostly low LAA-950 values; no scan near 15 %; one hospital; kernel and LAA-950 level are mixed together |
| **Missing reference** | Physician extent and distribution grades; lung function; scans across the full severity range |
| **5 % criterion (2026-12-26)** | 3 of 33 scans at or above 5 %, all sharp-kernel, true status unknown. No crossing between methods or counting rules, but no value between 4.13 and 10.22 %, so equivalence near 5 % is not shown (`docs/parenchyma/60`, `71`) |
| **Independent software (2026-12-26)** | Same CT and same mask in 3D Slicer and CIP: identical counts in 14 of 14 cases (`docs/parenchyma/67`). Arithmetic only |
| **Scans near 5 % (2026-12-26)** | 1 of 79 measured patients lies between 3 and 8 %, none at 5 % or above. 21 of 100 scans were refused and 66 suitable patients were not measured, so no forecast is possible (`docs/parenchyma/76`, amended) |
| **Very high HU (2026-12-26)** | In 18 of 21 refused scans the values above 4095 HU lie away from the lung mask; their origin is not confirmed in any. A more detailed check exists as a synthetic design only (`81`, corrected in `86`; `82`) |
| **Physical size (2026-12-26)** | One phantom: 3 of 5 limits passed, 2 failed. Accuracy not established; cause unknown (`78`) |
| **Next (proposed)** | A source with more emphysema, such as COPDGene (`84`). Published benchmark: access uncertain (`70`) |
| **Needs physicians for** | The criterion and its method; visual extent grades by region |
| **Possible publication** | A transparent, versioned volumetric method with regional results against physician grades. Not publishable as a clinical result without them |

**Where the evidence is**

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

| | |
|---|---|
| **Clinical motivation** | Vessels are dense and airways contain air. Leaving either in the measured lung can shift the percentage of low-attenuation lung |
| **Question** | How much do vessels, airways and the lung edge change LAA-950, and does the choice of method matter near a decision value? |
| **Experiments so far** | Methods A–D on 33 scans; exact contribution of each step; 5-scan addendum |
| **Demonstrated** | Removing segmented vessels always raises LAA-950; removing the airway lumen almost always lowers it (30 of 33). From B to D the value never fell (exact counts: 28 up, 5 unchanged; the earlier "24 up, 9 unchanged" used rounded values), by 3.9–6.6 % of its value in the 7 scans at or above 1 %. About 90 % of that change comes from vessels |
| **Hypothesis** | Method choice could change a result near 15 %: by arithmetic, a B value of about 14.1–14.4 % would cross under D. No scan was in that range |
| **Limitations** | Automatic masks; small vessels and airways remain in every method; observed only up to about 13 % LAA-950 |
| **Missing reference** | Physician review of our masks (38 rows PENDING); manual vessel and airway masks |
| **Lung edge, synthetic (2026-12-26)** | A targeted edge method removed twice as much non-lung tissue as the one-voxel trim and lost almost no edge emphysema, **but deleted about two thirds of a dense scar. It failed 2 of 5 criteria and is not adopted** (`docs/parenchyma/66`) |
| **With the kernel (2026-12-26)** | Within patients, Method C instead of A changed the gap between sharp and soft images by a median of +0.29 points (`docs/parenchyma/77`, amended) |
| **Next (proposed)** | Decide how edge scars should be handled (`docs/parenchyma/72` §9). Finish the anatomical QA, then repeat the comparison without scans that fail. Later, test the segmentation on a public reference set (AirRC, AeroPath; needs a download and segmentation) |
| **Needs physicians for** | Mask accuracy; which definition of "lung tissue" is clinically intended |
| **Possible publication** | A step-by-step account of how exclusion choices move LAA-950, with reviewed masks |

**Where the evidence is**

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

| | |
|---|---|
| **Clinical motivation** | The same patient can get a different LAA-950 only because the images were reconstructed differently. That affects follow-up and any fixed threshold |
| **Question** | How far do kernel, slice geometry and noise move density measures, and what must be recorded or controlled? |
| **Experiments so far** | 15 pairs, then 60 sharp / soft pairs (Cohort B) with common-mask controls; texture tests; crop-placement tests |
| **Demonstrated** | LAA-950 was higher on the sharp kernel in 60 / 60 pairs (median +9.06 points, 95 % CI 6.65–11.12). The gap stayed with a common lung mask (+9.05). In the 22 Siemens pairs, where only the kernel differed on record, it was +9.65. Absolute agreement was poor (ICC 0.12) |
| **Hypothesis** | Higher noise pushes voxels below −950 HU. Noise was higher in 60 / 60 sharp images, but the cause was not tested |
| **Limitations** | One hospital; same acquisition is probable, not confirmed; 48 of 60 report-negative; Philips pairs also differ in slice geometry |
| **Missing reference** | Phantom or repeat scans; a physician reading of both reconstructions |
| **Vessel exclusion (2026-12-26)** | Did not reduce the gap in the studied pairs: median contrast within patients +0.29 points, 95 % interval 0.21 to 0.42, 45 pairs (`docs/parenchyma/77`, amended). Exploratory; 15 of 60 pairs lost to the HU rule, mostly Siemens; only 8 pairs differ in the kernel alone |
| **Next (proposed)** | Repeat only with reviewed masks and another source. No further use of Cohort B without a new approval |
| **Needs physicians for** | Whether a sharp-kernel value would mislead them; which reconstruction they would accept |
| **Possible publication** | The most mature line: paired kernel sensitivity with segmentation controls. The effect itself is already described in the literature (`docs/emphysema/01`), so any contribution lies in the paired design and controls |

**Where the evidence is**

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

| | |
|---|---|
| **Clinical motivation** | A model that reads the whole scan might notice patterns that a density threshold misses, or flag doubtful cases for review |
| **Question** | Do vision-language models add information to quantitative CT, and how reliable are their answers? |
| **Experiments so far** | CT-CLIP and COLIPRI scores on 278 development scans; 60-pair stability; crop placement; MedGemma and NV-Reason-CT probes |
| **Demonstrated** | Against report labels (32 of 278 positive), AUROC was 0.827 for COLIPRI, 0.751 for CT-CLIP and 0.704 for LAA-950. The COLIPRI and LAA-950 difference did not survive correction for multiple comparisons. Adding COLIPRI to LAA-950 raised report-label AUROC by 0.142; adding LAA-950 to COLIPRI gave 0.007 (interval includes 0) |
| **Also demonstrated** | Model scores moved less than LAA-950 between reconstructions, but changed with crop placement. Generative models gave unreliable severity and structured answers |
| **Not demonstrated** | Clinical accuracy; superiority to quantitative CT; that combining the two helps physicians |
| **Limitations** | Report labels favour models trained on the same hospital's reports; development data were reused; stable is not the same as correct |
| **Missing reference** | Blinded physician readings; data from another hospital |
| **Next (proposed)** | No new model runs now. Wait for physician readings, then the frozen comparison in `docs/emphysema/50`. Cohort C comes last |
| **Needs physicians for** | The reference for every accuracy claim; review of disagreements |
| **Possible publication** | Reconstruction and crop sensitivity of CT vision-language scores, with the negative results for generative models |

**Where the evidence is**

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

| | |
|---|---|
| **Clinical motivation** | No measure is useful unless physicians understand it, trust it for the right reasons, and agree on what it is compared with |
| **Question** | How consistently do physicians grade emphysema on these scans, and is the measurement display understandable and useful? |
| **Experiments so far** | None with physicians under protocol. Blinded pilot (14 + 2 pages), analysis plan, demonstration package, viewer v1.15 |
| **Demonstrated** | Technical readiness only: pages, measurements and controls pass automated tests |
| **Not demonstrated** | Reader agreement, usability, diagnostic value. The only gradings (4 scans, one reader) were not blinded |
| **Limitations** | The pilot measures agreement between two readers and usability. It cannot test accuracy or compare readers with the measurements |
| **Missing reference** | All of it: at least two blinded readers and an adjudication rule (`docs/emphysema/50`) |
| **Material (2026-12-26)** | One-case checklist (`docs/parenchyma/74`) and talking sheet (`83`). Not used yet |
| **Next (proposed)** | Human QA and usability of PQ-05; one supervised demonstration; then a decision on sending the blinded pilot |
| **Needs physicians for** | Everything beyond engineering |
| **Possible publication** | A reader-agreement and usability study first; a validation study only with a separate protocol |

**Where the evidence is**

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

## R06: Student project on institutional CT

| | |
|---|---|
| **Clinical motivation** | The clinical lead wants a student to quantify emphysema on institutional scans |
| **Question (suggested)** | How do region definition and segmentation failures affect LAA-950 on routine thin-slice scans? |
| **Experiments so far** | None |
| **Limitations** | No institutional DICOM read yet; no single program from DICOM to results |
| **Next (proposed)** | Ethics, data agreement, approved storage; then practice on public data (`docs/parenchyma/57`) |
| **Needs physicians for** | Research question, anatomical checks, supervision |

---

## Cross-cutting: DICOM ingestion and padding

| Item | Status |
|---|---|
| DICOM series loader (`src/lung_ct/ingest/dicom_series.py`) | 41 synthetic tests (`tests/test_dicom_series.py`); 11 public series identical to an independent reader (`docs/parenchyma/61`) and to DCMTK (`68`) |
| Padding safeguards | Loader: only tagged pixel padding is replaced, and untagged very low values are reported, not changed (`docs/parenchyma/24`). Viewer ROI: stored values below −1500 HU are excluded and counted. In CT-RATE NIfTI, padding was already converted to −1024 (`docs/parenchyma/35`) |
| Real-DICOM validation | **Done** on 20 public series: `docs/parenchyma/61` (plan: `36`, `47`) |

## Literature

`docs/emphysema/01`, `01b`, `02` (evidence register), `02b` (model and dataset register), `03a` (Fleischner definitions); review and matrix of 2026-12-26: `docs/parenchyma/50`, `51`; software: `52`; manuscript drafts in `docs/manuscript_emphysema/`.
