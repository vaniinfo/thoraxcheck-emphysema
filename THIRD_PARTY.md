# Code ownership and third-party licence inventory

*2026-12-25, made during the extraction (decision D7). Since 2026-12-26 the repository may be public (D19); no general licence is granted. Sources:*
- *the lung_ct model / dataset register `docs/emphysema/02b_model_dataset_register.csv` (licences as recorded there; re-check before any distribution);*
- *installed package metadata (read with `importlib.metadata` from the lung_ct core and model environments on 2026-12-25).*

## 1. Code in this repository

| Item | Finding | Open point |
|---|---|---|
| 197 Python files copied from lung_ct (scripts, `src/lung_ct`, tests) | written in the lung_ct project. No file carries a third-party copyright line, licence header or "adapted from / copied from / ported from" note (search of all copied `.py` files; the 6 hits refer to the project's own runs or scripts) | The absence of a marker is not proof of authorship. CT-CLIP parts: reviewed, see section 5. Still to review: the browser test harness (`scripts/test_canvas_viewer.py`, DevTools protocol, stdlib only) |
| lung_ct licence | **lung_ct has no LICENSE file** | The owner of the project code decides the licence (D7). Until then: all rights reserved by the owner, except the CT-CLIP-adapted parts (section 5) |
| New files (`scripts/_paths.py`, `link_external_data.py`, `privacy_audit.py`, `tools/migration/*`, `tests/isolation/*`, docs) | written during the extraction | same owner |
| Third-party source code vendored | **none**. Model code (CT-CLIP, COLIPRI, TotalSegmentator, NV-Segment-CT, MedGemma, NV-Reason-CT) is used from external environments. NiiVue 0.69.0 (BSD-2-Clause), which two page builders embed, is not in the repository either. Adapted code: section 5 | keep external |

## 2. Models (weights and code stay outside the repository)

| Model | Licence (register 02b) | Use here |
|---|---|---|
| CT-CLIP (and CT-CHAT) | CC BY-NC-SA 4.0 (all repository elements); access requires accepting the CT-RATE terms | external package `ct_clip`; scores in earlier runs |
| COLIPRI | MIT; model card: research purposes only, not clinical practice | external package `colipri` 0.1.3 |
| MedGemma 1.5 4B | Health AI Developer Foundations terms of use (gated) | external weights |
| NV-Reason-CT | OpenMDW-1.1 (per card; **full terms not reviewed**); research / education only | external weights |
| NV-Segment-CT (VISTA3D) | NVIDIA Open Model License (weights); Apache-2.0 (code) | external |
| TotalSegmentator 2.18.0 | Apache-2.0 (package); tasks used: `total`, `lung_vessels`. `heartchambers_highres` (commercial licence) not used | external environment; masks already saved |

## 3. Datasets

| Dataset | Licence (register 02b) | Consequence |
|---|---|---|
| CT-RATE | CC BY-NC-SA 4.0; gated; research / education only; no redistribution; no re-identification | no images, volumes, masks, per-scan values or scan identifiers in Git; anything derived and shared carries NC-SA terms |
| PatchChestCT | per its terms (`docs/history`, lung_ct data docs) | listed by the Cohort C exposure audit only |
| COPDGene, SPIROMICS, LTRC, MESA | controlled access | not used (governance documents only) |
| LIDC-IDRI, NLST, other TCIA collections | CC BY 3.0 / 4.0 plus TCIA policy (per collection) | not used here; candidate public DICOM sets (`docs/parenchyma/36`), not downloaded |

A public dataset does not by itself permit redistribution of derived per-scan values. Any such use is decided under D5.

## 4. Python packages (core environment, pinned in `pyproject.toml`)

| Package | Version | Licence (package metadata) |
|---|---|---|
| numpy | 2.4.6 | BSD-3-Clause (and bundled 0BSD / MIT / Zlib / CC0 parts) |
| scipy | 1.17.1 | BSD |
| nibabel | 5.4.2 | MIT |
| SimpleITK | 2.5.7 | Apache-2.0 |
| pydicom | 3.0.2 | MIT |
| python-gdcm (optional extra `dicom-lossless`; PyPI wheel, SHA-256 `c752d94d…5213`) | 3.2.6 | Apache-2.0 (package metadata and licence file); contains GDCM, which bundles other codecs whose notices are not listed in the wheel |
| scikit-image | 0.26.0 | BSD |
| pandas | 3.1.1 | BSD-3-Clause |
| matplotlib | 3.11.2 | matplotlib licence (PSF-based) |
| pillow | 13.0.0 | MIT-CMU |
| pytest (tests) | 9.2.0 | MIT |

Model environments (external, not installed here): torch 2.6.0 (BSD-3-Clause), transformers (Apache-2.0), accelerate (Apache-2.0), huggingface_hub (Apache-2.0), torchio 1.2.1 (Apache-2.0), nnunetv2 2.8.1 (Apache-2.0), TotalSegmentator 2.18.0 (Apache-2.0), colipri 0.1.3 (licence not in package metadata; MIT per register).

Transitive dependencies and `wheel`, as installed in this repository's `.venv` on 2026-12-25 (licence from package metadata):

| Package | Version | Licence |
|---|---|---|
| colorama | 0.4.6 | BSD License |
| contourpy | 1.3.3 | BSD License |
| cycler | 0.12.1 | BSD License |
| fonttools | 4.69.1 | MIT |
| ImageIO | 2.39.0 | BSD-2-Clause |
| importlib_resources | 7.1.0 | Apache-2.0 |
| iniconfig | 2.3.1 | MIT |
| kiwisolver | 1.5.1 | BSD License |
| lazy-loader | 0.6 | BSD-3-Clause |
| networkx | 3.6.1 | BSD-3-Clause |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pluggy | 1.7.0 | MIT License |
| Pygments | 2.21.1 | BSD-2-Clause |
| pyparsing | 3.3.4 | MIT |
| python-dateutil | 4.0.0 | BSD-3-Clause |
| tifffile | 2026.3.3 | BSD-3-Clause |
| typing_extensions | 4.16.0 | PSF-2.0 |
| tzdata | 2026.6 | Apache-2.0 |
| wheel | 0.48.0 | MIT |

## 5. CT-CLIP provenance review (2026-12-25)

Compared with the upstream source at commit `a2a155c601987820433c01db69b64d701d3d229d`.

| Our code | Upstream | Relation |
|---|---|---|
| `run_ctclip.py` `to_tensor`; the scaled variant in `emphysema_preproc_experiments.py` | `scripts/data_inference_nii.py` `nii_img_to_tensor` | **adapted**: same steps and constants, rewritten; changes: HU input, spacing from the header, resampling call |
| `ImageLatentsClassifier` in `run_ctclip.py` and `ctclip_runner_check.py` | `scripts/ct_lipro_inference.py` | **adapted**: same class and layer names (needed to load the checkpoint), shortened |
| Model construction in `run_ctclip.py`, `emphysema_clip_scores.py`, `ctclip_runner_check.py`; label list | `scripts/zero_shot.py` and others | **adapted**: published settings and label order |
| `ctclip_fetch.py`, `src/lung_ct/emphysema/coverage.py`, other callers | — | own code; no upstream code found |

No upstream file is copied into the repository.

**The four things are licensed separately:**

| Item | Terms | Consequence |
|---|---|---|
| Source code | The upstream README releases "all elements of CT-CLIP" under CC BY-NC-SA 4.0. The upstream repository has no separate LICENSE file | Copying and adapting for non-commercial use is permitted. Sharing requires attribution, a note of changes and the same licence |
| Model weights | On the gated CT-RATE page, CC BY-NC-SA 4.0 plus the access terms | not in the repository; each user accepts the terms |
| Training data (CT-RATE training split) | gated; no redistribution | never used or stored here |
| Research data (CT-RATE validation split) | the same terms | external, read-only; nothing from it in Git |

**Conclusion:** the licence itself permits storing the adapted parts here for
non-commercial research. The four files carry an attribution notice. This is a technical review, not legal advice.

**Restrictions that remain:**
- The lead approved public distribution on 2026-12-26 (D19). The adapted parts listed above are shared under CC BY-NC-SA 4.0
  (https://creativecommons.org/licenses/by-nc-sa/4.0/), with attribution and a note of changes.
- Shared copies of the adapted parts must stay CC BY-NC-SA 4.0. They cannot be put under a permissive or commercial licence.
  If the project needs one, these parts must be removed or rewritten independently.
- The CT-CLIP scripts do not run without the external package and weights.

## 6. Software used for comparison only (2026-12-26)

Installed outside the repository. No file, binary or source of these is in Git, and no project module imports them.

| Software | Version, source | Licence | Use |
|---|---|---|---|
| 3D Slicer (with VTK, ITK, DCMTK) | 5.12.4, revision 34645, official download, SHA-512 checked | Slicer licence (BSD-style; states research use, no clinical use) | comparison of counts, volumes and geometry (`docs/parenchyma/67`); DCMTK as second DICOM reader (`68`) |
| Chest Imaging Platform, Python source | commit `c73ca30a5f6d4e22ee2b812c7d38622190b03a0a`, official GitHub repository | CIP licence (BSD-style) | LAA-950, volume, Perc15 (`67`) |
| SlicerCIP source | commit `47c90af818e2ef4bdd4420d9a7b2fec7307afe23` | BSD-3-Clause | read only, not run |
| pandas 3.1.1, python-dateutil 4.0.0, six 1.17.0, tzdata 2026.6, future 1.0.0 | PyPI | BSD-3-Clause; BSD-3-Clause; MIT; Apache-2.0; MIT | needed by CIP |

`scripts/software_comparison_slicer.py` is our own code. It calls CIP functions and contains no CIP source. It fills in the region codes from CIP's own files at run time.

**Added 2026-12-29 (pilot SC2).** Same conditions: outside the repository, nothing in Git. `scripts/sc2_segment.py` calls the programs and contains no code of them.

| Software | Version, source | Licence | Use |
|---|---|---|---|
| LungMask | 0.2.22, PyPI | Apache-2.0 | lung masks (`docs/parenchyma/91`) |
| LungMask weights R231 | official GitHub release v0.0, SHA-256 `d5d2fc3d…cde69f` | not stated separately by the authors | local use only |
| fill-voids 2.1.2, fastremap 1.22.0 | PyPI | LGPL-3.0 | needed by LungMask |
| more-itertools 11.2.1, pydicom 3.0.2, SimpleITK 2.5.7, scikit-image 0.26.0, tifffile 2026.3.3, ImageIO 2.39.0, lazy-loader 0.6, packaging 26.4 | PyPI | MIT; MIT; Apache-2.0; BSD; BSD-3-Clause; BSD-2-Clause; BSD-3-Clause; Apache-2.0 or BSD-2-Clause | needed by LungMask |
| NV-Segment-CT | revision `afb51518…25c66a` | weights NVIDIA Open Model License; code Apache-2.0 | lung masks; installed earlier |

## 7. Phantom data (2026-12-26)

Downloaded outside the repository; no image or original sheet is in Git. The positions and reference volumes of the 12 objects are quoted in `configs/phantom_size_check_v1.json` and `docs/parenchyma/78`, with attribution.

| Item | Source | Licence | Use |
|---|---|---|---|
| Lung Phantom, 1 series | The Cancer Imaging Archive, [doi:10.7937/k9/tcia.2015.08a1ixoo](https://doi.org/10.7937/k9/tcia.2015.08a1ixoo) | CC BY 3.0 | physical size check |
| Sheet with positions and volumes, published with QIN-LungCT-Seg | The Cancer Imaging Archive, [doi:10.7937/K9/TCIA.2015.1BUVFJR7](https://doi.org/10.7937/K9/TCIA.2015.1BUVFJR7) | CC BY 3.0 | reference values (selected and rearranged) |
| xlrd 2.0.1 | PyPI, installed outside the repository | BSD-3-Clause | read the sheet once |
