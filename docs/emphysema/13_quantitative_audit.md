# Quantitative methodology audit (EM2, 2026-12-21)

**Run:** `runs/EM2_audit_pilot11_v2_20261221_121742` (script `scripts/emphysema_audit.py`).
- **Scans:** the 11 EM1 pilot scans.
- **Method:** every check is recomputed from the files on disk and compared with the stored EM1 values.
- **Labels:** none used.
- **Earlier run:** `runs/EM2_audit_pilot11_20261221_120424` had no source comparison and a kernel-note parsing bug. It is kept, superseded.

## 1. Summary

| Check | Result (11 scans) | What it shows |
|---|---|---|
| HU file unchanged since QC | 11 PASS | CT sha256 equals the hash QC recorded after conversion |
| Header scaling | 11 PASS | no further slope / intercept on read: values on disk are HU |
| Air anchor | 11 PASS | median of air outside the body lies within −1050..−950 HU |
| Blood anchor | 11 PASS | aorta median 0..100 HU, non-contrast |
| **Source voxel-by-voxel** | **5 PASS (0 voxels differ), 6 NOT CHECKED** | case014, case077, case009, case034 and case038: the CT-RATE source (sha256 equal to the QC record, cached in calib400) converted again with `ctrate_fetch.convert` is identical to our file. The other 6 sources are not on disk; a re-download needs the lead's HF token |
| Mask grid | 11 PASS | lobe and airway masks have the CT shape and affine (difference ≤ 1e-3); no resampling |
| Mask anatomy | 10 PASS, 1 WARN | right lobes right of left lobes, upper lobes above lower lobes, RML anterior to RLL (world RAS). WARN = one scan with high lobe medians from its known poor inflation, not a mask fault |
| Airway exclusion | 2 PASS, 9 WARN | see section 2 |
| Extrapulmonary air | 11 PASS | 0 lung-mask voxels are air connected to outside the body |
| Lobar aggregation | 11 PASS | lobe valid voxels add up to the whole lung; whole-lung LAA = voxel-weighted lobe LAA, not the mean of lobe % |
| Whole-lung denominator | 11 PASS | denominator = valid voxels (eroded, airways removed); 3.6–9.1 % of the outline removed |
| Physical volume | 11 PASS | \|det(affine)\| = product of column lengths (no shear) = header zooms; mL recomputed equal |
| −1024 clipping | 11 PASS (counts) | values at exactly −1024 are below every threshold, so LAA and Perc15 do not depend on whether −1024 is a floor |
| Padding vs low HU | 11 PASS | no scan has a −1024 spike in the lung together with recorded padding replacement |
| Kernel identification | 10 PASS, 1 WARN | the QC note and the metadata name the same kernel and class. WARN = one scan: the old QC record has no note; the class comes from metadata ("YA", sharp, marked inferred). This is the case behind fix 2 |
| QIBA slice criterion | 11 FLAG | no pilot scan is known to have slices of 1.0 mm or less (1.5 mm inferred, or unknown). A flag, not an exclusion |
| Reproducible | 11 PASS | EM1 stored LAA-950 equals the recomputation |

## 2. Airway lumen exclusion: what the warning means

The check expected airway-mask voxels inside the lung outline to be lumen air, with a median below −900 HU. The observed medians were −680 to −909 HU:
- TotalSegmentator's `lung_airways` mask includes the wall and partial-volume voxels of small airways;
- the 1-voxel dilation adds more.

**The expectation was too strict. This is not a fault in the exclusion.**

Effect of the airway step on whole-lung LAA-950:
- **Small in absolute terms:** at most −0.13 points.
- **Large in relative terms for low-burden scans:**
  - in two scans about nine tenths of a value near 0.1 % is removed;
  - in a third, about a quarter of a value near 0.5 %.
- **One low-burden scan in detail (EM5):** the airway zone holds about eight times as many voxels below −950 HU as the valid region. Most of the darkest voxels in this scan sit in or next to the airway mask.
  - That is expected for airway lumen.
  - Whether any of them are emphysematous lucencies next to small airways is **not verifiable** without a reader's region marks.
- **The step is not changed.** It is the documented definition (same as E31 / E32). Both values are reported: `laa950_pct_without_exclusions`, and in EM5 the airway-zone count.

## 3. −1024 HU floor and padding

- **Clipped floor:** several scanners store values clipped at −1024, with nothing below. For example, case066_a_1 has 2.6 million lung voxels at exactly −1024 and case077_a_1 has 72,635.
  - LAA at every threshold from −970 to −910, and Perc15 (always above −1024 here), are unaffected.
  - The mean and SD are slightly biased. The literature also notes that clipping biases low-density measures (01b, E47).
- **Padding:** the fetch step sets only values ≤ −2000 HU (outside the reconstruction circle) to −1024.
  - A −1024 spike in the lung is a limit only if padding was replaced (rule `padding_in_lung`).
  - None of the pilot scans meets that.
- **Regression tests:** both pilot fixes (clipped floor ≠ padding; kernel from metadata when the QC note is missing) now have regression tests built on the recorded real values of case077_a_1 and case066_a_1 (`tests/test_emphysema_quant.py`).

## 4. QIBA applicability

- **Profile:** "QIBA Profile: Computed Tomography: Lung Densitometry", Stage 2 (Consensus), 2020-09-04. Verified in `05b_qiba_verification.md`.
- **Requirements:** reconstructed thickness "Shall set to 1.0 mm or less"; a smooth kernel (GE Standard, Siemens B31f / B34f, Philips B, Canon FC17); no intravenous or oral contrast; single collimation ≤ 1.0 mm and total collimation ≥ 16 mm (not checked by us).
- **Claims:** about change over time only. Claim 3 covers RA-950 change. No single-scan or diagnostic claim is made.
- **Our use:**
  - Scans outside the profile are **nonconformant with a standardised profile**, not unsuitable for exploratory research.
  - Each is measured, flagged (`thick_slices`, `thickness_unknown`, `sharp_kernel`) and stratified.
  - No scan is excluded for thickness.
  - Even conformant scans are used outside the profile's claims, because we report single-scan values.
- **Slice thickness:** CT-RATE has no SliceThickness field. Thickness is inferred from the series description where it is written ("Thorax 1,50 Br40" → 1.5 mm), and is otherwise unknown. The z spacing (0.75–1.5 mm) is recorded separately; spacing is not thickness.

## 5. Not audited

- Voxel-level HU for 6 of 11 scans (source not on disk).
- Segmentation accuracy against expert masks for lobes or airways. Earlier E25 / E26 compared segmenters on lungs only.
- Collimation.
- Inspiration level beyond the volume and median-HU limits.

## Update 2026-12-21 (Phase 3): source voxel check completed

After authorized download of the 6 missing sources (`<datasets>/ct_rate/em_followup`), the audit was re-run:
`runs/EM2_audit_pilot11_v3_sources_20261221_173110`. `hu_source_voxelwise` is now **PASS on 11 of 11** pilot scans.
For each, the source file's sha256 equals the QC record and the re-converted source equals the stored volume voxel for voxel.
Six more scans were checked. Previously 5 of 11 were checked and 6 were NOT_CHECKED.
