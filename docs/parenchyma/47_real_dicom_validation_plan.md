# 47. Real-DICOM validation: recommended set and plan

*2026-12-26. **Approved and carried out the same day: results in `61`.** The text below is the plan as written before the download. It replaces the 15-series set of `36` §3 and keeps that document's protocol (V1–V9) and reference readers.*

**Source of the facts below:** the public text catalogue of NCI Imaging Data Commons (IDC), release v26, queried on 2026-12-26. The catalogue gives storage format, kernel, thickness, spacing and geometry flags for each series. It does **not** give rescale slope, intercept or padding values. Those are known only after a download.

## 1. Recommended set: 20 series, 15 studies, 3,215 files, about 1.6 GB

Exact series identifiers are kept locally in `local/dicom_plan/selection_v1.json` (dataset identifiers do not enter Git).

### Must load correctly

| # | Collection | Scanner | Kernel | Thickness / spacing, mm | Stored as | MB | Purpose |
|---|---|---|---|---|---|---:|---|
| V01 | Lung-PET-CT-Dx | Siemens Biograph 64 | B31f (soft) | 1.0 / 0.7 | unsigned | 186 | overlapping slices: spacing must not be taken from thickness |
| V02 | same study | same | B70f (sharp) | 1.0 / 0.7 | unsigned | 186 | same grid as V01: kernel pair; series selection |
| V03 | Lung-PET-CT-Dx | Philips iCT 256 | B | 1.0 / 1.0 | unsigned | 158 | thin Philips |
| V04 | same study | same | YB (lung) | 1.0 / 1.0 | unsigned | 158 | iterative reconstruction, same grid as V03 |
| V05 | same study | same | YB (lung) | 5.0 / 5.0 | unsigned | 32 | thick slices of the same scan |
| V06 | RIDER Lung CT | GE LightSpeed16 | LUNG | 1.25 / 1.25 | **signed** | 114 | signed pixels; GE padding expected |
| V07 | same study | same | STANDARD | 5.0 / 5.0 | **signed** | 43 | second kernel, thickness and field of view |
| V08 | same study | same | localizer | – | signed | 3 | must be skipped, never measured |
| V09 | QIN LUNG CT | GE LightSpeed VCT | STANDARD | 2.5 / 2.0 | **unsigned** GE | 90 | unusual for GE; implicit VR |
| V10 | QIN LUNG CT | Toshiba Aquilion | FC13 | 5.0 / 5.0 | unsigned | 40 | fourth vendor |
| V11 | CPTAC-LSCC | Philips Ingenuity | C | 3.0 / 3.0 | unsigned, **big-endian** | 58 | byte order |
| V12 | Phantom FDA | Siemens Definition | B40f | 1.5 / 1.5 | unsigned | 101 | known sphere sizes (layout 3: 5–40 mm) |
| V13 | Phantom FDA | Philips Mx8000 IDT 16 | B | 1.5 / 0.7 | unsigned | 227 | known sphere sizes (layout 2: 5–10 mm) |

### Must be refused, with a clear reason

| # | Collection | What is wrong | MB | Expected today |
|---|---|---|---:|---|
| V14 | NLST, Philips | lossless JPEG | 25 | refused: no local decoder. After a decoder is approved, it must load exactly |
| V15 | NLST, GE | lossy JPEG | 11 | refused: lossy data must never be measured |
| V16 | QIN LUNG CT, Siemens | uneven slice spacing | 33 | refused |
| V17 | QIN LUNG CT, Siemens | several images at one position | 46 | refused, or identical copies dropped and reported |
| V18 | TCGA-LUAD, GE | gantry tilt 10° | 9 | refused |
| V19 | CPTAC-LUAD, GE | 10 mm MIP series, not original CT | 18 | refused as a projection (since the correction in section 3) |
| V20 | NLST, GE | mixes signed and unsigned files | 60 | refused |

V01 with V02, V03–V05, and V06–V08 are also loaded as whole folders. The loader must then report several candidates and choose none.

**If a smaller first step is preferred:** V05, V07, V08, V10, V11 and V14–V20 cover most of the checks in about 380 MB. They leave out thin slices, unsigned GE and the phantoms.

## 2. Licence and access

| Collection | Licence per series (IDC) | Reference |
|---|---|---|
| Lung-PET-CT-Dx | CC BY 4.0 | doi 10.7937/tcia.2020.nnc2-0461 |
| RIDER Lung CT | CC BY 4.0 | doi 10.7937/k9/tcia.2015.u1x8a5nr |
| QIN LUNG CT | CC BY 3.0 | doi 10.7937/k9/tcia.2015.npgzyzbz |
| CPTAC-LSCC / CPTAC-LUAD | CC BY 4.0 | doi 10.7937/k9/tcia.2018.6emub5l2 / …pat12tbs |
| Phantom FDA | CC BY 4.0 | doi 10.7937/k9/tcia.2015.orbjkmux |
| NLST | CC BY 4.0 | doi 10.7937/tcia.hmq8-j677 |
| TCGA-LUAD | CC BY 3.0 | doi 10.7937/k9/tcia.2016.jgnihep5 |

- **Access:** public IDC storage, no registration or login (`36` §2). Attribution and dataset citations are required.
- **Licence conflict:** an older TCIA service still labels Phantom FDA CC BY-NC 3.0, while the TCIA page and IDC say CC BY 4.0. Both allow this non-commercial use.
- **LIDC-IDRI is not used**, because it is paused in this project. The set also avoids non-commercial licences.
- NLST is used only as a file-format test. It is not independent data for COLIPRI or NV-Reason-CT.
- **Storage:** `<datasets>/idc_dicom_validation/`, outside the repository, with size, source, licence and file hashes recorded.

## 3. What the loader supports

| Format | Today |
|---|---|
| Single-frame CT, uncompressed little-endian, signed or unsigned, slope and intercept per slice | supported; synthetic tests only |
| Big-endian; deflated; RLE; JPEG 2000 lossless | decoder available locally; not tested |
| Lossless JPEG and JPEG-LS | refused: decoder not installed |
| Lossy compression; MONOCHROME1; colour; rescale type other than HU | refused |
| **Enhanced (multi-frame) CT** | refused. IDC has only 4 such CT series, each over 900 MB, so refusal stays a synthetic test |
| Missing, uneven or conflicting slices; tilted or oblique series; mixed geometry | refused |
| Localizers, PET and other modalities | skipped and listed |

**Two gaps, found by reading the code and confirmed on synthetic files (2026-12-26).** **Both were corrected on 2026-12-26 with 14 new synthetic tests; not yet tried on real files.** The text below describes the earlier behaviour and the proposal.

   *As built:* MIP, MinIP, average, MPR, reformatted and volume-rendered image types are refused. "Derived" alone, or such words only in a description, give a warning. The padding tag is read from every file. If some files lack it and the others agree, the common value is used and the number of files is reported; if the others disagree, the series is refused.

1. **Projection and reformatted series are accepted.** Files marked MIP, MinIP or AVERAGE load as ordinary CT. Their HU are not the original values, so LAA-950 would be wrong without a warning. The catalogue lists 1,893 MIP series in 36 collections, so this is a realistic case.
   - *Proposed:* refuse image types MIP, MinIP, AVERAGE and REFORMATTED. Allow other derived images with a warning, because GE marks ordinary thin reconstructions, including V06, as derived.
2. **The padding tag is read from the first file only.** If that file has no tag but others do, padding of −2000 stays in the volume. The "untagged padding" warning appears only when it exceeds 5 % of voxels.
   - *Proposed:* read the tag for every slice, and report when slices differ.

Also to watch: slice positions rounded to 0.1 mm are refused as uneven at 0.625 mm spacing. This is safe, but it may exclude usable scans.

## 4. Order of work

1. Approve the set. (The two loader corrections are done.)
2. Decide on a local lossless-JPEG decoder (a new package). Without it, V14 tests refusal only.
3. Download only the listed series.
4. **Read the headers first** and tabulate slope, intercept, padding, orientation and storage format. Write the expected result for each series **before** running the loader.
5. Run V1–V9 of `36` §5 against SimpleITK/GDCM and DCMTK. Report every disagreement; do not adjust the expectation afterwards.
6. For V12 and V13, also compare sphere diameters with the stated sizes. Pass: within one voxel in each direction, for spheres of 10 mm or more.

**Coverage of rescaling and padding.** If no series has a slope other than 1, or none has a padding tag, that is reported and the synthetic tests remain the only evidence.

**What this will show:** that the loader reads these files as independent readers do. It will not show that HU are calibrated, that measurements agree between scanners, or that an institution's PACS export will work.
