# 57. Student project: processing institutional CT scans

*2026-12-26. Draft for the clinical lead, the student and the project lead. **No institutional scan may be processed until section 2 is complete.***

## 1. Exploratory research is not clinical use

| | This project | Clinical use |
|---|---|---|
| Purpose | study measurements | influence care |
| Results | research file only; not in the patient record, not given to treating staff | in the record |
| Ethics | IRB or ethics decision, data agreement | institutional clinical governance as well |
| Software | research version, stated limits | regulatory assessment, quality system, support |
| Segmentation check | every scan, by a person | validated, monitored process |
| Unexpected findings | rule agreed with the ethics board beforehand | normal reporting |

## 2. Before the first scan

- [ ] Research question, primary measure and analysis written down (suggested primary: LAA-950, Method D, as a continuous value)
- [ ] IRB or ethics decision, including incidental findings
- [ ] Data-use agreement; named people with access
- [ ] De-identification done **by the institution**; the institution keeps the key
- [ ] Storage and computer approved by the institution. Whether the current study workstation qualifies is **the institution's decision**
- [ ] Student training: human-subjects course, privacy, this guide, ten practice reviews
- [ ] Loader tested on real public DICOM (`47`), and on one de-identified test export from the institution
- [ ] Series-selection rule written before any result is seen

## 3. Which scans

| Item | Required | Preferred |
|---|---|---|
| Format | original DICOM, all slices, lossless | uncompressed |
| Type | original axial CT; **no MIP, MinIP, averages or reformats** | – |
| Coverage | complete lungs | a few cm margin |
| Slices | ≤ 1.25 mm, no gaps | ≤ 1.0 mm |
| Kernel | **smooth; the same for the whole study** | GE Standard, Siemens B31f / B34f, Philips B, Canon FC17 or equivalent |
| Breathing | full inspiration, stated | coached |
| Contrast | none; otherwise a separate group | none |
| Header | kernel, slice positions, spacing, rescale, padding, scanner, kVp, dose | iterative reconstruction level |

If only sharp-kernel images exist, **do not apply the 5 % criterion**. In our paired scans the sharp kernel added about 9 points.

Full list for the PACS administrator: `04`.

## 4. Steps for each scan

| Step | Who | What | If it fails |
|---|---|---|---|
| 1 Receive | student | coded folder, checksum, entry in the log | return to the institution |
| 2 Load | program | HU, geometry, padding, series type | recorded as refused, with the reason |
| 3 Select series | student, by the written rule | one series per scan | ask; never pick by result |
| 4 Segment | program, locally | lobes, airways, vessels | recorded as failed |
| 5 Measure | engine 1.0.0 | Methods A–D, ten regions | recorded as failed |
| 6 Technical check | student | coverage, alignment, side, leaks, gaps | flag |
| 7 Anatomical check | radiologist or chest physician | every flagged scan and a random 20 % of the rest | fail, or accept with a comment |
| 8 Export | program | one row per scan, method and region | – |
| 9 Lock | project lead | versions, hashes, counts | – |

- Steps 4 and 5 exist as separate research scripts. **A single program for steps 1–8 does not exist yet** (backlog, `59`).
- The 20 % share is a proposal, to be agreed with the clinical lead.
- The student does not decide alone that a segmentation is anatomically correct.
- Checks are done **before** the student sees the clinical data, and ideally before the LAA-950 value.

## 5. Research database

| Group | Fields |
|---|---|
| Identity | study code, scan number; **no name, record number, accession number or exact date** |
| Person (coded) | age band, sex, height, weight, smoking status, pack-years |
| Function, if approved | FEV1, FEV1/FVC, DLCO, days between test and CT |
| Scan | scanner, model, kernel, slice thickness, spacing, kVp, dose, contrast, inspiration |
| Processing | software and model versions, configuration hash, date processed, input hash |
| Quality | load status, segmentation status, technical and anatomical result, reviewer role (R1, R2), comment |
| Results | for each method and region: lung volume, LAA-950 below and at or below −950 HU, low-attenuation volume, Perc15, mean HU |
| Criterion | at or above 5 % (whole lung, rule K1), calculated by script, never typed |
| Exclusion | yes / no, reason code, who decided, when |

Smoking status matters: current smoking lowers LAA-950 (`50` §6).

## 6. Failures and exclusions

- Reasons fixed in advance: incomplete lungs, wrong series, unsuitable kernel or slices, contrast, severe motion, HU error, segmentation failure, surgery or large effusion.
- **Never exclude because a value looks surprising.**
- Every scan received appears in a flow diagram.
- Do not repair masks by hand in the first study. Mark them as failed, so that the failure rate is known.

## 7. Reproducibility

Same software version throughout. Configuration and model versions stored with each result. Five scans processed twice. Raw exports are read-only. Analysis from scripts, not spreadsheets edited by hand.

## 8. Who does what

| Role | Responsibility |
|---|---|
| Clinical lead | clinical question, anatomical checks or delegation, use of the criterion, incidental findings |
| Student | log, technical checks, database, first analysis under supervision |
| Project lead | software, versions, privacy audit, locking results |
| Institution | ethics, de-identification, storage approval, transfer |

## 9. A realistic first study

Thirty to fifty non-contrast, smooth-kernel, thin-slice scans. Describe how LAA-950 differs between Methods A–D, how often segmentation fails, and how often a scan changes side at 5 %. This needs no diagnosis as reference. A comparison with radiologists or lung function would be the second study.
