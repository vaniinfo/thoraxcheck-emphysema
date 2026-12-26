# 56. Validation plan, stages A to G

*2026-12-26. Proposal. Nothing here has been run except where marked done. Each stage needs its own approval and a protocol frozen before results are seen.*

## 1. Overview

| Stage | Question | Reference | Needs | Status |
|---|---|---|---|---|
| A. Numbers | Is the arithmetic right? | synthetic lungs, hand calculation, second program | nothing | done for the engine on synthetic masks (`61`); synthetic lungs still open |
| B. DICOM | Do we read real scanner files correctly? | three independent readers | 20 public series, 1.6 GB (`47`) | **done:** 11 series identical to the reference (`61`) and to DCMTK (`68`); phantom check open |
| C. Segmentation | Are lung, lobes, airways, vessels right? | a trained person, then a radiologist | people | 38 reviews pending |
| D. Open-source comparison | Same answer as independent software? | 3D Slicer with Chest Imaging Platform | installing the software | **same mask: done** (`67`); own mask: not started |
| E. Commercial comparison | Same answer as established products? | one or more products (`52`) | access agreement, suitable scans | not started |
| F. Radiologists | Does it agree with expert reading? | at least two independent readers | protocol, readers | concept in `docs/emphysema/50` |
| G. Robustness | How much do kernel, dose and slices matter? | paired scans, phantoms | approval; partly protected data | 60 pairs analysed; more proposed |

**Order:** A and C first, B in parallel, then D, then E. F and G need separate approval. No commercial comparison before C, because segmentation errors would be mistaken for method differences.

## 2. A: numbers

- **Done:** exact reproduction of 38 archived measurements; synthetic tests of counts, regions and overlaps.
- **Add:** (1) synthetic lungs with an exactly known LAA-950, including voxels at −950 HU and scans exactly on the 5 % line; (2) an independent recalculation of LAA-950, volume and Perc15 from the same mask with other software.
- **Pass:** identical voxel counts. Volume and Perc15 equal within rounding. Percentile rules differ between programs, so any difference must be explained.

## 3. B: real DICOM

As planned in `47`. The two known loader gaps are corrected with synthetic tests: projection series are refused, and the padding tag is read from every file. Pass: every voxel equals the reference readers, and every unsuitable series is refused with the right reason.

## 4. C: segmentation

- Student: technical checks on 38 scans. Radiologist: detailed checks on 12, plus every flagged scan (`45`).
- Later: overlap scores (Dice, surface distance) against public manual airway and vessel masks (`37`; needs a download and segmentation).
- Results are reported with failures included, then without them.

## 5. D and E: comparison with other software

### Two separate questions

| Test | Input | What a difference means |
|---|---|---|
| **1. Same CT, same mask** | our lung mask loaded into the other program | arithmetic or threshold rule |
| **2. Same CT, own mask** | each program segments by itself | segmentation and region definition |

Commercial programs usually allow only test 2.

### Rules

- **Identical input:** the same DICOM series, checked by file hash. One series per person.
- Defaults recorded: version, threshold, noise correction, exclusions. Run once with vendor defaults and once with noise correction off, if possible.
- Whoever runs the other program does not see our results.
- **Every failure is counted.** In one study a commercial tool failed on 19 of 49 scans (L02).
- **Method A is the prespecified main comparison with commercial software; Method D is reported beside it.** The one clearly published vendor rule uses the whole lobe mask, and no vendor states that vessels inside the lung are removed (`52`). Comparing only Method D would mix a difference in definition with a difference in quality. The method is not changed after seeing the results. If a vendor discloses another region before the comparison, the choice may be revised in writing first.

### What is compared

| Measure | Unit | Analysis |
|---|---|---|
| Total lung volume; five lobar volumes | mL and % | Bland–Altman |
| LAA-950 | points | Bland–Altman; also by level (below 5, 5–15, above 15 %) |
| Low-attenuation volume | mL | Bland–Altman |
| Perc15 | HU | Bland–Altman |
| Region definition | text | table, with "not disclosed" where unknown |
| Excluded airway and vessel volume | mL | descriptive, if available |
| At or above 5 % | yes / no | 2 × 2 table, percent agreement, kappa; margin to 5 % of every disagreement |

### Statistics

- Mean difference (systematic bias) and 95 % limits of agreement, **each with a confidence interval**. If differences grow with the value, use the ratio or a regression form.
- Mean and largest absolute error. No conclusion from correlation alone: programs correlated at 0.98 and still disagreed (L02).
- The person is the unit. Uncertainty by resampling people. Lobes of one person are analysed together, not as independent cases.
- Main result: LAA-950 bias and limits, Method A. Everything else is secondary.

### Size

The uncertainty of a limit of agreement is about ±1.96 × √(3/n) × SD of the differences:

| People | Uncertainty of each limit |
|---:|---:|
| 30 | ± 0.62 SD |
| 50 | ± 0.48 SD |
| 100 | ± 0.34 SD |

**Proposed:** 50 people, spread evenly across low, middle and high LAA-950, with at least 15 between 3 and 8 %. Our existing scans cannot supply this: 26 of 33 are below 1 %.

### What to expect

- Published benchmark on a standard protocol: average difference within 0.46 points, reproducibility coefficient 1.2 points (L04; exact meaning in `63` §1).
- **No pass limit is set yet.** Earlier suggestions (±0.5 and ±1.5 points) are withdrawn. Limits must be set with a reason before the comparison (`63`).
- **No program is the truth.** A difference starts an investigation of masks and rules. It is never settled by adjusting our method to match.

### Best data for this

The Kirby study used 50 COPDGene participants and reports that the images can be accessed through the RSNA quantitative imaging data warehouse. They come with published between-software results for the same images. **This is the most efficient benchmark we found.** Access terms, individual reference values and any restriction on our use still need checking. Nothing was requested or downloaded.

CT-RATE scans must not be sent to a vendor, because redistribution is not allowed. Commercial comparison needs data whose terms permit it, or software installed at the institution.

## 6. F: radiologists

- At least two thoracic readers, independent, blinded to all numbers and to each other. Written rule for disagreements.
- Reading: emphysema present or absent, Fleischner type and grade, extent by region, paraseptal emphysema marked separately.
- Results: agreement between readers first; then LAA-950 against their reading (rank correlation, ROC curve). The 5 % rule is tested as fixed, not tuned.
- Expect only modest agreement even if everything works: published kappa 0.16–0.22 (E32).

## 7. G: robustness

| Factor | Material | Status |
|---|---|---|
| Kernel | 60 pairs, Cohort B | analysed; **the 5 % question needs new approval** |
| Slice thickness | thin series averaged to thicker | proposal; development scans |
| Dose and noise | phantom, or simulated noise | proposal |
| Segmentation repeatability | same scan twice | proposal; needs approval to segment |
| Inspiration, contrast | institutional or public pairs | no data yet |

## 8. When may we say "validated"?

Only for a stated use, protocol and version. A to C show that the tool measures what it says. D and E show that it agrees with others. Only F, on independent patients, speaks to clinical meaning.
