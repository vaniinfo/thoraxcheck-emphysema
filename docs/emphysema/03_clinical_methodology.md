# Emphysema extension: clinical methodology (v0.1, 2026-12-21)

For researchers and the project lead. Wording sources: `03a_fleischner_definitions.md` (verified against full text),
`05b_qiba_verification.md` and `01_literature_review.md` / `01b_literature_followup.md`.

## 1. What is measured and what is not

| Concept | What it is | What it is not |
|---|---|---|
| Emphysema (visual) | Destruction of airspace walls, recognised by a reader as lucencies with a typical pattern (centrilobular, paraseptal, panlobular) | Not the same thing as low attenuation |
| Low-attenuation burden (LAA-950, LAA-910, Perc15) | The share of lung voxels below a HU threshold, or the HU at the 15th percentile | Not a diagnosis. Raised by noise, sharp kernels, air trapping, cysts, bullae of other causes and deep inspiration; lowered by thick slices, partial volume and shallow inspiration |
| Report-derived label (CT-RATE) | Whether the report text mentions emphysema (RadBERT classifier) | Not an image annotation. "Not mentioned" is not "absent" |
| Model scores (CT-CLIP, COLIPRI) | Uncalibrated image-text similarity shares | Not probabilities |
| Generative answers (NV-Reason-CT, MedGemma) | Text conditioned on the image and the prompt | Not evidence of correct visual localisation, even when the scan-level answer is right |

**Rule:** the quantitative engine reports burden only. No LAA cut-off decides presence or severity in this research
pipeline. The checklist's 6 % rule is a named legacy baseline (`12_legacy_6pct_rule.md`).

## 2. Visual reference: Fleischner classification (2015)

- **Centrilobular (score the dominant pattern):**
  - **trace:** less than 0.5 % of a lung zone;
  - **mild:** 0.5–5 % of a lung zone;
  - **moderate:** more than 5 % of any lung zone;
  - **confluent** and **advanced destructive:** defined in words only, with no percentage.
- **Paraseptal:** mild (lucencies of 1 cm or less) or substantial (mainly larger than 1 cm, beyond the apices).
- **Panlobular:** generalised destruction of all acini, usually lower-lobe predominant; the term is linked to alpha-1 antitrypsin deficiency.
- **Apical exception:** ignore fewer than four to five small (1 cm or less) juxtapleural lucencies at an apex.
- **Our addition:** lung zone = upper, middle or lower third of each lung. The statement does not define zone boundaries.
- **Key point for comparison:** visual percentages refer to the most affected **zone**. Whole-lung LAA-950 averages over the whole lung. A trace or mild grade can therefore co-exist with a very low whole-lung LAA-950, and a whole-lung number cannot be mapped onto a grade.

## 3. Quantitative measures

Details are in `05_quantitative_measurements.md`.
- **LAA-950:** strict `<` −950 HU is primary; `<=` is secondary (lead decision 2026-12-21). Also reported: LAA-910, a sweep from −970 to −910 HU, Perc15 (numpy linear) and LAV in mL.
- **Regions:** whole lung, five lobes, right / left, upper / lower, and middle lobe.
- **Valid region:** the lobe union eroded by 1 voxel, minus airways dilated by 1 voxel. Exclusions are counted.
- **Regional extras** for the subtle-disease track (EM5):
  - craniocaudal thirds per lung;
  - 20 mm block burdens;
  - low-attenuation clusters with equivalent diameters;
  - LAA in the edge band removed by erosion.
- **Reference values:** there is no validated clinical cut-off. Healthy never-smokers (MESA) have a median of 1.1 % (IQR 0.5–2.5 %).

## 4. Acquisition factors

| Factor | Direction of bias on LAA-950 | How we handle it |
|---|---|---|
| Sharp kernel | up (noise spreads voxels below −950) | flag; stratify; EM4 paired experiment |
| Thick slices / partial volume | down (small lucencies averaged with tissue) | flag above 1.0 mm (QIBA); stratify |
| Noise | up | blood SD in the aorta; flag above 45 HU |
| Shallow inspiration | down | volume < 3000 mL or median > −780 HU flagged |
| Contrast | down (slightly) | CT-RATE is non-contrast; aorta check |
| −1024 HU floor (scanner clipping) | none on LAA or Perc15; mean slightly up | note, not a limit |
| Padding replaced at fetch | could add false air if inside the lung | limit only when padding was replaced and a spike is in the lung |

**QIBA nonconformance is not unsuitability.** Scans outside the profile are measured, flagged and stratified, never
silently excluded.

## 5. How results are worded

- **Burden:** "x % of the valid lung is below −950 HU (strict)".
- **Never written:** "emphysema present because x > y".
- **The minimal case:** "In one physician-confirmed case of minimal emphysema, whole-lung LAA-950 was 0.015 %, suggesting that global quantitative measurements may not adequately reflect subtle or localized emphysematous changes." This is one case; it is not evidence that quantitative CT cannot detect minimal emphysema.
- **Locations:** a location is "verified" only when a reader marked it. Otherwise it is written as unverified.
- **Model outputs:** each is reported with its input coverage and its training-data overlap status.
