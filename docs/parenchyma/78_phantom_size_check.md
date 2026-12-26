# 78. Physical size check with one public phantom

*2026-12-26. Approved as P06 (D44). Test plan and limits were committed before any object was measured (`649c890`, `configs/phantom_size_check_v1.json`).*

> **Amendment of 2026-12-26 (Q05, D49). The results are unchanged.**
> - Agreement of the three readers shows consistent decoding and calculation *for one measuring rule*. It does not show that physical sizes are right.
> - **Physical-size accuracy is not established across the objects:** two large and two small objects were outside their limits.
> - The explanation by our measuring rule (section 4) is not verified. "Not the likely cause" in section 1 is a judgement; the result neither shows nor excludes a loader fault.
> - The failures stand. No tuning and no repeat.

## 1. Answer

**The check was passed only in part: 3 of 5 limits.** The scale of the images is plausible: the eight large objects have a median volume error of −1.5 %. Two large and two small objects were outside their limits. Nothing was changed afterwards to improve this.

The DICOM reading itself is not the likely cause: three independent readers gave the same counts and volumes for every object, and a wrong scale would shift all objects together.

## 2. Data

| Item | Value |
|---|---|
| Collection | Lung Phantom, The Cancer Imaging Archive ([doi](https://doi.org/10.7937/k9/tcia.2015.08a1ixoo)), CC BY 3.0 |
| Series | 1 series, 237 images, 127.5 MB; GE, LUNG kernel, 1.25 mm |
| Reference | "True Volume" of 12 objects, from a sheet published with QIN-LungCT-Seg ([doi](https://doi.org/10.7937/K9/TCIA.2015.1BUVFJR7)), CC BY 3.0 |
| How the reference was obtained | **not stated in the sheet.** Values look rounded to 10 µL |

Licence, terms and reference volumes were confirmed before the download. The files are outside Git.

**Loader:** the series was accepted without a warning. It is a GE series whose −2000 padding is correctly named in the header. The two refused GE series (`68`) stay refused.

## 3. Result

| Limit set in advance | Result | |
|---|---|---|
| P1 All 12 objects found | 12 of 12 | pass |
| P2 Large objects: median error within ±5 % | −1.5 % | pass |
| P3 Each large object within ±10.4 % | 6 of 8; the others +40.3 and +51.8 % | **fail** |
| P4 Each small object within ±20 % | 2 of 4; the others −41.8 and −26.6 % | **fail** |
| P5 Three readers agree | identical | pass |

Left and right were correct for all 12.

## 4. Possible reasons, not tested

- **Two large objects too big:** a neighbouring wall or structure may have been counted with the object.
- **Small objects too small:** the step that cuts off attached vessels (2 mm) may also remove parts of small, faint objects. Without that step the four errors were −10.2, −9.0, +5.2 and +11.2 %. This was reported in advance as a side result; it does not replace the failed limit.

Both would be faults of our simple measuring rule for this test, not of the emphysema engine, which does not use it.

## 5. What this does not show

- No statement about emphysema, HU accuracy or lung segmentation.
- A scale error below about 5 % would not be noticed.
- One scanner, one series.

**Next, if wanted:** a version 2 with a better way to separate the objects needs a new plan on a different series. Repeating it on this one would be tuning.
