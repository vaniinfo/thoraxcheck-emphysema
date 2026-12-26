# 25 External dataset feasibility for independent emphysema validation

**Status: planning only.** Desk research of public web pages on 2026-12-21. Nothing was applied for, registered for or downloaded. No project data was sent anywhere. Every claim has a source number in brackets (see section 6). "Not found" means we looked and did not find it. It does not mean "no".

Models in scope: COLIPRI, CT-CLIP, NV-Reason-CT (training data: [06b](06b_model_capability_overlap_matrix.md) sections 3 and 4). MedGemma has been removed from the active pipeline and is not assessed here.

What we want from a dataset:
- Independent **visual** emphysema reads by physicians (presence; ideally Fleischner subtype and grade).
- Original HU volumetric CT (DICOM).
- Ideally the same scan reconstructed with a soft and a sharp kernel.
- No overlap with the models' training data.

## 1. Summary

- No dataset meets every need. The best ones are NIH-funded US COPD cohorts. All need a formal proposal and a data agreement, and some need an institution that can sign for us.
- **COPDGene** has the most: about 9,650 baseline scans with Fleischner subtype and grade, and paired soft/sharp kernels. But the visual scores were made by trained research analysts, not physicians. A thoracic radiologist settled large disagreements.
- **MESA COPD** has the cleanest physician reference: four chest radiologists scored subtype extent on 321 scans. It is small and has only a soft kernel. The access route for images is not published.
- **NLST** is the easiest to get (TCIA, CC BY 4.0, no application). It has paired kernels and a radiologist yes/no emphysema flag (CDAS). But COLIPRI and NV-Reason-CT are **confirmed** to have trained on NLST images. It is not independent for them.
- LIDC-IDRI has no emphysema labels. UK Biobank has no CT. We found no grand-challenge emphysema CT dataset.

## 2. Dataset table

Abbreviations: Vis = visual. LAA-950 = % lung voxels below -950 HU. Perc15 = 15th percentile of the lung density histogram. DUA = data use agreement. DMDA = data and materials distribution agreement.

| Dataset | Access route | Institution needed? | Agreement | Volumetric CT | Original HU (DICOM) | Emphysema presence | Visual subtype | Visual severity | Quantitative (LAA-950 etc.) | Paired kernels | Scanner diversity | Patients (with visual scores) | Overlap with the three models |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **COPDGene** | dbGaP controlled access: phenotypes phs000179, CT images phs004023 (hosted on NHLBI BioData Catalyst) [S3, S4, S5]. Or a COPDGene ancillary study proposal [S6] | Yes for dbGaP: PI with permanent position, eRA Commons account, institutional Signing Official [S7, S8] | dbGaP Data Use Certification; ancillary route uses a data access certification form [S6, S8] | Yes. Inspiratory and expiratory, sub-mm slices [S9] | Yes, DICOM ("de-identified images") [S6]. Exact format on BDC not checked | Yes (Fleischner visual) [S1, S2] | Yes: centrilobular (6 grades) and paraseptal (3 grades) [S1] | Yes: Fleischner grade absent / trace / mild / moderate / confluent / advanced destructive [S1] | Yes, study-derived (used in many papers [S10]). Exact variable names in the release not checked | **Yes**. Siemens B31f + B45f; GE STANDARD + BONE [S9, S10] | Multi-centre, Siemens and GE, ≥16-row MDCT [S9] | About 10,000 enrolled [S9]; about 9,650 with baseline visual scores [S1]. Readers: trained research analysts "with no previous experience in radiologic interpretation"; disagreements >1 grade adjudicated by a thoracic radiologist [S2, S11] | **No known overlap.** Not named in any of the three model papers or cards. NV-Reason-CT's "NIH internal" set (15,991 cases) is not itemised, so overlap cannot be fully excluded [P3] |
| **SPIROMICS** | GIC at UNC: DMDA, then account and data request form. Raw DICOM, or machine-learning work, needs an **ancillary study proposal** [S12, S13] | Not stated [S12] | DMDA with UNC; recharge fees apply [S12] | Yes. Inspiration and expiration [S14, S15] | Raw DICOM available through the ancillary route [S13] | Partly. Fleischner visual subtypes scored in at least one sub-study [S16]. Cohort-wide visual reads not found | Yes in that sub-study (CLE, PSE) [S16] | Yes in that sub-study (Fleischner grades) [S16] | Yes, radiology centre does quantitative CT on all scans [S15] | **Yes**. Inspiration and expiration each at B35 (analysis) and B30 (radiologist reading), and vendor equivalents [S15] | Multi-centre, several vendors [S15] | 2,863 on BioLINCC [S14]. Number with visual scores not found. BioLINCC lists no images [S14] | **No known overlap** (same caveat on NV-Reason-CT "NIH internal") |
| **MESA COPD / MESA Lung** | Proposal to MESA Coordinating Center; DMDA for collaborators [S17, S18]. Image access route not published | Not stated. Collaboration with a MESA investigator appears expected [S18] | DMDA [S18] | Yes, full-lung CT [S19] | Not stated. Scans described at 0.625 mm, so likely DICOM | Yes [S19] | Yes: % of each lung zone with CLE, PLE, PSE [S20, S19] | Yes, as % extent per zone [S20] | Yes, percent emphysema in MESA Lung [S21] | **No**. B35 / Standard only [S19] | Siemens and GE 64-slice [S19] | MESA COPD: 321 scans (317 usable), **four chest radiologists** [S19, S20]. MESA Lung Exam 5: 3,205 with CT [S21]. Visual reads at Exam 5: not verified | **No known overlap** (same caveat) |
| **NLST via TCIA** | Public download with TCIA Data Retriever [S22] | No | CC BY 4.0; TCIA data usage policy [S22] | Yes, 26,254 subjects, 73,116 studies, about 11 TB [S22] | Yes, DICOM [S22] | Only in CDAS data (see next row). TCIA clinical subset has screen-level emphysema flags (`has_emphys`) [S23] | No | No | Not provided by the trial | **Yes**. Most studies have a soft and a sharp series from one acquisition: Siemens B30f/B50f, GE STANDARD/BONE or LUNG, Philips C/D or B/D [S24, S25] | Siemens, GE, Philips [S25]; multi-site | 26,254 | **CONFIRMED** for COLIPRI (vision-only pre-training on NLST, no patient exclusions, one random kernel per acquisition) [P2]. **CONFIRMED (inherited)** for NV-Reason-CT, whose encoder starts from COLIPRI [P3]. CT-CLIP: no known overlap |
| **NLST via CDAS** | Project proposal ("Data-only" or "Images"), NCI review, then Data Transfer and Use Agreement [S26] | Not stated [S26] | Data Transfer and Use Agreement [S26] | Same images as TCIA, also on hard drive [S26] | Yes | **Yes**: screening radiologist recorded "Emphysema" as an abnormality (`sct_ab_desc` = 59) [S27] | No | No (yes/no only) [S28] | No | Same as TCIA | Same as TCIA | 26,254. Readers: NLST site radiologists, single read, yes/no. Agreement with densitometry was "slight" in one sub-study [S28] | Same as TCIA row: **CONFIRMED** for COLIPRI and NV-Reason-CT |
| **ECLIPSE** | Clinical data: dbGaP phs001252. CT images: provided by GSK on request [S29] | dbGaP rules apply to clinical data [S7] | dbGaP DUC; separate GSK permission for images [S29] | Yes [S30] | Not stated | Yes, radiologist visual scores [S30] | "Predominant type" recorded [S30] | Yes, radiologist estimate of extent [S30] | Yes, LAA-950 (VIDA) [S30] | **No**. Low spatial frequency kernel only [S30] | Siemens and GE, multi-centre [S30] | About 1,972 with CT in the visual-score paper [S30]. Whether visual scores are in the dbGaP release: not found | **No known overlap** |
| **CanCOLD** | Sub-study proposal through the CanCOLD data portal, reviewed by a committee [S31] | No, but **data cannot leave Canada**. For international teams a CanCOLD analyst runs the analysis [S31] | Fees on cost recovery [S31] | Yes, inspiration and expiration, 1 mm [S32] | Not stated | Yes [S32] | Not stated in the source read | Yes, visual emphysema scores [S32] | Yes [S32] | Not stated | 9 Canadian sites, ≥16-row scanners [S32] | 1,561 at baseline [S32]. Two experienced chest radiologists; most scans read by one of them after a 50-case agreement check [S33] | **No known overlap** |
| **RAD-ChestCT** (public subset) | Zenodo restricted record, request permission [S34] | Not stated | CC BY-NC-ND 4.0, no redistribution [S34] | Yes | **No**: HU clipped to [-1000, 1000] and resampled to 0.8 mm, stored as .npz [S34] | Report-derived labels. Emphysema column likely but not checked [S34] | No | No | No | No | Single US health system | 3,630 volumes, 3,072 patients [S34]. No visual reads | **No known training overlap**, but COLIPRI and NV-Reason-CT already **published results** on it [P2, P3]. Not untouched |
| **Copenhagen CT Emphysema Database** (Sørensen et al.) | Direct download from author page [S35] | No | Free for research; no redistribution or commercial use [S35] | **No**: 115 single 2D slices and 168 patches [S35] | 16-bit TIFF, unit not stated [S35] | Yes (slice leading pattern) [S35] | Yes: NT, CLE, PSE, PLE [S35] | Yes, per-slice severity file [S35] | No | No. Sharp ("bone") kernel only [S35] | One GE LightSpeed QX/i [S35] | 39 subjects. Chest radiologist plus pulmonologist, consensus [S35]. Link to the Danish Lung Cancer Screening Trial: **not confirmed** on the page | No known overlap. **Not usable** for 3D models |
| **LIDC-IDRI** | TCIA public download [S36] | No | CC BY 3.0 [S36] | Yes | Yes, DICOM | **No emphysema labels** (nodules only) [S36] | No | No | No | Not checked | Multi-vendor | 1,010 | No known overlap. Not usable as a reference standard |
| **UK Biobank** | Not applicable | | | **No chest CT** in the imaging study [S37] | | | | | | | | | Not applicable |
| **Grand-challenge** | Search found no emphysema CT challenge with labels [S38] | | | | | | | | | | | | VESSEL12 has emphysema in some scans but no emphysema labels [S38] |

Not found / not verified:
- Whether COPDGene visual scores are in the dbGaP phenotype release or only through the ancillary route. One paper says to use dbGaP **and** submit an ancillary proposal [S1].
- The MESA route for raw CT images, and whether Exam 5 has radiologist visual subtype reads.
- SPIROMICS cohort-wide visual reads, and who did the reading in [S16].
- CanCOLD: whether raw images can be released at all (portal lists "CT scan" as a data type).
- The original source of the Copenhagen database (the candidate "Danish Lung Cancer Screening Trial" link).
- Whether the RAD-ChestCT public label file has an emphysema column.

## 3. Overlap with model training data

Classes: **CONFIRMED** = a model paper or card says it was used. **POSSIBLE** = same source family, or the model's data is undisclosed in a way that could include it. **NO KNOWN** = no document links them. "No known" is not proof of independence.

| Dataset | CT-CLIP | COLIPRI | NV-Reason-CT |
|---|---|---|---|
| NLST (TCIA or CDAS) | No known | **CONFIRMED**: MAE pre-training on about 72k NLST scans, no exclusions [P2] | **CONFIRMED (inherited)**: encoder initialised from COLIPRI [P3] |
| COPDGene | No known | No known | No known. "NIH internal" (15,991 cases) is not itemised [P3] |
| SPIROMICS | No known | No known | No known (same caveat) |
| MESA | No known | No known | No known (same caveat) |
| ECLIPSE | No known | No known | No known |
| CanCOLD | No known | No known | No known |
| RAD-ChestCT | Not checked | Evaluation only, published [P2] | Evaluation only, published [P3] |
| CT-RATE (our current data) | CONFIRMED [06b] | CONFIRMED [06b] | CONFIRMED [06b] |

Other facts behind this table:
- **CancerVerse** (NV-Reason-CT training, 22,720 cases) is a JHU/BodyMaps multi-cancer CT dataset with 13 tumour types (liver, kidney, pancreas, colon and others). It is on Hugging Face under CC BY-NC-ND 4.0 [S39, S40]. NV-Reason-CT used it only for cancer-focused questions, but it did take 4,668 chest crops from it [P3]. Its hospital source is not stated in what we read. We found no link to COPD cohorts.
- **"NIH internal"** (NV-Reason-CT): 15,991 training and 5,092 validation patients. Contents are not public [P3]. This is the main reason we cannot fully rule out overlap with US cohorts. It seems unlikely, but it is not documented.
- All three models share the CT-RATE training source, and NV-Reason-CT shares COLIPRI's encoder. On any external set their errors may be correlated.
- Using NLST would test COLIPRI and NV-Reason-CT on a source they have already seen as images (not with emphysema labels). It is still not independent.

## 4. Ranked recommendation

Ranking puts independent **physician** visual reads first, then data quality (DICOM, paired kernels), then size and ease of access.

1. **MESA COPD (MESA Lung)**. Why: four chest radiologists scored CLE, PLE and PSE extent by lung zone on every scan [S19, S20]. Original-resolution volumetric CT. No known overlap. Limits: only 321 scans; single soft kernel; image access route not published. Needs: contact with the MESA Coordinating Center, a paper or ancillary proposal (likely with a MESA co-investigator), and a DMDA.
2. **COPDGene**. Why: the largest Fleischner-scored set (about 9,650), subtype **and** grade, paired soft/sharp kernels on the same scan, DICOM. No known overlap. Limit: the visual scores come from trained non-physician analysts with radiologist adjudication [S2, S11]. Our own physicians could re-read a sample to check this. Needs: dbGaP request for phs000179 and phs004023 (PI with eRA Commons, institutional Signing Official, Data Use Certification) **and/or** a COPDGene ancillary study proposal.
3. **SPIROMICS**. Why: paired B35/B30 kernels for both inspiration and expiration [S15]; Fleischner visual subtypes exist for at least one sub-study [S16]. No known overlap. Limits: size of the visually scored subset unknown; raw DICOM and machine-learning use both need an ancillary study proposal [S13]; fees. Needs: DMDA with UNC, ancillary study proposal through CDART/MAST, committee review.
4. **ECLIPSE**. Why: radiologist visual severity and predominant type on about 1,972 subjects [S30]. Limits: soft kernel only; images only by GSK permission [S29]. Needs: dbGaP request (phs001252) plus a separate request to GSK.
5. **NLST (TCIA + CDAS)**. Why: free, immediate, huge, paired kernels, DICOM, radiologist yes/no emphysema flag. Limits: **confirmed** overlap with COLIPRI and NV-Reason-CT; yes/no single read with poor agreement with densitometry [S28]. Use: a reconstruction-robustness set, or a check for CT-CLIP only. Not an independent test of the lead model. Needs: nothing for TCIA images; CDAS project proposal and Data Transfer and Use Agreement for the abnormality tables.
6. **CanCOLD**. Why: radiologist visual scores, population cohort. Limit: data cannot leave Canada, so we could not run our models ourselves [S31]. Needs: sub-study proposal and fees; a CanCOLD analyst would run the analysis.
7. **RAD-ChestCT**. Report-derived labels, HU clipped and resampled, already used as a published test set by two of the models. Not a visual reference standard.

Not suitable: Copenhagen CT Emphysema Database (2D slices only; useful only to train or check readers on example patterns), LIDC-IDRI (no emphysema labels), UK Biobank (no CT).

Practical points for the lead:
- Ranks 1 to 4 all need an institution that can sign agreements. dbGaP also needs a PI in a permanent post with an eRA Commons account [S7, S8]. Check first whether the project has such an institution.
- None of these sources says it will send data to an individual without an institution.
- Our security rule (no CT to external endpoints) is not affected: these routes bring data **in**. Each agreement will add its own storage and security rules. Read them before applying.

## 5. Decisions made without explicit guidance

- MedGemma excluded from the overlap table because it is out of the active pipeline.
- MESA ranked above COPDGene because the brief puts physician visual reads first. If size and paired kernels matter more, swap ranks 1 and 2.
- RAD-ChestCT added though not on the candidate list, because two models already report results on it.

## 6. Sources

Model papers (as in [06b](06b_model_capability_overlap_matrix.md)):
- [P2] COLIPRI, arXiv 2510.15042 v3: https://arxiv.org/html/2510.15042v3
- [P3] NV-Reason-CT, arXiv 2609.27511 v2: https://arxiv.org/html/2609.27511v2

Datasets:
- [S1] Emphysema subtyping on thoracic CT using deep neural networks, Sci Rep 2023 (COPDGene, 9,650 subjects, Fleischner scales, access via dbGaP + ancillary proposal): https://www.nature.com/articles/s41598-023-40116-6 ; arXiv https://arxiv.org/pdf/2309.02576
- [S2] Lynch et al., CT-based visual classification of emphysema, COPDGene, Radiology 2018 (analyst readers): https://pubs.rsna.org/doi/full/10.1148/radiol.2018172294
- [S3] dbGaP approved requesters, phs000179 (lists phs004023 for CT imaging): https://www.ncbi.nlm.nih.gov/projects/gap/cgi-bin/GetAuthorizedRequestDownload.cgi?study_id=phs000179.v6.p2
- [S4] BDC release notes 2025-07-15 (COPDGene imaging phs004023): https://bdcatalyst.gitbook.io/biodata-catalyst-documentation/written-documentation/release-notes/2025-07-15-bdc-release-notes
- [S5] BDC PIC-SURE release notes, 28 January 2026: https://bdcatalyst.gitbook.io/biodata-catalyst-documentation/written-documentation/explore-available-data/pic-sure-for-biodata-catalyst-user-guide/release-notes/28-january-2026
- [S6] COPDGene 10.0 Protocol (ancillary study proposals; de-identified images): https://copdgene.org/P4/1_COPDGene_10.0_Protocol_Jun_13_2023.pdf ; older protocol https://copdgene.org/P2/CentralStudyProtocol_06%20Oct%202014.pdf
- [S7] NIH, How to request and access datasets from dbGaP: https://grants.nih.gov/policy-and-compliance/policy-topics/sharing-policies/accessing-data/dbgap
- [S8] dbGaP request procedures: https://dbgap.ncbi.nlm.nih.gov/aa/dbgap_request_process.pdf ; dbGaP FAQ https://dbgap.ncbi.nlm.nih.gov/beta/FAQs/data-access-requests/
- [S9] Regan et al., COPDGene study design, COPD 2010 (protocol table with kernels): https://www.tandfonline.com/doi/pdf/10.3109/15412550903499522
- [S10] Gallardo-Estrella et al., Normalizing CT data reconstructed with different kernels, Eur Radiol 2015 (COPDGene b31f/b45f, STANDARD/BONE): https://link.springer.com/article/10.1007/s00330-015-3824-y
- [S11] Emphysema progression at CT by deep learning, COPDGene, Radiology 2022 (radiologist adjudication): https://pubs.rsna.org/doi/full/10.1148/radiol.213054
- [S12] SPIROMICS, Obtaining data: https://www.spiromics.org/spiromics/obtaining-data
- [S13] SPIROMICS and SOURCE Ancillary Studies Policy v20241211: https://www5.cscc.unc.edu/spiromics/sites/default/files/documents/SPIROMICS_and_SOURCE_Ancillary_Studies_Policy_v20241211_FINAL.pdf
- [S14] BioLINCC SPIROMICS page: https://biolincc.nhlbi.nih.gov/studies/spiromics/
- [S15] SPIROMICS Radiology Manual of Procedures (revised 11/20/12): https://biolincc.nhlbi.nih.gov/media/studies/spiromics/Procedure%20Manuals/Radiology_Manual_of_Procedures.pdf
- [S16] Bhatt et al., Centrilobular emphysema and coronary artery calcification, SPIROMICS, Respir Res 2018: https://link.springer.com/article/10.1186/s12931-018-0946-1
- [S17] MESA home page: https://www.mesa-nhlbi.org/
- [S18] MESA publications and collaboration page: https://www.mesa-nhlbi.org/researchers/publications
- [S19] Häme/Angelini et al., MESA COPD texture prototypes, arXiv 1612.01820: https://arxiv.org/html/1612.01820
- [S20] Smith et al., Pulmonary emphysema subtypes on CT: the MESA COPD Study, Am J Med 2014: https://www.amjmed.com/article/S0002-9343(13)00844-9/fulltext
- [S21] Robust quantification of percent emphysema, MESA Lung, arXiv 2402.18383: https://arxiv.org/pdf/2402.18383
- [S22] TCIA NLST collection: https://www.cancerimagingarchive.net/collection/nlst/
- [S23] NLST Database Query Tool data dictionary (TCIA): https://www.cancerimagingarchive.net/wp-content/uploads/NLST_Database_Query_Tool_Data_Dictionary_2012_10_25-Revised-1-28-2014.pdf
- [S24] Krishnan et al., Multipath cycleGAN for NLST kernel harmonization, Med Phys 2025: https://pmc.ncbi.nlm.nih.gov/articles/PMC12596234/
- [S25] Harmonizing the NLST: kernel resolution and FOV compensation, PLOS ONE 2026: https://pmc.ncbi.nlm.nih.gov/articles/PMC13637926/
- [S26] CDAS NLST page: https://cdas.cancer.gov/nlst/
- [S27] CDAS NLST spiral CT abnormalities data dictionary (59 = Emphysema): https://cdas.cancer.gov/files/download/s4x07c3hld/sct_comparison_abnorm.dictionary.d040722.pdf
- [S28] AI-driven emphysema detection in LDCT, NLST subcohort (yes/no reads, slight agreement): https://pmc.ncbi.nlm.nih.gov/articles/PMC9156637/
- [S29] Radiomic analysis of CT in COPD, ERJ Open Res (ECLIPSE dbGaP phs001252; CT from GSK): https://publications.ersnet.org/content/erjor/12/3/01224-2025
- [S30] Gietema et al., Quantifying the extent of emphysema, ECLIPSE, Acad Radiol 2011: https://www.sciencedirect.com/science/article/abs/pii/S1076633211000535
- [S31] CanCOLD data access: https://cancold.ca/data-access/
- [S32] Quantitative CT and visual emphysema scores, CanCOLD, ERJ Open Res 2023: https://publications.ersnet.org/content/erjor/9/2/00523-2022
- [S33] Findings on thoracic CT, CanCOLD, PLoS One (reading design): https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0166745&type=printable
- [S34] RAD-ChestCT Zenodo record: https://zenodo.org/record/6406114 ; description https://glassboxmedicine.com/2022/07/21/rad-chestct-publicly-available-multi-abnormality-ct-scan-dataset/
- [S35] Computed Tomography Emphysema Database: https://lauge-soerensen.github.io/emphysema-database/ ; paper doi 10.1109/TMI.2009.2038575
- [S36] TCIA LIDC-IDRI collection: https://www.cancerimagingarchive.net/collection/lidc-idri/
- [S37] UK Biobank Imaging Data Symposium summary: https://community.ukbiobank.ac.uk/hc/en-gb/articles/31970445186589-UK-Biobank-Imaging-Data-Symposium-summary-and-resources
- [S38] VESSEL12 challenge details: https://vessel12.grand-challenge.org/Details/
- [S39] CancerVerse paper (JHU): https://www.cs.jhu.edu/~zongwei/publication/li2026cancerverse.pdf
- [S40] CancerVerse, MICCAI 2026: https://papers.miccai.org/miccai-2026/0148-Paper0562.html

## Spot-check of key claims (main session, 2026-12-21)

This document was drafted by a research subagent. The two claims that decide the NLST ranking were re-read in the primary sources.

| Claim | Source re-read | Result |
|---|---|---|
| COLIPRI pre-trained on NLST images | [P2] §3.4, §4, appendix | **Confirmed.** Vision-only pre-training uses NLST ("about 72k chest CTs scans without associated reports"). Correction to "no exclusions": the authors kept **one randomly chosen reconstruction kernel per acquisition**; no other exclusion is stated. The exact number of NLST scans used is not given. |
| NV-Reason-CT inherits it | [P3] §3.2, §2.1 | **Confirmed.** The vision encoder is "initialized from released COLIPRI pretrained weights" and is then trained end-to-end. NV-Reason-CT's own training data are CT-RATE, CancerVerse and an internal NIH dataset. Whether CancerVerse contains NLST was **not checked** (unknown). |

**Related fact found during the check.** On CT-RATE, COLIPRI kept one reconstruction per acquisition: the one with the lowest in-plane voxel size. That applies to the CT-RATE training split; our cohorts come from the validation split. This is relevant background for Cohort B, but does not change it.

**Not re-checked:** the access, DUA, count and label claims for MESA, COPDGene, SPIROMICS, ECLIPSE, CanCOLD and RAD-ChestCT. The "unverified" list above still applies.

## Second verification pass (Phase 4 interim brief §10, 2026-12-21)

A second research subagent checked the claims for the non-NLST datasets against public sources. Nothing was registered for or downloaded. The MESA correction was re-read in the primary source by the main session. **The corrections below override the text above where they conflict.**

### Corrections

| Dataset | Earlier text | Corrected (source) | Checked by main session |
|---|---|---|---|
| MESA COPD | four chest radiologists scored every scan; 317 usable | 127 participants were read for reliability; "Scans for the remaining 192 MESA COPD Study participants were read by a single rater". 318 were analysed (3 of 321 excluded for motion). Reconstruction: a "high spatial contrast algorithm", 0.75 mm, with no kernel named. The arXiv 1612.01820 description (B35/Standard, 0.625 mm, four-reader global labels) differs (PMC3882898) | **yes** |
| MESA | image access route unverified | dbGaP phs000209 holds derived lung CT variables, not images. The raw image route appears to be the MESA P&P Committee or Coordinating Center (unconfirmed) | no |
| CanCOLD | paired kernels "not stated" | "low ('b35f') and high spatial frequency (edge enhancing)" reconstructions. Visual score is 6 zones × 0–4 severity, with no subtype. Two thoracic radiologists checked agreement on 50 cases; the remaining scans were read once (PMC10086696; PLoS One 0166745) | no |
| SPIROMICS | paired kernels "Yes" | On Siemens the second reconstruction is B30/B31, which is **not sharper** than B35, so it is not a soft/sharp pair. GE Standard/Detail and Philips B/YB differ more. The S16 visual reads: 300 participants, 4 radiologists + 1 pulmonologist, Fleischner CLE (6 grades) and PSE (3 grades) (PMC6299495) | no |
| RAD-ChestCT | licence CC BY-NC-ND 4.0 | CC BY-NC-ND 4.0 **or** a custom Duke licence. The emphysema label exists and is report-derived (triggers include "bulla/bullae"). "3,072 patients" is **unverified** | no |
| Copenhagen | origin unverified (DLCST?) | Gentofte University Hospital exploratory study, **not** DLCST. The page says 115 slices, the paper 117 | no |

### Verified claims (summary)

| Dataset | Claims verified |
|---|---|
| COPDGene | about 9,650 subjects with baseline visual scores; analyst readers with adjudication by a thoracic radiologist; CLE 6 / PSE 3 grades; B31f + B45f and STANDARD + BONE pairs; images in dbGaP phs004023 on BDC |
| SPIROMICS | GIC access, DMDA, fees; ancillary proposal needed for raw DICOM and machine learning; 2,863 subjects on BioLINCC without images |
| ECLIPSE | dbGaP phs001252 (clinical); CT from GSK; about 1,972 subjects; severity 0–5 and predominant type; soft kernel only |
| CanCOLD | data stay in Canada; a CanCOLD analyst runs the analysis; inspiration + expiration CT |
| RAD-ChestCT | restricted Zenodo; HU clipped to ±1000; 0.8 mm; .npz; 3,630 volumes; COLIPRI uses it as an external test set |
| LIDC-IDRI, UK Biobank | as stated (UK Biobank has no chest CT) |

### Still unverified

- COPDGene visual scores in the dbGaP release, and the image file format of phs004023.
- CanCOLD image release.
- MESA Exam 5 visual subtype reads.
- ECLIPSE quantitative software.
- Patient-level overlap of COPDGene, SPIROMICS, MESA, ECLIPSE and CanCOLD with COLIPRI or NV-Reason-CT training. No model paper read so far names them, but the full COLIPRI paper was not read; status **unknown**, not "none".

### Effect on the ranking

MESA COPD's rank-1 case rested partly on multi-reader subtype scoring of every scan. Most scans (192 of 318) were single-reader, which weakens it. COPDGene (adjudicated, about 9,650 subjects, Fleischner grades, paired kernels) is now at least as strong.

**Revised recommendation:** COPDGene and MESA COPD jointly first, with COPDGene preferred if its visual scores are obtainable through dbGaP/BDC. The final order depends on the open items above. NLST remains non-independent for COLIPRI and NV-Reason-CT, and is not described as external validation.
