# P02: Complementary Assessment of Emphysema Using 3D Vision-Language Models and Quantitative Chest CT

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S10, S11).

## In plain words

There are two very different ways for a computer to look for emphysema on CT:

- **Quantitative CT (QCT)** counts very dark voxels. It is easy to explain, but it reacts strongly to scanner settings and can miss small visible disease.
- **A 3D vision-language model (VLM)** has learned from many scans and their reports. It gives a score for how well a scan matches a phrase such as "emphysema". It may notice patterns, but it cannot easily explain them.

**The question:** judged by independent physicians, does a combination of both agree better than the **best single method that we test**, not just better than the weaker one? Specialized networks trained for emphysema exist. Without testing one on the same patients, we cannot claim to beat them.

## Possible contribution

Automatic emphysema detection, disagreement between visual and density assessment, and the idea of combining images with QCT are **already published**. P02 could add:
1. a fair test of the *added value* against the strongest single method, chosen on development data and locked before the test;
2. test patients whose possible use in model training was checked;
3. a reference from at least two blinded physicians, not from reports or from LAA-950 itself;
4. stability **and** accuracy across reconstructions of the same scan.

See the [novelty matrix](01_novelty_matrix.md). One preprint of December 2026 is close.

## What we have seen so far

All results are exploratory. **No physician reference was used.** Labels came from reports by a text classifier. The scans come from the same hospital source as the training data of the models.

| Statement | Kind | Population | Source |
|---|---|---|---|
| AUROC against report labels: COLIPRI 0.827 (0.750–0.895), CT-CLIP 0.751 (0.657–0.837), LAA-950 0.704 (0.606–0.790) | Exploratory | 278 development patients, 32 report-positive | [19](../../emphysema/19_statistical_audit.md) §1 |
| COLIPRI minus LAA-950: +0.123 (0.009 to 0.234). **Not significant after Holm correction** (p = 0.17) | Exploratory; correction applied | same | [19](../../emphysema/19_statistical_audit.md) |
| Adding COLIPRI to LAA-950: +0.142 (0.049 to 0.254) | Exploratory | same, out of fold | [49](../../emphysema/49_cv_complementarity_audit.md) |
| Adding LAA-950 to COLIPRI: +0.007 (−0.012 to 0.046) | **Negative: no gain shown over the best single method** | same | [49](../../emphysema/49_cv_complementarity_audit.md) |
| The intervals of the two added-value results are flawed: copies of one patient could fall into training and test folds | **Known defect** | same | [49](../../emphysema/49_cv_complementarity_audit.md) §4 |
| LAA-950 came from a faster, less exact segmentation in 246 of 278 patients | Limitation | same | [14](../../emphysema/14_physician_cohort.md), [19](../../emphysema/19_statistical_audit.md) |
| Scores moved less between sharp and soft images than LAA-950: median 0.277 SD (COLIPRI), 0.124 SD (CT-CLIP), 2.76 SD (LAA-950) | Observation; **stability is not accuracy** | 60 pairs, 48 report-negative | [33](../../emphysema/33_cohortB_results.md) |
| Scores also move when only the position of the input box changes: median 0.173 SD (COLIPRI), 0.268 SD (CT-CLIP) | Limitation | 277 scans | [40](../../emphysema/40_D3_preprocessing_RESULT.md) |
| In a few scans the standard input box cut off part of the lung | Defect of the standard preprocessing | COLIPRI 1, CT-CLIP 4 of 277 | [40](../../emphysema/40_D3_preprocessing_RESULT.md) |
| Choice of prompt changes generative answers; MedGemma answered the same on black images as on real ones; answers did not depend on the slices chosen | **Negative** | small probe sets | [PX05](../../prompt_tests/PX05_emphysema_lvlm_RESULT.md), [PX06](../../prompt_tests/PX06_slice_selection_RESULT.md), [PX07](../../prompt_tests/PX07_medgemma_conditioning_RESULT.md) |
| NV-Reason-CT did not keep to the requested format, and its severity answer often contradicted its own presence answer | **Negative** | small probe set; 60 pairs | [PX08](../../prompt_tests/PX08_nvreason_structured_RESULT.md), [33](../../emphysema/33_cohortB_results.md) |
| Methods can detect minimal emphysema | **Not shown.** One local case study was inconclusive | – | [RESEARCH_TOPICS](../../../RESEARCH_TOPICS.md) R01 |

**Warning from outside data:** in the closest preprint (S34), the same two models reached lower values against *radiologist* labels in another population: COLIPRI 0.711 and CT-CLIP 0.545. Our report-label values are probably optimistic.

## Feasibility

| Need | State |
|---|---|
| Models, code, input checks | Exist from earlier work; versions recorded |
| Physician-labeled development set | **Missing** |
| Independent test set with a known exposure status | **Missing.** CT-RATE and NLST do not qualify |
| Readers: about 250 hours for 450 patients, with third reader, repeats and pairs | **Missing** |
| Supervised comparator | One model with public weights found (S46); conditions not yet met ([protocol](02_protocol_DRAFT.md) §2) |
| Sponsor and permissions | **Missing** |

**Main risks:** no gain over the best single model (our pilot suggests this); too few positive patients; a competitor publishes the same analysis; hidden overlap with training data.

Next: [protocol](02_protocol_DRAFT.md) · [statistics](03_statistical_analysis_plan_DRAFT.md) · [experiments](04_experiment_registry.md) · [data](05_dataset_reference_plan.md) · [decisions](06_decision_gates.md)
