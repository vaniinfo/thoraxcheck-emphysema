# 59. Backlog and decisions

*2026-12-26. Priority 1 comes first. "Approval" means that work has not started and will not start without it.*

> **Update 2026-12-26, after the independent review:** B5 (second calculation), B6 and B7 are done (`67`, `66`). E3 is built as a candidate (`65`). B8 and E9 changed: see `70` and `68`. Q6, Q7, Q11 and Q13 are answered; Q12 was answered with **no general option**. Open decisions are in `72` §9.

## 1. Research backlog

| # | Priority | Item | Needs | Stream |
|---|:--:|---|---|---|
| B1 | 1 | Human QA of the 38 scans; PQ-05 first (`45`) | student, radiologist | R02, R05 |
| B2 | – | **Done:** 5 % protocol (`60`) | – | R01 |
| B13 | 1 | Smooth-kernel scans between 3 and 8 %, to study borderline cases | source of scans; new segmentation; approval | R01 |
| B3 | 1 | Clinical lead answers the region questions (`54` §9) | clinical lead | R02 |
| B4 | 1 | Institution: ethics, data agreement, storage (`57` §2) | institution | R06 |
| B5 | 2 | Synthetic lungs with known answer; second independent calculation (`56` A) | approval | R01 |
| B6 | 2 | Lung-edge experiment, stage 1, synthetic (`64`) | approval; after B3 and B5 | R02 |
| B7 | 2 | SlicerCIP comparison with the same mask (`63` stage 1) | approval to install | R01 |
| B8 | 2 | Kirby 2020 images: register at QIDW, read the agreement (`63`) | approval; a named person | R01 |
| B9 | 3 | Kernel effect at 5 %, Cohort B pairs | separate approval; frozen design | R03 |
| B10 | 3 | Commercial comparison (`56` E) | vendor access; suitable data | R01 |
| B11 | 3 | Radiologist reading study (`56` F) | protocol, readers | R05 |
| B12 | 4 | Student study, 30–50 scans (`57` §9) | B4, E1, E2 | R06 |

## 2. Engineering backlog

| # | Priority | Item | Needs |
|---|:--:|---|---|
| E1 | – | **Done:** real-DICOM test (`61`) | – |
| E9 | 1 | Explicit, recorded option for GE scans whose padding tag is wrong (`61` §9) | approval |
| E10 | 3 | Another public phantom with consistent headers, for physical size | approval to download |
| E2 | 2 | One program from DICOM folder to results, with log and failure list | approval; after E1 |
| E3 | 2 | Viewer v1.16 and engine 1.1.0 as specified in `62` | approval; v1.15 and engine 1.0.0 stay frozen |
| E4 | 2 | Licence for our code (O-4) | lead |
| E5 | – | **Done:** lossless-JPEG decoder, python-gdcm 3.2.6 (Apache-2.0) | – |
| E6 | 3 | SEG and SR export (`58` step 2) | approval |
| E7 | 4 | Local DICOM test server (`58` step 3) | approval |
| E8 | 4 | Pinned NiiVue file; cleanup of temporary folders | lead |

**Done in this round:** the two loader gaps (`47` §3), with 14 new synthetic tests.

## 3. Decisions for the project lead

*Q1, Q2 and Q3 were answered on 2026-12-26 (approved and done). New: Q11–Q13.*

| # | Decision | Recommendation |
|---|---|---|
| Q1 | Reference form of the criterion | **K1 as published:** ≤ −950 HU, ≥ 5 % |
| Q2 | Run the frozen 5 % protocol on the 33 + 5 scans | yes |
| Q3 | Download the 20 public DICOM series | yes |
| Q4 | Who does the student and the radiologist QA | name them outside Git; start with PQ-05 |
| Q5 | Demonstration while v1.15 still says 15 % | show it, and say aloud that 5 % is now proposed. No rebuild first |
| Q6 | Synthetic tests (B5, then B6) | yes; no patient data |
| Q7 | Install 3D Slicer with SlicerCIP | yes, after B1 has started |
| Q8 | Ask about the Kirby images, and contact vendors | images yes; vendors after B7 |
| Q9 | Cohort B at 5 % | later |
| Q10 | Licence for our code | needed before any hospital installation |
| Q11 | Build the next viewer (`62`) | yes, after the clinical lead has read the new texts |
| Q12 | GE padding option (E9) | yes: explicit, never automatic |
| Q13 | Lung-edge experiment, stage 1 (`64`) | yes; synthetic data only |

## 4. Decisions for the clinical lead

1. Do scar, consolidation and large bullae count as measured lung? (`54` §9)
2. Is it acceptable that small vessels remain?
3. Is 5 % meant for the vessel-excluded lung, although published values come from regions whose vessel handling is not fully described? (`52` §6)
4. Research question and supervisor for the student project.
5. Contact person for ethics and PACS.
