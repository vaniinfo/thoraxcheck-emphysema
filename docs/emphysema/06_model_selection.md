# 06 Model selection: emphysema extension

Status: source check 2026-12-21. Every row is also in [02b_model_dataset_register.csv](02b_model_dataset_register.csv) with its URL.
Background: [../research/Chest CT model candidates.md](../research/Chest%20CT%20model%20candidates.md), [../RELATED_WORK.md](../RELATED_WORK.md).
Clinical literature is in `02_evidence_register.csv` (separate file).

Rules used here: a number is given only if it was seen in the source. "Not verified" means we looked and could not confirm.
"Local" means measured in this repository on our RTX 3090, not a published number.

## 1. Summary

| Model | Type | Input | License | Runs on our 24 GB GPU? | Trained on CT-RATE? | Emphysema result found |
|---|---|---|---|---|---|---|
| CT-CLIP | Contrastive encoder (scores) | 3D, 480x480x240, HU -1000..1000 | CC BY-NC-SA 4.0 | Yes (local env in use) | Yes, official train split | Per-label only in supplement; not verified |
| COLIPRI-CRM | Contrastive encoder (scores) | 3D, 2 mm, 192^3 (card) | MIT, research only | Yes (local, in use) | Yes, carved from official train split; official valid = its test | Paper: not extracted. Local PT01: AUROC 0.83 (85 scans, 16 positive) |
| CT-CHAT | Generative (text) | 3D via CT-CLIP encoder | CC BY-NC-SA 4.0 | 8B: not verified; README asks 1x A100 | Yes (VQA built from CT-RATE) | None found |
| MedGemma 1.5 4B | Generative (text) | 2D slices, max 85, 896x896, 3 HU windows | Health AI Developer Foundations terms | Yes, local 17.4 GB allocated / 20.0 GB reserved | No: report says CT-RATE "not seen during any model development stages" | None per condition |
| NV-Reason-CT | Generative (text), native 3D | 3D, 2 mm, 192^3, HU NIfTI | OpenMDW-1.1 (terms not reviewed in detail) | Yes, local 12.5 GB | Yes, 20,000 CT-RATE patients (= train split size) | None found |
| NV-Segment-CT | Segmentation | 3D CT, class/point prompts | NVIDIA Open Model License (weights), Apache-2.0 (code) | Yes, local 8-14 GB | Not applicable | No emphysema class; has 5 lobes, airway, trachea |
| Merlin | Encoder (abdomen) | 3D NIfTI | MIT | Not tested | Not trained on CT-RATE per earlier repo note; not re-verified | None |
| M3D-LaMed, RadFM | Generative | 3D | Apache-2.0 / MIT | M3D: not tested; RadFM README asks A100 80 GB | Not verified | None |

## 2. Per-model notes

**CT-CLIP** (Hamamci et al., arXiv 2403.17834 v5; DOI 10.1038/s41551-025-01599-y). Preprocessing per paper: 0.75 x 0.75 x 1.5 mm, 480x480x240, HU clipped to -1000..1000.
Three checkpoints in the CT-RATE HF repo: zero-shot (`CT-CLIP_v2.pt`), VocabFine, ClassFine (`CT_LiPro_v2.pt`). 18 labels incl. Emphysema.
Per-label AUROC sits in Extended Data Figs 3-5 / supplement, which we could not read as text, so no emphysema number is quoted.

**COLIPRI** (Wald et al., ECCV 2026; arXiv 2510.15042 v3; HF `microsoft/colipri`). Shared weights = COLIPRI-CRM, about 0.3B parameters.
Training: CT-RATE (vision-language and vision-only; train/val split taken from the official training split) plus NLST (about 72k scans, vision-only).
Paper: "The official validation split of CT-RATE serves as our final test split." Zero-shot prompts "{abnormality} present" / "no {abnormality} present".
Zero-shot macro AUROC (COLIPRI-CRM): CT-RATE 79.81, RAD-ChestCT 73.23 (macro excludes medical material and lymphadenopathy).
Note: the card says the processor gives 192^3 at 2 mm; the paper text describes 160^3 at 2 mm for training. We use the processor.

**CT-CHAT** (CT-RATE paper; GitHub `CT-CHAT`). Generative. Paper: the vision encoder is CT-CLIP's pretrained ViT plus a projector into an LLM
(Llama 3.1 8B/70B, Mistral, Vicuna). The README says "CT-ViT" and has a 70B/80B inconsistency. Inference: README asks for at least 1 A100 for small models.
It shares CT-CLIP's encoder, so its errors are not independent of CT-CLIP.

**MedGemma 1.5 4B** (HF `google/medgemma-1.5-4b-it`, v1.5.0 2026-01-13; tech report arXiv 2604.05081 v2). Not native 3D: up to 85 axial slices,
sampled evenly along z, each 896x896 with a 3-channel HU window (-1024..1024, -135..215, 0..80). Already implemented in `src/lung_ct/vlm/ct_representation.py`.
CT-RATE validation macro-F1: 26.9 (report Table 5) / 27.0 (card). No per-condition results. The report states CT-RATE was held out from all training.

**NV-Reason-CT** (Myronenko et al., arXiv 2609.27511 v2; HF `nvidia/NV-Reason-CT` v0.1). Native 3D Primus ViT initialised from COLIPRI, Qwen3.5-4B,
13,824 visual tokens, 2 mm, 384 mm cube. Training: CT-RATE 47,149 cases / 20,000 patients, CancerVerse, NIH internal. Card: research/education only,
not for diagnosis; Linux listed; our Windows run works (12.5 GB). Self-reported CT-RATE macro-F1 0.614, macro-AUROC 0.871; no emphysema number.

**NV-Segment-CT** (VISTA3D renamed). Segmentation only, not a VLM. No emphysema class. Useful as a second lobe/airway segmenter (already compared with TotalSegmentator in E25).

## 3. Generative vs contrastive

- CT-CLIP and COLIPRI are **contrastive encoders**. They return a similarity score between the scan and two short texts. They do not write text,
  do not localise, and the score is **not a probability** until calibrated on held-out labels.
- CT-CHAT, MedGemma 1.5 and NV-Reason-CT are **generative LVLMs**. They write free text. Their yes/no answers have no native confidence; any
  "confidence" must come from repeated sampling or token probabilities and must be calibrated too.
- No candidate outputs an emphysema subtype, extent or location that has been validated. Subtype must not be read from any of them.

## 4. 24 GB feasibility (local measurements unless marked)

| Model | Peak GPU memory | Source |
|---|---|---|
| MedGemma 1.5 4B, 85 slices | 17.4 GB allocated / 20.0 GB reserved | docs/STATUS.md (E3) |
| NV-Reason-CT | 12.5 GB | docs/STATUS.md |
| NV-Segment-CT | 8-14 GB | docs/STATUS.md (E25) |
| TotalSegmentator | 1.8-5.6 GB | docs/STATUS.md |
| CT-CLIP, COLIPRI | run locally; peak not recorded | record in Phase 1/3 runs |
| CT-CHAT 8B | not measured; README asks 1x A100 | not verified |
| RadFM | not measured; README asks A100 80 GB | likely infeasible |

Run GPU stages one after another in separate processes (project rule). Two of the larger models at once will not fit.

## 5. Datasets

| Dataset | Access | License | Size | Emphysema labels | Subtype / visual grade | Volumetric CT | Overlap risk |
|---|---|---|---|---|---|---|---|
| CT-RATE (our local data, valid_*) | HF, accept terms | CC BY-NC-SA 4.0 | 25,692 scans, 21,304 patients; train 20,000 / valid 1,304 patients | Yes, text-derived (RadBERT-RoBERTa classifier fine-tuned on 1,000 manually labelled reports). Local: 600 of 3,039 valid volumes = 1 | No | Yes | valid split is held out for CT-CLIP, COLIPRI, NV-Reason-CT; same hospital and label pipeline, so it is an internal test, not external |
| COPDGene | dbGaP controlled access (phs000179) or ancillary study proposal | DUC | about 10,000 smokers | Yes, QCT and visual | Yes: Fleischner visual CLE (6 grades) and paraseptal (3 grades) by trained analysts (Lynch 2018: 3,171; Sci Rep 2023: 9,650) | Yes, insp + exp | Low (not reported in candidate training) |
| SPIROMICS | spiromics.org / BioLINCC / dbGaP | request | 2,983 participants | QCT (VIDA, LAA-950) | Not confirmed released | Raw image release not verified | Low |
| NLST | TCIA open download; full clinical data via CDAS | CC BY 4.0 | 26,254 subjects with CT, about 11 TB | Radiologist abnormality code 59 = Emphysema (CDAS) | No | Yes (low dose) | COLIPRI (and NV-Reason-CT via its encoder) pre-trained on NLST |
| LIDC-IDRI | TCIA | CC BY 3.0 | 1,010 patients | None found | No | Yes | Low |
| Sorensen emphysema database | website download, research only, no redistribution | custom | 39 subjects, 115 slices, 168 patches | Yes | Yes: NT/CLE/PSE patches; NT/CLE/PSE/PLE slices + severity 0-5 | **No, 2D only** | None |
| RAD-ChestCT | Zenodo, restricted, request | not confirmed | 3,630 released of 35,747 | Report-derived (SARLE); emphysema label not confirmed | No | Yes | External for CT-RATE models |
| LTRC | BioLINCC application | NHLBI limited access | >4,200 participants | Core-lab QCT (-950 HU) + semi-quantitative reports + histology | Not confirmed | Yes | Low |
| MedGIFT ILD | signed agreement | research use | 128 patients | Emphysema pattern not confirmed | No | Sparse HRCT | Low |

The only verified source of **volumetric** CT with **visual subtype grades** is COPDGene, and it needs an application. The only freely downloadable
subtype labels (Sorensen) are 2D slices from 39 subjects.

## 6. Overlap and independence risks

1. **CT-RATE valid is not external.** CT-CLIP, COLIPRI and NV-Reason-CT trained on the CT-RATE training split from the same hospital, scanners and
   report style. Results on valid_* are internal held-out results. CT-RATE patient split is by patient; we did not verify that no patient appears in both splits.
2. **Labels are model outputs.** CT-RATE emphysema labels come from a text classifier on reports. They are not image-verified, have no subtype or extent,
   and a report that does not mention emphysema is not proof of absence.
3. **Shared encoders.** CT-CHAT uses CT-CLIP's encoder. NV-Reason-CT's encoder starts from COLIPRI. Agreement between these pairs is weak evidence.
4. **NLST** was used to pre-train COLIPRI, so NLST is not independent for COLIPRI or NV-Reason-CT.
5. **MedGemma 1.5** is the only generative candidate that states CT-RATE was never used in training, and it uses a different image encoder. It is the
   most independent of the CT-RATE-trained models, but independence of errors is still an assumption to test, not a fact.
6. Self-reported benchmark numbers come from the model authors; different papers report different numbers for the same model.

## 7. Recommendation for the Phase 3 generative LVLM pilot

Use **NV-Reason-CT as the primary generative reader and MedGemma 1.5 4B as the second**, both already integrated and measured on our GPU.

- NV-Reason-CT: native 3D, HU input, fits in 12.5 GB, highest self-reported CT-RATE scores; but trained on CT-RATE train and correlated with COLIPRI.
- MedGemma 1.5: CT-RATE never seen in training (per report) and a different encoder, so it is the better check on overlap effects; but 85 sampled 2D
  slices can miss focal or mild emphysema, and its published CT-RATE macro-F1 is low (26.9).
- Do not add CT-CHAT (24 GB not verified, CT-CLIP encoder duplicate, weak published scores) or RadFM (A100 80 GB recommended).
- Treat both as text evidence to be compared with the quantitative LAA measures, scored against a "most common answer" baseline, with calibration
  on a development subset before any score is reported. Keep the final test subset untouched.
- If an external check is wanted, apply for COPDGene (visual subtype grades on volumetric CT). RAD-ChestCT is the next option for presence only.

## 8. Not verified

- Per-label emphysema AUROC for CT-CLIP and COLIPRI in their papers (supplement / extended tables not readable as text).
- Text-classifier F1 for the CT-RATE Emphysema label (Supplementary Table 2 of the CT-RATE paper; values not visible).
- Whether CT-CHAT 8B runs in 24 GB; its exact input resolution.
- OpenMDW-1.1 terms in detail (license name verified, conditions not reviewed).
- Merlin training data and CT-RATE use (card does not name datasets); M3D-LaMed input size and training data (card README empty).
- Whether COPDGene visual scores come with the dbGaP release; COPDGene imaging accession phs004023 (seen only in a medRxiv paper).
- Whether SPIROMICS raw CT images are released; whether RAD-ChestCT and MedGIFT ILD contain an emphysema label; RAD-ChestCT license.
- Patient-level disjointness of the CT-RATE train and valid splits beyond the paper's statement.

## Update 2026-12-21 (verification for the Phase 2 review)

See `06b_model_capability_overlap_matrix.md` for the full matrix with sources. Corrections to the text above:

- **Emphysema results do exist for all four models.** The NV-Reason-CT paper's appendix (Tables A1–A4) reports them on the CT-RATE validation split. The NV-Reason-CT authors measured all four; the numbers are not from each model's own developers.

  | Model | Emphysema F1 | Emphysema AUROC |
  |---|---|---|
  | NV-Reason-CT | 0.527 | 0.813 |
  | CT-CLIP, zero-shot | 0.444 | 0.743 |
  | COLIPRI | 0.371 | 0.769 |
  | MedGemma 1.5 | 0.335 | not reported |

  This replaces "no emphysema number" above.
- **CT-CLIP used the validation split to choose its prompt wording** (paper Fig 4b). The split was used for a model choice, though not for training.
- **MedGemma's documents conflict on CT-RATE.** The technical report says CT-RATE was not seen in development, but the model card lists CT-RATE among datasets. Patient-level overlap is **Unknown**, because part of the training data is undisclosed.
- **COLIPRI's installed package reorients to RAS** and resamples linearly to 2 mm. The paper uses B-spline, and the model card example shows SAR+. The effect has not been measured.
- **Overlap with our `valid_*` scans:**
  - CT-CLIP, COLIPRI and NV-Reason-CT: training-split overlap is Confirmed at dataset level. Validation-split patients are Ruled out by the authors' statements, but the split has already been used for their published evaluations.
  - MedGemma: Ruled out by the developers at dataset level (with the conflict noted above); Unknown at patient level.
