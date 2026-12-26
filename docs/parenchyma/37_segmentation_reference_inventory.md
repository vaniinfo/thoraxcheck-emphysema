# 37. Public reference datasets for vessel and airway segmentation: limited inventory (nothing downloaded)

*2026-12-25. Discovery only, from public web pages and challenge papers read on 2026-12-25. **Nothing was downloaded, no model was trained and no segmentation was run.***

*Some official pages (grand-challenge.org for PARSE, ATM'22 and VESSEL12; PubMed Central; Figshare) refused automated access. Facts from those come from the challenge papers on arXiv or from search-result snippets. Snippet-only facts are marked "(snippet)". Licences marked "unclear" were not found and are not guessed.*

**Our masks** (`configs/parenchyma_feasibility_v1.json`) are saved TotalSegmentator 2.18.0 outputs:
- task `total`: five lobes, trachea, aorta, heart;
- task `lung_vessels`: lung_arteries, lung_veins, lung_airways, lung_airways_wall.

## 1. Inventory

| Task | Dataset | CTs with labels | Annotation type | Contrast | Licence / access | Source |
|---|---|---|---|---|---|---|
| Pulmonary artery | **PARSE 2022** | 100 training with labels (30 validation, 73 hidden test) | **Semi-automatic**: "performed using MIMICS software semi-automatically based on region growing", 5 experts, merged by voting | CTPA (contrast), 1 mm | Annotations under "CC BY-NC-ND" (the page states version "6.0", probably a typo; snippet); challenge-only use; data agreement | parse2022.grand-challenge.org; arXiv 2304.03708 |
| Artery + vein (+ airway) | **AirRC** (Sci Data 2025) | 254 LUNA16 scans: arteries, veins, airway lumen, airway wall | **Semi-automatic + extensive manual correction** (region growing / Otsu "only as a starting point"); annotator credentials not verified | mostly non-contrast (LUNA16; not verified per case) | Masks CC BY 4.0 (GitHub statement; the Figshare page was not reachable); CT from LUNA16, whose terms were not checked. Masks at 1 mm isotropic | github.com/b-niu/AirRC |
| Artery + vein | **HiPaS** (Nat Commun 2025) | about 250 released (GitHub; the paper cohort is larger) | **Not stated** on the release; labels follow the PARSE standard up to "Stage 2" branch depth | non-contrast (release title) | Zenodo licence field "MIT License"; **.npz arrays with no visible spacing or affine** | zenodo.org/records/14879605 |
| Artery + vein | **CARVE14** | 10 fully + 45 partially annotated, low-dose non-contrast | **Manual** observers; some voxels "non-determined" (snippet) | non-contrast | unclear; access not verified | Charbonnier et al., IEEE TMI 2015 |
| Vessels (combined) | **VESSEL12** | 20 test + 3 example scans | **Sparse points**: 7,352 points (2,238 vessel) where 3 observers agreed; no artery/vein split; lung masks automatic | mixed | unclear; registration (snippet) | vessel12.grand-challenge.org; Rudyanto et al., MedIA 2014 |
| Several, incl. pulmonary vein | **TotalSegmentator dataset v2** | 1,228 CT | **Model-generated then refined**: "a preliminary nnU-Net was trained, and its predictions were manually refined, if necessary" | mixed routine | CC BY 4.0; open. Its `total` classes include pulmonary_vein but no pulmonary artery. The lung_vessels training data are not shown as public | zenodo.org/records/10047292 |
| Airway | **AeroPath** | 27, all public | **Semi-automatic + manual refinement** in 3D Slicer by a trained engineer, verified by a pulmonologist; trachea included | contrast CTA, 0.5–1.25 mm, heavy pathology | CC BY 4.0; open | zenodo.org/records/10069289; arXiv 2311.01138 |
| Airway | **ATM'22** | 300 training labels public (50 validation, 150 hidden test) | **Model pre-labels then manual correction** by three radiologists; later work reports incomplete labels and one misaligned case | not stated; 0.45–1 mm; LIDC-IDRI + one hospital | no licence named; signed data agreement by e-mail | atm22.grand-challenge.org; arXiv 2303.05745 |
| Airway | **AIIB23** | 120 training (fibrosis HRCT) | three radiologists (snippet); details not verified | ≤ 1 mm | unclear | arXiv 2312.13752 |
| Airway | **EXACT'09** | 40 CT, **no public labels** | reference built from participants' accepted branches; evaluation through the organisers only | — | unclear | image.diku.dk/exact |
| Airway | **BAS** | 90 | not verified; described elsewhere as coarse | — | hosting and licence not found | — |

## 2. Could they evaluate our existing masks?

**Not directly.** Every reference sits on its own scans. To compare, we would have to run our segmentation on their CT. That means a download plus segmentation, and both are out of scope now. **None of these datasets can check the masks of our 33 CT-RATE scans.** Those can only be checked by the local visual QA (`33`).

If the lead later approves an external evaluation:

| Task | Best candidate | Verdict | Main caveats |
|---|---|---|---|
| Artery and vein | AirRC | **yes (best fit)** | open, CC BY 4.0, manual correction, mostly non-contrast, separate arteries / veins / airway lumen / wall like our `lung_vessels` outputs. Caveat: 1 mm isotropic masks (resampling must be stated); LUNA16 terms to check |
| Artery and vein | HiPaS, CARVE14 | partial | HiPaS: no geometry in the files (conflicts with our geometry rules), depth-limited labels, annotation method unstated. CARVE14: only 10 full scans, licence unverified |
| Pulmonary artery | PARSE | partial | contrast CTPA only; no-derivatives, challenge-only terms; main vs intrapulmonary arteries defined differently from our lung_arteries |
| Combined vessels | VESSEL12 | partial | points only: a "vessel / not vessel" hit test, not Dice or volume |
| Airway | AeroPath | **yes (small check)** | open, CC BY 4.0, 27 scans, trachea included (separate it from our trachea mask); contrast CTA and heavy pathology, unlike our scans |
| Airway | ATM'22 | partial | large, but labels are model-seeded and known to be incomplete; data agreement |
| Any | TotalSegmentator dataset | **no** | not independent: built with the same model family as our masks |

**Definition mismatches to settle first:**
- How far into the periphery the reference goes. Incomplete references make our true vessels and airways look like false positives.
- Trachea included or not.
- Main (mediastinal) vs intrapulmonary arteries.
- Contrast vs non-contrast.
- Native vs resampled grids.
- "Fewer detected branches" is not airway loss (`PROJECT_GUIDELINES.md`).

## 3. Not verified

- Exact licence text for PARSE, ATM'22, VESSEL12, CARVE14, AIIB23 and BAS.
- Format and validation-label release for ATM'22.
- The AirRC Figshare page and its annotator credentials.
- The HiPaS case count and annotation method.
- Whether the TotalSegmentator lung_vessels training data are public.
- Not checked at all: CAS2023, other Zenodo / Figshare vessel sets, and LIDC-derived airway labels other than BAS / ATM.
