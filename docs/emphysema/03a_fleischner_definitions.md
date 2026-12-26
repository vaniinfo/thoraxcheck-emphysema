# 03a Fleischner emphysema visual classification: exact definitions

Status: checked 2026-12-21. Use this as the wording source for the physician review form.
Primary source: Lynch DA, Austin JHM, Hogg JC, et al. "CT-Definable Subtypes of Chronic Obstructive Pulmonary Disease: A Statement of the Fleischner Society." Radiology 2015;277(1):192-205. doi:10.1148/radiol.2015141579, PMID 25961632, PMC4613878 [F1].

Verification labels:
- **Full text (Fig 1)** = read from the image of Figure 1 ("Visually defined patterns of COPD at CT"), the statement's definition table, on PMC.
- **Full text (body)** = read from the article body or figure captions on PMC.
- **Secondary** = read in a later paper, not the 2015 statement.

## 1. Definitions (exact wording)

Figure 1 heading: "**1. Centrilobular Emphysema:** the dominant pattern should be scored".

| Subtype / grade | Exact wording | Verified |
|---|---|---|
| CLE, trace | "**Trace Centrilobular Emphysema (CLE):** minimal centrilobular lucencies, occupying < 0.5% of a lung zone." | Full text (Fig 1) |
| CLE, mild | "**Mild CLE:** scattered centrilobular lucencies, usually separated by large regions of normal lung, involving an estimated 0.5-5% of a lung zone." | Full text (Fig 1) |
| CLE, moderate | "**Moderate CLE:** many well-defined centrilobular lucencies, occupying more than 5% of any lung zone." | Full text (Fig 1) |
| CLE, confluent | "**Confluent CLE:** coalescent centrilobular or lobular lucencies, including multiple regions of lucencies that span several secondary pulmonary lobules, but not involving extensive hyperexpansion of secondary pulmonary lobules or distortion of pulmonary architecture." | Full text (Fig 1) |
| CLE, advanced destructive | "**Advanced Destructive Emphysema (ADE):** panlobular lucencies, with hyperexpansion of secondary pulmonary lobules and distortion of pulmonary architecture." | Full text (Fig 1) |
| Panlobular | "**Panlobular Emphysema** Associated with A1AT Deficiency: most commonly, a lower lobe predominant pattern involving generalized destruction of all acini more or less equally." Body: "PLE specifically refers to diffuse emphysematous destruction across the lobule" | Full text (Fig 1 + body) |
| Paraseptal, mild | "**Mild Paraseptal Emphysema (PSE):** small ( ≤1 cm), well-demarcated rounded juxtapleural lucencies, aligned in a row along a pleural margin, sometimes including along an interlobar fissure, and sometimes including a few small rounded lucencies immediately central to the juxtapleural lucencies." | Full text (Fig 1) |
| Paraseptal, substantial | "**Substantial Paraseptal Emphysema:** mainly large (>1 cm diameter) juxtapleural cyst-like lucencies or bullae, involving more than the lung apices, aligned in a row along a pleural margin, and sometimes including adjacent to an interlobar fissure." | Full text (Fig 1) |
| Apical exception (applies to "Emphysema*") | Fig 1 footnote: "* = If there are fewer than four to five small (≤1 cm) juxtapleural circumscribed areas of lucency in the apex of a lung, ignore." Body (PSE section): "it is reasonable to ignore or discount the presence of up to four or five small cysts (≤1 cm) at the lung apices." | Full text (Fig 1 + body) |
| Bullae | "Bullae (avascular low-attenuation areas >1 cm in diameter, with a thin but perceptible wall) are found in all types of emphysema … but are most commonly associated with PSE." | Full text (body) |

Supporting text from the body (exact):
- CLE: "small well-defined or poorly defined areas of low attenuation surrounded by normal lung … usually upper lung predominant … The low-attenuation areas may range from less than 1 mm to more than 3 cm in diameter."
- Confluent vs advanced destructive: "Confluent emphysema may be differentiated from advanced destructive emphysema by the presence of a preserved rim of normal lung attenuation intervening between areas of lung destruction, and by the absence of lobular hyperexpansion, architectural distortion, or splaying or decreased caliber of vessels."
- Advanced destructive: "manifested as a generalized decrease of attenuation of the lung without focal hypoattenuation … and represents an advanced stage of CLE."

## 2. How COPDGene applied it (Lynch 2018)

Lynch DA, Moore CM, Wilson C, et al. "CT-based Visual Classification of Emphysema: Association with Mortality in the COPDGene Study." **Radiology** 2018;288(3):859-866, doi:10.1148/radiol.2018172294, PMC6122195 [F2]. This is the COPDGene visual-scoring paper. It is in *Radiology*, not *AJRCCM*.

| Item | What the source says | Verified |
|---|---|---|
| Grades used | Parenchymal (non-paraseptal) emphysema: none, trace, mild, moderate, confluent, advanced destructive. Fig 1 legend: trace "involved less than 0.5% of the lung zone"; mild "0.5%–5.0% of the lung zone"; moderate "more than 5% of the lung zone"; confluent and advanced destructive have no percentage | Full text (body) |
| Panlobular | "the term panlobular emphysema is now reserved for the emphysema found in subjects with α-1 antitrypsin deficiency"; confluent and advanced destructive replace what "previously was called panlobular" | Full text (body) |
| Paraseptal | Not reported in Lynch 2018. The 3-level paraseptal score (absent, mild, substantial) for COPDGene comes from a later deep-learning paper (Sci Rep 2023, PMC10465555) | Secondary |
| Readers | Trained research analysts, "no previous experience in radiologic interpretation", two reads per scan, four analysts in total | Full text (body) |
| Training and adjudication | Reference set of 700 scans read by five Fleischner Society members. Analysts trained on 20 + 80 scans with review of discordances. "Each scan was read by two analysts, and discordances with regard to scoring were adjudicated by a thoracic radiologist." | Full text (Appendix E1) |
| Display windows | "window width 1500 and window level -700 for airways, and window width 700 and window level -750 for emphysema" | Full text (Appendix E1) |
| Agreement | Presence κ 0.79-0.85; grade weighted κ 0.71-0.80 (Table 1, four analyst pairs) | Full text (Table 1 image) |
| Lung-zone definition (how a "lung zone" is bounded) | **Not stated** in the 2015 statement, Lynch 2018 body or Appendix E1 | — |

## 3. Later Fleischner documents

- **No 2025 update to the visual classification was found.** The "Fleischner 2025" item in our registers (E28, San José Estépar et al., AJRCCM 2025) is a position paper on **CT densitometry in clinical trials**, not a revision of the visual grades.
- The Fleischner **Glossary of Terms for Thoracic Imaging** (Radiology 2024, doi:10.1148/radiol.232558, PMC10902601), Figure 64, shows the same five centrilobular subtypes "according to reference 63": trace, mild, moderate, confluent, advanced destructive. No new wording for the grades was found in the parts read [F3].

## 4. Points that matter for our protocol

1. **Percentages refer to a lung zone, not the whole lung.** "<0.5% of a lung zone" for trace cannot be compared with whole-lung LAA-950. The minimal-emphysema case (whole-lung LAA-950 0.015%) is consistent with either grade. The visual percentage is a reader's estimate of the most affected zone.
2. "**the dominant pattern should be scored**" applies to CLE. The form should ask for one dominant CLE grade plus a separate PSE grade, not one combined grade.
3. The **apical exception** (fewer than four to five small ≤1 cm juxtapleural lucencies at an apex: ignore) should be printed on the form.
4. **6% LAA-950 appears in the 2015 statement**, which matters for the legacy 6% rule (lead item 3). It is used as a cut-off for "significant emphysema" when defining airway-predominant disease: "absence of significant emphysema (defined in this analysis as quantitative CT extent of low-attenuation area <6%)". Figure 14 also says: "There is a group of subjects without visually defined emphysema who have more than 6% of pixels less than −950 HU at quantitative CT. Further work is needed … these individuals cannot currently be classified." So **the statement does not support "LAA-950 > 6% = emphysema present"**. It describes >6% without visual emphysema as unclassified.
5. Lung-zone boundaries are not defined in these sources. The form must define them (e.g. upper/middle/lower per lung) and label that as our choice.

## Sources

- [F1] Lynch DA et al. Radiology 2015;277(1):192-205. https://pmc.ncbi.nlm.nih.gov/articles/PMC4613878/ (Figure 1 image: https://cdn.ncbi.nlm.nih.gov/pmc/blobs/963a/4613878/52f7d0370c49/radiol.2015141579.fig1.jpg ; Table 1 image: …/1a22f6c94a10/radiol.2015141579.tbl1.jpg)
- [F2] Lynch DA et al. Radiology 2018;288(3):859-866. https://pmc.ncbi.nlm.nih.gov/articles/PMC6122195/ ; Appendix E1 via Europe PMC supplementary files: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6122195/supplementaryFiles
- [F3] Bankier AA et al. Fleischner Society: Glossary of Terms for Thoracic Imaging. Radiology 2024. https://pmc.ncbi.nlm.nih.gov/articles/PMC10902601/
- Secondary for COPDGene paraseptal scale: Sci Rep 2023, https://pmc.ncbi.nlm.nih.gov/articles/PMC10465555/
