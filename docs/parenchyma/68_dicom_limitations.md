# 68. DICOM limitations: GE padding, phantoms, and a second independent reader

**Added on 2026-12-26: the Lung Phantom of section 4 was downloaded with approval and measured; see `78`. The text below is unchanged.**

*2026-12-26. Follows `61` §9. Public scans already on disk; **no image was downloaded.** The two GE series stay blocked and the loader was not changed.*

## 1. Answer

- **GE padding is understood, but remains refused.** The scanner filled the area outside the scanned circle with −2000, while the header names another value (32767).
- **A second independent reader, DCMTK, agrees with our loader on every voxel** of all 11 loaded series.
- **One small public phantom looks suitable** for the missing physical-size check. It needs approval to download.

## 2. GE padding (V06, V07)

| | V06 | V07 |
|---|---|---|
| Scanner, kernel | LightSpeed16, LUNG | LightSpeed16, STANDARD |
| Image field / scan field | 380 / 500 mm | 500 / 500 mm |
| Padding value named in the header | 32767 | 32767 |
| Voxels with that value | **0** | **0** |
| Fill value found (stored) | −2000, which becomes −3024 HU | −2000, which becomes −3024 HU |
| Header tag "smallest pixel value" | −2000 | −2000 |
| Share of all voxels | 21.3 % | 29.6 % |
| Other voxels below −1024 HU | 0 | 0 |
| Same pattern in every slice | 217 of 217 | 81 of 81 |

**Where the fill lies**
- **V06:** only outside the round image field. No filled voxel lies inside it.
- **V07:** also inside, because this image is off-centre and reaches beyond the 500 mm scan field. A 500 mm circle centred on the scanner axis (patient x = y = 0), together with the image circle, explains the pattern: 525 of about 77,500 filled pixels per slice differ, all at the rounded edge.
- So the fill is a fixed geometric border, not air in the patient.

**What the vendor documents say.** The GE conformance statements found (Revolution CT, Revolution ACT) list the padding tag as "sent". In the parts we could read, no value and no −2000 rule is given. The statement for the LightSpeed16 itself was not found. **We therefore have no vendor confirmation.**

**Why it stays blocked.** Two series from one scanner in one collection are not enough for a general rule. A rule based on the value alone could also hide a real error in the HU scale.

**If the lead later wants an option, all of these should hold** (proposal, not implemented):
1. the user names the value; nothing is detected automatically;
2. the value is far outside the CT range (below −1024 HU);
3. every voxel with this value lies outside the image circle or the scan circle, within one pixel;
4. the pattern is the same in every slice;
5. no measured lung voxel touches it;
6. the report and the CSV state the option, the value and the voxel count.

**V09** (padding value 0, equal to −1024 HU) loads as before, with its warning.

## 3. Second independent reader: DCMTK

`scripts/dicom_dcmtk_check.py`, local run `DV2_dcmtk_check_20261226`. DCMTK decoded headers and pixels; position, order and HU were then calculated apart from the loader.

| | Result |
|---|---|
| Series | 11 of 11 loaded series |
| Slices / voxels | 2,134 / 559,415,296 |
| Voxels with a different HU value | **0** |
| Largest difference of a corner position | below 10⁻¹¹ mm |
| Formats covered | little-endian explicit and implicit, big-endian, lossless JPEG |

**Shared parts**

| Reader | Header | Lossless JPEG (V14) |
|---|---|---|
| Our loader | pydicom | GDCM |
| SimpleITK (`61`) | GDCM | GDCM: **same decoder as our loader** |
| Own reference reader (`61`) | own | own |
| **DCMTK (new)** | own | own copy of the IJG library. GDCM also contains an IJG-based codec, so **a common ancestor is likely** |

The DCMTK programs came with 3D Slicer. The comparison script was written by the same team as the loader. The refused series were not repeated with DCMTK.

This updates `61` §3, which says that DCMTK was not installed. That was correct when written.

## 4. Public phantoms for a check of physical size

The FDA phantom was refused because every slice has another Frame of Reference (`61` §5). Candidates, from public catalogue text only:

| Collection | Content | Known dimensions | Geometry in the catalogue | Size, licence | Assessment |
|---|---|---|---|---|---|
| **Lung Phantom** ([doi](https://doi.org/10.7937/k9/tcia.2015.08a1ixoo)) | 1 series, 237 slices, GE LightSpeed VCT, LUNG kernel, 1.25 mm | 12 lesions, effective diameter 10 or 20 mm; −630, −10, +100 HU | regular, no tilt | 127.5 MB, CC BY 3.0 | **first choice** |
| QIBA CT-1C | 213 series; Philips and Toshiba among them; 1 mm | QIBA phantom; **reference volumes not found in the catalogue** | 211 of 213 regular | about 170 MB per 1 mm series, CC BY 3.0 | second, if reference volumes are found |
| Phantom FDA ([doi](https://doi.org/10.7937/k9/tcia.2015.orbjkmux)) | 4,433 series | **best documented:** volume from weight and density for each nodule | catalogue says 4,430 regular, but our two were refused | 782 GB in total, CC BY 4.0 | reference values useful; headers unsuitable so far |
| Multicentre phantoms ([doi](https://doi.org/10.1002/mp.13385)) | COPDGene II lung phantom, Catphan 700, abdominal phantom; about 64 scans | outer size of the lung phantom, 15 × 25 cm; insert sizes not given | not known | CC BY (version unclear) | better for **HU accuracy** of lung foam than for size |

**Open risks**
- The catalogue does **not** show the Frame of Reference. "Regular" there does not prove that our loader will accept a series; the FDA phantom is the example.
- Lung Phantom is a GE series with signed pixels and may have the same padding fault as V06. The loader would then read it with a warning, and the engine would refuse it. Sphere volume could still be checked with the loader alone.
- "Effective diameter" describes lesions of several shapes. Exact volumes must be found before use. Without them the check is only approximate.

## 5. Still open

JPEG-LS, JPEG 2000, RLE and deflated files, other orientations and institutional exports remain untested (`61` §9).

## 6. Sources

GE conformance: [Revolution CT](https://www.gehealthcare.com/content/dam/gehc/sitecore-migrated-assets/widen/2018/01/25/0204/gehealthcarecom/migrated/2018/02/19/0840/perability-dicom-computed-tomography-gehc-dicom-conformance_revolution_doc1552197_rev1_pdf.pdf) · [Revolution ACT](https://www.gehealthcare.com/content/dam/gehc/sitecore-migrated-assets/documents/us-global/products/interoperability/dicom/computed-tomography/gehc-dicom-conformance_revolutionact-17bw35-13_doc1959285_rev3.pdf) (search excerpts only)
Phantoms: [Lung Phantom](https://wiki.cancerimagingarchive.net/display/Public/Lung+Phantom) · [Phantom FDA](https://wiki.cancerimagingarchive.net/display/Public/Phantom+FDA) · [multicentre phantoms](https://pmc.ncbi.nlm.nih.gov/articles/PMC6849778/) · Imaging Data Commons catalogue, queried 2026-12-26
