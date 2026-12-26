# 58. PACS integration: architecture proposal

*2026-12-26. **Proposal only.** Nothing is implemented. No hospital system was contacted or connected. Regulatory points are for discussion with the institution and a regulatory adviser; they are not legal advice.*

## 1. Recommendation

1. **Start without a PACS connection:** a workstation that reads de-identified DICOM exported by the institution.
2. **Then a small service inside the hospital network**, behind a DICOM router, reading from and writing to a **research archive**, not the clinical PACS.
3. **Clinical PACS only after** validation, a regulatory decision and hospital approval.

Images never leave the institution. No cloud service is part of this proposal.

## 2. Three ways to run it

| | A. Workstation | B. Hospital-hosted service | C. Clinical integration |
|---|---|---|---|
| Input | exported folder | DICOM receive or DICOMweb | same, routed automatically |
| Output | local tables and pages | DICOM results in a research archive | results in the clinical PACS |
| Identity | coded only | pseudonymised at the entrance | real patient identity |
| Users | student, project team | approved researchers | clinicians |
| Regulation | research and ethics approval | same, plus IT security approval | **likely a medical device** |
| When | now, once `57` §2 is complete | after stages A–C of `56` | separate project |

## 3. Data flow (B)

```
CT / PACS --> hospital de-identification --> DICOM router --> receiver
                                                                |
                                                     check: series type, kernel,
                                                     slices, HU  (refuse + reason)
                                                                |
                                                          job queue (GPU, one at a time)
                                                                |
                                       segmentation --> measurement engine --> human check
                                                                |
                                           SEG + SR + report --> research archive
                                                                |
                                                            audit log
```

The measurement engine stays separate from all network code, so that the validated part does not change when the connection does.

## 4. DICOM connections

| Function | Classic DICOM | Web (DICOMweb) | Proposal |
|---|---|---|---|
| Receive images | C-STORE | STOW-RS | C-STORE first: supported almost everywhere |
| Find studies | C-FIND | QIDO-RS | not in the first version; the hospital pushes chosen studies |
| Fetch images | C-MOVE / C-GET | WADO-RS | later, if the hospital prefers it |
| Send results | C-STORE | STOW-RS | to the research archive |
| Confirm safe storage | Storage Commitment | – | before any local copy is deleted |

- **PACS or VNA:** both look the same to us (a DICOM address or a web address). The hospital decides.
- **Series completeness:** C-STORE has no reliable "series finished" signal. Wait for a quiet period, then compare the number of images with the expected number, and run the loader's gap check.
- An existing open-source server (for example Orthanc) could do receiving and sending. Its licence and security must be reviewed first. We should not write our own.

## 5. Results as DICOM

| Result | Object | Notes |
|---|---|---|
| Lung, lobe, airway, vessel and edge masks | **DICOM Segmentation (SEG)** | same frame of reference as the CT; states algorithm name and version |
| LAA-950, volumes, Perc15 | **Structured Report (SR)**, measurement template TID 1500 | refers to the SEG and the source images; standard codes where they exist |
| One-page report | Encapsulated PDF | for people; SR is for computers |
| Colour overlay | Secondary Capture | only for systems that cannot show SEG; clearly marked |

- The IHE "AI Results" profile describes this pattern: a measurement report with SEG for regions. **Follow it instead of inventing our own.**
- **Same study, new series.** Results keep the Study Instance UID, get new Series and Instance UIDs, and refer to the source images. Original images are never changed.
- **Every result states:** "Research use only. Not for diagnosis", engine and model versions, method (A–D), rule at −950 HU, kernel, slice thickness and human-check status.
- The 5 % criterion is **not** written into the SR as a finding.
- Today we have none of these outputs. NIfTI masks must be converted with an exact round-trip test.

## 6. Security, privacy and operation

| Topic | Requirement |
|---|---|
| De-identification | by the institution, using the DICOM confidentiality profile (PS3.15 Annex E) and local law; includes private tags and burned-in text |
| Login | hospital single sign-on; roles: viewer, checker, administrator; no shared accounts |
| System identity | list of allowed DICOM addresses, plus encrypted connection. The DICOM name (AE title) alone is not security |
| Encryption | on the network and on disk |
| Audit log | who, what, when, which study, which version; append-only; kept by hospital IT |
| Network | own segment; no outbound internet; updates through hospital IT |
| Updates | list of software parts, vulnerability checks, tested release, way back to the old version |
| Backup and downtime | clinical work must never depend on this service |
| Retention | temporary CT copies deleted after storage is confirmed; masks, results and logs kept as the ethics approval states |

## 7. Regulation and licences

- **Research use** needs ethics approval and a data agreement. It must not influence patient care.
- **Clinical use** of software that measures disease from CT is likely to be medical-device software. In the US, comparable products were cleared through 510(k) under codes JAK, LLZ or QIH (`52`). The EU has its own rules. **Qualified regulatory advice is needed before any clinical step.**
- A "research use only" label does not remove these duties if results are used for care.

| Part | Licence question |
|---|---|
| TotalSegmentator `total`, `lung_vessels` | Apache-2.0 as stated by the authors; also says "not a medical device" (`53`) |
| CT-CLIP parts | **non-commercial (CC BY-NC-SA); keep out of any integrated service** |
| CT-RATE-based results | data terms must be checked before any commercial use |
| Our own code | **no licence chosen (O-4)**; a hospital needs one |
| DICOM server | licence review before use |

## 8. Roadmap

Each step starts only when the previous exit condition is met and approved. No dates are given: they depend on the institution.

| Step | Content | Exit condition |
|---|---|---|
| 0 | Real public DICOM files (`47`) | all series read correctly or refused correctly |
| 1 | One local program: DICOM folder to results | same numbers as the frozen engine; failures listed |
| 2 | SEG and SR files, offline | exact round trip; opens in two independent viewers |
| 3 | Test server on one computer, public or synthetic data | receive, process, return; interrupted transfers handled |
| 4 | Institution: de-identified exports on an approved workstation | ethics, data agreement, `57` completed |
| 5 | Hosted service with a research archive | IT security approval; audit log tested |
| 6 | Clinical PACS | **separate project:** stages D–F of `56`, regulatory route, quality system |

## 9. Questions for the hospital

1. Which PACS or VNA, and is there a DICOM router and a research archive?
2. Can it store and show SEG and SR?
3. Who de-identifies, and with which tool?
4. Is a GPU server possible inside the network?
5. Which security review, login system and audit rules apply?
6. How long is the thin smooth-kernel series kept? **If only thick or sharp images are archived, the 5 % criterion cannot be used.**

## 10. Sources

DICOM: [Segmentation, PS3.3 A.51](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_A.51.html) · [storage, PS3.4 B](https://dicom.nema.org/medical/dicom/current/output/chtml/part04/chapter_B.html) · [storage commitment, PS3.4 J](https://dicom.nema.org/medical/dicom/current/output/chtml/part04/chapter_J.html) · [web services, PS3.18](https://dicom.nema.org/medical/dicom/current/output/chtml/part18/PS3.18.html) · [de-identification, PS3.15 E](https://dicom.nema.org/medical/dicom/current/output/chtml/part15/chapter_E.html) · [report templates, PS3.16 A](https://dicom.nema.org/medical/dicom/current/output/chtml/part16/chapter_A.html)
IHE: [AI Results (AIR)](https://www.ihe.net/uploadedFiles/Documents/Radiology/IHE_RAD_Suppl_AIR.pdf) · [AI Workflow (AIW-I)](https://www.ihe.net/uploadedFiles/Documents/Radiology/IHE_RAD_Suppl_AIW-I.pdf)
US rules: [21 CFR 892.2050](https://www.ecfr.gov/current/title-21/section-892.2050) · [45 CFR 164.514](https://www.ecfr.gov/current/title-45/section-164.514)
Overview: [RSNA primer](https://doi.org/10.1148/radiol.232653)
Section 6 is general engineering practice, to be replaced by the hospital's own rules.
