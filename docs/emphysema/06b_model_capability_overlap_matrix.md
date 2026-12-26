# 06b Model capability and training-overlap matrix

Status: source check 2026-12-21. Companion to [06_model_selection.md](06_model_selection.md) and [02b_model_dataset_register.csv](02b_model_dataset_register.csv).
Scope: the four models used in Phase 2 (CT-CLIP, COLIPRI, NV-Reason-CT, MedGemma 1.5 4B). Only public documents and local files were read. No model was loaded.

Rules: every statement has a source. "Not stated" means the source says nothing about it. "Local" means read from this repository's files or model folders.

## 1. Exact versions used here (local)

| Model | Weights version used here | Code / package | Evidence |
|---|---|---|---|
| CT-CLIP | `CT-CLIP_v2.pt` (base), `CT_VocabFine_v2.pt`, `CT_LiPro_v2.pt` (ClassFine), from the CT-RATE dataset repo, `models/CT-CLIP-Related/`. SHA-256: base `75eeb75a…c8c9`, VocabFine `12dc7d50…e941`, ClassFine `9246d9c8…d7d`. The HF dataset revision was **not recorded** at download. Our byte sizes (1,769,618,697 / 1,769,606,516 / 1,769,654,858) match the files last changed in HF commit `40a50d36f4204b8170487fe6dc62a17e8785878d` (2024-10-10). HF hides the LFS SHA-256 without login, so the hash match is **not verified**. | github.com/ibrahimethemhamamci/CT-CLIP @ `a2a155c601987820433c01db69b64d701d3d229d` (2025-07-18); torch 2.5.1+cu124, transformers 4.44.2; text encoder microsoft/BiomedVLP-CXR-BERT-specialized @ `5157bdba…` | `models/ct_clip/PROVENANCE.json`; `runs/E21_ctclip_base_85cases_20261123_223802/run_manifest.json`; HF API tree `https://huggingface.co/api/datasets/ibrahimhamamci/CT-RATE/tree/main/models/CT-CLIP-Related` |
| COLIPRI (COLIPRI-CRM) | `microsoft/colipri` @ `892e42ec363f6c561b89c459d60fcd95ac1a99bf` (= HF main on 2026-12-21) | pip `colipri==0.1.3`; tokenizer `microsoft/BiomedVLP-CXR-BERT-specialized` @ `5157bdba1437a3aed316dacb1a5b68edf96b9902` | `configs/colipri_ct_v1.json`; `models/colipri/hf/hub/models--microsoft--colipri/refs/main`; HF API |
| NV-Reason-CT | `nvidia/NV-Reason-CT` @ `386b93e034983f6c1fc841a43833a1b6a0cd9c13` (= HF main on 2026-12-21); card version 0.1 | github.com/NVIDIA-Medtech/NV-Reason-CT @ `b4abd354fef90819ec40dd637c3bd14521b8023c`; config.json lists transformers 5.6.2 | `configs/nvreason_ct_v1.json`; `models/nvreason/repo/.git/refs/heads/main`; local README |
| MedGemma 1.5 4B-it | `google/medgemma-1.5-4b-it` @ `91850547d9f0b2fdd21aa7c5f4f3d1a8a52c243b` (= HF main on 2026-12-21); card "Model version 1.5.0", created Jan 13, 2026 | preprocessing from Google-Health/medgemma notebook @ `ea92d0f17e7ed56c16773d6a23d0a27d7e90b274` (local copy sha256 `75f527af…efb1`); config.json lists transformers 4.57.1 | `configs/medgemma_ct_v1.json`; local README (sha256 `f27a352b…c95`) |

## 2. Capability matrix

| | CT-CLIP | COLIPRI | NV-Reason-CT | MedGemma 1.5 4B |
|---|---|---|---|---|
| Family | Image-text **embedding** (contrastive). Scores, no text | Image-text **embedding** (contrastive). Scores, no text | **Generative** LVLM, native 3D | **Generative** LVLM, 2D multi-slice |
| Architecture | 3D factorised ViT (CT-ViT) + CXR-BERT text encoder [P1] | Primus 3D ViT image encoder + CXR-BERT-based text encoder, attention pooling, 768-d projection [local package config; P2] | Primus 3D ViT initialised from COLIPRI + Qwen3.5-4B, 3D MRoPE, 8x8x8 patches -> 24^3 = 13,824 visual tokens [local card; P3] | Gemma 3 decoder + SigLIP encoder (MedSigLIP, frozen from MedGemma 1); 256 tokens per image [local card; P4] |
| Input type | Native 3D volume | Native 3D volume | Native 3D volume | Up to 85 axial 2D slices (multi-slice) |
| Input size | 480 x 480 x 240 [P1] | 192^3 (package `input_size: 192`). Paper training text says 160^3 [P2] | 192^3 (384 mm cube) [local preprocessor_config.json] | 896 x 896 per slice, max 85 slices, equidistant sampling above 85 [P4; local preprocessor_config.json] |
| Spacing | 0.75 x 0.75 x 1.5 mm [P1] | 2 mm isotropic, linear, no antialias (package 0.1.3) | 2 mm isotropic, trilinear [P3; local config `pixdim`] | No resampling; native slices [P4; our config `resample: false`] |
| HU handling | Clip -1000..1000, /1000 -> [-1, 1] [P1] | Clamp -1000..1000, rescale to [-1, 1]; pad with image minimum [package 0.1.3] | Pad -1000 HU, clip -1000..1000, /1000 [P3; `configs/nvreason_ct_v1.json`] | 3 RGB windows: (-1024, 1024), (-135, 215), (0, 80) HU [P4; notebook ea92d0f] |
| Orientation | Array layout as stored in CT-RATE. Checked locally on case023 (`models/ct_clip/orientation_check_case023.json`) | Reorient to RAS (package config `orientation: RAS`). **Note:** the HF card example prints `orientation: SAR+` after processing. This does not match the installed 0.1.3 config. We follow the installed package | Reorient to LPS [P3] | Axial slices, superior->inferior; radiological display (our config) |
| Crop | Centre crop/pad | Centre crop/pad | Anatomy-aware chest crop, cranio-caudal centre on detected lungs [P3] | None; whole stack subsampled |
| Output used here | Two-prompt softmax "present" share | Two-prompt softmax | Free text + Yes/No answers | JSON free text |
| Licence | CC BY-NC-SA 4.0 [GitHub README; CT-RATE card] | MIT; card: "research purposes only… not meant to be used for clinical practice" [HF card @892e42e] | OpenMDW-1.1 [HF card @386b93e] | Health AI Developer Foundations terms (gated) [HF card @9185054] |

Gap: COLIPRI paper preprocessing (B-spline to 0.5 mm, then cropping) is not the same as the 0.1.3 package (linear to 2 mm). Weights were trained with the paper pipeline. Inference here uses the package pipeline. The effect is not measured.

## 3. Training data

| Model | Training data (as documented) | Source |
|---|---|---|
| CT-CLIP | CT-RATE training split (20,000 patients). VocabFine and ClassFine were fine-tuned on CT-RATE labels | [P1] |
| COLIPRI | CT-RATE official **training** split, re-split into 18,798 train / 992 val subjects (the paper says this val split is identical to the CT-CLIP paper's). NLST (vision-only MAE). Card: "trained with data from Turkey and the USA only" | [P2]; HF card |
| NV-Reason-CT | CT-RATE 47,149 cases / 24,128 studies / 20,000 patients; CancerVerse 22,720 cases; NIH internal 15,991 cases. Encoder initialised from COLIPRI, so it inherits COLIPRI's NLST pre-training | local card; [P3] Table 1 |
| MedGemma 1.5 4B | Gemma 3 base (text/code corpus); MedSigLIP encoder pre-trained on "a variety of de-identified medical data"; public sets listed on the card; "multiple diverse proprietary datasets", including "CT dataset 1" (US outpatient network) | local card "Data card" section; [P4] |

## 4. Overlap with CT-RATE (our scans are `valid_*`)

Classes: **Confirmed** = the source says it was used. **Possible** = plausible but not documented either way, or the documents conflict. **Unknown** = no information. **Ruled out (author statement)** = the developers say it was not used. We cannot check this independently.

| Model | (i) Dataset level: CT-RATE used in training? | (ii) Patient level: our valid patients in training? | VALIDATION split specifically | Indirect exposure of the validation split |
|---|---|---|---|---|
| CT-CLIP | **Confirmed** (train split) [P1] | **Ruled out (author statement)**: 20,000 train / 1,304 valid patients, split by patient [P1]. Patient IDs are not public, so we cannot verify | **Ruled out for weight training (author statement)**. But the paper chose its prompt template ("prompt 7") from mean AUROC/F1 over seven prompts on the internal validation set plus two external sets (Fig 4b) [P1]. So the validation split **informed a model-selection choice** | The CT-RATE labels themselves come from a RadBERT classifier tuned on 1,000 manually labelled CT-RATE reports. Which split those reports came from is **not stated** [P1] |
| COLIPRI | **Confirmed** (train split; own val carved from train) [P2] | **Ruled out (author statement)** [P2] | **Ruled out (author statement)**: "The official validation split of CT-RATE serves as our final test split." [P2] | Used as the **published test set**. Results on it are already public, so it is not untouched for anyone reusing it. NLST used in pre-training |
| NV-Reason-CT | **Confirmed** (card `datasets: ibrahimhamamci/CT-RATE`; 20,000 patients) | **Ruled out (author statement)**: evaluation on "3,039 public validation cases… 1,304 patients", "Held out from the same source datasets as training" [local card; P3] | **Ruled out (author statement)**. The repo's `datalists/` hold only **128 sample records** each (sft, grpo), all `train_fixed` paths and none `valid_`. This is consistent with the statement but is **not** the full training list | Encoder from COLIPRI (validation split not used there either). The paper reports a corrected 3,002-case validation manifest [P3]. Whether the validation split was used to pick the checkpoint: **not stated** (the paper only says "The resulting GRPO checkpoint is used") |
| MedGemma 1.5 4B | **Ruled out (author statement), with conflicting card wording.** Tech report Table 1 marks CT-RATE "Out of Distribution: Data not seen during any model development stages" and says all evaluations used held-out data [P4]. **But** the HF card's "Data ownership and documentation" list includes CT-RATE, followed by "In addition to the public datasets listed above, MedGemma was also trained on…". That list also contains evaluation-only sets (e.g. Mendeley lab reports, which the report also marks OOD), so it reads as attribution, not a training list. We record the conflict rather than resolve it | **Unknown.** No patient-level documentation. The proprietary/licensed data and the Gemma 3 base corpus are not itemised, so overlap through undisclosed sources cannot be checked (a US outpatient CT network makes patient overlap with an Istanbul hospital unlikely, but that is not documented) | **Ruled out (author statement)**. Evaluated on the CT-RATE validation split: 1,564 acquisitions / 1,304 patients (text), 1,558 examples (Table 1) [P4] | The report says prompts were changed between versions and "sometimes had a significant effect on benchmark performance". Whether CT-RATE validation results guided those prompt changes is **not stated** [P4] |

Points that apply to all four:
- An author statement is not proof. "Not reported in training" never proves independence, and that matters most for MedGemma, whose sources are partly undisclosed.
- All four models have already published results on the CT-RATE validation split. Our `valid_*` scans are an **internal, already-reported test set** (same hospital, same report-derived labels), not an external or untouched one.
- CT-CLIP, COLIPRI and NV-Reason-CT all trained on the CT-RATE training split from the same hospital. NV-Reason-CT shares COLIPRI's encoder. Their errors are probably correlated.

## 5. Published per-label emphysema results on CT-RATE validation (correction to 06)

[06_model_selection.md](06_model_selection.md) says no per-label emphysema number was found. The NV-Reason-CT paper appendix has one for all four models. These numbers come from **the NV-Reason-CT authors**, not the original developers. They used a 3,002-case corrected manifest, a fixed 0.5 threshold, and positive-class F1 [P3, Tables A1-A4].

| Model (as evaluated in [P3]) | Emphysema F1 | Emphysema AUROC |
|---|---|---|
| NV-Reason-CT | 0.5270 | 0.8130 |
| CT-CLIP zero-shot ("Ours (Zero-shot)") | 0.4435 | 0.7426 |
| CT-CLIP VocabFine | 0.2828 | 0.7518 |
| COLIPRI, released checkpoint | 0.3706 | 0.7690 |
| COLIPRI, VoxelFM evaluation | 0.4676 | 0.7545 |
| MedGemma 1.5 | 0.3350 | not reported (no continuous score) |

NV-Reason-CT on its internal NIH validation cohort (balanced, 169 emphysema positives): F1 0.7483, AUROC 0.8643 [P3, Table 9].
Our local COLIPRI PT01 result (AUROC 0.83, 85 scans, 16 positive) is a different subset and prompt and cannot be compared directly.

## 6. Sources

- [P1] Hamamci et al., CT-RATE / CT-CLIP, arXiv 2403.17834 v5: https://arxiv.org/html/2403.17834v5 ; code https://github.com/ibrahimethemhamamci/CT-CLIP
- [P2] Wald et al., COLIPRI, arXiv 2510.15042 v3: https://arxiv.org/html/2510.15042v3 ; card https://huggingface.co/microsoft/colipri (read at revision 892e42e)
- [P3] Myronenko et al., NV-Reason-CT, arXiv 2609.27511 v2: https://arxiv.org/html/2609.27511v2 ; card https://huggingface.co/nvidia/NV-Reason-CT (local snapshot 386b93e)
- [P4] MedGemma 1.5 Technical Report, arXiv 2604.05081 v2: https://arxiv.org/html/2604.05081v2 ; card https://huggingface.co/google/medgemma-1.5-4b-it (local snapshot 9185054)
- CT-RATE dataset card and file tree: https://huggingface.co/datasets/ibrahimhamamci/CT-RATE
- HF model API (revision check, 2026-12-21): https://huggingface.co/api/models/microsoft/colipri , …/nvidia/NV-Reason-CT , …/google/medgemma-1.5-4b-it

## 7. Not verified

- The SHA-256 of our CT-CLIP checkpoints against HF (size match only), and which CT-RATE repo revision they were downloaded from.
- Which CT-RATE split supplied the 1,000 manually labelled reports used to train the label classifier.
- Whether NV-Reason-CT or MedGemma used CT-RATE validation results to pick checkpoints or prompts.
- MedGemma pre-training corpora at item level (not disclosed).
- The effect of the COLIPRI paper-vs-package preprocessing difference.
