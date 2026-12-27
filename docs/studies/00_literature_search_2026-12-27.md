# Literature search record, 2026-12-27

*Planning document. It records what was searched, what was read, and what each study does and does not answer for the two proposed studies. It extends the earlier matrix in [docs/parenchyma/51](../parenchyma/51_literature_evidence_matrix.csv) and the review in [docs/parenchyma/50](../parenchyma/50_quantitative_emphysema_literature_review.md); it does not replace them.*

> **Update, same day:** [04](04_literature_update_2026-12-27.md) adds S46–S53, exact queries, and higher access levels for S36 and S37. The row S20 below was corrected.

## 1. How to read this record

- **Date of all searches:** 2026-12-27. One screener (an AI coding agent). No second person checked the selection.
- **This is a targeted search, not a systematic review.** "Not identified" means: not found with these queries, in these sources, on this date. It is never evidence that a study does not exist.
- Bibliographic data and abstracts come from PubMed unless another source is named. According to PubMed, the DOIs below belong to the listed articles.
- Descriptions are in our own words. No article copy is stored in this repository.

**Access level of each study**

| Code | Meaning |
|---|---|
| **FT** | Full text read (open copy in PubMed Central) |
| **HT** | Open preprint HTML; the parts relevant to emphysema were read, and the quoted table values were checked in the page text |
| **AX** | Open preprint HTML; relevant statements were extracted automatically from the first part of the text and were **not** checked line by line |
| **AB** | Abstract and bibliographic data only |

**Access that was blocked or limited**
- 2025 Fleischner position paper (S01) and Curiale 2026 (S33): no full text was available through PubMed Central. Abstract only.
- medRxiv preprint (S10): the full-text page refused access. Abstract from the medRxiv interface only.
- COLIPRI and NV-Reason-CT papers: only the first part of the text could be read automatically.
- No paywall was bypassed, and nothing was purchased or requested.

## 2. Search log

**PubMed** (number of records returned; all titles were screened)

| # | Topic of the query | Records |
|---|---|---|
| 1 | Vessel exclusion and low attenuation area | 6 |
| 2 | Segmentation, airway or boundary effect on emphysema measurement | 3 |
| 3 | Kernel conversion or harmonization and emphysema | 17 |
| 4 | Deep learning plus visual score, added value | 0 |
| 5 | Foundation or vision-language model, and emphysema or COPD | 73 |
| 6 | Deep learning, and visual, radiologist or Fleischner grading | 24 |
| 7 | Reader agreement by lobe | 3 |
| 8 | Vessels or airways excluded or subtracted | 15 |
| 9 | Software variability of low attenuation measures | 18 |
| 10 | Visual and quantitative assessment together in COPDGene | 8 |
| 11 | CT-CLIP, CT-RATE, 3D CT vision-language models | 9 |
| 12 | Fleischner glossary | 1 |
| 13 | Editorials on this topic | 0 |
| 14 | Photon-counting CT, kernel and visual assessment | 0 |
| 15 | COPD deep learning combined with low attenuation area | 2 |
| 16 | Lung peel and core, partial volume | 2 |
| 17 | Airway removal and emphysema index | 0 |
| 18 | Averaging kernel with airway removal | 0 |

**Web searches** (9): vision-language severity versus LAA; fusion of quantitative CT and deep learning; kernel robustness of vision-language models; QIBA lung density profile; reconstruction consistency on CT-RATE; publication status of CT-CLIP; effect of vessel and airway exclusion; language models and Fleischner grading; checks of the seed references.

**Direct checks:** arXiv listing for 2612.07933, 2510.15042 and 2609.27511; medRxiv interface for S10; QIBA wiki for the profile status.

**Seen only in search results, not read:** arXiv 2612.00288, 2606.24570, 2604.24146, 2609.26924, 2611.40796, 2606.07775, 2203.14616 (CT foundation models and kernel adaptation). They must be read before either protocol is frozen.

## 3. Standards, position papers and reviews

| ID | Reference | Type | Access | What it gives us | What it does not answer |
|---|---|---|---|---|---|
| S01 | Fleischner Society position on quantitative CT, 2025. PMID 40126404, [doi](https://doi.org/10.1164/rccm.202410-2012SO) | Position paper | AB | Current expert view on quantitative CT in lung disease | Full recommendations not read; must be read before a freeze |
| S02 | Fleischner statement on CT-definable subtypes of COPD, 2015. PMID 25961632, [doi](https://doi.org/10.1148/radiol.2015141579) | Society statement | AB this round; definitions recorded earlier in [03a](../emphysema/03a_fleischner_definitions.md) | Visual categories used as the reference vocabulary | Boundaries of the lung zones are not defined |
| S03 | Fleischner glossary, 2024. PMID 38411514, [doi](https://doi.org/10.1148/radiol.232558) | Glossary | AB | Terms | No measurement rules |
| S04 | QIBA CT lung density profile, Stage 2 consensus, 2020-09-04 (public wiki, status re-checked) | Technical profile | Earlier full reading, [05b](../emphysema/05b_qiba_verification.md) | Thin slices (1.0 mm or less), smooth kernel, no contrast; repeatability claims made **after** blood vessels and airways are removed | It makes claims about change over time, not about a single cutoff such as 5 % |
| S05 | Liu H et al. 2026, systematic review of density thresholds. PMID 43009182, [doi](https://doi.org/10.1093/bjr/tqag269) | Systematic review | AB | 737 records reviewed, 5 studies included; agreement between threshold and visual assessment was poor to moderate (kappa 0.22, −0.06, 0.48) | Few studies; anatomical region definition is not its question |

## 4. Quantitative CT: region definition, software and reconstruction

"Reference" = the comparison standard used in the study. "Overlap" and "Gap" refer to Study P01.

| ID | Study | Design and cohort | Comparator / reference | Main result | Access | Overlap | Gap for P01 |
|---|---|---|---|---|---|---|---|
| S06 | Kirby 2020. PMID 32160310, [doi](https://doi.org/10.1002/mp.14130) | 50 COPDGene participants, 8 software tools, thin slices, smooth kernel | Tools against each other; no visual reference | LAA-950 bias within ±0.46 points; reproducibility coefficient 1.2 % (1.0–1.4) | FT | Removal of the trachea, main bronchi and vessels was **required of every tool** | Each tool used its own mask; no "with versus without exclusion" comparison; lobes not studied |
| S07 | Lim 2016. PMID 27029047, [doi](https://doi.org/10.1371/journal.pone.0151498) | 66 COPD patients, 53 analyzed, 4 programs | Programs against each other | Mean differences up to 4 %, limits of agreement −7 to 14 %; clear lobe errors in 27 of 53 | FT | Software spread, lobar error | One program was run with and without a vessel step, but that step improved **lobe separation**; it did not remove vessels from the measured lung |
| S08 | Wielpütz 2014. PMID 25386874, [doi](https://doi.org/10.1371/journal.pone.0112898) | 49 patients, several programs | Programs against each other | Wide limits of agreement (as far as −27.0 / 16.9 %) | AB | Software spread | Cause by anatomical step not isolated in the abstract |
| S09 | Heussel 2006. PMID 17021978, [doi](https://doi.org/10.1055/s-2006-926823) | 30 datasets, 4 programs | Programs against each other | Differences near 1 % | AB | Software spread | As above |
| S10 | Zhang J 2022, **preprint**. [doi](https://doi.org/10.1101/2022.10.31.22281562) | 722 training, 1,006 validation scans; airway removal plus local averaging | Severity taken from radiology reports | AUC 0.782 for none versus rest, 0.985 for severe versus rest | AB | Airway removal used to improve LAA | Separate effect of airway removal not stated in the abstract; vessels not mentioned; not physician-graded for the study |
| S11 | Bedei 2026. PMID 41732365, [doi](https://doi.org/10.1016/j.dib.2026.112556) | 100 healthy adults, one scanner, one sharp kernel | None (data descriptor) | Publishes texture tables from lobe masks **with and without** vessels and airways | FT | **Closest mask design found** | No low-attenuation effect or comparison reported, no emphysema, no reconstruction pairs, no readers |
| S12 | Gierada 2010. PMID 19931472, [doi](https://doi.org/10.1016/j.acra.2009.08.007) | 21 subjects, 20 combinations of kernel and thickness | Histology | Correlation with histology 0.55–0.68, depending on the combination | AB | Kernel and thickness effect | Region definition not varied |
| S13 | Bakker 2023. PMID 36543148, [doi](https://doi.org/10.1159/000528628) | 98 COPD patients, one scan reconstructed twice | Paired reconstructions | Sharp versus smooth bias 6.2 %, limits −4.2 to 16.6 | AB | Same-scan kernel effect | No interaction with anatomical exclusion |
| S14 | Bak 2020. PMID 32601950, [doi](https://doi.org/10.1007/s00330-020-07020-3) | 131 patients, kernel conversion | Paired reconstructions | Conversion reduces the difference | AB | Kernel effect | As above |
| S15 | Jin 2019. PMID 31185463, [doi](https://doi.org/10.1088/1361-6560/ab28a1) | 353 NLST scans with standard and sharp images, 4 scanners | Paired reconstructions | Harmonization reduces the difference | AB | **Shows that NLST contains kernel pairs** | As above |
| S16 | Tanabe 2021. PMID 35112080, [doi](https://doi.org/10.3389/frai.2021.769557) | 30 + 30 patients, kernel conversion | Paired reconstructions | Conversion reduces the difference | AB | Kernel effect | As above |
| S17 | Krishnan 2024, PMID 38530135, [doi](https://doi.org/10.1002/mp.17028); 2025, PMID 41206352, [doi](https://doi.org/10.1002/mp.70120); 2026, PMID 42832530, [doi](https://doi.org/10.1371/journal.pone.0352075) | Up to 105,191 NLST scans of 23,669 participants; 1,000 same-session pairs in the first study | Paired reconstructions | Large-scale harmonization of emphysema values | AB | Kernel effect at scale | As above |
| S18 | Mets 2012. PMID 22618522, [doi](https://doi.org/10.1007/s00330-012-2489-z) | 75 patients, iterative reconstruction | Paired reconstructions | Reconstruction changes emphysema values | AB | Reconstruction effect | As above |
| S19 | Rodriguez 2017. PMID 28376262, [doi](https://doi.org/10.1002/mp.12255) | Phantom | Known phantom values | Cutting values at −1024 HU can bias density | AB | Technical limit relevant to stored CT values | No patients |
| S20 | Kroschke 2026. PMID 42760429, [doi](https://doi.org/10.1007/s00330-026-12887-9) | 101 patients, low and ultra-low dose in one session, two kernels, two readers | Paired acquisitions and visual reading | Quantitative index "6.2 %" higher at ultra-low dose; the abstract does not say whether points or relative (*corrected: first recorded as points*); visual scores shifted toward lower severity | AB | Paired design with readers | Region definition not varied in the abstract |
| S21 | Kerber 2025, PMID 39729642, [doi](https://doi.org/10.1097/RLI.0000000000001128); Ledda 2025, PMID 39704802, [doi](https://doi.org/10.1007/s00330-024-11254-w) | 101 and 361 patients, dose comparisons | Paired doses | Visual kappa 0.70 between doses; LAA strata weighted kappa 0.57 between doses | AB | Dose effect | As above |
| S22 | Theilig 2015, PMID 25604910; Chan 2016, PMID 26776294 | Lung "peel and core" analysis (Theilig: in lymphangioleiomyomatosis) | None for this purpose | Regional concept only | AB | Lung edge treated separately | Not a test of edge removal in emphysema |

## 5. Visual assessment against quantitative CT

| ID | Study | Design and cohort | Reference | Main result | Access | Meaning for P01 and P02 |
|---|---|---|---|---|---|---|
| S23 | Amaza 2021. PMID 33976544, [doi](https://doi.org/10.2147/COPD.S284477) | 1,221 participants, LAA-950 of 5 % or more | Visual reading | Concordance 61 %; kappa 0.22 and 0.16 | AB | Discordance near this cutoff is **already established** |
| S24 | Liu H 2026. PMID 42911634, [doi](https://doi.org/10.1093/bjr/tqag236) | 352 low-dose scans, 4 readers | Reader consensus | Full reader agreement in 266; Fleiss kappa 0.738; LAA of 6 % or more agreed with visual in 61.3 %, kappa 0.173 | AB | Same conclusion in screening CT |
| S25 | Wiedbrauck 2024. PMID 38110294, [doi](https://doi.org/10.1097/RCT.0000000000001572) | 298 patients | One radiologist | AUC 0.802 at a cutoff of 4.7 % for moderate or worse emphysema | AB | A cutoff near 5 % has been studied; one reader only |
| S26 | COPDGene workshop 2012. PMID 22429093, [doi](https://doi.org/10.3109/15412555.2012.654923) | 294 scans, 58 observers | Visual reading | 75 % concordance between visual and quantitative | AB | Reader variability must be measured |
| S27 | Park 2020. PMID 31283919, [doi](https://doi.org/10.1016/j.chest.2019.06.015) | 9,080 participants | Visual and quantitative subtypes, outcomes | Defines groups with visual but not quantitative emphysema, and the reverse | AB | The discordant groups of P2-RQ2 and P2-RQ3 are known; the VLM part is not covered |
| S28 | Lynch 2018. PMID 29762095, [doi](https://doi.org/10.1148/radiol.2018172294) | 3,171 COPDGene participants, trained analysts | Visual Fleischner grade | Visual grade is related to outcome | AB | Visual grades exist in COPDGene; release to outside users unverified |
| S29 | Hartman 2021. PMID 33516140, [doi](https://doi.org/10.1016/j.ejrad.2021.109561) | 134 patients, 5 readers, most affected lobe | Reader consensus and QCT | Kappa 0.459 and 0.370 between readers; consensus versus QCT 77 % and 82 % | AB | Lobar reading is only moderately repeatable |
| S30 | Wisselink 2023. PMID 36731401, [doi](https://doi.org/10.1016/j.ejrad.2023.110709) | 117 patients, grading per lobe | Readers | Alpha 0.79 and 0.85 | AB | A per-lobe form can work with trained readers |
| S31 | Müller 2017. PMID 28987683, [doi](https://doi.org/10.1016/j.ejrad.2017.08.015) | 50 patients, lobar programs | Programs against each other | Right middle lobe limits −14 to 17.4 % | AB | Lobar results are exploratory |
| S32 | Lowe 2019. [doi](https://doi.org/10.15326/jcopdf.6.5.2019.0149) | COPDGene diagnosis proposal | Not a cutoff study | Uses LAA-950 of 5 % or more | From the earlier review | The 5 % convention has no derivation there |
| S33 | Curiale 2026. PMID 42188737, [doi](https://doi.org/10.1148/radiol.252958) (erratum PMID 42377134) | 5,823 participants, CT foundation model | Later change in lobar density | r 0.433 and 0.471; AUC 0.70 | AB | Foundation models and lobar density are already linked; endpoint is progression, not visual presence |

## 6. Artificial intelligence for emphysema and combined approaches

| ID | Study | Design and cohort | Comparator / reference | Main result | Access | Overlap with P02 | Gap for P02 |
|---|---|---|---|---|---|---|---|
| S34 | Liu H et al., arXiv [2612.07933](https://arxiv.org/abs/2612.07933) v1, 2026-12-04, **preprint** | Large CT pretraining; 1,257 lung-screening series with **radiologist labels**; many published models compared | Radiologist labels | Emphysema AUC without task training: COLIPRI 0.711, CT-CLIP 0.545, NV-Reason-CT 0.771, RadFinder 0.786, FlexiCT 0.744, MedGemma 1.5 0.563, own model 0.735. Own severity grade: exact 0.462, within one grade 0.984 | HT | **Closest competitor:** presence and severity, several of our candidate models | No densitometry comparator, no combination with LAA, no reconstruction test found. Number of positives and reader design not found |
| S35 | Sotoudeh-Paima 2026. PMID 42717029, [doi](https://doi.org/10.1007/s00330-026-12800-4) | Deep-learning emphysema segmentation, COPDGene and others | Annotations by one reader; visual centrilobular score in 101 patients | Correlation with the visual score 0.77 versus 0.47 for LAA; across dose and kernel, bias ± limits 0.0 ± 3.6 versus 5.2 ± 8.0 for LAA | FT | Robustness **and** agreement with visual grade, against LAA | Not a VLM; compares methods, does not combine them |
| S36 | Lidén 2024. PMID 37552259, [doi](https://doi.org/10.1007/s00330-023-09985-3) | 474 validation scans | Visual score, lung function | Correlation with visual 0.78 versus 0.41 for LAV-950 | AB | Learned score closer to visual than density | No combination in the abstract |
| S37 | Humphries 2020. PMID 31793851, [doi](https://doi.org/10.1148/radiol.2019191022) | 2,407 training, 7,143 test, 1,962 external | Visual Fleischner grade | Automatic grade related to outcome | AB | Supervised comparator trained on visual grades | Not a VLM, no paired reconstructions in the abstract |
| S38 | Oh 2022. PMID 35579519, [doi](https://doi.org/10.1148/radiol.213054) | 5,056 participants | Visual and quantitative progression, outcome | Learned visual score adds prognostic information | AB | Visual and quantitative together | Endpoint is outcome |
| S39 | Fuhrman 2023. PMID 36681685, [doi](https://doi.org/10.1038/s41598-023-27549-9); Wu 2021. PMID 34826824, [doi](https://doi.org/10.1088/1361-6560/ac3dc8) | 865 low-dose scans; image-patch classification | Labels of the dataset | AUC 0.94 ± 0.04 (Fuhrman) | AB | Emphysema detection and subtype classification **are established** | No combined, exposure-audited external test |
| S40 | Sarsembayeva 2026. PMID 41590936, [doi](https://doi.org/10.3390/jimaging12010051) | LIDC-IDRI, 497 scans; test set of 59 with 7 positives | **Labels defined from LAA and mean HU** | Combined AUC 0.996 versus 0.732 and 0.766 | FT | Combination of image features and LAA | **Circular:** the label is computed from the added feature. No physician reference. Test-set size reported inconsistently |
| S41 | Carvalho 2026. PMID 43072576, [doi](https://doi.org/10.1016/j.chest.2026.11.021) | 5,975 NLST participants; external 268 and 10,302 | Lung function | Combined network and 20 QCT features: agreement 0.86 / 0.85 / 0.71 versus 0.83 / 0.82 / 0.50 for images alone | AB | **The idea of adding QCT to a 3D network is established** | Endpoint is lung function, not visual emphysema; not a VLM |
| S42 | CT-CLIP / CT-RATE, Hamamci 2026. PMID 41680439, [doi](https://doi.org/10.1038/s41551-025-01599-y); arXiv [2403.17834](https://arxiv.org/abs/2403.17834) | 25,692 scans of 21,304 patients | Report-derived labels | Model and public dataset | AB | Candidate model | Emphysema against blinded readers not addressed in the parts seen |
| S43 | COLIPRI, arXiv [2510.15042](https://arxiv.org/abs/2510.15042), **preprint** | Pretrained on CT-RATE and NLST | Report-derived labels | General evaluation; one reconstruction kept per CT-RATE acquisition | AX | Leading candidate model | No emphysema-specific result in the part read |
| S44 | NV-Reason-CT, arXiv [2609.27511](https://arxiv.org/abs/2609.27511), **preprint** | CT-RATE plus further sources | Report-derived labels | General evaluation | AX | Excluded from the core design (own format failures) | – |
| S45 | MedGemma 1.5, arXiv [2604.05081](https://arxiv.org/abs/2604.05081), **preprint** | General medical model | Various | General evaluation | AB | Excluded from the core design | – |

## 7. What the search changed

1. **Exclusion is standard practice, not a new method.** S04 and S06 already remove vessels and airways before measuring. Method A is therefore described as the *no-exclusion comparator*, not as the usual clinical definition.
2. **S07 is not a precedent for "C minus A".** An early reading of the search result suggested that it was. The full text showed that its vessel step served lobe separation.
3. **A controlled "with versus without exclusion" comparison on the same mask and engine was not identified** for LAA-950 in emphysema. S11 has the closest mask design, but reports no such effect. This is a gap in our search result, not proof of absence.
4. **P02 has a close competitor (S34)** that reports presence and severity for several of the same models against radiologist labels. Our remaining question is narrower: added value in combination with QCT.
5. **Negative signal for P02:** COLIPRI reached 0.711 and CT-CLIP 0.545 in S34. Our report-label values (0.827 and 0.751) are probably optimistic for a radiologist reference. The two populations differ, so the numbers are not directly comparable.
6. **Paired reconstructions exist in COPDGene (S35) and NLST (S15, S17).** Whether the released COPDGene files contain both images is unverified. NLST is unsuitable as an unseen test for COLIPRI, which was pretrained on it.

## 8. Still to do before any freeze

- A second person repeats the screening, and adds Embase or Scopus if the library has access.
- Read in full: S01, S10, S13, S20, S33, S41, and the unread preprints in section 2.
- Repeat the search shortly before each freeze and before submission. This field changes monthly.
