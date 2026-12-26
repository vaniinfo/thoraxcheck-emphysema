# Emphysema extension: architecture (proposed, Phase 0)

Research framework only. Each engine writes its own run folder; only the evidence stage reads more than one.

```text
CT (NIfTI, HU verified by QC; laterality verified)
  |
  +-- Quantitative engine (CPU, core env)          src/lung_ct/emphysema/densitometry.py, quality.py
  |     TotalSegmentator masks (existing)           scripts/emphysema_quant.py -> runs/EM1_quant_*
  |     LAA sweep, Perc15, volumes, groups, suitability
  |     Phase 4: spatial.py (subpleural bands, clusters, regional distribution)  [experimental]
  |
  +-- VLM detection engine (GPU, one at a time)      existing runners + new emphysema prompt configs
  |     CT-CLIP (environments/ct_clip, scripts/run_ctclip.py)          -> runs/EM2_ctclip_*
  |     COLIPRI (environments/colipri, scripts/agent_classify.py)      -> runs/EM2_colipri_*
  |     raw similarities per prompt, pos / neg margin; never called probabilities
  |
  +-- LVLM interpretation engine (GPU)                existing runners + structured emphysema schema
  |     NV-Reason-CT (native 3D)   MedGemma 1.5 4B (multi-slice 2D; less CT-RATE overlap)
  |     Experiments A-C image-only (claim-blinded)   -> runs/EM3_lvlm_*
  |
  +-- Evidence assessment (CPU)                       src/lung_ct/emphysema/evidence.py (Phase 5)
        reads the three engines' run folders; claim-level SUPPORTING / REFUTING / UNCERTAIN / INSUFFICIENT_DATA;
        discordance list; deterministic rules first; provenance per evidence item     -> runs/EM5_evidence_*
        Experiments D-E (evidence-augmented, anchoring) are SEPARATE runs, never mixed into this stage

Visualization: overlay NIfTI per scan (EM1) -> canvas viewer v8 outline "Below -950 HU (inner lung)" (exists);
new overlays / dashboard panels need the lead's approval (docs/REVIEW_PAGE_FORMAT.md).
Physician review: blinded package first (plain images, no model or quantitative output), assisted package second.
```

## Isolation rules

| Rule | How it is enforced |
|---|---|
| Quantitative engine never sees model output | it reads only CT, masks, QC and config; reference labels are copied into its output as context and not read by any calculation |
| Image-only VLM / LVLM runs never see measurements | their configs contain prompts and image settings only; evidence-guided slice selection is a separate, labelled condition |
| Only the evidence stage combines | it reads run folders by path; every input path and hash goes into its manifest |
| Synthetic / wrong suggestions (Experiment E) | own run prefix (`EM6_anchor_*`), never read by the evidence stage or by any reader page |
| Correlated sources | CT-CLIP, CT-CHAT, COLIPRI and NV-Reason-CT share CT-RATE training data and, in part, encoders (`06_model_selection.md`); agreement between them is not treated as independent confirmation |

## Environments and GPU

Core (`.venv`) for the quantitative and evidence stages. GPU stages run one at a time in their existing environments
(`environments/ct_clip`, `colipri`, `nvreason`, `vlm`), as in `run_full_pipeline.sh`. Peak GPU memory is recorded per
run; resolution, coverage and precision are fixed in each config and never changed silently.
