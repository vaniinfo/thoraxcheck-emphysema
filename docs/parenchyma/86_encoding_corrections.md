# 86. Engineering note: two corrections to `81` and `82`

*2026-12-26. Tasks R01 and R02 (D50). Design, tests and recheck plan were committed before the recheck (`2f7cc14`). **No measurement, engine, decoder, viewer or limit changed.***

## 1. Answer

- **Our rule about unused DICOM bits was wrong.** The proposed check refused valid samples. The existing decoder was right. A corrected version 2 of the design exists; it is still not in force.
- **Our check of NIfTI scaling could not fail.** A correct recheck of the 21 file headers confirms the earlier statement: slope 1, intercept 0 in 21 of 21.
- All 21 scans stay refused. The origin of their high values is still not confirmed.

## 2. Unused DICOM bits (R01)

A CT sample often uses 12 of 16 bits. **The standard says a reader may assume nothing about the other bits**, not even that they are zero or repeat the sign ([DICOM PS3.5 2026e, 8.1.1](https://dicom.nema.org/medical/dicom/current/output/chtml/part05/chapter_8.html)).

| | Version 1 (`81`) | Version 2 |
|---|---|---|
| Unused bits not zero | refused (S4) | **ignored**, as the standard requires |
| Raw 16-bit cells and decoded samples | mixed up | two separate inputs; the wrong one is rejected |
| Decoded sample outside the range of Bits Stored | – | refused |
| Bits Allocated, Bits Stored, High Bit, sign | only partly checked | must be present, consistent and allowed for a CT Image: 16 allocated, 12–16 stored, High Bit = Bits Stored − 1 |
| Rescale Type missing | counted as HU for any CT | HU only if the image is ORIGINAL, not a LOCALIZER and not multi-energy; otherwise uncertain ([PS3.3 2026e, C.8.2.1](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_C.8.2.html)) |
| Overflow | refused | refused, tested on the calculated HU |

**Existing decoder:** `stored_to_hu` drops the unused bits. `81` called this a gap and `85` listed it as a fault. **Both statements are withdrawn.**

**Tests:** 67 passed (`tests/test_ct_encoding_v2.py`). The same 12-bit samples with four different patterns in the unused bits, signed and unsigned, give the same HU in version 2, in the existing decoder and through pydicom 3.0.2. Known answers around −950 HU, fractional slopes, 26 metadata faults, 10 unit cases, overflow, padding and non-finite values are included. Version 1 and its 46 tests are unchanged.

**Open, not guessed:** derived images without a unit; multi-energy images marked HU; Enhanced CT, which stores scaling per frame. The first two are "uncertain", the third is refused.

## 3. NIfTI scaling (R02)

NiBabel clears the scaling values in the header once a file is loaded; the applied values are kept elsewhere, in the array proxy ([NiBabel documentation](https://nipy.org/nibabel/nifti_images.html#data-scaling)). The audit in `82` read the cleared header. It would have reported "no extra scaling" for any 16-bit file.

**Shown with synthetic files** (17 tests, NiBabel 5.4.2): the old check saw "none" for every scaling, including slope 2 and 0.5. The existing HU conversion uses the applied values and was correct each time.

**Recheck of the 21 scans**, header bytes only, after the exclusion check was run again:

| Item | Scans |
|---|---:|
| Identity confirmed: file records 1 and 0, NiBabel applies 1 and 0 | **21** |
| Other scaling | 0 |
| Unknown | 0 |
| 16-bit integer; shape as in the conversion record | 21 |
| Voxels loaded | 0 |

This describes our converted files. It says nothing about the original DICOM encoding.

## 4. Same weakness elsewhere, not yet rechecked

- **`13` (native HU precision):** `scripts/parenchyma_hu_cast_audit.py` reads scaling from the loaded header in the same way. Its statement "no scaling" for **584 files is therefore untested**; the 16-bit storage is confirmed. Nothing suggests a different scaling: our converter saves 16-bit files, and a synthetic file saved this way records 1 and 0. These files go beyond the 21 scans approved for this round, so they were not opened.
- `scripts/parenchyma_exclusion_review.py` records scaling the same way for the scans of `25`. The HU values there are not affected, because the conversion uses the applied scaling.

## 5. What this does not show

- That the 21 scans are correctly encoded or usable.
- Anything about anatomy, lung masks or the 5 % value.
- That the proposed check may be used. It sorts scans for a person to review; it does not accept them.
