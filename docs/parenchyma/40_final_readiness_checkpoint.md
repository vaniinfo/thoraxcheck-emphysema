# 40. Parenchyma: final clinical readiness checkpoint

*2026-12-25. Work stopped here to wait for human QA and clinical feedback.*

*Done in this round:*
- *no new experimental phase, no download, no segmentation, no inference;*
- *no access to Cohort C or institutional data;*
- *nothing distributed, committed or pushed.*

*The AI assistant did not view any CT image or screenshot. Every result below is an automated check unless it is marked as a human item. **No human visual QA or usability test has taken place.***

## 1. Decisions recorded (`32`)

| Decision | Recorded effect |
|---|---|
| Revised technical exclusion rules approved for future development runs | Phase 2 cohort (33 scans) and its results preserved unchanged |
| PQ-95, PQ-98 | stay excluded until local human review (`33` §8) |
| QCT engine 1.0.0 | approved for new development work; frozen engine and results kept |
| Delivery | standalone HTML default; binary folder option kept for unusually large scans |
| Demonstration cases PQ-05, PQ-52, PQ-74 | provisionally approved, subject to visual QA and sharing permissions |
| 15 % whole-lung criterion (Q-C1) | unresolved, pending clinical clarification |

## 2. Final viewer changes: v1.13 (`35`)

Changes:
- method names (Whole lung / Edge-trimmed lung / Lung minus segmented vessels and airways / Edge-trimmed lung minus segmented vessels and airways), with A–D kept as identifiers;
- a headline with whole-lung LAA-950, measured volume, low-attenuation volume and segmented volume;
- larger fonts and a larger histogram on a % scale;
- explicit "segmented only" wording;
- the restored **circular ROI tool**: yellow outline, move, resize, clear; three views; native HU; physical mm; padding excluded; local 2D wording.

| Automated check | Result |
|---|---|
| 43 v1.13 pages (3 clinical + 2 demo + 33 QC + 5 addendum QC) | all lossless; all numbers equal the source runs |
| Historical pages (PV4, PV6, PD1; 43 pages) and the frozen viewers | unchanged (hashes); v1.12 rebuild byte-identical |
| ROI tests (synthetic geometry vs an independent RAS-mm reference; fractional HU; padding; mouse draw / move / resize; outline position after zoom, pan, panel, full screen, restore, fit; page numbers byte-identical before and after) | 83 / 83 (5 pages) and 38 / 38 (2 demo pages) |
| Viewer regression (38 checks) | 38 / 38 on 7 pages |
| Display suite | 26 / 26 (QC 25 / 25) on 4 pages; PQ-21 at 5 window sizes |
| pytest | 615 passed, 4 xfailed |

## 3. Human QA instructions (`33`, `34`)

- **START HERE (`33`).** An ordered list of the 38 QC pages; the 12 detailed-review scans are marked:
  - PQ-04, PQ-05, PQ-21, PQ-41, PQ-47, PQ-71, PQ-73, PQ-88;
  - addendum: PQ-46, PQ-61, PQ-75, PQ-94.
- For each check it says:
  - which outlines to turn on and which structures to inspect;
  - what counts as an obvious problem;
  - how to code the result: PASS / CONCERN / FAIL / CANNOT_ASSESS;
  - which findings go to a physician.
- The technical reviewer (student) does Level 1 only. The qualified reader assesses anatomical accuracy.
- The register has new columns `qc_page_v113`, `reviewer_role` and `physician_review_needed`, plus a backup copy. **All 38 rows are PENDING.**
- A separate 18-item usability checklist for the three demonstration pages (`34`), with a CSV in the package. **Not tested.**

## 4. Public DICOM validation proposal (`36`)

| Item | Content |
|---|---|
| Candidates | 8 TCIA / IDC collections with original DICOM and stated licences: LIDC-IDRI (CC BY 3.0), RIDER Lung CT (CC BY 4.0), NSCLC-Radiomics (CC BY-NC 3.0, documented missing slices), Lung-PET-CT-Dx (CC BY 4.0), Phantom FDA (CC BY 4.0), RICORD (CC BY-NC 4.0), QIN-LUNG-CT, NLST. CT Lymph Nodes was rejected (converted to DICOM) |
| Proposed set | about 15 series |
| Protocol | V1–V9: series choice, stored values, HU conversion, order and spacing, orientation, pixel spacing, padding, physical volume, air / aorta sanity |
| Reference readers | 3D Slicer, SimpleITK / GDCM, DCMTK |
| Status | **Nothing downloaded.** Needs the lead's approval; LIDC stays paused unless she allows a loader-test use |

## 5. Segmentation reference inventory (`37`)

| Use | Candidates |
|---|---|
| Best fit for our artery / vein / airway masks | **AirRC** (CC BY 4.0; semi-automatic with manual correction; LUNA16 scans) |
| Small airway check | **AeroPath** (CC BY 4.0, 27 scans) |
| Partial only | PARSE (CTPA, no-derivatives, challenge-only); HiPaS (no geometry in files); CARVE14; VESSEL12 (points only); ATM'22 (model-seeded labels) |
| Not independent | the TotalSegmentator dataset |

**None can evaluate the masks of our own 33 scans.** Comparing would need our segmentation run on their CT, which is out of scope. Nothing was downloaded.

## 6. Institutional data requirements (`38`)

The PACS requirements (`04`), the institutional requirements (`52`), the noise methodology (`22`) and the readiness checklist (`29`) now list:
- kernel;
- slice thickness and spacing (every slice position);
- pixel spacing;
- CTDIvol and other dose fields;
- contrast;
- inspiratory status;
- scanner manufacturer and model;
- reconstruction algorithm;
- paired soft / sharp reconstructions.

They also state that display smoothing does not correct acquisition-related variability, and that no correction factors are applied.

## 7. Physician demonstration package (`39`)

- Complete proposed README text: `39`, also `README_for_physicians_DRAFT.md` in the package.
- Pages (v1.13, local, **not distributed**):
  - DEMO-A `<archive>\runs\PD2_physician_demo_package_v113_20261225\pages\PQ-05_clinical.html` (79.8 MB, soft kernel)
  - DEMO-B `<archive>\runs\PD2_physician_demo_package_v113_20261225\pages\PQ-52_clinical.html` (104.3 MB, sharp kernel)
  - DEMO-C `<archive>\runs\PD2_physician_demo_package_v113_20261225\pages\PQ-74_clinical.html` (49.6 MB, soft kernel)
- Correction to the PD1 draft: DEMO-B is "of the remaining suitable scans, the largest change". PQ-05's change (0.174 points) is larger than PQ-52's (0.116).

## 8. Remaining blockers

| Blocker | Owner |
|---|---|
| Level 1 visual QA, 38 scans | study team (technical reviewer) |
| Level 2 visual QA, 12 scans (+ PQ-52, PQ-74 recommended) | qualified reader |
| Local review of PQ-95 and PQ-98 | qualified reader, then the lead |
| Usability checklist on a physician-type laptop (real full screen, readability, ROI use) | study team, then one physician if the lead agrees |
| Approval of the README text; confirmed permission to show the embedded CT images to the named physicians | lead |
| Q-C1: which measurement the 15 % criterion is for | clinical lead |
| Public DICOM test set: approval to download about 15 series (`36`) | lead |
| Any external segmentation evaluation (`37`): would need a download and a segmentation run, so a new decision | lead |
| Institutional data: ethics / IRB approval, data-use agreement, PACS export (`04`, `52`) | institution, lead |

## 9. Addendum (same day): control parity audit and v1.14

- **Control parity audit** (`41`): the original QCT demonstration pages (QD1 DEMO-1 and DEMO-2, identical code) were compared control by control with v1.13. Controls that may have been lost in the redesign:
  - right / left lung and upper / lower regions;
  - single-lobe highlight;
  - drag-to-window;
  - one-click "all outlines off";
  - single-view cross-hair;
  - ROI lobe share;
  - Median HU column;
  - scan acquisition facts.

  Neither version has export, screenshot or a scale bar. 3D is intentionally not restored. Recommendations only; not implemented.
- **v1.14** (`42`), at the lead's request: MIP 10 mm restored and MinIP 10 mm added (display only; all three views; native HU before windowing; badge with the images and mm; return to native for outlines and ROI).
  - All 43 pages were rebuilt: `<archive>\runs\PV8_parenchyma_viewer_v114_20261225_181804\`. All are lossless, with numbers equal to the runs.
  - The v1.13 rebuild is byte-identical, and 46 historical pages (v1.13 and QD1) are unchanged.
  - The register has a `qc_page_v114` column; all rows are still PENDING. START HERE (`33`) points to the v1.14 pages.
- **Demonstration package now v1.14** (PD2 kept unchanged):
  - DEMO-A `<archive>\runs\PD3_physician_demo_package_v114_20261225\pages\PQ-05_clinical.html`
  - DEMO-B `<archive>\runs\PD3_physician_demo_package_v114_20261225\pages\PQ-52_clinical.html`
  - DEMO-C `<archive>\runs\PD3_physician_demo_package_v114_20261225\pages\PQ-74_clinical.html`
- The README draft (`39`) explains MIP and MinIP, with a caution that MinIP exaggerates low attenuation. The usability checklist (`34`) has 2 new items (20 in total).
