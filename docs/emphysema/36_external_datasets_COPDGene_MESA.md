# 36 External datasets (D6): COPDGene and MESA access investigation

Phase 5 brief §9.

**What was done**
- Public web sources only: official study sites, dbGaP, BioLINCC, NIH notices and PubMed.
- Done on 2026-12-22 by a research sub-task, then summarised here.
- Five public policy and protocol PDFs were fetched only to read their text, then deleted.

**What was not done:** no registration, application, sign-in, acceptance of terms or download of study data.

**Verification**
- One key fact was re-checked directly: the dbGaP phs004023 page (see table).
- The other URLs are from the sub-task and were not each re-opened.
- This is not legal advice.

Confidence labels:
- **[OFF]** confirmed from an official source;
- **[PAPER]** from a peer-reviewed paper;
- **[NF]** not found or not verified.

## 1. COPDGene

| Item | Finding | Source | Conf. |
|---|---|---|---|
| Routes | dbGaP for researchers outside the study; an ancillary-study route (DUA with National Jewish Health, committee review, home-institution IRB) | copdgene.org/P4/1_COPDGene_10.0_Protocol_Jun_13_2023.pdf (pp. 31–33) | OFF |
| Ancillary terms (2014 policy, may be outdated) | a COPDGene investigator as co-investigator; transfer costs paid by the requester; manuscript approval; no redistribution; data "not be directly accessible from the internet" | copdgene.org/P2/ASP-Policies&Procedures_06Nov2014.pdf | OFF (dated) |
| CT images | dbGaP substudy **phs004023.v1.p2**: "This study contains CT imaging files, obtained at each of the on-site visits"; "CT files are DICOM"; "Roughly 9,500 of the participants have one or more CT imaging files". **Re-checked directly 2026-12-22.** | ncbi.nlm.nih.gov/projects/gap/cgi-bin/study.cgi?study_id=phs004023.v1.p2 | OFF |
| Hosting | images on NHLBI BioData Catalyst (BDC); consent groups c1 HMB, c2 DS-CS | BDC release notes 2025-07-15 | OFF |
| Local download | a 2021 BDC request-for-comments states that source data may not be downloaded outside the cloud ecosystem; current binding status unknown | BDC ecosystem security statement (RFC) | NF |
| Visual Fleischner grades | scored by trained analysts (two readings per CT) for 3,171 participants; whether they are distributed via dbGaP is unknown | PMC6122195 (Lynch et al.) | PAPER / NF |
| Quantitative measures | LAA-950 (3D Slicer, VIDA) in papers; per-scan distribution via dbGaP not confirmed | dbGaP phs000179 | PAPER / NF |
| Reconstruction | inspiratory and expiratory; Siemens B31f/B45f 0.75 mm, GE STANDARD 0.625 mm, Philips B 0.9 mm | Regan et al., COPD 2010 (via secondary papers) | PAPER |
| Training exposure | Humphries et al., Radiology 2020 (Fleischner classifier, 2,407 participants); DrasCLR pretrained on all COPDGene CT (public weights). Exposure of the project's CT VLMs: unknown | PMID 31793851; PMC10872608 | PAPER / NF |

## 2. MESA (Lung / COPD)

| Item | Finding | Source | Conf. |
|---|---|---|---|
| Routes | a paper or ancillary proposal through the Coordinating Center with a **MESA sponsor** (senior MESA author); BioLINCC distributes datasets only, with no lung study listed | mesa-nhlbi.org/researchers; biolincc.nhlbi.nih.gov/studies/mesa | OFF |
| Agreement | Data and Materials Distribution Agreement (DMDA). "Data" explicitly includes "computed tomography scans". No transfer of data or derivatives; encrypted storage off public platforms; manuscripts to MESA 30 days before submission; annual report; maximum 5 years, then destruction | MESA_DMDA_Version_11.06.2023; DMDA instructions 3.21.24 | OFF |
| dbGaP | phs000209 lists no lung or imaging substudy | dbGaP | OFF |
| Lung CT for outsiders | no public channel found | — | NF |
| Visual subtypes | MESA COPD study: CLE/PSE/PLE scored visually in 318 smokers (κ 0.70); distribution unknown | Smith et al., Am J Med 2014 | PAPER / NF |
| Quantitative and reconstruction | Exam 5 full-lung CT (~3,200), VIDA; 0.625–0.75 mm; GE and Siemens | arXiv 2402.18383, 2501.08902 | PAPER |
| Training exposure | MESA images were used in emphysema-subtype learning papers (e.g. Yang et al., IEEE TMI 2021); no public foundation model found | — | PAPER |

## 3. NIH rules relevant to AI processing

- **NOT-OD-24-157 (from 25 Jan 2025).** Approved users of controlled-access data attest to NIST SP 800-171 (or ISO 27001/27002 outside the US). Third-party and cloud systems need their own attestation. The notice is worded for genomic data; whether it covers the imaging-only substudy is unknown.
- **NOT-OD-25-081.** Putting controlled-access data into public generative-AI tools breaks non-transferability. Models built on the data are data derivatives and may not be kept after closeout.
- **NOT-OD-25-083.** Excludes institutions in certain countries.
- **dbGaP requests** need the PI and the institutional Signing Official (both with eRA Commons accounts) and a Data Access Committee review.

## 4. Application requirements (summary)

- **COPDGene through dbGaP (phs004023 + phs000179):**
  - PI and Signing Official with eRA accounts;
  - a research-use statement and the DUC;
  - IRB approval if the consent group requires it;
  - security attestation;
  - probably BDC access, with cloud costs.
- **COPDGene ancillary study:**
  - REDCap proposal;
  - a COPDGene co-investigator;
  - IRB;
  - DUA with National Jewish Health;
  - committee approvals;
  - transfer costs;
  - manuscript review.
- **MESA:**
  - a MESA sponsor;
  - a paper or ancillary proposal;
  - DMDA signed by the PI and the institution, with the IRB letter;
  - encrypted storage, annual reports, 30-day review, destruction at the end.

## 5. Suggested strategy (a suggestion, not a decision)

1. **COPDGene first.** It is the only confirmed public route to DICOM plus published visual Fleischner grades.
   - **Before applying, confirm:**
     - whether the visual grades and LAA-950 are in the release;
     - whether images must stay inside BDC.
   - **If they must stay inside BDC:** the project's local-only design (all models run on the workstation) may not be allowed as it stands. Running models inside BDC would need its own policy check.
2. **In parallel, ask the COPDGene administrative core** whether an ancillary study would allow local processing and release of the visual grades.
3. **MESA second.** It needs a collaborator first.
4. **Prepare:**
   - Signing Official and eRA accounts;
   - an IRB determination;
   - the security status of the workstation;
   - a written plan: local processing only, no external AI service, no model training or retention.
5. **Training exposure.** Models trained on COPDGene (e.g. DrasCLR, the Humphries classifier) would not be external on COPDGene. The CT VLMs' own exposure must be checked before any "external" claim.

## 6. Open questions

- Whether images can be downloaded locally or are BDC-only.
- Consent-group limits: the DUC PDFs were not read.
- Whether the visual grades and per-scan quantitative values are in the dbGaP release, and how they link to DICOM series.
- Whether NIST 800-171 and NOT-OD-25-081 apply to imaging-only substudies.
- MESA lung CT availability and cost.
- Review timelines.
- The training exposure of the CT VLMs used here.
- Eligibility of the project's institution.

**Status:** nothing submitted, agreed or downloaded. The next steps need the project lead's decision.
