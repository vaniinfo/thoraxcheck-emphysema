# Clinical demonstration of lung segmentation, 3D reconstruction and quantitative CT (QD1)

*Status:*
- *Page type v1.9 APPROVED by the project lead (brief "ThoraxCheck — Final Clinical Demonstration Review", 2026-12-24).*
- *Final pages: `runs/QD1_qct_demo_20261224_095709/`. Not sent.*
- *Not a physician reading page, and not part of the blinded pilot.*
- *Prompted by a clinician reviewer's recommendation: (1) 3D reconstruction and segmentation of the lungs excluding other tissues; (2) HU over all lung voxels and the percentage below −950 HU.*

Kept strictly apart from the blinded assessment (docs 08–10):
- a different builder (`scripts/build_qct_demo.py`);
- a different viewer build (v8 with a results panel);
- different run folders (`runs/QD1_*`);
- no reading id, no form, no export.

## 1. What already existed and was reused

| Capability | Before this work | Reused as |
|---|---|---|
| Original CT display | viewers v4–v10 | viewer v8, unchanged code |
| Lung and lobar segmentation | saved TotalSegmentator lobe, trachea and airway masks | outlines and 3D surfaces |
| Voxels below −950 HU on the CT | v8 outline; saved EM1 overlay NIfTIs | the saved overlay, as outline and 3D points |
| HU histogram | saved in each EM1 scan record; static figures | interactive histogram |
| Whole-lung and lobar LAA-950 | EM1 engine, unit-tested | values copied from the saved run |
| Interactive 3D | none | **new**: WebGL surfaces and points |

- **Recommendation 2** was already met.
- **Recommendation 1** was partly met. Chest wall, mediastinum, airways and the partial-volume edge are excluded; pulmonary vessels stay inside the measured lung. This is the unchanged primary method. The lead will clarify the reviewer's intended meaning before any vessel-excluded measurement is considered.

## 2. The page

- **Left: viewer v8**, opening on thin slices because outlines are drawn on native slices only:
  - outlines: Lung lobes, Trachea, Airways, Below −950 HU (measured lung);
  - Measure HU circle;
  - windows; Axial 2.5 mm and MIP 10 mm.
- **Right, five parts:**
  - a banner: research demonstration, not a diagnosis, low attenuation is not emphysema;
  - a case-role note;
  - **Measurements:** saved values for whole lung, sides, zones and lobes;
  - **HU histogram;**
  - **3D lungs:** lobe surfaces, low-attenuation points, current-slice plane, presets, orientation letters;
  - **Method & quality.**

## 3. Cases (final)

**Rule** (enforced by the builder):
- the patient must not be in the physician pilot, Cohort A, the EM3 reserve, the Cohort B sample or the Cohort C pool;
- saved masks and a saved EM1 run must exist;
- only patient ids are read from the membership files.

| Page | Role | Whole-lung LAA-950 | Measured volume (R / L) | Perc15 | Kernel / noise | Suitability flags |
|---|---|---|---|---|---|---|
| *3 individual-scan row(s) withheld (D5)*. Roles: DEMO-1 primary demonstration; DEMO-2 limitation example; DEMO-3 low-value comparison (replaces DEMO-2 in the primary demonstration) |

- DEMO-3 has only a few hundred measured voxels below −950 HU.
- Scan ids are in the local run manifest only.

## 4. DEMO-2 segmentation check (read-only, no new segmentation)

Script `scripts/inspect_demo_segmentation.py` reads the saved CT and masks.
- Run: `runs/QD2_segcheck_DEMO-2_20261224_094134/`.
- Screenshots: `axial_levels.png` (apex, upper, mid, lower, base), `coronal_sagittal.png` (coronal centre, sagittal through each lung), `area_profile.png`.

| Item | Finding (from the saved files) |
|---|---|
| *8 individual-scan row(s) withheld (D5)* |

**Conclusion:**
- The asymmetry is supported by the images: a smaller left hemithorax with a higher left lung base, gas-containing abdominal organs beneath it, and a denser left lower lobe.
- Possible anatomical explanations, none verified and no diagnosis made: elevation of the left hemidiaphragm; volume loss of the left lower lobe; a small amount of left pleural fluid.
- The segmentation follows the aerated lung, but this anatomy makes side and lobar values unrepresentative. DEMO-2 is therefore kept as a documented limitation example, and DEMO-3 is the low-value comparison.

The same check on the other candidates:
- **DEMO-1 and DEMO-3:** bases level; only small uncovered air volumes.
- **One other candidate** had a large uncovered air volume inside the chest and was not used.

## 5. One measured-lung definition throughout

The measured lung is the lobe union eroded by 1 voxel, minus the airway lumen dilated by 1 voxel, with vessels included.

The CT outline, the 3D points and the histogram all come from the saved overlay of the EM1 run (1 = measured lung, 2 = below −950 HU), which is the same mask the table values were computed from.

**Build-time checks, 10 per case, all passed for all three cases:**
- the measured-lung voxel count equals the saved count;
- the −950 HU voxels reproduce the saved LAA-950, all lie below −950 HU, and none are missing;
- every lobe's recounted LAA-950 equals the saved value;
- the lobe histograms add up to the saved whole-lung histogram bin by bin;
- all −950 HU voxels lie inside the viewer crop.

**Subsampling:** the 3D points are subsampled only when there are more than 50,000. The 3D tab says so explicitly; DEMO-1 shows 48,036 of 624,465 voxels (every 13th), while DEMO-2 and DEMO-3 show all of them. The table and the histogram always use every voxel. The page also notes that points are seen through the whole lung depth.

## 6. Wording cleanup (lead's request)

The reused v8 viewer carried assessment wording. It is replaced in the demonstration pages only (asserted exact replacements; viewer v8 itself is unchanged):

| Before | After |
|---|---|
| "You can already use the grading form on the right." | "The measurements on the right can be read while the scan loads." |
| "Your grades are saved in this browser and are not affected." | "The measurements on the right are not affected." |
| "TotalSegmentator (used by the tool)" | "TotalSegmentator (saved masks)" |
| "… no answer or measurement on this page uses it." | "Only the saved TotalSegmentator masks are shown." |
| "(the emphysema measure)" | "(the measured lung of the quantitative CT method)" |
| "not checked by a reader" | "not checked by a person" |
| "Nothing outlined: TotalSegmentator: Heart + aorta" | removed (those masks are not part of the page) |

The build stops, and the test fails, if any of these phrases remains in the page: "grading form", "your grades", "used by the tool", "no answer", "the emphysema measure", "Save & Export" or "Who is reading".

Low attenuation is named as "below −950 HU" or "LAA-950" everywhere, and the banner says it is not the same as emphysema.

## 7. Tests

`scripts/test_qct_demo_page.py` gave **13 / 13** for each of the three pages in Edge and in Chrome with software WebGL (Microsoft Basic Render Driver), and in Edge with the hardware GPU (NVIDIA RTX 3090).

The checks:
- separation and wording;
- no http(s) reference;
- open state;
- all 70 table values equal the saved run;
- for every region, the histogram's share below −950 HU equals the saved LAA-950;
- the overlay is drawn at a saved low-attenuation voxel; the lobe outline is drawn;
- 3D points are drawn (count of new amber pixels when switched on);
- 3D orientation against the mask centroids;
- rotation and presets;
- the plane follows the slice;
- the method tab;
- offline;
- **no-WebGL fallback**: with WebGL disabled, the 3D tab says it is not available, and the CT viewer, table and histogram still work.

**Integrated-graphics laptop: UNTESTED.** No such machine is available here.

## 8. Limitations

- Research values; not clinically validated; not a diagnosis. Low attenuation is not emphysema.
- Vessels are not removed (unchanged method). Lobar values depend on the segmentation and, as DEMO-2 shows, on anatomy.
- LAA-950 depends on kernel, slice thickness, noise, inspiration and calibration.
- The 3D surfaces are display only (smoothed, step 2).
- Pages are 91–128 MB and contain public CT-RATE images: share only inside the research group.

## 9. Files

- Builders: `scripts/build_qct_demo.py` and `scripts/build_qct_demo_page.py`.
- Test: `scripts/test_qct_demo_page.py`.
- Segmentation check: `scripts/inspect_demo_segmentation.py`.
- Pages: `runs/QD1_qct_demo_20261224_095709/DEMO-1.html`, `DEMO-2.html`, `DEMO-3.html`.
- Test runs: `runs/V19_qct_demo_test_DEMO-*_20261224_0959*` to `_1003*`.
- Segmentation checks: `runs/QD2_segcheck_*_20261224_094*`.
- Institutional data requirements: `docs/emphysema/52_institutional_data_requirements.md`.
