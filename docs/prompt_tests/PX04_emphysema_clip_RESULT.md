# PX04: CT-CLIP and COLIPRI zero-shot emphysema prompts, RESULT (2026-12-21)

**Plan:** `PX04_emphysema_clip_PLAN.md`, frozen before scoring. **Prompts:** `configs/emphysema_clip_prompts_v1.json`.

**Runs:**

| Step | Run | Notes |
|---|---|---|
| COLIPRI scores | `runs/PX04_colipri_emphysema_20261221_124830` | 480 scans. Stored image embeddings reused; 0 newly encoded; 0 truncated prompts |
| CT-CLIP scores | `runs/PX04_ctclip_emphysema_20261221_124916` | 480 scans, 0 failed; about 3–6 s and 3.98 GB GPU per scan. The latent score equalled the published two-prompt call on every scan |
| Analysis | `runs/PX04_analysis_*` (one per model) | development set only |

**Development set:** 278 patients (32 report-positive), from `runs/EM3_cohort_20261221_130429/development_set.csv`.
The physician cohort, the reserve and reader-seen patients were scored but **not analysed**.

## 1. Presence (reference: CT-RATE report-derived label)

| Model | ens_embed (primary) | ens_mean | Single pairs | Frozen rule outcome |
|---|---|---|---|---|
| COLIPRI | **0.827** | 0.829 (diff CI −0.002 to 0.006) | 0.804–0.825 | no alternative beat ens_embed; ens_embed kept |
| CT-CLIP | **0.751** | 0.753 (diff CI −0.001 to 0.005) | 0.726–0.771 (pair0 CI −0.035 to 0.071) | ens_embed kept |

**Densitometry on the same 278 patients** (EM3 sampling proxy; mixed fast/full masks):

| Measure | AUROC |
|---|---|
| LAA-950 | 0.704 (soft kernels only: 0.755) |
| LAA-910 | 0.660 |
| Perc15 | 0.619 |

**Reading this table:**
- The reference is report text written at the same hospital whose reports trained both CLIP models (02b). This favours the CLIP models over densitometry; it is not evidence that they see emphysema better.
- Published validation-split results (NV-Reason-CT paper appendix): CT-CLIP AUROC 0.743 and COLIPRI 0.769. Our CT-CLIP value is close to that. Our COLIPRI value is higher, with different prompts and a different patient subset.
- These AUROCs come from 32 positives. Patient-bootstrap intervals are wide (see `analysis.json`).
- In this split, prompt selection had already been done once by the CT-CLIP authors (Fig 4b). This is not a held-out result.

## 2. Subtype and distribution prompts (descriptive only)

| Target | Report-mention positives in development | COLIPRI ens_embed | CT-CLIP ens_embed |
|---|---|---|---|
| Centrilobular | 0 | — | — |
| Paraseptal | 5 | 0.98 | 0.78 |
| Panlobular | 0 | — | — |
| Bullous | 1 | 0.97 | 0.95 |
| Upper predominance | 8 | 0.85 | 0.71 |
| Lower predominance | 2 | 0.64 | 0.67 |

All targets have fewer than 10 positives, so the plan keeps them descriptive. **The subtype scores are not specific.**
Spearman correlation with the presence score:

| Prompt group | COLIPRI | CT-CLIP |
|---|---|---|
| Subtype prompts | 0.83–0.90 | 0.97–0.99 |
| Predominance prompts | 0.63–0.65 | about 0.80 |

So a high "paraseptal" score mostly re-states "emphysema present". With 0 centrilobular and 0 panlobular mentions, the
subtype prompts cannot be checked on this data at all.

## 3. Minimal case (EM5; the case document is kept locally)

Both models score it below most report-negative development scans: COLIPRI ranks it at 39 % of report-negatives,
CT-CLIP at 22 %. **Neither flags it.**

## 4. Conclusions within the plan

- The frozen prompt form for EM3 and EM4 is **ens_embed** for both models.
- No accuracy claim is made. Confirmation is planned on the physician-graded cohort.

## Correction 2026-12-21 (COLIPRI score scale)

EM7 (`docs/emphysema/20_reconstruction_robustness.md`) found that `scripts/emphysema_clip_scores.py` computed COLIPRI pair scores
as sigmoid(margin × temperature); the COLIPRI package (`colipri/model/multimodal.py`, `classify`) divides by the temperature.
CT-CLIP's convention (× exp(t)) was right. The script now uses the per-model convention, and a CPU `rescore` command recomputed
COLIPRI from the stored embeddings: `runs/PX04_colipri_emphysema_rescored_20261221_165222`. The original run is kept unchanged.

| COLIPRI "emphysema", development 278 / 32 | Old scale | Package convention |
|---|---|---|
| ens_embed AUROC (primary) | 0.827 | 0.827 (ranks identical, ρ = 1.000) |
| ens_mean AUROC | 0.829 | 0.826 |
| single pairs | 0.804–0.825 | 0.804–0.824 |
| score range | 0.495–0.513 | 0.017–1.000 |

The frozen rule outcome (ens_embed kept) does not change. Subtype ens_mean values change more (lower predominance 0.717 → 0.671);
subtype scores were already documented as uninformative.
