# 44. First physician demonstration: PQ-05

*2026-12-26. For the project lead. **Nothing has been sent, and no person has checked the page yet.***

## 1. The file

| Item | Value |
|---|---|
| Page | `runs\PD4_physician_demo_package_v115_20261225\pages\PQ-05_clinical.html` |
| Size | 79,888,084 bytes (79.9 MB) |
| Viewer | page type `quantitative_parenchyma_viewer_v1`, format v1.15, clinical mode, **frozen** |
| SHA-256 | `6154ebb0f87fcc0a526fed88da68d3e71f669633eb35786e6f250580c96f80ef` |
| README | `runs\PD4_physician_demo_package_v115_20261225\README_for_physicians_DRAFT.md` (SHA-256 `5490a991…ae7a2`; not approved yet; describes all three demonstration scans) |
| Delivery conditions | `NOT_SENT_README_STUDY_TEAM.txt` in the same folder |
| QC page of the same scan (study team only) | `runs\PV9_parenchyma_viewer_v115_20261225_203656\qc\PQ-05_qc.html` |

Checked on 2026-12-26: the page equals its package manifest and the PV9 page, and all 22 hashes of the v1.15 freeze record are unchanged.

**Why PQ-05 first:** soft kernel, no automated quality warning, and the most low-attenuation lung among the suitable soft-kernel scans. It was not chosen for being above or below a threshold.

## 2. Sharing permission: the main obstacle

The page contains the CT itself, cropped around the lungs without loss. The CT-RATE terms (dataset page, read again on 2026-12-26) say: "Redistribution of the dataset or any portion thereof is not allowed."

**Giving someone the file is therefore different from showing it to them.** This is a reading of the terms, not legal advice.

| Way to demonstrate | What it needs |
|---|---|
| **In person, on the study workstation (recommended)** | The lead's authorisation. No copy leaves the workstation |
| Screen sharing | The lead's authorisation, and a check that the meeting service does not record or keep the images |
| Sending the file | Written confirmation from the dataset provider, or the institution's data office, that this physician may receive it; plus the lead's authorisation. The physician accepting the CT-RATE conditions personally may be part of the answer, but it is not known to be enough |

De-identification alone, or the dataset licence alone, is not permission.

## 3. What the lead must complete before the demonstration

This is the proposed minimum for PQ-05 alone. The existing package rule asks for all three scans and all 31 usability items on each page. Using the smaller minimum is a decision for the lead (section 6).

| # | Check | Who |
|---|---|---|
| 1 | **Technical check of the QC page**: 5 items (guide `45`) | the lead or a trained student |
| 2 | **Anatomical check of the QC page**: 9 items | a radiologist or chest physician; the lead cannot sign this unless qualified |
| 3 | **Usability**: the 12 items below, on the laptop that will be used | the lead |
| 4 | Read and approve the README, or the short instructions in section 5 | the lead |
| 5 | Decide how it is shown (section 2) and record the authorisation | the lead |

**The 12 usability items** (numbers from `34`, steps in `46`): 1 opens; 2 headline values readable; 3 measured lung understood; 7 scrolling and three planes; 8 display thickness; 9 the −950 HU outline; 10 full screen and back; 11 zoom, pan, Fit; 13 yellow circle; 15 orientation letters; 17 wording does not suggest a diagnosis; 30 opens fitted.

Stop if the circle, the numbers or left and right look wrong, or the page does not open. Record what happened. Do not change the page: v1.15 is frozen.

## 4. During the demonstration

- Say first: research software, not a diagnosis, not validated.
- The segmentation has had no physician review, unless check 2 has been done.
- 15 % is a proposed research criterion for the whole lung only. Its measurement method is undecided.
- Let the physician use the page before explaining it. Note where they hesitate.
- If this physician may later be a blinded pilot reader, decide that first. A demonstration shows them the tool's measurements, although PQ-05 is not a pilot case.

## 5. Short instructions for the physician (draft, needs the lead's approval)

> **Lung density on CT: a short demonstration**
>
> This is research software. It is not a diagnosis and is not validated for clinical use. The scan is from a public, de-identified dataset.
>
> 1. Look at the CT first. Scroll with the mouse wheel and switch between Axial, Coronal and Sagittal.
> 2. Read the box at the top right. It shows the share of the lung below −950 HU, the measured lung volume and the low-attenuation volume.
> 3. Open **Outlines** and tick **Below −950 HU (measured)** to see where those voxels are.
> 4. Click a row in the regions table, such as **Upper lobes**, to highlight that region.
> 5. Press **Measure ROI** and draw a circle in the lung to read its density.
> 6. Press **Full screen** to enlarge the CT, and Esc to return.
>
> Low attenuation is not by itself emphysema. Smaller vessels and airways stay in every measurement. The 15 % line is a proposed research value, not a diagnostic threshold.
>
> Please tell us:
> - Can you judge the lungs on this display?
> - Do the highlighted low-attenuation areas match what you see?
> - Is any name or number unclear or misleading?
> - Which measurement would you want for emphysema: with or without the segmented vessels and airways?
> - What is missing?

If the file is ever handed over, add: "Please do not forward or upload this file, including to AI tools."

## 6. Decisions for the lead

1. How the page is shown: in person (recommended), by screen sharing, or as a file.
2. Whether the PQ-05-only minimum in section 3 is enough for the first demonstration.
3. Whether the anatomical check of PQ-05 may take place in the same session, with the same physician. If so, the physician must be told that it has not been done.
