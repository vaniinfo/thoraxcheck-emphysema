# 53. Where the software comes from

*2026-12-26. Checked against the source code, `pyproject.toml` and `THIRD_PARTY.md`. For the clinical lead and collaborators. A technical summary, not legal advice.*

## 1. Short answer for clinicians

ThoraxCheck is **our own application code built on established, mostly open-source components**. We wrote the measurement engine, the clinical viewer and the analysis programs. We did not invent the measurements, and we did not train any AI model. **It was not developed entirely from scratch.** The code was written with an AI coding assistant.

## 2. Component by component

| Component | Ours | Reused |
|---|---|---|
| **Clinical viewer** (v1.15) | page, display, overlays, region tables, region-of-interest tool, export (`build_parenchyma_viewer.py`, `parenchyma_viewer_assets_v1_15.py`) | no viewer library. Uses standard browser functions (2D canvas, built-in decompression). Python: numpy, nibabel, scipy |
| **Blinded physician viewer** | questions, blinding rules, page builder (`build_blinded_viewer_v2s1.py`) | image display by **NiiVue 0.69.0** (BSD-2-Clause), placed inside each page |
| **QCT engine 1.0.0** | code, Methods A–D, checks, output format | numpy and scipy operations. **LAA-950, Perc15 and the density mask are published methods** (E09–E11) |
| **DICOM loader** | checks, refusals, geometry, HU conversion | file reading and decompression by **pydicom** (MIT) |
| **Lung and lobe masks** | choice, quality checks | **TotalSegmentator 2.18.0**, task `total` (pretrained) |
| **Airway and vessel masks** | how they are combined | **TotalSegmentator**, task `lung_vessels` (pretrained) |
| **Second segmentation model** | comparison scripts | **NV-Segment-CT / VISTA3D** (pretrained) |
| **Vision-language models** | prompts, scoring, analysis | **CT-CLIP, COLIPRI, MedGemma 1.5, NV-Reason-CT** (pretrained) |
| **CT-CLIP scripts** | rewritten and shortened | **adapted from CT-CLIP** in four files, marked in each file |
| **Analysis framework** | protocols, statistics scripts, reports, tests | numpy, scipy, pandas, matplotlib, scikit-image |

"No viewer library" means none was found in the source of the clinical viewer: no external script, library name or licence text. A search cannot prove authorship line by line.

## 3. What is our contribution

- Four defined measurement regions, with an exact account of how much each exclusion changes the result.
- A versioned engine that reproduces its own earlier results exactly.
- A viewer that shows what was counted and what was removed.
- Refusal of unsuitable input instead of silent processing.
- Paired experiments on reconstruction kernels with segmentation controls.

These are engineering and study-design contributions. **We make no claim that they are the first of their kind.**

## 4. Licences and limits

| Item | Terms | Effect |
|---|---|---|
| numpy, scipy, nibabel, pydicom, scikit-image, pandas, SimpleITK, pillow, matplotlib | BSD, MIT, Apache and similar | research and commercial use allowed with notices |
| NiiVue | BSD-2-Clause | the same |
| TotalSegmentator `total`, `lung_vessels` | listed by its authors as openly available for any usage, Apache-2.0 (read 2026-12-26) | allowed. Its authors state it is not a medical device and not intended for clinical usage. Licence terms of the training data: not checked |
| TotalSegmentator `heartchambers_highres` | separate licence | not used |
| **CT-CLIP code, weights, CT-RATE data** | **CC BY-NC-SA 4.0**; data may not be redistributed | **non-commercial only.** Viewer pages with CT-RATE images may not be passed on |
| MedGemma, NV-Reason-CT, NV-Segment-CT | own model terms | review before any use beyond this research |
| Our own code | **no licence chosen yet** (O-4) | others have no clear permission to reuse it |

**Correction:** `29` item A3 called `lung_vessels` non-commercial. The authors' current list does not support that.

**For a product or PACS tool:** the measurement line (viewer, engine, loader, TotalSegmentator) does not depend on CT-CLIP or CT-RATE. It can be kept apart from the non-commercial parts. That separation needs a formal licence review before any commercial step.
