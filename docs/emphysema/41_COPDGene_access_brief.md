# 41 COPDGene access brief (for a faculty sponsor)

**Status:** draft for discussion. Nothing has been applied for, registered for, accepted or downloaded. This is not legal or compliance advice; the institution and the data providers decide.
**Prepared:** 2026-12-22 (Phase 6). Builds on [36](36_external_datasets_COPDGene_MESA.md) and [25](25_external_dataset_feasibility.md).

## 1. Purpose and research objectives

ThoraxCheck is a non-commercial, exploratory research project. It compares quantitative CT (QCT) emphysema measures (LAA-950, LAA-910, Perc15) with emphysema scores from three vision-language models (VLMs): COLIPRI and CT-CLIP (contrastive models) and NV-Reason-CT (a generative model). All of them run locally on one GPU workstation. No model is trained or fine-tuned.

So far all development data come from CT-RATE: one hospital, with labels taken from report text, which are not a reference standard. Observations to date:
- LAA-950 is strongly affected by the reconstruction kernel.
- The VLM scores change less between paired reconstructions but are sensitive to crop placement.
- There is no independent visual reference yet.

COPDGene would let us test these observations against independent visual grades on a second, multi-centre data source.

| RQ | Question | What COPDGene would add |
|---|---|---|
| RQ1 | How do reconstruction differences affect QCT emphysema measures? | Paired soft/sharp reconstructions of the same acquisition |
| RQ2 | Are VLM emphysema signals stable across paired reconstructions? | The same pairs, on a source the models were not documented to have seen |
| RQ3 | How do anatomical coverage and crop placement affect model predictions? | Multi-scanner, full-inspiration scans of varied lung size |
| RQ4 | Do QCT and VLM signals give complementary evidence against an independent visual assessment? | Fleischner visual grades scored by trained analysts, with radiologist adjudication |

## 2. What we would need

**2.1 CT acquisitions**
- Required: baseline (Phase 1) inspiratory CT in DICOM with original HU.
- Strongly preferred: both reconstructions of the same inspiratory acquisition (e.g. a soft and a sharp kernel).
- Optional: expiratory CT, used only for descriptive QA; it is not in the current research questions.
- Size: a stratified subset of a few hundred participants would be enough. We do not need the full cohort.

**2.2 Visual emphysema grades**
- Fleischner-style centrilobular grade (none, trace, mild, moderate, confluent, advanced destructive) and paraseptal grade (none, mild, substantial). Emphysema presence follows from these grades.
- Reader information if available: reader count, adjudication flag, and agreement with the adjudicated score.
- Note: in COPDGene these grades come from trained research analysts, with discordances adjudicated by a thoracic radiologist, not from physicians reading every scan.

**2.3 Subtype and regional annotations:** panlobular or other subtype flags, and zone or lobe extent if it exists. Whether regional visual scores were recorded is unknown.

**2.4 Quantitative measures:** whole-lung and, if available, lobar LAA-950, LAA-910 and Perc15 (and lung volume) from the study's own pipeline, with the software named and the reconstruction each value was computed on.

**2.5 Reconstruction metadata:** kernel, slice thickness and interval, scanner make and model, dose (CTDIvol/DLP), reconstruction method (FBP or iterative). We expect most of this in the DICOM headers.

**2.6 Image–annotation linkage:** a subject ID and visit (phase) ID that link each DICOM series to its visual grades and QCT values, plus a series-level key that identifies which reconstruction the QCT values were computed on.

## 3. Known model training exposure

| Model | COPDGene named as training data? | Basis |
|---|---|---|
| CT-CLIP | Not named. Trained on CT-RATE | Model paper, per [06b](06b_model_capability_overlap_matrix.md); not re-read on 2026-12-22 |
| COLIPRI | Not named. Pre-trained on CT-RATE and NLST (vision-only); evaluated on RAD-ChestCT | arXiv 2510.15042v3, full text searched 2026-12-22 |
| NV-Reason-CT | Not named. Trained on CT-RATE, CancerVerse and an "NIH internal" set (15,991 cases) whose source cohorts are not described. Encoder initialised from COLIPRI | arXiv 2609.27511v2, full text searched 2026-12-22 |

- "Not named" is not proof of independence. The NV-Reason-CT "NIH internal" set cannot be ruled out.
- Other public COPDGene-trained models exist, for example DrasCLR (self-supervised on COPDGene CT) and the Humphries et al. 2020 Fleischner classifier (literature, [36](36_external_datasets_COPDGene_MESA.md)). They are not part of our pipeline. Any model of that kind would not be external on COPDGene.

## 4. Access routes and requirements

**Route A: dbGaP and BioData Catalyst (BDC)**
- Studies:
  - CT images: **phs004023** (COPDGene imaging substudy, DICOM);
  - phenotypes: **phs000179** (parent study).
- Consent groups listed for the imaging data on BDC: c1 HMB and c2 DS-CS.
- Request: the PI submits a Data Access Request (DAR) with a research-use statement. The institutional Signing Official (SO) reviews and co-signs it. A Data Access Committee then reviews it.
- PI eligibility: a permanent, professor-level position (or senior researcher) with an eRA Commons account.
- IRB: approval only where the consent group requires it. The DS-CS group may limit use to COPD-related research; the DUC wording has not been read.
- Term: access lasts one year and can be renewed. Annual reports are due, and at close-out the SO confirms the data were destroyed.
- Security (NOT-OD-24-157, in effect since 25 January 2025):
  - Approved users attest that their institution meets NIST SP 800-171.
  - Third-party or cloud systems used for the data need their own attestation.
  - The notice is written for controlled-access human **genomic** data. Whether it binds an imaging-only substudy is unknown, so plan as if it does.

**Route B: COPDGene ancillary study**
- Submit a REDCap proposal, reviewed by the Ancillary Studies and Publications Committee (and the Executive Committee).
- Required: IRB review at the home institution, and a data use agreement with National Jewish Health before release.
- Manuscript proposals and final drafts are reviewed (protocol p. 31–33).
- Older (2014) ancillary policy terms, possibly outdated: a COPDGene co-investigator, transfer costs, and data "not be directly accessible from the internet".

## 5. Local versus hosted processing

- A BDC request-for-comments page (RFC #11, 2021, status "Comment only") states that BDC policy "does not allow download of source data outside the cloud ecosystem". Whether this binds phs004023 images today is **unknown**.
- If Route A requires in-platform processing, our local-only design would need either:
  - GPU inference inside BDC (Seven Bridges or Terra), with model weights brought in under a separate policy check and cloud costs; or
  - Route B, if the ancillary DUA allows local download to a secured workstation.
- Our workstation's NIST SP 800-171 status has not been assessed.

## 6. Institutional and faculty responsibilities

- **Faculty sponsor:**
  - is the dbGaP PI or ancillary study PI;
  - owns the research-use statement;
  - is accountable for compliance, annual reports and close-out;
  - adds project staff as authorised personnel.
- **Signing Official:** co-signs the DAR or DUA and confirms data destruction at close-out.
- **IRB:** issues a determination or approval for secondary use of de-identified data.
- **Institutional IT security:** confirms or attests that the workstation (or the cloud workspace) meets NIST SP 800-171: encryption, access control, logging and patching.
- **Project team:** works locally only, keeps a written data-flow record, trains no model and keeps none built on the data, and publishes aggregates only, subject to the publication review.

## 7. External AI sharing restrictions

- **NIH rule (NOT-OD-25-081, March 2025):** controlled-access data may not be shared with public generative-AI tools through prompts. Generative AI models built on the data count as data derivatives and may not be retained after close-out. The notice addresses genomic data; we will apply it to imaging data too.
- **Our own policy is stricter.** We never send images, reports, or patient-level derived data (measurements, model outputs, grades, even under research codes) to any external AI service, **including the project's external AI research reviewer**. Only aggregate statistics would leave the workstation, and only where the DUC or DUA allows it.
- All three VLMs run as local weights with no network calls during inference.

## 8. Confirmed vs needs verification

Access date for all URLs: 2026-12-22.

| Capability | Status | Source |
|---|---|---|
| COPDGene CT images in dbGaP as DICOM; about 9,500 participants with CT; one file set per on-site visit | **CONFIRMED** | https://www.ncbi.nlm.nih.gov/projects/gap/cgi-bin/study.cgi?study_id=phs004023.v1.p2 |
| Parent study phs000179 includes inspiratory and expiratory CT | **CONFIRMED** | https://www.ncbi.nlm.nih.gov/projects/gap/cgi-bin/study.cgi?study_id=phs000179.v6.p2 |
| phs004023 on BDC, consent groups c1 HMB, c2 DS-CS (listed as planned Q3 2025) | **CONFIRMED** (planned listing; live status not re-verified) | https://bdcatalyst.gitbook.io/biodata-catalyst-documentation/written-documentation/release-notes/2025-07-15-bdc-release-notes |
| dbGaP PI eligibility, SO co-signature, DAC review, one-year term, close-out | **CONFIRMED** | https://grants.nih.gov/policy-and-compliance/policy-topics/sharing-policies/accessing-data/dbgap |
| Ancillary route: REDCap proposal, committee review, home IRB, DUA with National Jewish Health; outside requests otherwise go to dbGaP; images also visually scored by the Imaging Core | **CONFIRMED** | https://copdgene.org/P4/1_COPDGene_10.0_Protocol_Jun_13_2023.pdf (pp. 31–33) |
| NIST SP 800-171 attestation (genomic data wording) | **CONFIRMED** (applicability to imaging UNKNOWN) | https://grants.nih.gov/grants/guide/notice-files/NOT-OD-24-157.html |
| No controlled-access data into public generative AI; models are derivatives | **CONFIRMED** (genomic wording) | https://grants.nih.gov/grants/guide/notice-files/NOT-OD-25-081.html |
| No download of source data outside BDC | **CONFIRMED as RFC text only** (2021, "Comment only"); current binding status UNKNOWN | https://bdcatalyst.gitbook.io/biodata-catalyst-documentation/community/request-for-comments/nhlbi-biodata-catalyst-ecosystem-security-statement |
| Fleischner CLE grades by trained analysts, two reads, radiologist adjudication (first 4,000 participants; 3,171 analysed) | LITERATURE | Lynch et al., Radiology 2018, PMC6122195 |
| Visual scores for about 9,650 participants; paraseptal 3-level scale | LITERATURE | Sci Rep 2023, PMC10465555 |
| Paired kernels (Siemens B31f/B45f, GE STANDARD/BONE), sub-mm slices | LITERATURE | Regan et al., COPD 2010; Gallardo-Estrella et al., Eur Radiol 2015 |
| LAA-950 / Perc15 computed by the study (whole lung and lobar) | LITERATURE | multiple COPDGene papers |
| Visual grades included in the dbGaP/BDC release | **UNKNOWN** | not found on dbGaP study pages |
| QCT variables (whole lung, lobar) in the release, and which series they came from | **UNKNOWN** | — |
| Both reconstructions distributed in phs004023 | **UNKNOWN** | study page does not mention kernels |
| Local download of BDC images allowed | **UNKNOWN** | see RFC row |
| Local AI inference allowed under the DUC or ancillary DUA | **UNKNOWN** | — |
| Training exposure of the three VLMs | Not named in COLIPRI or NV-Reason-CT papers; CT-CLIP not re-read; NV-Reason-CT "NIH internal" set UNKNOWN | arXiv 2510.15042v3; arXiv 2609.27511v2 |
| Review timelines | **UNKNOWN** | not stated on the NIH page |

## 9. MESA (secondary option)

- **Visual reads:** the MESA COPD Study has visual CLE/PSE/PLE scoring by chest radiologists on about 318 scans (literature), but most scans were read by a single reader.
- **Access:** through the MESA Coordinating Center with a MESA sponsor, and a Data and Materials Distribution Agreement whose "data" include CT scans (official, per [36](36_external_datasets_COPDGene_MESA.md); not re-verified on 2026-12-22).
- **Agreement terms:** no transfer of data or derivatives, encrypted storage, manuscript review 30 days before submission, annual reports, destruction after at most 5 years.
- **Limits:**
  - dbGaP phs000209 lists no lung images;
  - single soft reconstruction, so no paired kernels;
  - no public route to the images.
- **Recommendation:** pursue MESA only if COPDGene fails, or as a physician-read complement.

## 10. What we are NOT asking for or doing

- Not asking for genotype, omics, biospecimens, or identifiable or limited-dataset information (e.g. dates).
- Not training, fine-tuning or retaining any model on COPDGene data.
- Not sending any COPDGene image or patient-level value to any external service or AI tool, including our AI reviewer.
- Not redistributing data, and not linking COPDGene to other datasets at the participant level.
- Not making clinical, diagnostic or commercial claims.
- Not applying, registering or contacting anyone before the faculty sponsor agrees.

## 11. Questions for faculty

1. Are you willing to act as PI (dbGaP) or ancillary study PI, and do you hold an eRA Commons account?
2. Who is our Signing Official, and has the institution made NIST SP 800-171 attestations before?
3. Do you prefer Route A (dbGaP/BDC), Route B (ancillary study), or an inquiry first (draft in [42](42_COPDGene_inquiry_DRAFT.md))?
4. Would the IRB treat this as non-human-subjects research or as exempt secondary use?
5. If images must stay inside BDC, is cloud GPU inference acceptable, and who pays?
6. Do you have contacts in COPDGene who could act as co-investigator?
