# 93. SC2 results and checkpoint 2026-12-29

> **STOP FOR REVIEW. The ten-scan pilot is finished. No other research execution is authorized.**

*For the independent reviewer and the project lead. It answers the hand-off on branch `research-validation-handoff`, commit `62221ef`. Protocol: `92`, frozen in commit `1aedf77` before the first real run. The lead approved the LungMask installation (D58) and the publication of these group results (D59).*

**This is a feasibility test with ten development scans. It does not show which mask is right, and it is not a clinical validation.**

## 1. Answer

- Both programs worked on all ten scans, at the first attempt.
- **In nine of ten scans, LAA-950 hardly depended on which program drew the lung:** less than 0.05 percentage points for each program.
- **In one scan it did,** and in opposite directions: one program left out a large region, the other included more than the baseline. That scan needs a human look first.
- This is a weak test. In half of the scans the baseline LAA-950 was below 1 %, where a difference can hardly become large. No scan was within one point of 5 %.

## 2. Tasks

| Task | State |
|---|---|
| SC2-01 Feasibility, licences | done (`91`). Two programs runnable, Chest Imaging Platform blocked |
| SC2-02 Protocol before the first run | done (`92`). Ten of ten scans eligible |
| SC2-03 Ten scans | done: 20 of 20 runs, no second attempt, no missing case |
| SC2-04 Comparison | done, this document |
| SC2-05 Local comparison page | done as a proposal (`94`). **No person has reviewed it** |
| SC2-06 Checks | done, section 6 |
| SC2-07 Records | done, then stopped |

## 3. Observed results

Program minus baseline (TotalSegmentator, Method A). Ten patients. Median, in brackets the middle half (quartiles).

| Whole lung | NV-Segment-CT | LungMask R231 |
|---|---|---|
| **LAA-950, below −950 HU, points** (main result) | **−0.002** (−0.008 to 0.000) | **+0.001** (−0.006 to +0.015) |
| The same without sign | 0.007 | 0.011 |
| LAA-950, at or below −950 HU, points | −0.002 (−0.008 to 0.000) | +0.001 (−0.006 to +0.015) |
| Higher / lower than the baseline | 3 / 7 scans | 6 / 4 scans |
| Difference below 0.05 points | 9 of 10 | 9 of 10 |
| Lung volume, % | −1.1 (−1.5 to −0.8) | +0.6 (+0.3 to +0.7) |
| Lung volume, mL | −41 (−50 to −32) | +27 (+11 to +28) |
| Low-attenuation volume, mL | −0.6 (−1.5 to −0.2) | +0.1 (0.0 to +1.3) |
| Perc15, HU | 0.0 (−0.8 to 0.0) | 0.0 (0.0 to +1.0) |
| Mean density, HU | −2.0 (−3.2 to −0.8) | +1.2 (−1.0 to +2.3) |
| **5 % reference: scans that change side** | **0 of 10** | **0 of 10** |

| Shape of the masks | NV-Segment-CT | LungMask R231 |
|---|---|---|
| Dice | 0.982 (0.976 to 0.982) | 0.986 (0.977 to 0.987) |
| Jaccard | 0.964 (0.953 to 0.966) | 0.972 (0.956 to 0.974) |
| Voxels in only one mask, mL | 150 (130 to 154) | 114 (99 to 121) |
| Mean surface distance, mm | 0.9 (0.8 to 1.1) | 0.4 (0.3 to 0.5) |
| HD95, mm | 7.3 (5.3 to 10.9) | 1.0 (1.0 to 1.4) |
| Differing voxels within 3 mm of the baseline surface, % | 93 (91 to 96) | 99 (97 to 99) |

- **Right and left lung:** medians between −0.002 and +0.001 points.
- **With the same vessel and airway masks removed from all:** medians of 0.000 points for both programs.
- **Soft and sharp kernels** (five scans each) gave similarly small medians. This does not compare kernels, because the patients differ.
- **Warnings:** one per program, both in the deviating scan ("volume differs much from the baseline"; "much dense tissue inside").
- **5 % reference:** for comparison only, not applied for interpretation, because the scan conditions are unsuitable or not recorded for all ten.

**Not shown here:** means, extremes, the planned exploratory interval and values of single scans. The mean would nearly reveal the deviating scan. They were calculated and are kept locally.

## 4. The deviating scan

*This look at the parts was made after the results were known.*

- Almost all disputed tissue held very few voxels below −950 HU.
- So the low voxels stayed almost the same, and **the lung volume in the denominator** changed. Leaving the region out raised LAA-950; including more lowered it.
- More than half of the disputed voxels lay deeper than 3 mm from the baseline surface. It is not an edge effect.

**Possible explanation, not verified:** dense lung or fluid. LungMask includes dense lung and fluid by design. **Only a qualified reader can say what the region is and which mask is right.**

## 5. What this supports, and what it does not

**Supported, for these ten scans:**
- Separately produced whole-lung masks can be made here and compared on the original CT.
- Where the masks agreed well, so did LAA-950.
- A large difference in how dense tissue is handled can change LAA-950 through the volume alone.

**Hypotheses:**
- In scans with much dense disease, the choice of program may matter more than the lung edge.
- The larger HD95 of NV-Segment-CT may come from the region where the vessels enter the lung. Not checked.

**Not answered:**
- Which mask is right. There is no physician reference.
- The effect near 5 %. "No scan changed side" says little, because no scan was close.
- The effect in severe emphysema: one scan was above 5 %.
- Agreement with commercial software.

**Weaker than it looks:** NV-Segment-CT was partly trained with labels made by the baseline program. Its agreement is not independent confirmation. LungMask is the more independent comparison.

## 6. Checks

| Check | Result |
|---|---|
| Counts by a second way of counting | equal for all 30 masks |
| The unchanged measurement engine on the NV-Segment-CT lobes | equal in 10 of 10 |
| Baseline counts against stage 1 and the archived run | equal in 10 of 10 |
| Position of the masks (known pattern sent through each program's resampling, around the lung) | overlap 0.95–0.99; best position always without shift |
| Unit tests | 841 passed (20 new) |
| Comparison page, drawn data | 39 of 39 checks in Edge and in Chrome |
| Comparison page, ten real pages | 110 of 110 checks in Edge. Numbers only; no image was shown to an AI service |
| Frozen design, engines, clinical and blinded viewers | unchanged |

Time: about 1.8 minutes for NV-Segment-CT and 2.5 minutes for LungMask in total; at most 15 GB of GPU memory.

## 7. Deviations and faults

1. **The phantom check was changed before the freeze** (`92` §7). NV-Segment-CT had failed the first draft. *Please judge whether this is acceptable.*
2. **The position check looked bad on some real scans** (down to 0.60). It was meant for the phantom only. Cause: air outside the body, which both programs cut away. Repeated around the lung after the results, it was good.
3. **NV-Segment-CT depends slightly on how a file is stored** (overlap 0.95–1.00 on the phantom). Its results on the real scans hold for the stored form.
4. **Our first test of the real pages could have read the page before.** The test now checks the scan name; all pages were tested again.
5. The drafts of the page test had two errors of their own (reference counts, a marker under the crosshair). The page was not at fault.
6. Two demonstration scans of the project are among the ten. They belong to the approved stage 1 selection.
7. The training tables of the two programs were read by an automatic page reader.

## 8. Limits

Ten scans, one source, automatic masks only, mostly little emphysema, two programs. All programs work on a coarser grid than the scan. The warning limits are not validated. CT-RATE exposure of NV-Segment-CT is unknown.

## 9. Decisions requested

| # | Question | Recommendation |
|---|---|---|
| 1 | Who looks at the deviating scan, and then the other nine? | A qualified reader, with the local page and its checklist. **Before any further run** |
| 2 | How should dense lung and fluid be handled in the lung volume? | A clinical answer, together with the questions in `75`. It matters for P01 |
| 3 | Extend to the 33 scans? | Not yet. It would repeat the same weakness: few scans with emphysema and none near 5 % |
| 4 | A group with scans near 5 %, or a physician or commercial comparison? | More useful than more of the same scans. Each needs its own approval and data source |
| 5 | Download the Chest Imaging Platform image (2.8 GB)? | Only if a non-AI comparison is wanted |
| 6 | Accept the comparison page `94` as a format? | After decision 1 |

**None of these is approved. Work has stopped.**
