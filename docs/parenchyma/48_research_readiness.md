# 48. Research readiness, 2026-12-26

*For the project lead. Migration is closed (baseline `f567a73`). Preparation only: nothing was sent to physicians, downloaded or segmented, and **no human review has taken place**.*

## 1. Physician demonstration: technically ready, not cleared to show

- **File:** `runs\PD4_physician_demo_package_v115_20261225\pages\PQ-05_clinical.html` (79.9 MB, v1.15, SHA-256 `6154ebb0…f80ef`), unchanged since the freeze.
- **Still missing:** anatomical QA, usability check, README approval, and a decision on how it is shown.
- **Main obstacle:** the page contains the CT, and the CT-RATE terms do not allow redistribution of any portion. Showing it in person on the study workstation avoids handing over a copy.
- Details, minimum checks and short instructions: `44`.

## 2. Anatomical QA: ready to start

- Open `local\human_review\index.html`. It opens all 38 pages, guides each check and exports the answers.
- **Student:** 5 technical checks on all 38 scans. **Radiologist or chest physician:** 9 anatomical checks on 12 scans, plus every flagged scan.
- No real scan can yet be named as an example of a pass or a failure. The index uses drawings, and lists scans to look at closely from automated checks.
- Guide: `45`.

## 3. Usability: ready to start

All 31 items, in order of use, with the expected behaviour: `46`. Twelve are proposed as the minimum before a first demonstration.

## 4. Real-DICOM validation: set proposed, nothing downloaded

- 20 series, 1.6 GB, four vendors, openly licensed, no login. Thirteen test correct loading (one of these must be skipped) and seven must be refused.
- **Two loader gaps** should be fixed first: projection series (MIP, MinIP, averages) are accepted as ordinary CT, and the padding tag is read from the first file only.
- Rescale and padding values are not in the public catalogue. Whether the set covers them is known only after download.
- Plan: `47`.

## 5. Research portfolio

| | Strongest finding so far | What is missing most |
|---|---|---|
| R01 Volumetric measurement | reproduces all 38 archived measurements exactly | physician extent grades; scans near 15 % |
| R02 Vessel and airway exclusion | excluding segmented vessels and airway walls raised LAA-950 by 3.9–6.6 % of its value in the 7 scans at or above 1 % | reviewed masks |
| R03 Kernel and acquisition | sharp kernel higher in 60 / 60 pairs, median +9.06 points | phantom or repeat scans; physician reading of both |
| R04 Vision-language models | report-label AUROC 0.83 / 0.75, against 0.70 for LAA-950; difference inconclusive after correction | blinded physician reference; another hospital |
| R05 Physician assessment | none yet; tools prepared | physicians |

These are observations on development data from one hospital, not clinical results. Full summaries: `RESEARCH_TOPICS.md`.

## 6. Recommended sequence

| Step | Work | Workstream | Needs |
|---|---|---|---|
| 1 | Human checks of PQ-05 | R05 | lead, one radiologist |
| 2 | One supervised demonstration; ask which lung definition and criterion make clinical sense | R05, R01 | decisions 1–3 |
| 3 | Fix the two loader gaps; then the DICOM validation | R03 | decisions 4–5 |
| 4 | Anatomical QA of the other 37 scans; repeat methods A–D without failed scans | R02 | student, radiologist |
| 5 | **Kernel × exclusion:** does removing vessels and airways change the +9-point kernel gap? 60 existing pairs; all 120 images already have the masks | R02, R03 | decision 6; protocol frozen first |
| 6 | Scans around 10–20 % LAA-950, after the criterion's method is decided | R01 | new segmentation, later decision |
| 7 | Blinded physician pilot, then a validation protocol | R05, R04 | later decision |

Steps 1 and 3 can run at the same time. Step 5 is the best next computation: it joins the two best-supported lines and needs no download, segmentation or model. No new vision-language runs are recommended until physician readings exist.

## 7. Decisions requested

| # | Decision | Recommendation |
|---|---|---|
| 1 | How PQ-05 is shown | in person, on the study workstation; no copy handed over |
| 2 | Minimum checks for PQ-05 alone, instead of all three scans and 31 items each | accept the minimum in `44` §3 |
| 3 | Who does the anatomical check of PQ-05 | a radiologist or chest physician before the demonstration; otherwise in the same session, stated openly |
| 4 | Correct the two loader gaps | yes; new tests, no effect on frozen measurements |
| 5 | Download the 20 series (1.6 GB) and add a lossless-JPEG decoder package | yes to both, after decision 4 |
| 6 | Use the protected Cohort B pairs for step 5 | yes, with a protocol frozen before any value is computed |
| 7 | Commit these documents and the QA index tool locally | approved 2026-12-26, with a public push (D19) |

**Q-C1 stays open:** which method the 15 % criterion is meant for. It is a clinical question for the demonstration, not one the data can settle.
