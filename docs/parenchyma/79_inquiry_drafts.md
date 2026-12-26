# 79. Drafts: benchmark inquiry and COPDGene access

*2026-12-26. **Drafts only. Nothing was sent, and no registration or application was made.** They continue `70` and `docs/emphysema/25`. A named person must send them after the lead approves. Text in [brackets] is to be filled in.*

> **Refined on 2026-12-26 (Q04):** `84` replaces section 3 and its list of access routes, and changes two sentences of the inquiry in section 1. Still drafts; nothing was sent. In section 3, "leaving out vessels and airways did not reduce this" holds for the patients studied only.

## 1. Inquiry to RSNA (draft)

> **Subject: Availability of the QIBA lung density CT set (Kirby et al., Medical Physics 2020)**
>
> Dear colleagues,
>
> We are an academic research group testing a program that measures low-density lung on CT. We would like to compare it with the results in "Inter- and intra-software reproducibility of computed tomography lung density measurements" (doi 10.1002/mp.14130). That study used 50 COPDGene participants and images from the Quantitative Imaging Data Warehouse.
>
> Could you tell us:
>
> 1. Is this image set still available, and where?
> 2. What are the conditions of use? May we analyse it with our own software and publish summary results? Do COPDGene rules also apply?
> 3. Can you share the results per scan and per program, without naming the programs?
> 4. Are the lung masks available?
> 5. Is there a written definition of the measured lung: which airways and vessels were removed, and whether a voxel at exactly −950 HU was counted?
>
> If you no longer hold the data, could you tell us whom to ask?
>
> This is non-commercial research. We do not plan to rank or name any product.
>
> With kind regards,
> [name, role, institution]

## 2. Can our Method A be compared with that study?

**Only under conditions.**

| Needed | State |
|---|---|
| Same counting: below −950 HU | possible; both forms are implemented |
| Same lung region | **not known.** All programs removed at least the trachea and main bronchi. Method A uses the lung lobes and removes nothing inside them |
| Results per scan and program | not published |

Method A is the closest conventional choice. We do not assume that it equals the region of any program. Without results per scan, only our own methods can be compared with each other. No result would show equivalence with a commercial product.

## 3. COPDGene: summary for a faculty sponsor (draft)

> **Purpose.** To test how the choice of lung region and reconstruction changes a CT measure of emphysema (LAA-950), in patients who cover the full range of disease.
>
> **Why COPDGene.** Our present public scans contain almost no moderate values: of 79 suitable patients, one lay between 3 and 8 %. COPDGene has about 10,000 participants, standard inspiration scans, soft and sharp images of the same scan, and visual emphysema grades.
>
> **What we ask.** Baseline inspiration CT with soft and sharp reconstruction, the acquisition data, and the visual emphysema grades, for a sample to be fixed in a written protocol.
>
> **What works today (technical checks only)**
> - Counts, volumes and LAA-950 agree with two independent programs when the same lung mask is used (14 of 14 cases).
> - DICOM reading agrees with an independent reader for every voxel of 11 public series.
> - A phantom check of physical size was passed only in part (3 of 5 limits).
> - In 45 patients, a sharp image raised LAA-950 by a median of about 8 points. Leaving out vessels and airways did not reduce this.
>
> **What is missing**
> - No radiologist or chest physician has checked the lung masks.
> - No comparison with visual grades or lung function.
> - 5 % is a proposed research value and is not validated for our measured region.
>
> **What we need from you:** a faculty member as principal investigator, the institution's signing official, ethics review, and approved storage.

**Access routes recorded earlier (`docs/emphysema/25`; check again before applying):** controlled access through dbGaP (phs000179 for clinical data, phs004023 for CT images) or a COPDGene ancillary study proposal. dbGaP needs a principal investigator with a permanent position and an institutional signing official.

**Open points:** whether the visual grades are in the dbGaP release; the image format; and that the grades were made by trained analysts, with a thoracic radiologist only for larger disagreements. They are not a reading by physicians of every scan.

## 4. Before anything is sent

1. The lead approves the text and names the sender.
2. The answers to `75` are known, at least questions 1 and 5.
3. PQ-05 has had its human review (`74`).

PACS and institutional data stay planning only (`58`).
