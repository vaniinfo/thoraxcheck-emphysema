# 70. The QIBA / Kirby benchmark: what is available

**Added on 2026-12-26: a draft of the inquiry is in `79`. Nothing was sent.**

*2026-12-26. Discovery only (D35). **No registration, request or download was made.** It extends `52` and `63`.*

## 1. Answer

- The benchmark is well suited to our question: 50 COPDGene participants, 10 in each GOLD grade 0–4, analysed by 8 programs.
- **Current access is uncertain.** RSNA stated in 2023 that the data warehouse (QIDW) would no longer be maintained.
- **No lung masks and no result per scan were found** in the public sources, only summary statistics.
- The programs are anonymous. **No result can be linked to a named product.**

## 2. What was checked

| Question | Finding | Source | Confidence |
|---|---|---|---|
| Where are the images? | the paper names `qidw.rsna.org`; the QIBA profile says "available for download upon request" | S1, S2 | high, as of 2020 |
| Is the site running? | the address answers with the start page of a data server. Whether the collection is still there **was not checked**, because that needs an account | seen 2026-12-26 | low |
| Is it maintained? | **"will no longer be maintained after the transition"**; contributors were to be asked to find other repositories | S3 | high |
| New home? | none found | search | open |
| Registration | self-registration and no fee, according to old RSNA pages | search excerpts, 2015 and undated | low |
| Terms of use | **not public, not read** | – | open |
| Scans | the profile describes two per person, about 6 and 3 mGy; the paper used one full-dose scan each | S1, S2 | high |
| Acquisition | full inspiration, smooth kernels (B31f, Standard, B), 0.625–0.75 mm slices | S1 | high |
| Masks | **not mentioned** as available | S1, S2 | medium |
| Values per scan | **not published.** The profile suggests forming a consensus mean, but gives only reproducibility coefficients | S1, S2 | high |
| Publication | Kirby and others, Med Phys 2020 | S1 | high |

## 3. Published reference values

| | Coefficient between programs (95 % interval) | Average difference of one program, largest |
|---|---|---|
| Total lung volume | 0.35 L (0.32–0.37) | ±0.22 L |
| LAA-950, below −950 HU | 1.2 points (1.0–1.4) | ±0.46 points |
| Perc15 | 1.8 HU (1.6–2.0) | ±0.97 HU |

- The abstract prints "±0.22 mL" for volume. The text and Table II of the paper say **litres**.
- The profile asks a new program to stay below 0.31 L, 1.2 % and 1.7 HU. These are its medians over programs, slightly lower than the overall values above.
- These numbers describe agreement **between** programs. They are not accuracy, and they are not our tolerance (D29).

## 4. Which comparison would be allowed and meaningful

| Comparison | Possible? |
|---|---|
| Our coefficient, calculated as in the paper, against the published range | **only if** values per program and scan are supplied |
| Our values against a consensus per scan | same condition |
| Our four methods against each other on these scans | yes, once the images are obtained and the terms allow it |
| "ThoraxCheck agrees with product X" | **no**, the programs are anonymous |

**Methods**
- **Method A is the first, conventional comparator; B, C and D are reported beside it.**
- **We do not claim that any program's region equals Method A.** All eight were asked to remove at least the trachea and main bronchi, and vessels without a stated amount. Their exact regions are not known. For this data set, a program's region may lie between our methods.
- Use "below −950 HU" for this comparison, because the paper did. Report "at or below" beside it.

**Use of the data:** they come from COPDGene participants. Use may also depend on COPDGene rules. This must be read in the agreement before any download. Results per person would stay out of Git.

## 5. Proposed next step (needs approval and a named person)

1. **Write to RSNA first** (the address in S3 is a general one). Ask:
   - Is the lung-density set still available, and where?
   - What are the terms, including publication and use with our own software?
   - Can the values per program and scan be supplied, still anonymous?
   - Are masks available?
2. Register only after the terms are known.
3. If RSNA cannot help: ask the authors of the paper, or apply to COPDGene directly.

**Without values per scan, the set is still useful, but not as a benchmark:** it would be a well-standardised, smooth-kernel sample with 40 COPD patients. It could also help with the borderline question (`69`).

## 6. Sources

- S1: according to PubMed, Kirby M and others. Inter- and intra-software reproducibility of computed tomography lung density measurements. Med Phys 2020. [doi:10.1002/mp.14130](https://doi.org/10.1002/mp.14130), PMC7944589. Full text read.
- S2: [QIBA Profile, CT Lung Densitometry, 4 September 2020](https://qibawiki.rsna.org/images/a/a8/QIBA_CT_Lung_Density_Profile_090420-clean.pdf). Sections 3.9, 4.2 and Appendices F and G read.
- S3: [RSNA QUIC questions and answers, 7 September 2023](https://qibawiki.rsna.org/images/d/d3/09.07.2023_LINK_to_FAQ_PDF_document2.PDF), question 21.
