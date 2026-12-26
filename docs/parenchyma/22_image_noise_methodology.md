# 22. Image noise, reconstruction kernel and display: what affects the image and what affects the measurement

*2026-12-25, Phase 3 (brief part B). Source of the numbers: `runs/PV3_viewer_quality_20261225_134512/quality.json` and doc `19`. Nothing here was re-measured.*

## 1. Why this note exists

The PQ-21 page looked grainy. Doc `19` found two causes: the source scan is noisy, and viewer v1.10 enlarged it without smoothing. This note separates five things that are easy to confuse. Only the first two can change a measurement.

| # | Effect | Where it acts | Changes the CT values? | Changes LAA-950 or any measurement? |
|---|---|---|---|---|
| 1 | **Acquisition noise** (dose: tube current, CTDIvol; patient size) | The scanner data | Yes: it is in the stored HU | **Can.** Noise spreads the HU histogram. In a lung whose HU sit near −950, more voxels fall below −950 by chance |
| 2 | **Reconstruction kernel and grid** (sharp vs soft kernel; pixel size; slice spacing; iterative or filtered back-projection) | The reconstruction | Yes: it is in the stored HU | **Can.** Sharp kernels raise image noise and LAA-950. Earlier project data: Cohort B, about +9 points for sharp kernels |
| 3 | **Display interpolation** (nearest-neighbour vs smoothed enlargement) | The screen only | No | **No.** Measurements are computed from native HU, never from the drawn image |
| 4 | **Display-only slab averaging** (2.5 / 3 / 5 mm mean of adjacent native images) | The screen only | No | **No.** The slab is a view. The page's numbers come from the native voxels |
| 5 | Window level / width | The screen only | No | No |

**Display smoothing and slab averaging do not correct the measurements.** They make the image easier to look at. The measured LAA-950 of a noisy scan is the same whatever the display shows. If acquisition noise raises a scan's LAA-950, no display setting removes that effect.

## 2. Observed in the three demonstration scans (descriptive)

Noise was estimated as the SD of native HU in the aorta, eroded by 2 voxels (blood). Real variation in the blood adds to it, so these are **upper bounds** on noise.

| Scan | Scanner, kernel | Pixel, head-foot spacing | CTDIvol, tube current | Aorta SD, HU: native / 2.5 mm / 5 mm slab | Grey levels per SD (lung window) |
|---|---|---|---|---|---|
| *3 individual-scan row(s) withheld (D5)*. Native aorta SD ranged from about 20 to about 115 HU |

What these numbers show:
- PQ-21 combines a low dose, a sharp kernel and very small pixels. All three raise per-voxel noise.
- Slab averaging lowers the displayed noise less than independent noise would predict (2 images: 113.7 → 88.5, not → 80; 3 images: → 75.0, not → 66). Adjacent reconstructed images are correlated, and the aorta contains real variation. This is a description, not a noise model.
- A slab cannot help PQ-71 at 2.5 or 3 mm: its images are 3 mm apart, so there is nothing to average. The page says so.

## 3. What the comparison is not

- **PQ-21 vs PQ-05 is not a controlled comparison of kernels.** The scans differ in scanner, manufacturer, dose, patient, pixel size, slice spacing and kernel at the same time. The difference in noise cannot be attributed to the kernel alone.
- The aorta SD is a noise indicator, not a validated noise measurement. No phantom was used.
- No statement is made about how much acquisition noise changes LAA-950 in PQ-21 or any other scan. That would need repeated scans of the same patient, or a phantom, which this project does not have.

## 4. How acquisition noise can affect LAA-950 (mechanism, not a finding)

- LAA-950 counts voxels below −950 HU. Noise widens the HU distribution around the true lung density.
- For a lung with mean density around −850 to −880 HU, a wider distribution puts more voxels below −950. LAA-950 rises with noise even if the tissue is unchanged.
- Sharp kernels and thin slices increase per-voxel noise. Low dose increases it too.
- Published QCT practice handles this by protocol standardisation (fixed soft kernel, dose, slice thickness), by kernel conversion or noise-reduction methods validated for that purpose, or by stratification. **None of these is implemented here, and the display slab is not one of them.** Averaging the HU before measuring would be a different measurement method. It would need its own validation and would not be comparable with LAA-950 on native images.

## 5. Consequences for the project

1. **Measurements:** unchanged. The engine (`23`) measures native HU on the native grid. No smoothing, slab or resampling is applied before measuring.
2. **Display:** v1.12 opens the clinical demonstration on a 2.5 mm mean slab with smoothing, and the QC pages on native images with smoothing (`20`). The active display is labelled on the image as display-only.
3. **Interpretation:** a scan with high noise (low dose, sharp kernel, thin slices) may show a higher LAA-950 than the same lung scanned with a soft kernel and normal dose. Kernel and LAA-950 level are already confounded in this sample (`10` §2).
4. **Institutional research outputs must keep the acquisition metadata** with every measurement: manufacturer and model, convolution kernel, reconstruction method (iterative or not) if recorded, slice thickness and spacing, pixel size, tube voltage, tube current or exposure, CTDIvol, and reconstruction diameter. The DICOM loader (`24`) keeps these tags without identifiers. The QCT engine records the scan geometry. A study analysis must be able to stratify or adjust by kernel and dose.
5. **Not done:** no noise correction, no kernel harmonisation, no noise-matched comparison. Any of these would be a new, separately validated method.

## 6. Addendum 2026-12-25: acquisition metadata and no correction factors

The institutional data requirements now ask for every acquisition factor listed in `04`:
- kernel;
- slice thickness and spacing;
- pixel spacing;
- CTDIvol and other dose fields;
- contrast;
- inspiratory status;
- scanner;
- reconstruction algorithm;
- paired soft / sharp reconstructions.

These factors are recorded with each result, and results are reported by them.

**Display smoothing does not correct acquisition-related measurement variability.** The viewer's smoothing and display slabs change only what is drawn (`20`). LAA-950 is always computed from the stored native HU, so a noisy sharp-kernel scan keeps its noise-related LAA-950 whatever the display shows.

**No acquisition correction factors** (kernel conversion, noise or dose adjustment, density correction) are applied. Any such method would be separate work, validated on its own before use (`30` Q-P3-8). Where paired soft and sharp reconstructions exist, they let the kernel effect be described on the same patient. They do not justify a correction.
