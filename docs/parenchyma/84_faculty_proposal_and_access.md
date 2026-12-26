# 84. Faculty proposal and access to outside data

*2026-12-26. **Draft. Nothing was sent, requested, registered or accepted.** Refines `79` and `docs/emphysema/25`. Section 1 is for a faculty sponsor; section 2 is the evidence behind it.*

## 1. Proposal for a faculty sponsor (draft)

**Title.** How the choice of lung region and image reconstruction changes CT emphysema measurement

**Problem.** LAA-950 is the share of lung voxels at or below −950 HU. It changes with the lung region measured and with the reconstruction kernel. We do not know how much this matters near a proposed research value of 5 %. Of 79 patients we could measure, one lay between 3 and 8 % and none at 5 % or above. A source chosen for COPD should contain more such patients.

**What we ask of you.** Act as principal investigator. Help to find the institution's signing official, the ethics route and approved storage. Agree on the clinical questions below.

**Three separate questions**

| | Question | Compared with | Can show | Cannot show |
|---|---|---|---|---|
| A | Is the calculation right? | other software, **same mask** | same counts and volumes | correct lung masks |
| B | Does the whole chain agree? | published or shared results per scan, **each with its own mask** | size of the differences between programs | which one is right |
| C | Does it match what physicians see? | independent blinded readings | agreement with readers | a diagnosis |

**Endpoints (proposed)**
- *Main:* difference in LAA-950 between lung definitions A to D in the same patient, in percentage points, against a clinical difference fixed in advance.
- *Second:* sharp minus soft reconstruction; agreement with visual grade; share of failed scans.

**Design (proposed)**

| Topic | Plan |
|---|---|
| Sample | one scan per patient; random order within LAA groups <1, 1–3, 3–5, 5–8, 8–15 and ≥15 %; about 70 patients as a starting point, recalculated when the clinical difference is known |
| Groups for analysis | scanner maker, kernel, slice thickness and breath are never pooled without being shown separately |
| Reference | at least two readers who do not see the numbers or each other; a third decides disagreements. Existing COPDGene grades came from **trained analysts**, with a thoracic radiologist for larger disagreements. They are not blinded physician readings |
| Separation | patients for setting up and for testing are split once, before any result; no patient, repeat visit or second reconstruction appears in both. No model is trained. Any overlap with training data of the segmentation program is checked and reported |
| Missing scan information | separate "incomplete" group; not compared with 5 % |
| Failed or refused scans, bad masks | counted with the reason in every group. No replacement by hand. Masks reviewed by a qualified person |
| Order of decisions | lung definition and clinical difference are agreed **before** any comparison is seen |
| Data protection | ethics review, data use agreement, storage named in the agreement, no online AI services, no attempt to identify anyone |
| Publication | group results only; check the terms on review, acknowledgement and small groups before writing |

**Where we stand.** Calculation and DICOM reading were checked against independent programs. A phantom size check met 3 of 5 limits. No physician has reviewed the lung masks. There is no comparison with visual grades or lung function.

*This is a proposed design. It is not a registered study and not a data request.*

## 2. What can be obtained, and how sure we are

*Public pages read on 2026-12-26. "Verified" means that the page says so. It does not mean that we have access.*

**COPDGene**

| Item | State | Detail |
|---|---|---|
| CT images | **verified; controlled access** | DICOM; about 9,500 participants with at least one file ([dbGaP phs004023](https://www.ncbi.nlm.nih.gov/projects/gap/cgi-bin/study.cgi?study_id=phs004023)) |
| Soft and sharp reconstruction of the same scan | **uncertain** | described for the study (`docs/emphysema/25`); the dbGaP page does not say which are included |
| Acquisition data | **uncertain** | DICOM headers may hold them; which fields remain after de-identification is not stated |
| Clinical data and lung function | **verified; controlled access, separate study** | 10,719 participants ([dbGaP phs000179](https://www.ncbi.nlm.nih.gov/projects/gap/cgi-bin/study.cgi?study_id=phs000179)) |
| Visual emphysema grades | **uncertain; probably needs a proposal** | not named on either page. A study of about 9,650 graded scans worked under an ancillary study ([paper](https://www.nature.com/articles/s41598-023-40116-6); its data statement could not be opened again today) |
| Lung masks | **not found** | – |
| Permitted uses | **partly verified** | consent groups "health/medical/biomedical" and "COPD and smoking" ([NCPI](https://ncpi-data.org/research/studies/phs000179)). The full agreement was not read; ethics or non-profit conditions are open |

**Ways in.** (a) dbGaP: the principal investigator and the institution's signing official apply together through NIH accounts; an NIH committee decides; partners at other institutions apply separately. (b) An ancillary study proposal to COPDGene ([protocol](https://copdgene.org/P4/1_COPDGene_10.0_Protocol_Jun_13_2023.pdf)). Both may be needed.

**QIBA benchmark (50 COPDGene participants)**

| Item | State |
|---|---|
| Images | **uncertain.** The 2019 profile says access was by request ([profile](https://qibawiki.rsna.org/images/c/c9/QIBA_CT_Lung_Density_Profile_062619-appendix-resolved.pdf)). RSNA wrote in 2023 that the image warehouse is no longer maintained ([FAQ](https://qibawiki.rsna.org/images/d/d3/09.07.2023_LINK_to_FAQ_PDF_document2.PDF)). No new location found |
| Results per scan and program | **not published**; needs permission |
| Lung masks | **not found** |
| Exact lung definition per program | **not found** |

**What the benchmark could validate.** With images only: that our program runs on them, and how methods A to D differ. With results per scan as well: question B. With their masks too: question A. **Never question C**, because it holds no physician reference.

## 3. Changes to the RSNA inquiry in `79` §1

The text stays a draft. Two changes:
- Replace "a program that measures low-density lung on CT" with "a research program, not clinically validated, that measures low-density lung on CT".
- Question 1 becomes: "RSNA's 2023 FAQ says that the Quantitative Imaging Data Warehouse is no longer maintained. Is this image set still available, and who holds it now?"

It needs a named human sender and the lead's approval.

## 4. Before anything is sent

1. A faculty sponsor agrees.
2. The clinical lead has answered `75`, at least questions 1, 5 and 6.
3. PQ-05 has had its human review (`74`).
4. The lead approves the final text and the sender.

The amendment in `76` §5 stays **proposed**.
