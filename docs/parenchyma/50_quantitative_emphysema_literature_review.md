# 50. Quantitative emphysema on CT: what the literature supports

*2026-12-26. For the clinical lead, the student researcher and the project lead. Source ids (E..) refer to `docs/emphysema/02_evidence_register.csv`; ids L01–L18 are new and are in the evidence matrix `51_literature_evidence_matrix.csv`, with the access level of every source. This review adds to `docs/emphysema/01` and `01b`; it does not replace them.*

## 1. Short answers

| Question | Answer | Strength of evidence |
|---|---|---|
| Is −950 HU justified? | Yes, as a convention. It matched pathology best on early thin-section CT (E10, E11). Later multidetector CT favoured −960 or −970 HU (E12) | pathology studies, small, abstracts read |
| Is 5 % an accepted criterion? | It is a **published research definition**, used by COPDGene 2019 (L01) and later studies (E32). It is not a validated diagnostic cut-off | definition read in the source; no rationale given there |
| Is it ">5 %" or "≥5 %"? | The COPDGene 2019 definition is **≥ 5 % of the lung at ≤ −950 HU**. Other papers write "more than 5 %" | full text |
| Can 5 % be used on any scan? | No. Its authors warn that other protocols and software "may require different thresholds" (L01) | full text |
| Do radiologists and the 5 % rule agree? | Only slightly to fairly: kappa 0.16–0.22 in 1,221 people (E32) | full text |
| Do published methods remove vessels? | Yes in principle. The QIBA profile and an eight-tool comparison both include removal of airways and vessels, but **neither defines how much** (E27, L04) | full text |
| Is 5 % validated for lung with *all segmented* vessels removed? | We found no study that tests this | gap in our search, not proof of absence |
| Does trimming the lung edge matter? | We found no study that measures the effect of trimming on LAA-950, or how much paraseptal emphysema it removes | gap in our search |

**Main message:** adopting 5 % is reasonable as a research criterion if it is tied to a stated protocol. The reconstruction kernel matters far more at 5 % than the choice of lung mask (section 8).

## 2. How CT densitometry developed

- 1984: low CT density linked to emphysema in the lung (E08). 1988: the "density mask", which highlights voxels below a threshold (E09).
- 1995–1996: −950 HU chosen against pathology (section 3).
- From 2008: large cohorts (COPDGene, SPIROMICS, MESA) with fixed protocols (E24, E26, E23).
- 2020: QIBA profile, consensus stage: ≤ 1 mm slices, smooth kernel, no contrast, coached inspiration. Its claims concern **change over time only** (E27, `docs/emphysema/05b`).
- 2025: Fleischner Society position paper for clinical trials (E28).

## 3. Why −950 HU

| Study | Scanner | Best threshold | Reference |
|---|---|---|---|
| Gevenois 1995 (E10), 63 patients | thin sections every 1 cm | −950 HU: the only one of eight thresholds (−900 to −970) with no significant difference from pathology | macroscopic |
| Gevenois 1996 (E11), 38 patients | same type | −950 HU: strongest correlation | microscopic |
| Madani 2006 (E12), 80 patients | 4-row, 1.25 mm | −960 to −970 HU; correlations of about 0.54–0.59 | both |

The threshold therefore depends on the scanner and the reconstruction. −950 HU remains the common choice for comparability.

**Strictly below, or at and below?** Both occur. Below: E10, E11, E23, E27, L04. At or below: L01, L02, L03, L16, E32 and Table 1 of E28. No source we read explains the choice. On whole-number HU data the difference is the voxels at exactly −950 HU. We report both.

## 4. Where 5 % comes from

1. **COPDGene 2019 (L01)** lists "≥ 5% emphysema (low attenuation area [LAA] ≤ -950 Hounsfield units [HU]) on inspiratory CT" as one CT abnormality among several. The paper gives **no derivation** for 5 %. It says the thresholds "were developed based on COPDGene CT imaging protocols and the specific software used".
2. **Amaza 2021 (E32)** uses the same definition and cites L01. The text also writes ">5%" in places.
3. **Fleischner 2025 (E28)** reports that more than 5 % "appeared to be associated with an increased incidence of exacerbations", citing one analysis of two cohorts (L05, not readable by us). It lists "5% or greater" as an option for trial entry. It also says "the best threshold for dichotomizing quantitative lung density remains unclear".

**Compared with people without lung disease:**

| Group | LAA-950 | Source |
|---|---|---|
| 854 healthy never-smokers from a study of people aged 54–93 | median 1.1 %, middle half 0.5–2.5 %; higher in men, with age and height; differs by ethnicity | E23 |
| 70 men, mean age 36, good lung function | upper limit of normal 2.73 % | L06 |
| 200 people on a **low-dose** protocol, half with mild visual emphysema | mean 8.3 % with and 8.4 % without emphysema | E33 |

The first two rows make 5 % plausible as "more than usual" on a standard protocol. The third shows it can fail completely on another protocol: people **without** visible emphysema averaged 8.4 %.

## 5. 5 % against radiologists

Amaza 2021, 1,221 participants, one centre, standard kernel, VIDA software:

| | Radiologist: emphysema | Radiologist: none |
|---|---:|---:|
| LAA-950 ≥ 5 % | 306 | 157 |
| LAA-950 < 5 % | 320 | 438 |

- **Our calculation from this table**, with the radiologist as reference: the 5 % rule finds 49 % of visual emphysema (306/626) and is negative in 74 % of people without it (438/595).
- The paper reports a "sensitivity of 66.1%" at 5 %. That equals 306/463, which is the share of CT-positive people in whom the radiologist also saw emphysema. The two figures answer different questions, so do not quote 66 % as the sensitivity of the 5 % rule.
- Visual-only emphysema was more common in current smokers and women.
- Conclusion: a value below 5 % does not exclude emphysema, and a value above it does not prove it. Similar findings: E02, E03, E33, L16.

## 6. What changes the number besides disease

| Factor | Direction | Size reported | Source |
|---|---|---|---|
| Sharp kernel | up | +2.4 points (sharp), +9.4 (over-enhancing); 33 % against 41 % at 1 mm | E15, E16 |
| **Our 60 paired scans** | up | **+9.06 points, median; higher in 60 of 60** | `docs/emphysema/33` |
| Very low dose | up | +7 points with filtered back projection, +2 with iterative reconstruction | L09 |
| Reduced dose / iterative reconstruction | up / down | significant in 22 patients | L08 |
| Thicker slices | down | 33 % at 1 mm against 22 % at 10 mm | E16; also L10 |
| Incomplete inspiration | down | bias when below 90 % of full volume | E14, E27 |
| Contrast agent | down | index −9 % (12 patients); significant underestimation (60 patients) | E18, L07 |
| Current smoking | down | lower LAA, attributed to inflammation | E32, L17 |

## 7. The lung region that is measured

**Airways.** Fleischner 2025: without airway segmentation, "the airway volume is included in the total lung volume". The trachea and large bronchi contain air near −1000 HU, so leaving them in raises LAA-950. Tools must remove at least these (L04).

**Vessels.** Vessels are dense. Removing them hardly changes the low-attenuation volume, but it shrinks the lung volume it is divided by, so the percentage rises.
- QIBA bases its claims on histograms "after segmentation of the thoracic cavity and removal of blood vessels and airways" (E27).
- Kirby 2020 asked eight tools to remove vessels, with "no instruction ... on the amount of acceptable blood vessel exclusion" (L04).
- Fleischner lists central airway and vessel removal among the main sources of variation between programs (E28).
- Some work uses an upper HU limit instead. The open-source CIP code offers extra statistics on voxels below −500 HU, which leaves out most vessel tissue without a vessel mask.

**So does 5 % transfer to a vessel-free lung?** Not established. The software behind the COPDGene definition removed vessels to an extent that L01 does not state. By arithmetic, removing vessels that fill 5–6 % of the lung turns 4.7 % into about 5.0 %. The shift is small, but it can move a borderline scan.

**Lung edge.** Edge voxels mix lung with chest wall (partial volume). They usually read too dense, which lowers LAA-950 slightly. Trimming them also removes real lung, and paraseptal emphysema lies exactly there (E01). Our own data show both effects (`54`). In one cohort, paraseptal emphysema had little physiological effect compared with the other types (L13), but it is still emphysema, and a method should not delete it unseen.

## 8. How much each choice matters at 5 %

| Source of difference | Typical size, LAA-950 points | Where from |
|---|---:|---|
| Method B to D near 5 % | about 0.2–0.3 | our 7 scans at or above 1 %: +3.9 to 6.6 % of the value; projection |
| Software, standard protocol | up to 0.46 bias; 95 % of differences within 1.2 | L04, eight tools, 50 people |
| Software, advanced disease, other protocol | mean 1.7–5.0; limits as wide as −27 to +17 | L02, three tools |
| Software, lobes | mean up to 4; limits −7 to +14 | L03, four programs |
| Sharp against soft kernel | about 9 | our 60 pairs |

A sharp kernel alone can move many scans from below to above 5 %. **The criterion therefore needs an acquisition rule before it needs a better mask.**

## 9. Comparisons between programs

- **Kirby 2020 (L04)** is the best benchmark: 50 COPDGene participants, eight anonymous tools (four academic, four commercial). The abstract gives the volume bias as "±0.22 mL"; the tables show it is litres. The images are described as available through the RSNA quantitative imaging data warehouse.
- **Wielpütz 2014 (L02):** 49 patients with advanced COPD. Mean index 38.8 % (YACTA), 37.0 % (LowATT), 33.5 % (Pulmo 3D). One commercial tool failed on 19 of 49 scans, and LowATT counted central airways as emphysema in 17 of 49.
- **Lim 2016 (L03):** 53 patients, lobes. Philips prototype about 3–4 points lower than the others.
- Two of these programs apply noise correction (YACTA), so equal thresholds do not mean equal methods.
- All three studies advise using the same software throughout a study.

## 10. What we could not confirm

- Why 5 % was chosen. Neither L01 nor E32 explains it.
- The exact analysis behind the exacerbation finding (L05): a letter whose full text and abstract were not available to us.
- Any study isolating the effect of full vessel exclusion or edge trimming on LAA-950. PubMed and web searches on 2026-12-26 found none. Embase, IEEE and Scopus were not searched. **This supports no novelty claim.**
- Many sources were read as abstracts only (see the matrix). Quotations from E28 and L01 came through an automated page reader and should be checked against the PDF before publication.

## Key references

Full list with DOIs in `51`. E28: San José Estépar 2025, doi 10.1164/rccm.202410-2012SO. E32: Amaza 2021, doi 10.2147/COPD.S284477. L01: Lowe 2019, doi 10.15326/jcopdf.6.5.2019.0149. L02: Wielpütz 2014, doi 10.1371/journal.pone.0112898. L03: Lim 2016, doi 10.1371/journal.pone.0151498. L04: Kirby 2020, doi 10.1002/mp.14130. E23: Hoffman 2014, doi 10.1513/AnnalsATS.201310-364OC. PubMed was the source of the bibliographic data.
