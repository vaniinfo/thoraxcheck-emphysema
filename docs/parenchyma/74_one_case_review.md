# 74. One-case human review: PQ-05, v1.15 beside v1.17

*2026-12-26. For the study lead, the student and the clinical reader. **No person has done this review yet.** Nothing was sent.*

**Start here:** open `local\human_review\START_HERE_side_by_side.html` in Edge or Chrome on the study workstation. It opens both pages, holds the checklists below and saves the answers as a file. Built by `scripts/build_one_case_review.py`; it contains no CT.

*A one-page talking sheet for the meeting is in `83`.*

> **Note of 2026-12-27.** For the newer candidate v1.18 use the sheet in `89` and `local\human_review\START_HERE_v1_18.html`. This document and its entry page stay valid for v1.15 and v1.17.

## 1. The two pages

| | Page 1: first demonstration | Page 2: candidate |
|---|---|---|
| Version | v1.15, frozen | v1.17, **not accepted, not frozen** |
| Scan | PQ-05, soft kernel | the same CT, masks and measurements |
| Counting rule when opened | below −950 HU | at or below −950 HU |
| Research criterion | 15 % (old proposal) | 5 %, **not applied to this scan**: slice thickness, contrast and inspiration are not recorded |

**To compare numbers, set "Voxels counted" on page 2 to "below −950 HU".** The values must then be equal.

## 2. Answers

| Code | Meaning |
|---|---|
| **Pass** | looked at, no problem |
| **Concern** | usable, but something is doubtful: describe it |
| **Fail** | wrong, or not usable: describe it and stop using that part |
| **Cannot assess** | not visible, or outside your training. This is a proper answer, not a pass |

## 3. Student or study lead: technical checks

| # | Check | Fail if |
|---|---|---|
| T1 | Both pages open; the CT is large and clear | error, blank or distorted image |
| T2 | Left and right: heart and aortic arch on the side marked L, liver on R | sides are swapped |
| T3 | First to last image: both lungs are complete | lung is cut off |
| T4 | Scrolling works in Axial, Coronal and Sagittal | images jump, or the order is wrong |
| T5 | Full screen, Esc, zoom, Fit | the image does not come back |
| T6 | The outlines lie on the anatomy, on five or more images | outlines are shifted |
| T7 | HU under the cursor: air outside the body about −1000, aorta clearly above 0 | implausible values |
| T8 | ROI circle: draw, move, clear | it leaves its place on the anatomy |
| T9 | Methods A, B, C, D: the numbers change, the CT does not | no change, or an error |
| T10 | Same counting rule on both pages: same LAA-950 and volumes | any difference |
| T11 | Page 2 says why the 5 % criterion is not applied, and the reason is understandable | reason missing or misleading |

## 4. Radiologist or chest physician: anatomy

| # | Question |
|---|---|
| A1 | Does the lung outline follow the true lung edge at the chest wall, mediastinum and diaphragm? |
| A2 | Is any real lung left out? Is any tissue outside the lung included? |
| A3 | Are the excluded vessels and airways really vessels and airways (Methods C and D)? |
| A4 | Is there scar, consolidation, collapsed lung or a bulla? If yes, is it inside or outside the measured lung? |
| A5 | Is the marked low-density area lung tissue, or airway, edge or noise? |
| A6 | Is the image good enough to judge lung density? |
| A7 | How certain are you, and what would you need to be more certain? |

A student's "pass" does not answer A1–A7.

## 5. Short walkthrough (about 10 minutes, estimate)

1. Page 1: scroll through the lungs once without outlines.
2. Read the box at the top right.
3. Turn on **Below −950 HU (measured)** and look at two or three marked areas.
4. Switch Method A to D and watch what leaves the measured lung.
5. Draw one ROI in normal-looking lung and one in a marked area.
6. Page 2: repeat steps 2 and 4. Read the text about the 5 % criterion aloud. Is it clear?
7. Fill in the checklist and press **Save answers**.

## 6. First-session checklist (minimum)

- [ ] The lead has authorised this viewing. It takes place in person, on the study workstation. No file is handed over (`44` §2).
- [ ] The reader was told: research software, not validated, no diagnosis, masks not reviewed.
- [ ] T1–T11 done by the student or lead before the clinical reader starts.
- [ ] A1–A7 done by a radiologist or chest physician.
- [ ] Answers saved in `local\human_review\`, with role, initials and date. The folder was copied to a second local drive.
- [ ] Stop if left and right, the outlines or the numbers look wrong. Do not change a page.

Never take a screenshot, e-mail or upload a page, or paste it into an AI tool.

## 7. What this review does not replace

The anatomical QA of all **38 scans** (`45`) and the **31 usability items** (`46`) remain required and untested. One scan cannot support any statement about accuracy.
