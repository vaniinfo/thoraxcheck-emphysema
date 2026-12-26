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

## 11. Amendment, 2026-12-26: operating rules for the roadmap

*Still a proposal (D37). Nothing is implemented or connected, and no patient data was accessed.*

### Receiving images

| Situation | Rule |
|---|---|
| Same image sent twice, identical | keep one, count the copy |
| Same image identifier, different content | **stop the study**, keep both, ask a person |
| Series sent again later | new version of the input; the earlier result stays and is marked "replaced input" |
| Transfer incomplete | wait for a quiet period, compare with the expected number of images, check for gaps. If still incomplete: status "incomplete", **no measurement** |
| Images arrive after the measurement | result marked "input changed"; a person decides on a repeat |
| Expected number unknown | the gap check alone cannot find missing slices at the top or bottom. Record "completeness not confirmed" and let a person check the lung coverage |

### The right series and the right patient

1. **Source series check** before measuring: CT, original image, kernel, slice spacing, orientation, HU scale, one Frame of Reference. The result stores the identifiers and a fingerprint of the exact images used.
2. **Several suitable series:** the software proposes and gives reasons; a person chooses. It never chooses silently.
3. **Association:** each result refers to the study, series and images it came from. A result is never attached by name or date alone.
4. If the hospital corrects or merges patient records, the links are updated by the hospital's process. Results that cannot be matched are held back.

### Failures

- Every job has one visible state: received, incomplete, refused, waiting, running, failed, waiting for a person, approved, sent.
- **Temporary faults** (network, busy GPU) are retried up to three times with growing pauses. **Refusals** (unsuitable images) are never retried.
- Running a job twice must not create two results. The job key is input fingerprint + software version + configuration.
- After the last retry the job goes to a list that a person checks. **No failure is silent.**
- Sending counts as done only after storage is confirmed.

### Human approval

- Nothing leaves the service before a named, trained person has checked the segmentation and approved the result.
- The approval stores who, when, what was seen and which version. A changed result needs a new approval.
- A rejected result is kept with the reason and is not sent.

### Versions and origin of each result

Stored with every result: input fingerprint; loader, segmentation model and engine versions; configuration and criterion hashes; method (A–D); counting rule; warnings; approval. An old result is **never overwritten**. A new version creates a new result that refers to the old one.

### Two separations

| Separation | Rule |
|---|---|
| **Research archive / clinical archive** | separate systems, addresses and access rights. The service has **no write access to the clinical PACS**. Moving anything from research to clinical use is a separate project (step 6) |
| **Quantitative service / vision-language service** | separate programs, queues, versions, logs and results. The measurement never uses language-model output, and a failure of one does not stop the other. Language-model text is never stored in the same report as measurements. **The first versions contain no language model** |

### Tests to add to the roadmap

| Step | Added exit condition |
|---|---|
| 2 | a result always leads back to the exact input and versions |
| 3 | duplicate, changed, late, incomplete and mixed-patient transfers, each with synthetic data; restart in the middle of a job; full disk; unreachable archive |
| 5 | test that the service cannot write to the clinical archive |
