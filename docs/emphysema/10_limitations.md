# Emphysema extension: limitations (kept current)

1. Reference standard: 4 physician-graded scans, 1 reader, 1 positive. No accuracy result is possible yet.
2. CT-RATE labels come from report text (a fine-tuned classifier), not image review; "not mentioned" is coded 0.
3. One hospital, one public dataset; CT-RATE validation scans are an internal test for CT-RATE-trained models.
4. Mixed reconstruction kernels; some studies have only a sharp kernel. Our "soft" kernels (Br40f, Br44f, B) are not on
   QIBA's smooth-kernel list, so LAA-950 is not directly comparable with COPDGene-protocol values.
5. Slice thickness is not in the CT-RATE metadata; it is inferred from the series description where written.
6. Inspiration level, spirometry and smoking history are not available; the inflation check is indirect.
7. Lobe and airway masks are TotalSegmentator predictions, not checked by a reader.
8. Some scanners store values clipped at -1024 HU; this does not change LAA or Perc15, but slightly raises mean / SD.
9. Low attenuation is not emphysema (air trapping, cysts, noise, partial volume and segmentation errors also produce it).
10. No validated LAA-950 cut-off for clinical severity exists (Fleischner 2025); none is used.
11. (2026-12-21) The sharp kernel raises LAA-950 by a median of 8.6 points against the soft reconstruction of the same
    acquisition (EM4, 15/15 pairs). Sharp-kernel values are not comparable with soft-kernel values and are not corrected.
12. The physician cohort (EM3) is enriched and unpowered: it cannot give prevalence, population sensitivity or
    specificity, or predictive values. It is 55 soft / 5 sharp, and 52 of its 60 patients were used in TR02.
13. The cohort's sampling proxy for the 52 calib400 scans comes from fast-mode (3 mm) masks with a trachea-only
    airway exclusion. It is used for strata only, not as a result.
14. CT-CLIP, COLIPRI and NV-Reason-CT were trained on the CT-RATE training split from the same hospital. The authors
    state that validation patients are separate, but the reports share style and the CT-CLIP prompt was chosen on
    this split. MedGemma's training-data overlap is Unknown (06b).
15. Subtype references (centrilobular, paraseptal, panlobular, bullous, lobar predominance) are report-text mentions
    with fewer than 10 positives in the development set. Centrilobular and panlobular have none.
16. The minimal-emphysema finding (EM5) is a single case. Its abnormality location is unverified.
17. ~~Six of the 11 pilot sources could not be re-checked voxel-by-voxel against CT-RATE.~~ Resolved 2026-12-21: 11 / 11 identical after authorized download (13).
18. (Phase 3) Cohort A's 33 TR02 fit-half patients had their report labels used to fit a COLIPRI emphysema cut-off; any model-vs-physician number on them is optimistic-biased. The emphysema report label of nearly every CT-RATE validation patient has been read in aggregate tables; Cohort C is "never imaged", not "never looked at" (21).
19. PX06 uses MedGemma, the only installed model that takes chosen slices. In PX07, its emphysema presence answer did not change across the tested image conditions (including all-black images) in the 85-slice format; it followed the question framing (this does not show that it ignores all image information). A negative PX06 does not show that slice selection cannot help another model. The dev12 scans are soft kernel, so S2–S4 kernel sensitivity is untested.
20. NV-Reason-CT does not follow structured output instructions (PX08 / PX08b); its severity grade is almost constant ("mild").
21. The minimal case's sharp reconstruction is "same acquisition, probable" (no acquisition id in CT-RATE); laterality and masks are carried over from the soft scan on the identical grid.
22. Cohort B has 3 report-positive patients of 15; presence agreement across kernels is mostly agreement on negatives.
23. Reader recall: in paired reading (EM9 order) a reader may recognise the second reconstruction of a patient.
24. (Phase 4) **Crop coverage.** CT-CLIP and COLIPRI centre-crop 360–384 mm. On 6 of 481 PX04 scans (chest + abdomen, 664–785 mm), they saw under half the lung where measured. The scores of those scans describe partial lung. The effect on EM6 is ≤ 0.0015 AUROC. Other long scans (154 over 360 mm) lose ≤ 0.03 % of lung where measured; only 148 scans have masks (doc 20 §4.5).
25. (Phase 4) **Multiplicity.** None of the 7 EM6 comparisons was prespecified. After Holm correction, only COLIPRI − Perc15 stays below 0.05, and its CI is wide. No confirmatory superiority claim is possible (doc 19 §9).
26. (Phase 4) **Pilot scope.** The 14 + 2 page pilot (12 Cohort A scans plus two reconstructions of one further case in stage A; corrected 2026-12-22 from "12 + 2") tests workflow, burden and agreement feasibility. It is not clinical validation, and its readers' judgements are not a reference standard until adjudication rules are set.
27. (Phase 4) **Cohort B sampling.** Pairs are "probable same acquisition" from 16 identical metadata fields; CT-RATE has no acquisition UID. Uncertain-kernel pairs are analysed separately. The 45 new pairs are development patients, so Cohort B is not independent of model or prompt choice.
28. (Phase 4) **Segmentation is a prediction.** Arms B and C of EM12 map one reconstruction's TotalSegmentator mask onto the other by geometry, without registration. A mapping is accepted only when body Dice ≥ 0.95 and the centroid offset is ≤ 3 mm.
29. (Phase 4) **NV-Reason-CT presence-only.** Severity and subtype outputs are removed from active use. Their almost-constant "mild" grade cannot be read as an assessment.
30. (Phase 4) **Coverage is unknown for most scored scans.** EM16 measured model-input coverage only where a full lobe mask exists (229 of 527 scored scans). The other 298 are "unknown", not "adequate". Three reliable-mask scans lose 51–86 % of the lung in COLIPRI / CT-CLIP preprocessing (doc 20 §4.5b).
31. (Phase 4) **Lung-centred inputs are not neutral.** On scans already fully covered, re-centring the crop on the lung moves margins by up to 0.9 development SD, and lung-fit resampling shifts CT-CLIP upward on every tested scan (EM18, doc 32). A coverage fix would change scores for reasons other than recovered lung.
32. (Phase 4) **Texture experiment scope.** EM17 uses 6 pairs and artificial transformations that do not reproduce a reconstruction kernel; the model-grid texture values are an approximation (doc 32).
33. (Phase 4) **EM12 consistency is not accuracy.** The 60-pair agreement figures (ICC 0.94 COLIPRI, 0.98 CT-CLIP, 0.12 LAA-950) are dominated by report-negative pairs (48 of 60) and have no physician reference (doc 33).
34. (Phase 5) **Coverage now measured for 476 of 527 scored scans** (EM16 229 + EM21 247). The 51 EM3 reserve scans remain unknown pending approval. Item 30 is superseded in its counts; its warning still applies to the 51 (doc 39).
35. (Phase 5) **Placement sensitivity.** In D3, moving the crop so that the lung is centred changed COLIPRI and CT-CLIP scores on fully covered scans by a typical 0.17 and 0.27 development SD, with no consistent direction. Any comparison of model scores across preprocessing choices carries this sensitivity (doc 40).
36. (Phase 5) **D3 subgroup intervals.** Three of the by-reconstruction intervals exclude zero; there are many comparisons, no multiplicity adjustment and small subgroups. They are observations, not findings (doc 40 §7).
37. (Phase 5) **Geometry exclusions rest on indirect evidence.** case059_a_2's true slice spacing is unknown; the exclusion follows from anatomical proportions outside the range of 8 reference scans, not from a confirmed header error (doc 34).
38. (Phase 6) **Coverage is relative to the acquired volume.** "Fully covered" means the TotalSegmentator lung within the acquired CT lies inside the model input; it does not mean the patient's whole anatomical lung was scanned. The 99.9 % / 99.0 % bands are engineering QA definitions, not clinically validated thresholds (doc 39).
39. (Phase 6) **Placement vs reconstruction sensitivity is a descriptive side-by-side.** D3 (277 development scans, crop placement) and Cohort B (60 patients, sharp vs soft reconstruction; 45 of them also in D3) differ in cohort, perturbation and label mix; no ratio between them is a tested quantity (doc 40 §10).
40. (Phase 6) **Crop-placement sensitivity is a model limitation.** The preprocessing workstream is closed: original preprocessing with coverage flags is retained; no further crop-offset, lung-fit, texture or threshold experiments (Phase 6 brief §3).
41. (Phase 6) **EM3 reserve coverage stays unknown** (51 scans), by decision; they remain excluded from segmentation and coverage processing.
42. (Phase 7) **Complementarity is exploratory and limited.** Adding COLIPRI to LAA-950 raised out-of-fold report-label AUROC by 0.142 (CI 0.049–0.254); adding LAA-950 to COLIPRI by 0.007 (−0.012 to 0.046). This does not show that combining beats COLIPRI alone. The bootstrap CI let patient copies cross folds, LAA-950 used proxy masks for most patients, the COLIPRI score file had the later-corrected temperature scaling, and the analysis was not prespecified (doc 49).
43. (Phase 7) **The pilot cannot answer RQ4.** Its plan compares readers with each other only; a separate validation study is required (doc 50).
