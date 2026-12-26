# 52. Emphysema software: what exists and how ThoraxCheck compares

*2026-12-26. Public sources only: FDA documents, manuals, papers, source code. No vendor was contacted and no software was installed. "Not disclosed" means not stated in the sources we read; it does not mean the feature is missing. L and E numbers refer to `51`.*

## 1. Main findings

1. **None of the six vendors states that vessels inside the lung are removed from the denominator.** Our Method D does remove them, so its LAA-950 should not be expected to equal a vendor's value.
2. **The clearest published vendor rule is from Siemens AI-Rad Companion:** voxels below −950 HU divided by all voxels in the lobe mask, with no subtraction mentioned. This is closest to our **Method A**.
3. "Below −950 HU" is the most common wording. YACTA and the 2019 COPDGene definition include −950 itself.
4. The QIBA profile asks for removal of **central** vessels and **central** airways, not of all vessels.
5. No vendor describes how the lung edge is refined.
6. Noise filters and versions matter. Imbio's filter was on by default in one version and depends on dose in a later one.

## 2. Commercial products

"FDA" gives the 510(k) number and decision date, checked in the openFDA database unless marked †. A clearance covers the stated intended use. It is not proof of accuracy.

### 2.1 Regulatory status, input and output

| Product, owner | FDA | Scan requirements | PACS and output |
|---|---|---|---|
| **Imbio Lung Density Analysis**; 4DMedical since 2023 | K141069 (2014-09-17) | non-contrast, smooth kernels named; under 3 mm recommended (v5.1) [S1] | DICOM in; colour images, PDF report, optional structured report [S1] |
| **LungQ**; Thirona | K173821 (2018-06-05), K232412 (2024-01-08), K250766 (2025-10-02) | not disclosed | DICOM in, report out; object types not disclosed |
| **VIDA**; VIDA Diagnostics ("VIDA Intelligence") | K083227 (2008-11-18), K200990 (2020-08-07) | not disclosed | DICOM query and retrieve; PDF or CSV † |
| **syngo.CT Pulmo 3D**; Siemens Healthineers | K123540 (2013-08-29) | not disclosed | can create a DICOM structured report [S2] |
| **AI-Rad Companion (Pulmonary)**; Siemens Healthineers | K213096 (2021-12-06), K233753 (2024-03-21) | slices up to 3 mm † | structured report † |
| **iNtuition / Aquarius, LowATT**; TeraRecon (ConcertAI †) | platform K121916 (2013-04-02); LowATT not named in it † | not disclosed | results sheet can go to PACS (L02) |
| **CT COPD, IntelliSpace Portal**; Philips | no specific 510(k) found | not disclosed | not disclosed |

† reported by our literature search from the FDA summary, manual, vendor page or press; not checked a second time.

**CE status:** Imbio and LungQ report CE marking †; current status under the new EU regulation was not confirmed for Imbio. Not checked for the others.
**Price, licences and academic access:** no public information found for any product. This has to be asked.

### 2.2 How LAA-950 is measured

| | Lungs and lobes | Airways | Vessels in the lung | Denominator | Rule at −950 HU | Noise / kernel |
|---|---|---|---|---|---|---|
| **Imbio** | lungs; lobes optional (v5.1) | segmented and kept apart; depth not disclosed | **not disclosed** | "percent of tissue below" the threshold | **below** (−950 itself counts as normal) [S3] | noise filter (see §1) |
| **LungQ** | 5 lobes, segments | segmented; whether excluded: not disclosed | **not disclosed** | paper: voxels in the lung segmentation † | FDA text "below"; one paper reports "at or below" † | not disclosed |
| **VIDA** | lungs, lobes, airway tree | not disclosed | **not disclosed** | "voxels marked as lung parenchyma" †, not further defined | papers differ: "below" †; "at or below" (L16) | not disclosed |
| **Pulmo 3D** | lungs, lobes, core and peel † | not disclosed | **not disclosed**; one unverified hint that they are excluded | not disclosed | threshold chosen by the user | not disclosed |
| **AI-Rad** | 5 lobes | no subtraction stated | **no subtraction stated** | **all voxels in the lobe mask** [S4] | below | noise warning only † |
| **LowATT** | lungs | central airways counted as emphysema in 17 of 49 scans (L02) | not disclosed | not disclosed | range −1024 to −950 used in L02 | not disclosed |
| **Philips** | lungs; lobes | airway tree segmented | not disclosed | "% of total lung volume" † | −950; exact rule not disclosed | optional filter † |

**Other metrics:** Perc15 is available in Imbio, LungQ and Pulmo 3D. The rest is not disclosed or not confirmed.
**Edge refinement:** not disclosed by any of them.

**Other products seen, not studied in depth:** GE Thoracic VCAR (K103480), Coreline AVIEW (K171199; K243689 mentions kernel conversion †), ClariPulmo (K203783; optional kernel and noise correction †).

## 3. What the comparison studies found

| Study | Result |
|---|---|
| Kirby 2020 (L04): 8 tools, 50 COPDGene scans | average bias within ±0.46 points; 95 % of differences within about 1.2 points; Perc15 1.8 HU; volume 0.35 L |
| Wielpütz 2014 (L02): YACTA, LowATT, Pulmo 3D; 49 patients | averages 38.8, 37.0, 33.5 %; limits as wide as −27 to +17 points; Pulmo 3D completed 30 of 49 |
| Lim 2016 ([doi](https://doi.org/10.1371/journal.pone.0151498)): YACTA (two versions), Pulmo 3D, Philips prototype; 53 patients | largest average difference 4 points, limits −7 to +14 |
| LungQ against VIDA, for FDA clearance | LAA-950 limits set in advance at ±1 point; judged equivalent; **observed values not published** |

Read together: programs agree within about 1 point on a controlled research protocol with good segmentation. On mixed or severe cases they can differ by much more. **A difference of 1 point matters for a scan near 5 %.**

## 4. Open-source software

| Program | LAA-950 | Region | Use for us |
|---|---|---|---|
| **3D Slicer with SlicerCIP, Parenchyma Analysis** (BSD) | strictly below −950, divided by all voxels in the region (checked in the source) | uses the mask it is given; its own automatic mask removes the airway tree; no vessel removal found | **first choice:** can load our mask, so arithmetic is tested alone |
| **Chest Imaging Platform** command line (BSD-style) | strictly below −950; Perc15 also | same | same calculation without the interface |
| **Lung CT Analyzer** (Apache-2.0) | class −1050 to −950 | voxels above 0 HU leave the lung volume: a density cut, not vessel segmentation | not suitable as reference |
| **lungmask**, **TotalSegmentator** (Apache-2.0) | none | segmentation only | lungmask: independent lung outline |

*Possible fault in Lung CT Analyzer:* its left functional volume adds the **right** emphysema volume (source, `getResultsFor`). Not reported to the authors; the lead may wish to.

## 5. ThoraxCheck against the field

| | ThoraxCheck | Commercial products | SlicerCIP |
|---|---|---|---|
| Regulatory clearance | **none; research only** | most have FDA clearance | none |
| Measurement rule | fully published, versioned | mostly not disclosed | source code open |
| Rule at −950 HU | below; "at or below" stored too | mostly "below" | below |
| Vessels removed | Methods C and D | not disclosed, or none stated | no |
| Airways removed | B, C, D | partly disclosed | in its own mask |
| Edge handling | fixed one-voxel trim (B, D); limits known | not disclosed | mask closing |
| Several region definitions side by side | **yes, A–D, with exact cause of each difference** | not found | no |
| Lobes, Perc15 | yes | most | lobes if labelled; Perc15 on the command line |
| Noise or kernel correction | **none** | some | none seen |
| Real DICOM input | **synthetic tests only** | yes | through 3D Slicer |
| PACS | **none** | yes | through 3D Slicer |
| Published comparison with other software | **none** | some | tools anonymous in L04 |
| Reader or patient-level validation | **none** | limited, varies | outside this review |

**Where we are useful:** openness, and showing how much the region definition changes the result. **Where we are behind:** real input, integration, validation and regulation. We do not claim that any single feature is new.

## 6. Consequences

- **Compare vendors with Method A first**, and show Method D beside it (`56` §5).
- The 5 % criterion comes from research software without documented full vessel exclusion. Applied to Method D it is a **different measurement**, which tends to give slightly higher values.
- Ask every vendor in writing: rule at −950, denominator, airway depth, vessels, edge handling, noise filter and version, research access and price.
- Obtain through a library: Wang 2015, [doi](https://doi.org/10.2214/AJR.14.13101), which may describe vessel exclusion in Pulmo 3D.

## 7. Sources

- FDA decisions: `https://api.fda.gov/device/510k.json?search=k_number:K213096` (change the number).
- [S1] Imbio LDA manual v5.1.0, [Philips document site](https://www.documents.philips.com/assets/Instruction%20for%20Use/20250508/cefba6b4c7e54e9b8961b2d7017aa266.pdf?feed=ifu_docs_feed)
- [S2] [K123540 summary](https://www.accessdata.fda.gov/cdrh_docs/pdf12/K123540.pdf)
- [S3] Imbio LDA manual v2.4.5, [vendor site](https://imbio-web-public.s3.us-east-1.amazonaws.com/Lung%20Density%20Analysis/Versions/2.4.5/EU/DES-7111_Imbio_CT_LDA_SW_Manual_EU.pdf)
- [S4] [K213096 summary](https://www.accessdata.fda.gov/cdrh_docs/pdf21/K213096.pdf), [K233753 summary](https://www.accessdata.fda.gov/cdrh_docs/pdf23/K233753.pdf)
- LungQ criteria: [K173821 summary](https://www.accessdata.fda.gov/cdrh_docs/pdf17/K173821.pdf); region: [doi](https://doi.org/10.1183/23120541.00492-2021)
- QIBA CT lung density profile, 2020-09-04: [PDF](https://qibawiki.rsna.org/images/a/a8/QIBA_CT_Lung_Density_Profile_090420-clean.pdf)
- [SlicerCIP](https://github.com/acil-bwh/SlicerCIP), [Chest Imaging Platform](https://github.com/acil-bwh/ChestImagingPlatform), [Lung CT Analyzer](https://github.com/Slicer/SlicerLungCTAnalyzer), [lungmask](https://github.com/JoHof/lungmask), [TotalSegmentator](https://github.com/wasserth/TotalSegmentator)
