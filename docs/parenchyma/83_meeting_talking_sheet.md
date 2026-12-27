# 83. Talking sheet for the physician meeting

*For the student and the study lead. Draft of 2026-12-26. Research software: no diagnosis, no validated threshold. No physician has reviewed any of this yet.*

## What we can say

| Topic | Say | Do not say |
|---|---|---|
| **Calculation** | With the same CT and the same lung mask, 3D Slicer and CIP count exactly the same voxels as we do (14 of 14 cases) | "Our lung masks are correct" |
| **Reading DICOM** | Independent readers get the same value for every voxel in the 11 public series we accepted | "Every hospital scan will work" |
| **Phantom** | 3 of 5 limits passed. Two large and two small objects were measured wrongly; we do not know why | "Sizes are verified" |
| **Sharp and soft images** | In 45 patients the sharp image gave more LAA-950, by a median of 8 points. Leaving out vessels and airways did not reduce this; it added 0.29 points. 15 of 60 pairs could not be measured. Only 8 pairs differ in the kernel alone | "This holds for all scanners" or "one method is better" |
| **Which lung is measured** | A new way to clean the lung edge deleted two thirds of an artificial scar. We rejected it. What belongs to "the lung" needs your decision | "The computer knows what is lung" |
| **5 %** | A proposed research line. Not tested on patients near 5 %, and not applied to any scan we have | "Above 5 % means emphysema" |

**The two pages:** v1.15 is the first demonstration and still names the old 15 % proposal. v1.17 is a candidate: it shows the measured values and says why no line is applied.

**Note of 2026-12-27:** a newer candidate, v1.18, shows the comparison with 5 % for all four methods and says beside it that it is not for interpretation. If you show v1.18, use the entry page and checks in `89`. Say: "This line is for research discussion. Below it does not mean healthy, above it does not mean emphysema."

## What we need to know (full text: `75`)

1. Which lung is the 5 % meant for: all of it, or without larger vessels and airways?
2. Scar, consolidation, collapsed lung, bullae: include, exclude, or mark?
3. Is removing non-lung tissue different from removing diseased lung?
4. How far should vessels and airways be removed?
5. Which scans are good enough: kernel, slices, breath, contrast?
6. **What difference in percentage points matters to you?** We need this before we see any comparison.
7. What would you do with a value just above or below 5 %?

## Agenda (about 30 minutes, estimate)

| Minutes | Item | Who |
|---:|---|---|
| 5 | What the program does and what is not tested | lead |
| 10 | One case, PQ-05, both pages (`74` §5) | student shows, clinician looks |
| 10 | The seven questions | clinician |
| 5 | Repeat the answers aloud; agree on next steps | lead |

## Actions

- [ ] **Before:** the lead confirms that the viewing is allowed by the institution and the dataset terms. It takes place on the study workstation; no file is handed over.
- [ ] **Student:** checks T1–T11, before the clinician arrives.
- [ ] **Clinician:** checks A1–A7. "Cannot assess" is a proper answer.
- [ ] **Student:** save the answers from `START_HERE_side_by_side.html` in `local\human_review\`, in the reader's own words, with role, initials and date.
- [ ] Nothing is photographed, e-mailed, uploaded or pasted into an AI tool.

**Still open after this meeting:** 38 anatomical checks and 31 usability items. One case does not close them.
