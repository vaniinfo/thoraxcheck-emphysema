# Emphysema: literature review of clinical and quantitative CT methods

Status: draft for the research team and physician readers. Written 2026-12-21.
Evidence register: [02_evidence_register.csv](02_evidence_register.csv). Ids such as `E16` point to rows in that file.

## 1. Purpose and scope

This review sets out what the literature supports before we write any emphysema code.
It covers:

- the Fleischner Society visual classification of emphysema,
- CT densitometry (LAA-950, LAA-910, Perc15) and the conditions it depends on,
- histological validation of the low-attenuation thresholds,
- the COPDGene, SPIROMICS and QIBA protocols,
- agreement between visual and quantitative assessment,
- automated subtype classification and deep-learning grading,
- studies that combine quantitative CT with language or vision-language models.

It does not cover the AI models themselves (CT-CLIP, COLIPRI, CT-CHAT, MedGemma) or public datasets. Another document covers those.

How we checked sources:

- Every paper was matched in PubMed by citation. We read the title, authors, journal, year, DOI and PMID there.
- Numbers come only from the abstract or from full text we opened. The CSV column `verification_level` says which.
- Where we read the full text through an automated page reader, the CSV says so. Those quotes should be spot-checked against the PDF before publication.
- Nothing in this review was invented. Section 7 lists what we could not confirm.

## 2. What is established and what is not

| Item | Status | Conditions or caveats | Ids |
|---|---|---|---|
| Fleischner visual classes: centrilobular (trace, mild, moderate, confluent, advanced destructive), panlobular, paraseptal (mild, substantial) | Established consensus scheme | Visual, reader-dependent. Percentages are estimates of how much of a lung zone is involved, not LAA values | E01, E02 |
| CLE grade percentages: trace < 0.5 % of a lung zone, mild 0.5-5 %, moderate > 5 % | Published, used in COPDGene | Confluent and advanced destructive are described in words only | E02 |
| LAA-950 (% of lung voxels at or below -950 HU) as an index of emphysema extent | Established research biomarker; used in trials | Needs thin sections, a smooth kernel, coached full inspiration, no contrast and a calibrated scanner | E10, E11, E27, E28 |
| Perc15 (HU at the 15th percentile of the lung histogram) | Established for longitudinal monitoring, mainly with lung-volume adjustment | Less sensitive to noise than LAA-950 but still affected by kernel, dose and inspiration | E20, E22, E27, E28 |
| LAA-910 | Used as a secondary threshold (COPDGene, QIBA background) | We found no validated rule that says "use -910 with sharp kernels" | E24, E27, E16 |
| A clinical severity cut-off for LAA-950 (for example 5 % or 6 %) | Not established | 5 % is a typical trial eligibility rule. The Fleischner 2025 paper says the best dichotomizing threshold "remains unclear" | E28, E01 |
| Normal range of LAA-950 | Research only | Healthy never-smokers: median 1.1 % (IQR 0.5-2.5 %), varying with sex, ethnicity, age, height and BMI. Reference equations exist, "although validation is pending" | E23 |
| QIBA claims | Longitudinal only | Same scanner, protocol and software at both time points. No cross-sectional or diagnostic claim | E27 |
| Automated subtype from local histograms or texture | Research method | Not histology-validated as subtype labels | E06, E07 |
| Deep-learning Fleischner grading | Research method | Trained and tested in research cohorts with standardized CT | E05 |
| Language or vision-language models combined with quantitative emphysema CT | Not found | See section 4.7 | E30, E31 (indirect) |

## 3. Key definitions for our code

**LAA-950 (also RA-950, %LAA-950, percent emphysema).**
The percentage of segmented lung voxels whose HU value is at or below -950.

- The COPDGene design paper writes "<−950 HU" (strict, E24). Later COPDGene papers write "-950 HU or less" (E02) and "≤ -950 HU" (E25).
- Table 1 of the Fleischner 2025 position paper prints "⩽−950 HU" (E28). Its abstract says "below".
- Gevenois (E11), MESA (E23) and QIBA (E27) say "below" or "lower than". None of them explains whether this wording was chosen on purpose.
- **Decision (project lead, 2026-12-21): strict `<` −950 HU is the primary LAA-950 (same as our existing E31 / E32 numbers, Gevenois, MESA, QIBA and the COPDGene design paper); `<=` −950 HU is reported beside it as `laa950_le_pct` (COPDGene later papers, Fleischner 2025 Table 1).** The difference is one HU bin. It is small but not zero on integer HU data, so both are recorded. (An earlier draft of this section proposed `<=`; superseded.)

**Perc15 (also PD15).**
QIBA defines it as the HU value below which 15 % of the lung falls. Fleischner 2025 defines it as "the 15th percentile point of the cumulative CT histogram".

- No source we read specifies an interpolation method.
- **Our choice: pick one method (for example the linear method in numpy), document it, and record it in the output.**

**Lung mask.**
QIBA requires that the central airways and central vessels are removed before the histogram is built (E27).

- Fleischner 2025 notes that if airways are not segmented, airway volume is counted as lung (E28).
- The trachea and main bronchi hold air at about -1000 HU. If they stay in the mask, LAA-950 goes up.

## 4. Topic summaries

### 4.1 Fleischner visual classification (E01, E02, E03)

- The 2015 Fleischner statement defines emphysema subtypes and grades for visual reading. Centrilobular emphysema has five grades: trace, mild, moderate, confluent and advanced destructive. Paraseptal emphysema is graded mild or substantial. Panlobular emphysema is "diffuse emphysematous destruction across the lobule" (E01).
- COPDGene put the scheme into practice with two analysts per scan. Weighted kappa was 0.71-0.80 (E02).
- Visual grade was linked to death. Compared with no visible emphysema, hazard ratios were 1.7 for mild, 2.5 for moderate, 5.0 for confluent and 4.1 for advanced destructive (E02). **Correction (2026-12-21, full-text check): these ratios come from the model NOT adjusted for LAA-950; after adjustment for LAA-950 the excess risk for advanced destructive emphysema did not persist** (see 01b_literature_followup.md).
- In a 58-reader workshop, agreement was only moderate for whether emphysema was present. It was only fair for centrilobular, paraseptal and bullous subtypes (E03).
- Implication: physician subtype labels are noisy. We should collect at least two reads per case and report agreement before using the labels as a reference.

### 4.2 Densitometry and its histological basis (E08-E13, E17)

- The idea comes from Hayhurst 1984 (E08) and the "density mask" of Müller 1988 (E09). Müller already warned that the best threshold "may vary in different scanners".
- Gevenois found that -950 HU best matched macroscopic morphometry (63 patients) and microscopic morphometry (38 patients). Both studies used incremental HRCT (E10, E11).
- On 4-row multidetector CT the best thresholds moved to -960 or -970 HU, and to the 1st percentile (E12, E13).
- A 573-scan correlation study found the best thresholds between -925 and -965 HU. The loss from simply using -950 was small (E17).
- Conclusion: -950 HU is a convention with histological support under specific acquisition conditions. It is not a physical constant.

### 4.3 Technical factors that change the numbers (E13-E16, E18, E19, E27, E28)

| Factor | Effect | Evidence |
|---|---|---|
| Sharp or edge-enhancing kernel | LAA-950 rises. Mean +2.4 points for sharp and +9.4 for overenhancing kernels versus standard (E15). At 1 mm: 33 % with B30f vs 41 % with B50f (E16). QIBA: hard kernels raise RA-950 "irrespective of disease severity" | E15, E16, E27 |
| Section thickness | Thinner sections give higher LAA-950 (1 mm B30f 33 %, 10 mm B30f 22 %). Thickness must not change between compared scans | E13, E16 |
| Threshold vs kernel | The kernel effect shrinks as the threshold rises. At -900 to -890 HU sharp kernels were no higher than smooth | E16 |
| Noise or low dose | Noise widens the histogram and overestimates emphysema. Smooth kernels and iterative reconstruction reduce noise, but iterative reconstruction varies by vendor | E27, E28 |
| Inspiration | Below full inspiration, LAA-950 drops and Perc15 rises. QIBA: strong bias if inflation is under 90 % of TLC. 100 % vs 90 % VC changed RA950 by only 2-3 points | E14, E22, E27 |
| IV contrast | Emphysema index -9 %, Perc15 change after contrast reported as "18 HU (9 HU)" in the abstract, ambiguous; check the PDF (n = 12). QIBA forbids contrast | E18, E27 |
| Calibration | Air and blood HU depend on position and can drift after tube replacement. QIBA phantom tolerance: air -1000 ± 6 HU, water 0 ± 6 HU | E19, E27 |
| Software and segmentation | The main source of between-software variation is the lung mask and how airways and vessels are removed | E27 |

### 4.4 Protocols: COPDGene, SPIROMICS, QIBA, Fleischner 2025 (E24, E26, E27, E28)

- **COPDGene** (E24) used scanners with 16 or more detector rows. Inspiration was scanned at 200 mAs and end-expiration at 50 mAs. Slices were sub-millimetre, with smooth and edge-enhancing reconstructions. VIDA and 3D Slicer computed the volume fractions below -950, -910 and -856 HU per lung and per lobe.
- **SPIROMICS** (E26) uses scanner-specific protocols at TLC and RV, monthly phantom scans and automated adherence checks. We could not read the kernel and dose values in its full text.
- **QIBA** (E27) requires:
  - reconstructed thickness of 1.0 mm or less,
  - a smooth kernel with an MTF matched to GE Standard, Siemens B31f/B34f, Philips B or Canon FC17,
  - a CTDIvol target of 3 mGy,
  - no contrast,
  - coached breath-hold.
  Its claims are longitudinal only. For example, a Perc15 decrease of at least 11 HU with volume adjustment signals progression with 95 % confidence.
- **Fleischner 2025** (E28) endorses the QIBA technique for trials and recommends volume-adjusted lung density for monitoring. It says densitometry-based diagnosis is "not yet fully translatable to clinical settings".

### 4.5 Visual versus quantitative agreement (E02, E03, E04, E28)

- Visual-quantitative concordance for emphysema was 75 % in the COPDGene workshop (E03).
- In ECLIPSE, visual severity correlated with %LAA at r = 0.77. Readers were also swayed by lesion size, subtype, distribution and gas trapping (E04).
- Fleischner 2025 notes that people with mild visual emphysema may have LAA-950 below 5 % (E28). COPDGene states that LAA-950 "may not detect mild or localized emphysema" (E02).
- Implication: disagreement between visual and quantitative results is expected. Our framework should label it "discordant evidence requiring physician review", not resolve it automatically.

### 4.6 Automated subtype and deep-learning grading (E05, E06, E07, E29)

- Local-histogram patterns in 9313 COPDGene smokers predicted function better than %LAA-950 (E06).
- Local binary patterns reached 95.2 % accuracy on 168 hand-picked ROIs. This is ROI-level accuracy, not whole-scan accuracy (E07).
- A CNN-LSTM trained on visual Fleischner grades (2407 training cases, 7143 test cases, external ECLIPSE test) gave grades linked to mortality (E05). We did not verify its agreement statistics against visual reads.
- A deep-learning model that converts sharp-kernel images to smooth-kernel images reduced the spread of emphysema measurements (E29). This is experimental, and we would have to validate it ourselves.
- None of these methods is an established clinical method.

### 4.7 Quantitative CT combined with language or vision-language models

- We searched PubMed and the web (December 2026). We did not find a study that combines quantitative emphysema CT measures with a vision-language model or an LLM. **This is a limit of our search (PubMed plus web; arXiv and IEEE not searched directly), not evidence that no such work exists; we make no "first" claim.** The follow-up search (01b) found fusion studies of image AI with quantitative features for COPD / spirometry, none with a language model. The NV-Reason-CT paper reports emphysema F1 / AUROC for NV-Reason-CT, CT-CLIP, COLIPRI and MedGemma 1.5 on the CT-RATE validation split (06b).
- The nearest examples are indirect:
  - an LLM agent that orchestrates PET/CT quantification tools. Its nodal specificity was 39.4 % (E30).
  - LLM extraction of emphysema mentions from report text (E31).
- So our primary research question has no direct precedent. Any claim of benefit must come from our own pre-registered experiments.

## 5. Implications for our implementation

1. **Primary metric:** LAA-950 with the `<=` operator, computed on a lung mask with the trachea and main bronchi removed. Use our existing TotalSegmentator lung and airway masks. Report lung volume next to it.
2. **Secondary metrics:** LAA-910 and Perc15, with a documented percentile method. Per-lobe values are optional and come from our existing lobe masks.
3. **Acquisition gate (per scan):** record kernel, slice thickness, contrast phase, kVp/mAs, and an estimate of inspiration level (lung volume) where DICOM metadata allows.
   - A scan is "reference-conditions" only if it is HU-verified, has a smooth kernel, a slice thickness of 1.0 mm or less and no contrast.
   - Every other scan is labelled "non-standard acquisition; values not comparable to published cohorts".
   - Many of our public scans (for example the COVID set) will fall in this group.
4. **Calibration check:** measure the HU of tracheal air or air outside the body. Flag the scan if it is far from -1000 HU. QIBA's phantom tolerance is ±6 HU. We have no validated in-vivo tolerance and must not invent one.
5. **No severity labels from LAA:** do not map LAA-950 to "mild, moderate, severe". Report it as "quantitative low-attenuation burden". Show the MESA healthy range (E23) only as context, with its acquisition caveats.
6. **Physician-facing grades:** use the Fleischner visual scheme (E01, E02) for reader forms and for "predicted emphysema subtype" wording. Never derive a subtype from density alone.
7. **Morphology:** cluster-size or local-histogram features (E04, E06) are research features and must be labelled experimental.
8. **Discordance:** visual-quantitative disagreement is expected (E03, E04). Treat it as a result to report, not an error to suppress.
9. **Sharp-kernel scans:** do not switch to -910 HU on the strength of folklore. Gierada (E16) shows the kernel effect is smaller at higher thresholds, but we found no source that sets -910 as the sharp-kernel standard. Report both thresholds and flag the kernel.

## 6. Open methodological questions for the team

- Our public data rarely has coached TLC. Should LAA be reported at all for scans with unknown inspiration, or only with a warning?
- Should vessel removal follow QIBA (central vessels only) or should we skip it? Either way, the choice must be documented.
- What reference standard will physicians give us: Fleischner grade per lung zone, or present/absent only?

## 7. What we could not verify

- The threshold used by Müller 1988 (often quoted as -910 HU). The abstract does not state it (E09).
- The kernel and slice details in Gevenois 1995/1996, Gietema 2011, Wang 2013, Castaldi 2013 and Parr 2006. We read abstracts only.
- Kernel names, dose and thickness in the SPIROMICS protocol (E26). The full text was not retrievable.
- The written definitions of the confluent and advanced destructive grades and the paraseptal grades in the Fleischner 2015 grade table (Figure 1 is an image). Trace/mild/moderate percentages come from E02.
- Humphries 2020 agreement statistics (kappa or accuracy against visual grades) and whether the model weights are public (E05).
- The QIBA profile's formal stage. We saw it only in a search-result summary of the QIBA status page. The profile PDF itself was read.
- Any explicit "use -910 HU for sharp kernels" recommendation. We did not find one.
- Any source that specifies `<` vs `<=` as a deliberate rule, or a percentile interpolation method.
- Kernel names in the Fleischner 2025 paper. The parts we read did not contain them.
- Any study that combines vision-language models with quantitative emphysema CT. We found none.

## Update 2026-12-21 (follow-up)

- Follow-up search, verification of all 31 sources and quotation check: `01b_literature_followup.md` (41 new sources, register rows E32-E72, access level per source in the last register column).
- Access level: 4 sources confirmed full text through PMC XML / PDF (E02, E16, E24, E27); E01 and E28 read through an automated page reader (E28 partly) and need a PDF spot-check; all others abstract only.
- Fleischner 2015 grade definitions are now verified against the full text (`03a_fleischner_definitions.md`). The QIBA Lung Densitometry profile stage is confirmed (Stage 2 Consensus, 2020-09-04; `05b_qiba_verification.md`). The two "not verified" items in section 6 about these are closed.
- No 2025 update of the Fleischner visual classification exists; "Fleischner 2025" in this review (E28) is the position paper on CT densitometry in trials.
