# Emphysema literature follow-up (Phase 2 checkpoint)

Status: draft for the research team. Searches were run on 2026-12-21.
This file adds to [01_literature_review.md](01_literature_review.md). It does not replace it.
Evidence register: [02_evidence_register.csv](02_evidence_register.csv). New rows are E32-E72. A new last column, `access_level_2026-12-21`, now gives the access level for all 72 rows.

## 1. What was done

1. We re-checked the 31 original sources (E01-E31) against PubMed metadata.
2. We tried to retrieve full text again for the six sources that the first review called full text.
3. We checked every quotation in `01_literature_review.md` against retrieved text.
4. We ran new searches on seven topics (a-g). 41 new papers were added (E32-E72).

How we checked:

- Metadata means PMID, DOI, title, first author, year and journal. All came from the PubMed record. Merlin (E64) is the only exception: it came from its arXiv page.
- "Full text read" means we retrieved the full text in this session, either from PubMed Central (PMC) or from the QIBA PDF.
- "Abstract only" means we read only the PubMed abstract. Numbers from these papers come from the abstract alone.
- No patient data or images were sent anywhere. Only public literature was queried.

## 2. Search log

Database is PubMed (through the PubMed tool) unless stated. All searches were run on 2026-12-21. "Hits" is the PubMed count. "Screened" is how many titles and abstracts we read.

| # | Topic | Database | Exact query | Hits | Screened | Included (new ids) |
|---|---|---|---|---|---|---|
| S1 | a | PubMed | `emphysema AND visual AND (quantitative OR densitometry) AND (trace OR mild) AND computed tomography` | 27 | 27 | E33, E34, E35, E36 (also found E38, E40) |
| S2 | a | PubMed | `emphysema computed tomography visual quantitative (discordance OR disagreement OR agreement) low-attenuation` | 7 | 7 | E32, E37 (also found E45) |
| S3 | b | PubMed | `paraseptal emphysema AND (quantitative OR densitometry OR "low attenuation") AND computed tomography` | 28 | 28 | E41 (also found E40, E58, E62) |
| S4 | b | PubMed | `(mild OR early OR localized OR regional) emphysema AND (LAA-950 OR "density mask" OR "lung density") AND (detect OR detection OR sensitivity) AND CT` | 59 | 30 (first 30 by relevance) | E39 (also found E48, E65, E66) |
| S5 | c | PubMed | `emphysema AND (reconstruction kernel OR kernel conversion OR harmonization) AND (quantification OR densitometry)` | 34 | 34 | E42, E43, E44, E46, E47 (also found E54) |
| S6 | d | PubMed | `deep learning AND chest CT AND reconstruction kernel AND (robustness OR generalizability OR variability OR domain shift)` | 19 | 19 | E49, E50, E51, E52, E53 |
| S7 | e | PubMed | `emphysema subtype classification CT (deep learning OR texture OR convolutional) centrilobular paraseptal` | 2 | 2 | E59, E60 |
| S8 | e | PubMed | `emphysema AND (pattern OR subtype) AND classification AND (deep learning OR neural network OR texture analysis) AND CT` | 15 | 15 | E55, E56, E57, E61 |
| S9 | f | PubMed | `(vision-language OR "large language model" OR "foundation model" OR multimodal) AND emphysema AND (CT OR computed tomography)` | 100 | 0 | None. Too broad: "multimodal" matched multimodal imaging. Replaced by S10 and S11 |
| S10 | f | PubMed | `("vision-language" OR "vision language" OR "large language model" OR "foundation model" OR "multimodal large language") AND (emphysema OR COPD) AND (CT OR "computed tomography")` | 1 | 1 | None new (the hit is E31) |
| S11 | f | PubMed | `("vision-language" OR "foundation model" OR "foundational model" OR "multimodal large language model") AND chest AND ("computed tomography" OR CT) AND (three-dimensional OR 3D OR volumetric)` | 13 | 13 | E63, E67 |
| S12 | f | Web search | `vision-language model emphysema chest CT zero-shot evaluation arXiv` | 9 results | 9 | E64 (arXiv page opened). The other preprints were not opened and not included (section 4f) |
| S13 | g | PubMed | `(COPD OR emphysema) AND deep learning AND ("quantitative CT" OR densitometry OR LAA) AND (combined OR fusion OR integrating OR multimodal)` | 9 | 9 | E68, E69, E70, E71, E72 |
| V1 | verification | Web search | `QIBA profile CT lung densitometry "irrespective of disease severity" kernel RA-950` | 9 results | - | Used only to find the QIBA PDF for E27 |

Totals: 13 literature searches (12 PubMed, 1 web), 314 PubMed hits (185 screened), 9 web results, and 41 new papers included.

Limits of this search:

- One database (PubMed) plus a web search. We did not search Embase, Scopus, IEEE Xplore or the arXiv listing itself.
- Computer-science venues are under-represented. Most CT vision-language work is on arXiv, so our view of topic f is partial.
- One reviewer screened, with no second screener.

## 3. Inclusion and exclusion criteria

Included:

- Human chest CT, CT phantoms or CT simulations.
- Topics a, b, c and e: the paper must be about emphysema or lung density.
- Topic d: deep-learning or feature robustness to reconstruction kernel or protocol on chest CT, for any disease.
- Topic f: 3D chest CT foundation or vision-language models, or a foundation model applied to emphysema.
- Topic g: COPD or emphysema models that combine image-based AI with quantitative CT features, or compare the two directly.
- Peer-reviewed journals and indexed proceedings. Preprints only when labelled (E64).
- Metadata confirmed in PubMed or on the arXiv page.

Excluded:

- Not CT (for example X-ray dark-field imaging).
- Narrative and pictorial reviews.
- Non-emphysema disease outside topic d.
- Items seen only in search-engine summaries and never opened.
- Papers whose emphysema relevance was only incidental, for example lung cancer, bone or cardiac outcomes.

## 4. Findings by topic

Numbers come from abstracts unless the paper is marked full text in the register.

### a. Visual versus quantitative disagreement in trace or mild emphysema

1. Disagreement is common. In 1221 COPDGene scans, radiologists and QCT (>= 5 % LAA-950) agreed on emphysema presence in 56-61 % of cases (kappa 0.16-0.22). Two groups of radiologists agreed with each other in 80 % (kappa 0.60) (E32).
2. In SCAPIS, readers agreed well on mild visual emphysema (alpha >= 0.8). Yet mean LAV950 was 8.3 % in the cases and 8.4 % in the controls (E33).
3. Discordant groups are real groups. COPDGene defined "visual without quantitative" and "quantitative without visual" emphysema subtypes. Both had mild COPD and were at risk of progression (E34).
4. Visual emphysema in smokers with normal spirometry (48 % of 4095) predicted faster decline in lung function and lung density over 5 years (E35). The baseline Fleischner pattern predicted later density decline (E36).
5. In established emphysema, visual CLE grade and LAV-derived grade agreed well (weighted kappa 0.73-0.75) (E37). Poor agreement seems to be a mild-disease problem.
6. Correction to our earlier review (from E02 full text): the hazard ratios we quoted (1.7, 2.5, 5.0, 4.1) come from the model that was **not** adjusted for LAA-950. After adjusting for LAA-950, the excess risk remained for mild CLE, moderate CLE and confluent emphysema, but **not** for advanced destructive emphysema. E02 also found visual emphysema in 44 % of smokers with normal spirometry.

### b. Quantitative CT limitations for localized, mild or paraseptal emphysema

1. The conventional density mask could not separate smokers with and without mild visual emphysema. An adjusted algorithm worked in the apical levels only (sensitivity 65-100 % at about 90 % specificity) (E38).
2. The "> 5 % below -950 HU" rule is debated and is often set per population. The -950 HU threshold itself shifts with slice thickness and breathing phase (E39). This matches E28 (section 2 of the first review).
3. Emphysema is unevenly spread across lobes. In smokers the per-lobe reading showed upper-lobe predominance. People in the same Fleischner category had very different lobar sum scores (E40).
4. Mild CLE was common whether or not airflow obstruction was present. Biologically it behaved differently from the other subtypes (E41).
5. Regional progression differs between people even when whole-lung decline is similar (E65).
6. Gap: we found **no study that measures how sensitive LAA-950 is for paraseptal emphysema specifically**. The PSE evidence in our set is visual (E01, E40) or patch-level (E56-E59). This gap is open, not settled.

### c. Reconstruction kernel effects and harmonisation

1. Same scans, different kernels: sharp versus smooth raised the emphysema score by 6.2 points on average. In one patient the difference reached 18 points (98 severe COPD patients) (E42). This adds to E15 and E16.
2. In virtual imaging trials even the best protocol was biased. LAA-950 error was -4 ± 5 % and Perc15 error 26 ± 10 HU at 100 mAs with iterative reconstruction and a smooth kernel (E43).
3. Lower dose without iterative reconstruction raised LAA%. Iterative reconstruction made the values consistent across tube currents (E48).
4. Scanner clipping of HU at -1024 caused systematic error in low-attenuation regions on a phantom (E47).
5. Deep-learning kernel conversion cut the sharp-versus-standard RA950 gap from 10.75 % to -0.07 % in NLST (E44). Two other groups reported similar results (E45, E46). E29 (earlier) also agrees. All are experimental, were trained on paired or NLST data, and need local validation.

### d. Deep-learning robustness across reconstruction kernels

1. A segmentation model trained on smooth kernels lost accuracy on sharp kernels: Dice 0.56 versus 0.64 after adaptation. The two predictions on a pair of kernels agreed at Dice 0.46 only (E49).
2. Across kernels only 15 % of radiomic features stayed reproducible, against 84 % within one kernel. Texture features were hit hardest (E50). Deep features were also affected (E51).
3. Three published IPF models all lost specificity on non-reference protocols. Dose and 3 mm slices were flagged as causes (E52).
4. Kernel conversion helped for some vendors but made agreement worse for non-lung-dedicated sharp kernels (CCC 0.81 fell to 0.43) (E53).
5. CNN emphysema subtype classifiers did worse when the reconstruction at training and test differed (E55).
6. A segmentation-based emphysema model reported better agreement with visual scores than LAA-950 (r 0.77 versus 0.47), and robustness across simulated kernels (E54). This is one paper and needs replication.

### e. Emphysema subtype classification

1. Patch-level subtype classifiers report high accuracy: 82-96 % (E56, E57, E58; E07 earlier). These are accuracies on curated patches or ROIs, not on whole scans.
2. With patient-level splits, a 3-class model on a 168-patch set reached a balanced accuracy of only 0.52 (E59). We did not verify whether this is the same data as E07. Either way it is a warning about optimistic patch-level evaluation.
3. Unsupervised texture patterns were reproducible and predicted the traditional subtypes (E60). Domain adaptation carried texture labels to cardiac CT (E61).
4. A single index built from automated subtypes was more strongly associated with lung function than LAA% (E62).
5. The main scan-level evidence is still the deep-learning Fleischner grading in COPDGene (E05). Its agreement statistics against visual reads are still unverified (the full text was not available).

### f. Foundation-model, vision-language and LVLM emphysema characterization

1. PubMed returned **no study that evaluates a vision-language model or LVLM on emphysema characterization** (S10, S11). The only emphysema plus LLM hit was report-text extraction (E31). This means only that PubMed did not show one. It does not mean no such work exists (see the search limits in section 2).
2. CT-CLIP and CT-CHAT (E63) use CT-RATE labels for 18 abnormalities taken from radiology reports. The PMC text we retrieved did not contain the word "emphysema", so emphysema-specific performance is **not verified**. The labels come from report text and are not a reference standard.
3. Merlin (E64, arXiv) reports zero-shot classification of 30 findings. Its abstract does not mention emphysema.
4. A CT foundational model predicted lobar density decline (lobar r 0.43-0.47, AUC 0.70 internal and external) (E65, E66). These are vision-only prognostic models, not language models.
5. A web search (S12) listed 2026 arXiv preprints (CT-DiagVLM, GLINT, Jolia, Uniferum) that may report per-disease zero-shot tables with emphysema rows. **We did not open them.** They are not included and none of their numbers are used here.

### g. Multimodal fusion of quantitative biomarkers with image-based AI

1. One hybrid model fed both a 3D CNN and 20 densitometry and tracheal features. It predicted FEV1/FVC better than either part alone: CCC 0.71 fused, 0.50 image only, 0.35 features only (E68).
2. QCT plus deep features gave AUC 0.92 (test) and 0.90 (external) for COPD identification (E69).
3. Image-only networks beat LAA-950 for COPD detection: external AUC 0.886 versus 0.742 (E70), and accuracy 81.7 % versus 68.1 % (E71).
4. One small study fused ResNet embeddings with %LAA and Perc15 and reported AUC 0.996 on bootstrapped internal validation (E72). The abstract does not give the reference standard or the sample size, so the evidence is weak.
5. In every fusion study the target was **spirometry or COPD status, not visual emphysema grade or subtype**. We found no fusion study that uses a language model.

## 5. Verification of the original 31 sources

All 31 matched PubMed on PMID, DOI, title, first author, year and journal. The exception is E27 (QIBA profile), which has no PMID or DOI. None failed metadata checks.

E03 is listed in PubMed under a collective author (COPDGene CT Workshop Group) with no individual first author. Our register entry is consistent with that.

Access level, as now recorded in the register:

| Id | Earlier claim | Access confirmed this session | Metadata OK | Notes |
|---|---|---|---|---|
| E01 | full text | Full text, **PMC HTML through an automated page reader**. PMC refused the XML | Yes | Quotes confirmed through the page reader. Spot-check against the PDF |
| E02 | full text | Full text, PMC XML | Yes | See the correction in 4a.6 |
| E16 | full text | Full text, PMC XML | Yes | Tables 2 and 3 confirmed. Uses "lower than" (strict `<`) |
| E24 | full text | Full text, PMC XML | Yes | Writes "% of lung <−950 HU" (strict `<`), not "or less" |
| E27 | full text | Full text, QIBA PDF (090420-clean) downloaded and extracted | n/a (no PMID or DOI) | Quote, 1.0 mm, ±6 HU, 3 mGy and 11 HU all confirmed. Profile stage not confirmed |
| E28 | full text | Full text, **PMC HTML through an automated page reader, first ~100k of ~276k characters only**. PMC refused the XML | Yes | See the quote table |
| E05, E26 | abstract | Abstract only. PMC XML requested again but not supplied | Yes | Open items from the first review stay open |
| All other 23 | abstract | Abstract only | Yes | - |

So 4 sources are now confirmed full text through PMC XML or PDF (E02, E16, E24, E27). Two (E01, E28) are full text only through an automated HTML page reader. We kept those two as "full text read" but flagged them for a PDF spot-check.

### Quotations in `01_literature_review.md`

| # | Quote or claim (as written in 01) | Source | Status |
|---|---|---|---|
| 1 | "involving an estimated 0.5% of upper lung zone" (register) | E01 | Verified against full text (page reader) |
| 2 | "more than 5% of upper lung zone" (register) | E01 | Verified against full text (page reader) |
| 3 | "measuring less than 1 cm" (register) | E01 | Verified against full text (page reader) |
| 4 | "more than 6% of pixels less than -950 HU" (register) | E01 | Verified against full text (page reader). It is the Figure 14 caption |
| 5 | Panlobular: "diffuse emphysematous destruction across the lobule" | E01 | Verified against full text (page reader) |
| 6 | "-950 HU or less" | E02 | Verified against full text and abstract |
| 7 | LAA-950 "may not detect mild or localized emphysema" | E02 | Verified against full text |
| 8 | "≤ -950 HU" | E25 | Verified against abstract |
| 9 | Table 1 says "at or below -950 HU" | E28 | **Not verbatim.** Table 1 uses the symbol "⩽−950 HU". The meaning matches. Rewrite as "Table 1 uses ⩽ −950 HU" |
| 10 | Abstract says "below" | E28 | Verified against abstract ("below −950 Hounsfield units") |
| 11 | best dichotomizing threshold "remains unclear" | E28 | Verified against full text (page reader) |
| 12 | "not yet fully translatable to clinical settings" | E28 | Verified against full text (page reader). The sentence continues past this point. Check the PDF before publication |
| 13 | "the 15th percentile point of the cumulative CT histogram" | E28 | Verified against full text (page reader). Table 1 reads "CT attenuation at the 15th percentile point of the cumulative CT histogram" |
| 14 | "may vary in different scanners" | E09 | Verified against abstract |
| 15 | 'inferior to' / 'lower than' (register note) | E10, E11 | Verified against abstract. "inferior to" is in E11; "lower than" is in both |
| 16 | Reference equations "pending validation" | E23 | **Not verbatim.** The abstract says "although validation is pending". Fix the wording |
| 17 | hard kernels raise RA-950 "irrespective of disease severity" | E27 | Verified against full text (QIBA PDF) |
| 18 | Perc15 +9 HU after contrast, n = 12 | E18 | n = 12 verified against abstract. The abstract reads "increased ... by 18 HU (9 HU)", which is ambiguous. **NOT verified - check PDF before publication** |
| 19 | All other numbers in sections 2-4 of 01 (E03 75 %, E04 r = 0.77, E07 95.2 %, E14 2-3 points, E15 2.4 / 9.4, E17 -925 to -965, E23 1.1 % IQR 0.5-2.5, E30 39.4 %) | various | Verified against abstract |

Corrections needed in `01_literature_review.md` (not edited here; for the author to apply):

- 4.1: the hazard ratios are from the model not adjusted for LAA-950. The advanced destructive association did not persist after LAA-950 adjustment.
- Section 3: the COPDGene design paper (E24) uses `<`. Only the later COPDGene papers (E02, E25) use `<=`. The current wording "COPDGene papers write ... or less" is true for E02 only.
- Row E28 in section 3: replace "at or below" with the symbol actually printed (⩽).
- Row E23 in section 2: replace "pending validation" with "validation is pending".

## 6. What this means for our protocol

- Our minimal-emphysema case is not unusual. The literature shows mild visual emphysema often has a normal-looking LAA-950 (E32, E33, E38). This is context only. It does not explain our case.
- Do not use any LAA cut-off (5 % or 6 %) as a diagnostic rule. The literature does not support one (E28, E39).
- Report per-lobe and per-zone values, not only whole-lung values. Disease is regional (E38, E40, E65).
- Record the kernel, dose, reconstruction method and slice thickness for every scan. Each one moves LAA-950 by several points (E42, E43, E47, E48).
- Check every scan for HU clipping at -1024 (E47).
- Do not use kernel conversion on our data until we validate it ourselves. It can fail on some kernels (E53).
- Expect any deep-learning or LVLM output to shift with the kernel. Our reconstruction-robustness experiment (RQ4) should use paired reconstructions where we have them (E49, E52).
- Treat patch-level subtype accuracy as optimistic. Judge subtype performance per patient (E59).
- CT-RATE emphysema labels come from report text. They are not a reference standard for our physician cohort (E63).
- We found no published LVLM evaluation for emphysema in PubMed. This does not make our approach "first". Our search did not cover arXiv properly, and several 2026 preprints were not opened.
- Fusion studies so far predict spirometry, not visual findings (E68-E72). Whether LVLMs add visual or morphological information beyond QCT is still an open question that our own experiments must test.

## 7. Open items

- Check E01 and E28 quotes against the publisher PDFs. Read the rest of E28 (about 176k characters unread).
- Check E18 Perc15 change in the PDF.
- Open and verify the 2026 arXiv CT vision-language preprints (S12) before citing any of their numbers.
- Repeat the topic f search in arXiv and IEEE Xplore, and record those queries in this log.
- Look further for a study on QCT sensitivity for paraseptal emphysema. None was found.
