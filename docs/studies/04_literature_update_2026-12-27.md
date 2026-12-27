# Literature update, 2026-12-27 (S10)

*Second search of the same day. It adds to the [first record](00_literature_search_2026-12-27.md) and keeps its access codes: FT full text, HT preprint HTML read in the relevant parts, AX automatic extraction not checked line by line, AB abstract only. One screener, an AI coding agent. **A second pass by the same agent is not independent human screening.** This is a targeted search, not a systematic review.*

## 1. Main results

1. **A supervised emphysema model with public weights exists (S46).** P02 can no longer say that no such comparator is accessible. Whether it may be used on our patients is still open.
2. **Combining CT image networks with a low-density measure is an established idea (S47, S41).** The published targets are COPD and lung function, not visually graded emphysema.
3. **The closest preprint (S34) is unchanged:** still version 1. It has no densitometry comparator, no combination and no reconstruction test.
4. **Kernel conversion strongly changes LAA-950 (S48).** This supports careful scan selection in P01.
5. None of this shows that our questions are new. We only did not identify a study that answers them.

AUROC values from different studies cannot be compared. The patients, labels and scans differ. **A published value is never a comparator on our patients.**

## 2. S34, Liu et al., arXiv [2612.07933](https://arxiv.org/abs/2612.07933)

Preprint, version 1 of 2026-12-04, not peer reviewed, CC BY 4.0, HT.

| Point | Found |
|---|---|
| Benchmark with radiologist labels | Lung screening: 848 studies, 1,257 series, 670 patient groups, 3 sources, 32 findings. **Several series per patient** |
| Other benchmarks | 25,405 and 15,196 series, and 3,002 CT-RATE series (1,564 studies), with labels from **reports** |
| Presence of emphysema, own model | AUROC 0.735 |
| Severity | Absent, mild, moderate, severe. **Not** the Fleischner scale. Exact 0.462, within one grade 0.984. "Mild" for an absent finding counts as within one grade |
| Paired interval | Only for the mean over 32 findings, not for emphysema |
| Densitometry, combination, reconstruction test | None found by text search. Kernels are named as a limitation |
| Preprocessing | Listed per model |
| **Not found** | Number of emphysema positives, interval for emphysema, number and blinding of readers, names of the sources |
| **Not verifiable** | Overlap of the benchmark with training data of the compared models, for example NLST |
| Code or weights | No link found |

## 3. Supervised emphysema methods

| ID | Study | What was read | Result | Reference | Public model? | Use for P02 |
|---|---|---|---|---|---|---|
| S35 | Sotoudeh-Paima 2026, PMID 42717029, [doi](https://doi.org/10.1007/s00330-026-12800-4) | FT, again | Correlation with visual centrilobular score 0.77 against 0.47 for LAA, in a group also used for fine-tuning (cross-validation). Across dose and kernel: bias ± limits 0.0 ± 3.6 against 5.2 ± 8.0 | Voxel labels by one resident, senior reader consulted | No statement found | Outputs only from the authors |
| S36 | Lidén 2024, PMID 37552259, [doi](https://doi.org/10.1007/s00330-023-09985-3) | **FT** (was AB) | Significant visual emphysema in the random group: AUROC 0.85 (0.74–0.96) against 0.49 (0.29–0.70) for low-density volume | Visual score by several readers; one scanner model, smooth kernel | Code as supplement; weights not stated | Strong evidence that supervised models can beat LAA |
| S37 | Humphries 2020, PMID 31793851, [doi](https://doi.org/10.1148/radiol.2019191022) | **AX** (was AB) | Weighted kappa 0.60 | Trained analysts, not radiologists | Not stated | COPDGene is not an unseen test for it |
| **S46** | **Xie 2023,** PMID 37644032, [doi](https://doi.org/10.1038/s41598-023-40116-6) | **FT** | Centrilobular grade: accuracy 52.2 %, weighted kappa 0.64. Paraseptal kappa 0.42–0.52. COPDGene, 9,650 people (2,407 training, 100 validation, 7,143 evaluation) | Analysts without radiology experience | **Yes:** [code and weights](https://github.com/DIAGNijmegen/bodyct-dram-emph-subtype), MIT | **Candidate for a conditional comparator (P2-E10)** |

**Cautions for S46**
- One of its training variants used LAA-950 as a helper label. It is then not independent of LAA-950.
- The whole COPDGene group was used, so COPDGene cannot test it as unseen.
- It was developed on smooth kernels and needs a lobe mask.
- The public page does not describe the training data or clinical limits. Whether COPDGene terms restrict the weights is not verified.
- Nothing was downloaded, installed or run.

## 4. Other additions

| ID | Study | Type, access | Relevance |
|---|---|---|---|
| S47 | COPD-TransNet, PMID 41501304, [doi](https://doi.org/10.1007/s10278-025-01785-z) (correction: PMID 42613501) | Original, AB | Image network plus low-density volume. AUROC 0.829 against 0.805–0.823 in 637 patients; 0.867 in 1,464 NLST participants. **Target: COPD by lung function** |
| S48 | Park H 2024, PMID 37428617, [doi](https://doi.org/10.1097/RLI.0000000000001003) | Original, AB | 5,178 low-dose scans. Kernel conversion changed the median LAA-950 from 18.2 to 2.6 %, and the share above 6 % from 96.3 to 39.3 % |
| S49 | Zhang X 2024, PMID 39267982, [doi](https://doi.org/10.1109/isbi56570.2024.10635299) | Conference paper, AB | Emphysema segmentation across scanners in MESA |
| S50 | Wisselink 2021, PMID 33721769, [doi](https://doi.org/10.1016/j.ejrad.2021.109646); Weikert 2022, PMID 35963191, [doi](https://doi.org/10.1016/j.ejrad.2022.110460) | Original, AB | Dose effect in 49 patients with COPD. Low-density volume plus airway wall thickness for COPD: AUROC 0.92 against 0.79 |
| S51 | Dharmaraj 2026, PMID 42243289, [doi](https://doi.org/10.1038/s41598-026-55142-3) | Original, AB | 2,000 single CT images; weakly relevant, not patient level |
| S52 | Baurzhan 2026, PMID 43174446, [doi](https://doi.org/10.3390/diagnostics16234052) | Narrative review | Emphysema quantification rests on a few shared cohorts |
| S53 | arXiv preprints, abstracts only: [2612.00288](https://arxiv.org/abs/2612.00288), [2606.24570](https://arxiv.org/abs/2606.24570), [2604.24146](https://arxiv.org/abs/2604.24146), [2609.26924](https://arxiv.org/abs/2609.26924), [2611.40796](https://arxiv.org/abs/2611.40796), [2606.07775](https://arxiv.org/abs/2606.07775), [2203.14616](https://arxiv.org/abs/2203.14616) | Preprints, AB | The seven unread items of the first record. **No abstract mentions emphysema.** 2606.24570 and 2609.26924 state released models. 2611.40796 warns that benchmarks with report labels can credit a model with findings that a paired test does not confirm |

According to PubMed, the DOIs above belong to the listed articles.

## 5. Model documents

| Model | Read | Found | Not found |
|---|---|---|---|
| COLIPRI, S43, arXiv [2510.15042](https://arxiv.org/abs/2510.15042) | First 200,000 of 225,088 characters, and the [model card](https://huggingface.co/microsoft/colipri) | Trained on CT-RATE (18,798 subjects) and images of NLST (about 26,000 patients). Tests: CT-RATE validation part and RAD-ChestCT. License MIT, research only, not for clinical practice. Results depend on the prompt by about 15 points | Emphysema result, kernel test. The model card names countries, not datasets. Proceedings version: page not reachable (error 503, twice) |
| CT-CLIP, S42, and [CT-RATE card](https://huggingface.co/datasets/ibrahimhamamci/CT-RATE) | Card | CC BY-NC-SA 4.0; 20,000 training and 1,304 validation patients | Emphysema against blinded readers |

## 6. Exact queries of this update

PubMed, 2026-12-27, sorted by date. All titles returned were screened.

| # | Dates | Query | Records |
|---|---|---|---|
| a | 2023/01/01–2026/12/27 | `(emphysema[Title]) AND ("deep learning"[Title/Abstract] OR "neural network"[Title/Abstract] OR "foundation model"[Title/Abstract]) AND (visual[Title/Abstract] OR Fleischner[Title/Abstract] OR segmentation[Title/Abstract])` | 9 |
| b | 2024/01/01–2026/12/27 | `(emphysema[Title/Abstract]) AND ("vision-language"[Title/Abstract] OR "foundation model"[Title/Abstract] OR "large language model"[Title/Abstract] OR "foundational model"[Title/Abstract]) AND (CT[Title/Abstract] OR "computed tomography"[Title/Abstract])` | 3 |
| c | 2020/01/01–2026/12/27 | `(emphysema[Title]) AND ("public"[Title/Abstract] OR "open source"[Title/Abstract] OR "publicly available"[Title/Abstract] OR "externally validated"[Title/Abstract] OR "external validation"[Title/Abstract]) AND ("deep learning"[Title/Abstract] OR "machine learning"[Title/Abstract]) AND CT[Title/Abstract]` | 2 |
| d | 2020/01/01–2026/12/27 | `(emphysema[Title/Abstract]) AND ("LAA-950"[Title/Abstract] OR "low attenuation"[Title/Abstract] OR "LAV-950"[Title/Abstract] OR densitometry[Title/Abstract]) AND ("deep learning"[Title/Abstract] OR transformer[Title/Abstract]) AND (fusion[Title/Abstract] OR combined[Title/Abstract] OR combining[Title/Abstract] OR integrated[Title/Abstract])` | 3 |

Web search, 2026-12-27 (result lists are not reproducible):
- `open source emphysema segmentation OR Fleischner grading CT deep learning model weights GitHub centrilobular paraseptal COPDGene license`
- `microsoft colipri Hugging Face model card training data NLST CT-RATE license intended use versions 2026`

**Reasons for inclusion:** emphysema on CT, and at least one of: supervised grading or segmentation, combination with density, kernel or dose effect, public model. Left out: other organs, no CT, no emphysema result. Reasons were not logged title by title.

## 7. Exact queries of the first search

The first record listed topics only. The texts below were recovered from the session record. Numbers are those of its section 2. No date limit unless given. Exact clock times are missing for some.

| # | Query | From | Records |
|---|---|---|---|
| 1 | `emphysema AND CT AND (vessel OR vascular) AND (exclusion OR removal OR segmentation) AND (low attenuation OR densitometry OR LAA)` | – | 6 |
| 2 | `emphysema quantification AND lung segmentation AND (effect OR influence OR impact) AND (airway OR boundary OR peripheral) AND computed tomography AND density` | – | 3 |
| 3 | `emphysema AND reconstruction kernel AND (conversion OR harmonization OR normalization) AND computed tomography` | – | 17 |
| 4 | `emphysema AND deep learning AND visual AND (Fleischner OR quantitative) AND CT AND (added OR incremental OR combined)` | 2019 | 0 |
| 5 | `(foundation model OR vision-language) AND chest CT AND (emphysema OR COPD)` | 2023 | 73 |
| 6 | `emphysema AND "deep learning" AND CT AND (visual score OR radiologist OR Fleischner)` | 2019 | 24 |
| 7 | `emphysema[Title] AND lobar AND quantitative AND visual AND agreement` | – | 3 |
| 8 | `(emphysema OR parenchyma) AND (low attenuation OR lung density OR densitometry) AND (vessels OR airways) AND (excluded OR excluding OR subtracted) AND CT` | – | 15 |
| 9 | `emphysema AND lung segmentation AND (software OR algorithm) AND (variability OR reproducibility) AND (LAA-950 OR emphysema index OR low attenuation)` | – | 18 |
| 10 | `visual emphysema AND quantitative emphysema AND (additive OR incremental OR combined OR discordance) AND COPDGene` | – | 8 |
| 11 | `(CT-CLIP OR CT-RATE OR COLIPRI OR "vision-language") AND chest CT AND 3D` | 2024 | 9 |
| 12 | `Bankier AA Fleischner Society glossary of terms for thoracic imaging 2024` | – | 1 |
| 13 | `Marrocchio Lynch editorial emphysema progression foundational model Radiology 2026` | – | 0 |
| 14 | `photon-counting CT emphysema quantification reconstruction kernel same scan visual` | – | 0 |
| 15 | `COPD AND "deep learning" AND (LAA-950 OR "percent emphysema" OR densitometry) AND CT AND (outperform OR added value OR combination)` | 2020 | 2 |
| 16 | `emphysema AND CT AND (subpleural OR peripheral OR "lung boundary" OR "partial volume") AND (erosion OR rim OR core) AND (density OR attenuation)` | – | 2 |
| 17 | `(airway OR trachea OR bronchi) AND removal AND ("emphysema index" OR "lung density" OR "percent emphysema") AND segmentation AND CT` | – | 0 |
| 18 | `emphysema quantification 3-dimensional averaging kernel airways removal severity classification` | – | 0 |

Web searches of the first round (8 of the 9 recorded; the text of the ninth, a check of the seed references, was not recovered):
- `vision-language model 3D chest CT emphysema severity quantitative LAA-950 radiologist comparison arXiv 2026`
- `combining quantitative CT densitometry LAA-950 with deep learning or foundation model features emphysema detection radiologist reference incremental AUC`
- `3D chest CT vision-language model robustness reconstruction kernel slice thickness same acquisition CT-CLIP COLIPRI`
- `QIBA profile CT lung densitometry consensus reconstruction kernel slice thickness smooth kernel vessels airways excluded claim RSNA QIBA QIBAWiki lung density profile stage`
- `"CT-RATE" multiple reconstructions same scan prediction consistency kernel foundation model chest CT robustness arXiv 2026`
- `CT-CLIP Nature Biomedical Engineering generalist foundation models multimodal dataset 3D computed tomography published 2026`
- `effect of excluding pulmonary vessels and airways from lung mask on emphysema index %LAA-950 CT densitometry comparison with and without vessel removal`
- `large language model OR vision-language model emphysema grading chest CT radiologist agreement Fleischner grade centrilobular 2026 study`

## 8. Still to do before a freeze

- A person repeats the screening; add Embase or Scopus.
- Full text of S01, S10, S13, S20, S33, S41, S47, S48 and of the S53 preprints that name released models.
- Written answer on the training data of each exact model version and on the terms for the S46 weights.
- Repeat all searches shortly before each freeze and before submission.
