# PX05: NV-Reason-CT and MedGemma 1.5 4B - emphysema feasibility probe - PLAN (frozen 2026-12-21, before any answer was read)

1. **Question:** can each model mention emphysema without being asked, answer when asked, describe the appearance, name a subtype, give a distribution, express uncertainty, and tell emphysema from cysts or other low-attenuation areas?
   **Decision it informs:** whether a larger generative-model experiment on the physician cohort is worth running, and with which prompts.
2. **Models:**
   - NV-Reason-CT (configs/nvreason_ct_v1.json, pinned revision): native 3D cube, 384 mm. Reasoning is on for P0 only.
   - MedGemma 1.5 4B (configs/medgemma_ct_v1.json): 85 uniformly sampled axial slices, official notebook representation, unchanged.
   - Greedy decoding.
3. **Scans:**
   - (a) the minimal-emphysema case (reader-graded, development);
   - (b) the 3 reader-graded "absent" development cases;
   - (c) 8 DEVELOPMENT patients from EM3 development_set.csv: 4 report-positive and 4 report-negative, drawn with seed 20261221 by the command below. No measurement or model output is used in the draw;
   - (d) the reconstruction pairs of EM4 (prompts P0, P2, P4, P5 and P7 only).
   - Earlier use: development only. The physician cohort and the RESERVE are not used.
4. **Reference:** none for accuracy. This is a feasibility probe. Report labels and the one reader grade are shown next to the answers only when the results are written up, never to the model.
5. **Prompts:** configs/emphysema_lvlm_probe_v1.json (sha256 61bb6302179e7050…). P0–P7, each its own conversation. P0, P1 and P3 do not mention emphysema; P2 and P4–P7 do. No example text.
6. **Measures (descriptive):**
   - spontaneous mention (P0 / P1 / P3) vs explicit answer (P2);
   - first-line answers to P2 and P7;
   - keyword flags for subtypes, lobes and uncertainty;
   - readable-answer rate;
   - seconds, peak GPU memory, tokens, truncation;
   - input coverage: the NV-Reason-CT cube cut-off; the MedGemma slices sampled out of the total.
   - Plausibility of the morphology described is NOT scored automatically; it is listed for physician review.
7. **Rule for "better":** none. Feasibility only. A model or prompt goes forward only if most answers are readable and it is not truncated. Accuracy is decided later on physician labels.
8. **Run command:** `environments/<env>/Scripts/python.exe scripts/emphysema_lvlm_probe.py {nvreason|medgemma} --qc-run <verified QC run> --cases ... --label ...`. Output: runs/PX05_*.
9. **Result file:** docs/prompt_tests/PX05_emphysema_lvlm_RESULT.md
10. **What this test may claim:** what the models output, how fast, and with what coverage.
    **What it may not claim:** accuracy, subtype or distribution ability, or that a correct yes means correct localisation.
11. **Confirmation planned:** on the physician cohort after grading (stage B, separately).

Changes after freezing: none
