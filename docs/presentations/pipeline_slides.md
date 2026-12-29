# From CT scan to viewer: how the ThoraxCheck emphysema pipeline works

*2026-12-29. Research use only. Not a diagnosis, not validated for clinical use.*

---

## Slide 1. Title

**On the slide**
- From CT scan to viewer
- How we measure very dark lung, step by step
- Research project, not a medical device

**Say**
"I will follow one CT scan through our pipeline. It goes from the scanner file, through checks and outlines, to a number and a page where a person can check that number."

---

## Slide 2. What we want to measure

**On the slide**
- Emphysema destroys the walls of tiny air sacs in the lung
- These areas hold more air, so they look darker on CT
- **LAA-950 = percentage of the measured lung at −950 HU or darker**

**Picture:** two sponges, one with small holes and one with large holes.

**Say**
"CT gives every point a density number in Hounsfield units, or HU. Air is about −1000 and water is 0. Healthy lung is somewhere around −850. We count how much of the lung is at −950 or darker. This number is not a diagnosis. Normal air in an airway is dark too."

---

## Slide 3. The whole pipeline

**On the slide**

```mermaid
flowchart LR
    A[1. CT file] --> B[2. Read and convert to HU]
    B --> C[3. Input checks]
    C -->|pass| D[4. Segmentation]
    C -->|fail| X[Stop and give the reason]
    D --> E[5. Mask checks]
    E -->|pass| F[6. Voxel measurement]
    E -->|fail| X
    F --> G[7. Build the viewer]
    G --> H[8. Human review]
```

| Step | Input | Output |
|---|---|---|
| 1–2. Read | CT file | 3D block of HU values |
| 3. Input checks | HU block | Accepted, or refused with a reason |
| 4. Segmentation | Accepted CT | Outlines of lobes, airways and vessels |
| 5. Mask checks | Outlines | Accepted, or refused with a reason |
| 6. Measurement | CT and outlines | LAA-950, volumes and other values |
| 7. Viewer | CT, outlines, values | One page that opens in a browser |
| 8. Human review | Viewer page | A person's judgment (**still to be done**) |

**Say**
"The main rule is: if something is wrong, stop and say why. We do not guess."

---

## Slide 4. Two ways in, and one link still missing

**On the slide**

| | DICOM files | NIfTI files |
|---|---|---|
| What it is | Format used by scanners and hospitals; usually one file per slice | Research format; the whole scan in one file |
| Where we used it | Tests of our reader, with public scans | Our research scans, from the public CT-RATE dataset |
| How far it went | Read, converted to HU, compared with other readers | **All the way to the viewer** |

- **Not yet done:** one real DICOM scan going through every step
- No hospital data has been used

**Picture:** two roads that should join before "Segmentation". Draw the DICOM connection as a dashed line.

**Say**
"The two halves work, but they are not joined yet. We tested the DICOM reader separately. The scans you see in the viewer came as NIfTI files. For a hospital scan, we would first have to build and test this link."

---

## Slide 5. Step 1: read the DICOM files

**On the slide**
- A scan is a folder with many slices, like a loaf of bread
- Each file holds a picture **and** information: position, spacing, scanner settings
- The program:
  1. reads the information in every file
  2. finds the CT series
  3. sorts the slices by their **position in the body**, not by file name
  4. leaves out the patient's name, ID, hospital and dates
- More than one series in the folder? It **stops and asks** which one to use

**Picture:** shuffled slices on the left, sorted slices on the right.

**Say**
"File names and image numbers can be in the wrong order, so we use the position stored in each slice. One folder can also hold a sharp and a soft version of the same scan. They give different results, so the program never chooses by itself."

---

## Slide 6. Step 2: turn stored numbers into HU

**On the slide**
- **HU = stored value × slope + intercept**
- Example: 74 × 1 + (−1024) = **−950 HU**
- Slope and intercept come from the file itself
- No rounding, no stretching of contrast, no cutting off of values
- Empty corners outside the scan ("padding") are marked, when the file names them

**Say**
"The scanner stores plain numbers. The file also contains the recipe for turning them into HU. This must be exact. One unit can decide whether a voxel counts: −950 counts and −949 does not."

**If asked:** left and right are also converted carefully. DICOM and our research format point the left–right and front–back axes in opposite directions, so the program changes the sign on purpose.

---

## Slide 7. Step 3: input checks

**On the slide**

| Question | Stop if |
|---|---|
| Is it a real CT series? | Other type of image, or a computed projection |
| Were the pixels kept exactly? | Compression that loses detail |
| Are all slices there? | A slice is missing, or two different images share one position |
| Are the slices evenly spaced? | Uneven spacing |
| Is the scan straight? | Tilted or oblique scan |
| Do the HU values make sense? | Below −2048 or above 4095 HU |

**Result with our research scans:** 42 scans checked → 33 measured, 9 left out with a recorded reason

**Say**
"A missing slice would give a wrong volume, and nobody might notice. So we refuse the scan. Of the nine we left out, five had values above the HU limit. The others had a quality flag, lung cut off at the edge of the scan, or a missing left–right check."

**If asked:** the first five rows are checks of the DICOM reader. The research scans came as NIfTI and had their own checks of values, geometry, left–right and coverage. The five scans above the limit were later measured in a separate group and never mixed with the 33.

---

## Slide 8. Step 4: segmentation, the outlines

**On the slide**
- Segmentation = the computer colors in body parts, voxel by voxel
- We use an existing AI program, **TotalSegmentator**. We did not train it
- It runs on our own computer. No scan leaves it

| Outlined | Why |
|---|---|
| Five lung lobes | This is the lung we measure |
| Airways and their walls | Air inside them is dark but normal |
| Arteries and veins | They are bright and are not air sacs |
| Windpipe, aorta, heart | Neighbors that must not be counted |

**Picture:** a drawn lung with five colored lobes, green airways, red arteries and blue veins.

**Say**
"This is the main step that uses AI. The program learned from scans that were outlined earlier. The result is called a mask. It is like a coloring book: the computer decides which voxels belong to which part. It can make mistakes, and it cannot see very small vessels and airways."

---

## Slide 9. Step 5: check the outlines

**On the slide**
- Same size and position as the CT? If not, **stop**
- All five lobes found?
- Is the left lung really on the patient's left?
- Is the lung volume believable?
- Is the lung cut off at the top or bottom?
- **These checks find big mistakes, not small ones**

**Say**
"The computer can notice that a lobe is missing. It cannot notice that a small patch of emphysema was colored as an airway. Only a person can see that, and this review has not been done yet."

---

## Slide 10. Step 6: count the voxels

**On the slide**
1. Take only the voxels inside the measured lung
2. Count them all
3. Count those at −950 HU or darker
4. Divide and multiply by 100

**Invented example**

| | |
|---|---:|
| Measured lung voxels | 1,000,000 |
| Voxels at −950 HU or darker | 48,000 |
| **LAA-950** | **4.8 %** |
| Size of one voxel: 0.7 × 0.7 × 1.0 mm | 0.49 mm³ |
| **Volume of very dark lung** (48,000 × 0.49 ÷ 1000) | **23.5 mL** |

- Also reported: lung volume, average HU, Perc15, each lobe

**Say**
"This step is counting, not AI. The same scan and the same outlines always give the same answer."

**If asked:** Perc15 is the HU value that the darkest 15 % of the lung lies at or below. A lower value means darker lung.

---

## Slide 11. Four ways to define "the lung"

**On the slide**

| Method | What is measured |
|---|---|
| **A** | The whole outlined lung |
| **B** | A without its outer voxel layer and without airways |
| **C** | A without airways, vessels, windpipe, aorta and heart |
| **D** | B and C together: everything removed |

- Same scan, four slightly different answers
- In 33 scans, the median change from A to C was only **−0.009 percentage points**
- None of these scans was close to 5 %

**Say**
"Leaving out bright vessels makes the measured lung smaller, so the percentage goes up. Leaving out dark airways brings it down. In our scans these effects nearly cancelled. We do not know yet whether that is true for patients near 5 %."

---

## Slide 12. Step 7: build the viewer

**On the slide**
1. Load the CT, the outlines and the results
2. Cut away the space around the lungs, with a small margin
3. **Count again** and stop if the numbers differ
4. Compress without losing a single value, then unpack and compare
5. Write one HTML file without the scan ID

**Picture:** three blocks (CT, outlines, numbers) going into one web page.

**Say**
"The viewer is one file that opens in a normal browser, even without internet. The builder does not trust its input. It counts again from the images inside the page. If one voxel is different, no page is made."

**If asked:** the page was built in versions. Version 1.15 is frozen, which means we no longer change it. Version 1.18 adds a comparison with 5 % and is still a proposal.

---

## Slide 13. What the viewer shows

**On the slide**
- CT slices from three directions, with zoom and brightness
- Colored outlines that can be switched on and off
- Very dark voxels highlighted
- Results for the whole lung and for single lobes, Methods A–D
- A circle tool to measure a small area
- Export of the numbers as a table
- A **5 % research reference, for comparison only**

**Safety rule:** if a recorded technical check has failed, the 5 % comparison is hidden

**Say**
"The number alone is not enough. The viewer lets a person see which voxels were counted and ask: is this emphysema, or is it an airway? The 5 % line is a research reference. It is not a limit for a diagnosis."

---

## Slide 14. How we tested it

**On the slide**

| Part | Test | Result |
|---|---|---|
| DICOM reader | 20 public series, compared with an independent reader | 11 loaded, **every voxel identical**. 9 refused |
| Measurement | 14 cases, compared with other software | Same voxel counts in all 14 |
| Viewer 1.18 | 15 artificial pages with known answers | 1,466 of 1,466 checks passed |
| Program code | 821 automatic tests | All passed |

**These tests show that the computer calculates correctly. They do not show that the outlines or the medical meaning are correct.**

**Say**
"Seven of the nine refusals were planned. We expected the other two, scans of a test object, to load. The reader refused them because their position information did not fit together. We kept the rule and did not loosen it."

---

## Slide 15. What is still missing

**On the slide**

| Done | Not done |
|---|---|
| DICOM reader tested on public scans | One DICOM scan through the whole pipeline |
| Outlines made by AI | Outlines checked by people (38 checks waiting) |
| Counting compared with other software | Comparison with physicians |
| Viewer built and tested by computer | Viewer tested by users (31 checks waiting) |

- No hospital data and no connection to a hospital system

**Say**
"The calculation has been checked. The anatomy and the medical value have not. That is the most important thing to remember."

---

## Slide 16. Summary and what we ask

**On the slide**
- CT → HU → checks → outlines → counting → viewer → **human review**
- The program stops when the input is not safe to use
- AI draws the outlines. Simple counting makes the number
- **Next:** people must check the outlines

**Questions for you**
1. Who could review the outlines?
2. Which scan settings should we accept?
3. Should connecting the DICOM reader to the rest be our next technical step?

---

# Backup

## Likely questions

**Where is the AI?** In the segmentation step. Reading, checking, counting and building the viewer follow fixed rules.

**Why not use the DICOM pictures directly in the viewer?** The viewer needs the CT, the outlines and the results together, and they must fit voxel by voxel.

**What happens if an outline is wrong?** The number can be wrong too. If emphysema is colored as an airway, Methods B, C and D leave it out.

**What if a mask is missing?** The methods that need it are reported as "not measurable". One known gap: a vessel or airway mask that exists but is empty gives no warning.

**Why does a sharp image matter?** In 60 pairs of sharp and soft images, the sharp one always gave the higher LAA-950, by a median of 9.06 points. A likely reason is image noise.

**Why refuse scans above 4095 HU?** Such values are unusual for a standard CT scale and need an explanation first. Metal is one possible cause. We could not confirm the cause in our scans.

**Can the hospital use it now?** No. It would need permission, validation, data protection and advice on medical-device rules.

## Word list

| Word | Meaning |
|---|---|
| **DICOM** | File format of scanners and hospitals |
| **NIfTI** | Research file format that holds a whole 3D scan |
| **HU** | Hounsfield units, the density scale of CT |
| **Voxel** | Tiny 3D box, the smallest part of a scan |
| **Series** | One set of slices that belong together |
| **Slope, intercept** | Two numbers in the file that turn stored values into HU |
| **Segmentation** | Coloring in body parts by computer |
| **Mask** | The colored area that results |
| **Lossless** | Made smaller without changing any value |
| **LAA-950** | Percentage of the measured lung at −950 HU or darker |

More medical background: [faculty note](../studies/03_faculty_discussion_note.md), section 2.

## Where each step is in the project

| Step | Program | Record |
|---|---|---|
| Read DICOM, convert to HU | [dicom_series.py](../../src/lung_ct/ingest/dicom_series.py), [hu.py](../../src/lung_ct/parenchyma/hu.py) | [24](../parenchyma/24_dicom_readiness.md), [61](../parenchyma/61_dicom_and_numerical_validation.md) |
| Get the CT-RATE scans | [ctrate_fetch.py](../../scripts/ctrate_fetch.py) | – |
| Input checks and the 33 scans | [parenchyma_phase2.py](../../scripts/parenchyma_phase2.py) | [10](../parenchyma/10_phase2_existing_mask_evaluation.md) |
| Segmentation | [segment_totalseg.py](../../scripts/segment_totalseg.py) | [02](../parenchyma/02_segmentation_inventory.md), [05](../parenchyma/05_segmentation_quality.md) |
| Mask checks | [coverage.py](../../src/lung_ct/emphysema/coverage.py) | [10](../parenchyma/10_phase2_existing_mask_evaluation.md) |
| Measurement | [engine.py](../../src/lung_ct/qct/engine.py), [settings](../../configs/qct_engine_v1.json) | [23](../parenchyma/23_qct_engine.md), [60](../parenchyma/60_criterion_5pct_results.md), [67](../parenchyma/67_software_comparison_stage1_results.md) |
| Viewer | [build_parenchyma_viewer.py](../../scripts/build_parenchyma_viewer.py), [version 1.18](../../scripts/build_parenchyma_viewer_v1_18.py) | [43](../parenchyma/43_viewer_v115_final_controls.md), [88](../parenchyma/88_viewer_v1_18_record.md) |
| Sharp and soft images | – | [33](../emphysema/33_cohortB_results.md) |
