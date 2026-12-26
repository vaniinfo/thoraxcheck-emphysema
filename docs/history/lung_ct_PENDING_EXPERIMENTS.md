# Pending experiments

Experiments that are planned but not yet run. Each one can later change a rule in the checklist configuration (`configs/checklist_v3_*.json`).
A rule changes only after the experiment has been run on a fit half and confirmed on a separate half, or after the project lead decides so and the
decision is recorded in the configuration's change notes.

When an experiment is run: write its plan in `docs/prompt_tests/<ID>_PLAN.md` before looking at any result, and its result in `<ID>_RESULT.md`;
then mark it here as done, with links.

| ID | Question | Feeds into | Status |
|---|---|---|---|
| PX01 | Does a three-source nodule rule meet the trust-rule bar? | `lung_nodule` rule `three_source_nodule_v1` (checklist_v3_13) | Pending |
| PX02 | Can our own Python version of AirQuant's cross-section measurement match AirQuant (MATLAB), so MATLAB can be dropped? | Airway calibre v2 (`src/lung_ct/airway/`), bronchiectasis measures; removes the MATLAB step | Run 2026-11-28: **bar failed** (large airways +1.4 mm vs AirQuant; tapering agreement better than v1). [Plan](prompt_tests/PX02_PLAN.md), [result](prompt_tests/PX02_RESULT.md) |
| PX01b | Are the nodule segmentation's candidates real nodules, and does it find the nodules radiologists agree on? (LIDC-IDRI, up to 4 radiologists per scan) | segmentation arm of `three_source_nodule_v1`; part of PX01 | Inputs being prepared (overnight job); plan frozen: [PX01b_lidc_nodule_PLAN.md](prompt_tests/PX01b_lidc_nodule_PLAN.md) |
| PX03 | Do the v3_13 AI-reader rules hold against image annotations checked by a chest CT physician? (PatchChestCT, 185 CT-RATE scans) | reader rules for hiatal hernia, bronchiectasis; two-source rules for aortic and coronary calcification | Waiting for the scan download (`fetch_patchchestct_scans.bat`); plan frozen: [PX03_patchchestct_PLAN.md](prompt_tests/PX03_patchchestct_PLAN.md) |

---

## PX01: three-source rule for lung nodule

**Added**: 2026-11-27, by the project lead, after one scan read "cannot tell" under checklist_v3_12 although all three sources said present.

**Why it is needed.** checklist_v3_13 answers "present" for lung nodule when three sources agree. This is a project-lead decision, not a tested rule:

| Source | Tested on the TR02 calibration scans? |
|---|---|
| Nodule segmentation model (TotalSegmentator `lung_nodules`): at least one candidate outlined | **No**: not run on the TR02 scans |
| AI reader NV-Reason-CT says present | Yes |
| Classifier COLIPRI above 0.9808 (cut-off fitted on the TR02 fit half) | Yes |

What is known so far (TR02, report labels; share of "present" calls the report mentions):

| Sources | Fit half (198 scans) | Confirm half (197 scans) |
|---|---|---|
| NV-Reason-CT alone | 68 of 90 (76 %) | 75 of 107 (70 %) |
| NV-Reason-CT + COLIPRI above 0.9808 | 41 of 54 (76 %) | 43 of 56 (77 %) |
| All three | not known | not known |

The bar for a condition to be decided this way (`RULE` in `scripts/trust_rules.py`): at least 10 calls, at least 90 % of them right, lower end of the
95 % bootstrap interval above 75 %. The two-source version does not meet it.

On the 46 RS01 review scans (descriptive only, **not** used to set anything, because these are the scans the doctors grade): 14 scans have all three
sources agreeing (candidates, NV-Reason-CT present, COLIPRI above 0.99); the report mentions a nodule on 9 of them.

**Plan (to be frozen in `docs/prompt_tests/PX01_three_source_nodule_PLAN.md` before any result is looked at):**
1. Run the nodule segmentation (pipeline step 2, `lung_nodules` task) on the 395 verified TR02 scans in `<datasets>/ct_rate/calib400`. All local;
   about 7 hours on the RTX 3090.
2. Fit half (198 scans, same split, seed 20261126): for candidate count at least 1, 2, 3 and 5, with NV-Reason-CT present, find the COLIPRI cut-off
   that gives the most report-confirmed calls while meeting the bar. Also test candidates + NV-Reason-CT without COLIPRI, and candidates + COLIPRI
   without NV-Reason-CT.
3. Confirm half (197 scans): apply the frozen choice once; report calls, share right, lower end, and how many report-positive scans it finds.
4. Report labels miss small nodules that a reader would call. Where the rule and the report disagree, take a sample to the two doctors as a second
   reference rather than counting it as a model error.

**What the result changes:**
- Meets the bar on the confirm half: keep a three-source rule with the tested candidate count and cut-off, as a new checklist version.
- Does not meet the bar: report it; the project lead decides whether to keep `three_source_nodule_v1` as a recorded decision or to go back to
  "cannot tell". In either case the doctors' RS01 grades are the second reference.

**Inputs already on disk**: `runs/TR02_nvreason_calib400_20261127_020852` (NV-Reason-CT answers), `runs/TR02_colipri_calib400_20261127_051541`
(COLIPRI scores), `runs/TR02_calibration_20261127_053515` (fit-half cut-offs), `<datasets>/ct_rate/calib400/cases.json` (halves, report labels).

---

## PX02: AirQuant-style airway measurement in Python (calibre v2), three-way comparison

**Added**: 2026-11-28, by the project lead, during the first AirQuant run on case066_a_1 ([AIRQUANT_ONE_CASE.md](AIRQUANT_ONE_CASE.md)).

**Why.** Today there are two ways to measure airway width on the same mask and the same centrelines:

| # | Method | How width is measured | Needs |
|---|---|---|---|
| A | AirQuant (Pakzad et al. 2024), MATLAB, `AirwayFWHMesl` | cuts a CT slice across the airway, casts rays, finds the half-brightness edge (FWHM), fits an ellipse (inner lumen and outer wall) | MATLAB + 4 toolboxes, a second computer |
| B | lung_ct calibre v1 (`calibre.py`) | counts mask voxels around each centreline point; never looks at CT brightness | Python only |
| C | **new: lung_ct calibre v2** (this experiment) | the same idea as A, written in Python | Python only |

MATLAB itself adds nothing to the result; the value is in AirQuant's method and its published validation. If C reproduces A, the
MATLAB step can be dropped and C can be described as agreeing with a published tool. B stays as a cheap, mask-only cross-check.

**Plan (set before any calibre v2 number exists and before the all-tube AirQuant results are read).**

1. **Licence (checked 2026-11-28: AirQuant is GPL-3.0, LICENSE file in https://github.com/ashkanpakzad/airquant).** Running AirQuant and using its output files
   is unrestricted. Translating its code into Python would make calibre v2 a GPLv3 derivative: anyone who receives it (for example a
   public code release with a paper, or collaborators outside the group) must get it under GPLv3 with source. lung_ct has no licence
   file yet. Decision: calibre v2 is written from the published method description (Pakzad et al. 2024 paper and the AirQuant
   tutorials: FWHM edges on rays, ellipse fit, the run parameters), not by translating AirQuant source files, so the project keeps
   its choice of licence. AirQuant is cited as the method reference; calibre v2 is never called "AirQuant". If the project lead
   later chooses GPLv3 for lung_ct, a direct port becomes an option. (Not legal advice; check with the university if code is
   released.)
2. **Method (calibre v2).** For every lung_ct tree branch: smooth the centreline (spline), take cross-section planes every 0.5 mm along
   it, sample the CT on each plane at 0.5 mm pixels with linear interpolation (AirQuant run settings: plane and spline sample size
   0.5 mm, max plane size 40), cast 60 rays from the centre at 0.2 mm steps, find on each ray the inner edge (half-way between the
   lumen minimum and the wall peak) and the outer edge (half-way between the wall peak and the lung outside), fit an ellipse to each
   set of edge points. Outputs per cross-section: inner and outer area, diameters; per branch: calibre v1 definitions reused
   (area-equivalent diameter, intratapering, intertapering), so A, B and C are summarised the same way.
3. **Synthetic check before any patient scan.** Tubes of known lumen radius (1-10 mm) and wall thickness, blurred like a CT, at
   1 x 1 x 1 mm and at this scan's 0.37 x 0.37 x 1.5 mm. Pass: lumen diameter within 10 % for diameters of 3 mm and more; report
   (no pass bar) below 3 mm.
4. **Three-way comparison on case066_a_1.** Same airway mask, same exported skeleton, same branch pairing as
   `scripts/airquant_import.py`. Pairs: A vs C (the main question), A vs B, B vs C. Primary set: branches of lung_ct
   generation 0-6 (above the 1.5 mm slice floor) whose AirQuant profile is complete and that carry no calibre v1
   `small_relative_to_voxel` / `non_circular_or_merged_lumen` flag. Deeper branches are reported separately, without a bar.
5. **Pass bar for "C reproduces A"** (primary set, lumen area-equivalent diameter): at least 15 pairs, mean difference within
   +/- 0.5 mm, 95 % limits of agreement within +/- 1.0 mm, Spearman rho at least 0.90. Intratapering is reported (rho) without a bar.
6. **Then a second scan** before any claim: case066_a_2 (same patient, soft kernel B) to see how much the kernel moves A, B and C.

**What it does not show.** Agreement with AirQuant is not accuracy: none of A, B or C is checked against hand-drawn airways here.
That needs a dataset with airway reference outlines (ATM'22 or EXACT'09; see `docs/AIRWAY_BRONCHIECTASIS_MEASURES.md`). At 1.5 mm
slices, airways only a few voxels across are uncertain in all three methods.

**Deliverables.** `src/lung_ct/airway/calibre_fwhm.py` (method), `scripts/airway_measure_fwhm.py` (per case), synthetic tests in
`tests/`, `scripts/airquant_import.py` extended to a three-way table, plan and result files `docs/prompt_tests/PX02_PLAN.md` /
`PX02_RESULT.md`.
