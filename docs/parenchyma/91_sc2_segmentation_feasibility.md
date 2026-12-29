# 91. SC2: which other lung segmentation programs can we run?

*2026-12-29. Task SC2-01 of the hand-off `62221ef`. Checked on this computer and in public sources. Used by the protocol `92`.*

## 1. Answer

| Program | State | Whole lung comparable? | Independent of our baseline? |
|---|---|---|---|
| **TotalSegmentator 2.18.0**, saved masks | baseline, not run again | yes (Method A) | – |
| **NV-Segment-CT** (VISTA3D) | **runnable**, installed since 2026-11-26 | yes, five lobe classes | **only in part.** Own network and weights. Its authors trained with the TotalSegmentator dataset and with labels made by TotalSegmentator |
| **LungMask R231** 0.2.22 | **runnable**, installed 2026-12-29 after the lead's approval (D58) | yes, right and left lung | **yes, as far as described.** Own network, own hospital scans, masks corrected by four readers. No use of TotalSegmentator is described |
| NV-Segment-CTMR | not installed, not requested | – | same family as NV-Segment-CT; weights for non-commercial research only |
| LungMask lobe model, fusion | not requested | for lobes | a separate comparator; not needed here |
| Chest Imaging Platform tools | **blocked** | unclear | probably. We have only its Python measuring source. We found no Windows program; a Docker image exists (1.72, about 2.8 GB), not downloaded |
| Commercial products | out of scope | – | – |

**Agreement between the baseline and NV-Segment-CT is weaker evidence** than agreement with LungMask, because the first two share training labels.

## 2. Exact versions

| | NV-Segment-CT | LungMask R231 |
|---|---|---|
| Source | Hugging Face `nvidia/NV-Segment-CT`, revision `afb51518…25c66a` | PyPI `lungmask` 0.2.22; weights from the official GitHub release v0.0, `unet_r231-d5d2fc3d.pth`, 124,340,403 bytes |
| Weights, SHA-256 | `120ed013…9f8f42` | `d5d2fc3d…cde69f` (starts with the code in the official file name) |
| Program licence | Apache-2.0 | Apache-2.0 |
| **Weights licence** | NVIDIA Open Model License | **not stated separately** by the authors; published in the same repository. Nothing is redistributed here |
| Training scans | 11,454 CT, public and in-house | 231 routine scans of one hospital department |
| CT-RATE in training? | not in the paper's table; in-house data are not listed scan by scan: **unknown** | not described; collected before CT-RATE was published |
| Helper packages | already installed | 10 packages; `fill-voids` and `fastremap` are LGPL-3.0. In their own folder; no existing environment was changed |

Full hashes: `configs/independent_segmentation_v1.json`.

Sources: [VISTA3D paper](https://arxiv.org/abs/2406.05285), [NV-Segment-CT card](https://huggingface.co/nvidia/NV-Segment-CT), [NV-Segment-CTMR card](https://huggingface.co/nvidia/NV-Segment-CTMR), [LungMask](https://github.com/JoHof/lungmask), [Hofmanninger 2020](https://doi.org/10.1186/s41747-020-00173-2), [Chest Imaging Platform](https://chestimagingplatform.org/segmentation.html). The training tables were read through an automatic page reader, not line by line by a person.

## 3. The regions are not defined in the same way

| | Baseline | NV-Segment-CT | LungMask R231 |
|---|---|---|---|
| Definition | five lobes | five lobes | right and left lung |
| Tumour, fluid, dense lung | not specified for these classes | not specified | **included on purpose** |
| Trachea | separate class | separate class | excluded |
| Vessels and bronchi inside the lung | inside | inside | not described; expected inside |
| Working grid | 1.5 mm | 1.5 mm | each slice reduced to 256 × 256 pixels |

A difference can therefore come from the definition and need not be an error. All three work on a coarser grid than the scan, so the edge is uncertain by about a millimetre.

## 4. What we already knew

NV-Segment-CT was compared with the baseline in November 2026 on **other** scans, and both were close to expert masks on ten COVID-19 scans. The warning limits in the protocol were written with this knowledge. None of the ten SC2 scans had been run with it.
