# 05b QIBA verification: which profile, which slice-thickness rule

Status: checked 2026-12-21 against the profile PDF and the QIBA wiki. This supports the 1.0 mm flag in `configs/emphysema_quant_v1.json` (`slice_thickness_max_mm: 1.0`).

## 1. Which document

| Item | Value | Source |
|---|---|---|
| Exact title | "QIBA Profile: Computed Tomography: Lung Densitometry" (title page) | PDF [Q1] |
| Wiki listing | "CT Lung Density 2020-09-04 (Contains Conformance Checklists, Appendix B)", shown with a second date, 2020-10-23 | [Q2] |
| Stage | **Stage 2: Consensus**. Not Stage 3 "Clinically Feasible" (formerly "Technically Confirmed"). No later stage is listed for lung density | [Q2] (read from page HTML) |
| File used | `QIBA_CT_Lung_Density_Profile_090420-clean.pdf`, 66 pages, sha256 `a28f3d910af2227f5914f7971dfc736e882eb69e437049ab4fac429c6c15e0d1` | [Q1] |
| Companion | "Protocols - Appendix E: CT Lung Density 2019-06-26" (xlsx, not read) | [Q2] |
| COPD/asthma profile | None in force. The archive page lists only superseded 2011 drafts ("COPD QIBA Profile 3/19/11 v0.2", "Lung Density QIBA Profile 8/24/11 v0.4 - (Iowa Version)", etc.) of the former COPD/Asthma committee, now the Lung Density Biomarker Committee | [Q3] |

The PDF itself does not print a stage or version number. The stage comes from the wiki listing.

## 2. Exact requirement text

Quoted from the PDF [Q1]. Some symbols (≤, ≥) were lost in our text extraction. Where that happened, the value is marked "symbol lost".

| Topic | Section | Exact text |
|---|---|---|
| **Reconstructed slice thickness** | 3.4.2 Protocol Design, row "Reconstructed Image Thickness", actor Physicist, DICOM Slice Thickness (0018,0050) | "Shall set to 1.0 mm or less." |
| Acquisition: single collimation | 3.4.2, "Nominal Tomographic Section Thickness" (Single Collimation Width 0018,9306) | "Shall set to Less than or equal to 1.0 mm using procedures in 4.1.3" |
| Acquisition: total collimation | 3.4.2, "Total Collimation Width" (0018,9307) | "Shall set to Greater than or equal to 16 mm." |
| Scan duration | 3.4.2 | "Shall set parameter values that will cover an axial field of view of 35 cm in 10 seconds or less." |
| Through-plane resolution | 3.4.2 | "…achieves a slice sensitivity profile with FWHM [symbol lost] 1.0 mm…" |
| Image QA check | 3.8.2, "Spatial resolution" | "Shall confirm the image headers (Single Slice Collimation (0018,9306) and Slice Thickness (0018,0050)) indicate the acquired and reconstructed resolutions [symbol lost] 1 mm" |
| **Kernel** | 4.1.3 (assessment procedure) | "…matched to an appropriately smooth modulation transfer function (MTF) such as the GE Standard…, Siemens B31f or B34f, Philips B, and Cannon [sic] FC17 kernels." 3.4.2 also requires "a minimum edge enhancement of 3%" and voxel-noise SD of [symbol lost] 20 HU in phantom materials |
| **Contrast** | 3.5.2 Subject Handling | "Shall NOT use intravenous contrast." "Shall NOT use oral contrast." 3.8.2: "Shall confirm the absence of IV contrast" |
| Dose | 3.4.1 (discussion, not a "Shall") | "strongly recommended that the CTDIvol be targeted to 3 mGy for an average sized patient (i.e. 75 kg)" |

**Verdict on our rule:** `slice thickness <= 1.0 mm` **matches** the profile's reconstructed-thickness requirement exactly. No correction is needed.
The profile also requires **single collimation ≤ 1.0 mm** and total collimation ≥ 16 mm. Our QC checks reconstructed thickness only. CT-RATE metadata would be needed for the collimation checks. Not checked here.

## 3. What the profile claims

Exact claims (Section 2) [Q1]:

1. "With lung volume adjustment (VA), a decrease in Perc15 of at least 11 HU is required for detection of an increase in the extent of emphysema, with 95% confidence."
2. "Without VA, a decrease in Perc15 of at least 18 HU indicates an increase in the extent of emphysema, with 95% confidence."
3. "Without VA, an increase in RA-950* of at least 3.7% indicates an increase in the extent of emphysema, with 95% confidence." Footnote: in some scanners "truncation at -1024 HU biases RA-950 values that are near zero".

- **LAA-950:** yes, the profile covers it, as RA-950 (relative area below -950 HU). The only claim is about **longitudinal change** (Claim 3). It gives **no** cut-off for presence, severity or diagnosis.
- **Cross-sectional use:** explicitly not covered. Open Issue 5: "No, there is not sufficient data at the present time to support a cross-sectional claim. Both current claims are longitudinal."
- **Scope:** whole lung only ("Whole lung at present. Regional measures may be introduced in later versions"). Same site, protocol and scanner make/model. The claims rest on histograms "after segmentation of the thoracic cavity and removal of blood vessels and airways".
- Minor inconsistency in the source: the discussion says "-18 and +18 HU in Claim 1", while Claim 1 states 11 HU and Claim 2 states 18 HU.

## 4. "Non-conformant" is not the same as "unsuitable for research"

- The profile states its own limit: "this document only states requirements to achieve the claim, not 'requirements for standard of care.'" Its requirements define the conditions under which **its longitudinal claims** hold.
- A scan with 1.5 mm or 2 mm slices, a sharp kernel or contrast is **non-conformant**. That means the QIBA repeatability numbers cannot be assumed for it. It does **not** mean the scan cannot be measured or used in research.
- Our cross-sectional, single-time-point use of LAA-950 is **outside the profile's claims even for conformant scans**. So QIBA conformance is a quality flag, not a validity guarantee.
- Suggested wording for outputs: "Acquisition does not conform to the QIBA CT Lung Densitometry profile (Stage 2 Consensus, 2020-09-04): reconstructed slice thickness > 1.0 mm. LAA-950 is reported for research with this limitation; QIBA performance claims do not apply."

## 5. Related, outside QIBA

The Fleischner 2015 COPD statement (Lynch et al.) Table 1 "CT Techniques Used for Visual and Quantitative Evaluation of COPD" gives "Reconstruction section thickness (mm) 0.625–1", "Acquisition collimation (mm) ≤1" and "Reconstruction algorithms: Smooth and sharp". This was read from the table image [F1]. It is consistent with the 1.0 mm limit.

## Sources

- [Q1] QIBA Profile: Computed Tomography: Lung Densitometry, file dated 2020-09-04: https://qibawiki.rsna.org/images/a/a8/QIBA_CT_Lung_Density_Profile_090420-clean.pdf
- [Q2] QIBA wiki, Profiles page (Stage 2: Consensus listing): https://qibawiki.rsna.org/index.php/Profiles
- [Q3] QIBA wiki, Archive - Lung Density: https://qibawiki.rsna.org/index.php/Archive_-_Lung_Density
- [F1] Lynch DA et al., Radiology 2015;277(1):192-205, PMC4613878, Table 1: https://pmc.ncbi.nlm.nih.gov/articles/PMC4613878/
