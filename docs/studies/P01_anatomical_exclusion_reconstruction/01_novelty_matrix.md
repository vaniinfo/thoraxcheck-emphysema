# P01 novelty matrix

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**

*Version 0.2, 2026-12-27.* *Source numbers (S01–S53), access level and DOIs are in the [literature record](../00_literature_search_2026-12-27.md) and its [update](../04_literature_update_2026-12-27.md). Targeted search of 2026-12-27; "not identified" is not proof of absence.*

**Labels:** *established* = answered by earlier work. *Incremental* = known in part; we could add detail. *Uncertain* = we could not tell from what we read. *Contradicted* = earlier evidence speaks against the idea.

| Aspect | Label | Earlier work | What is left for P01 |
|---|---|---|---|
| LAA-950 as a density measure | Established | S04, S12, S32 | Nothing |
| Automatic lung masks | Established | S06, S07 | Nothing |
| Leaving out large airways and vessels | **Established practice** | S04 and S06 require it | Not a new method. Method A is our no-exclusion comparator |
| Programs differ from each other | Established | S06 (±0.46 points under controlled conditions), S07 (−7 to 14 %), S08, S09 | Which anatomical step causes how much |
| Size of "with minus without exclusion", same mask and program | **Uncertain** | Not identified for LAA-950. S11 has both masks in healthy adults, but reports no such effect. S10 removes airways only | **Main question, P1-RQ1** |
| Smaller denominator raises the percentage | **Arithmetic, not a finding** | – | Nothing. *A ÷ (1 − f)* is an identity and is not a contribution |
| Effect of mask **errors** on LAA-950, judged by people | **Uncertain** | Not identified for this comparison. S07 reports lobe errors | **Core of the proposed contribution, P1-RQ6** |
| Size of the change in the single patient | Uncertain | Not identified | P1-RQ1b |
| Crossing of 5 % caused by the region alone | Uncertain; probably rare | S23–S25 study the cutoff, not the region | P1-RQ2 |
| Sharp kernels raise LAA-950 | Established | S12–S18 | Nothing |
| Exclusion reduces the kernel effect | **Contradicted by our own pilot data**; no outside study identified | [77](../../parenchyma/77_kernel_exclusion_pairs.md): +0.29 points, the other direction | P1-RQ3 as an estimate with an interval, not as a hoped-for benefit |
| Visual reading and LAA-950 disagree | Established | S05, S23–S27 | Does the *region definition* change the agreement? P1-RQ4 |
| 5 % identifies emphysema | **Contradicted as a general rule** | S05, S23, S24: poor to moderate agreement | Used only as a descriptive reference |
| Trimming the lung edge is harmless | **Contradicted by our synthetic test and by edge disease** | [66](../../parenchyma/66_edge_experiment_stage1_results.md); paraseptal emphysema lies at the edge (S02) | B and D stay secondary |
| Accuracy of the excluded masks in emphysema | Uncertain | Reference sets are listed in [37](../../parenchyma/37_segmentation_reference_inventory.md); not used | P1-E06 |
| Lobar differences | Incremental, weak | S07, S29–S31 show large errors and only moderate reader agreement | Exploratory only |

## Closest studies

- **S06 (Kirby 2020)** answers whether programs agree when all of them exclude vessels and airways. It does not say what exclusion itself does.
- **S11 (Bedei 2026)** has the closest pair of masks. It has no emphysema, no effect on LAA, no reconstruction pairs and no readers.
- **S13 (Bakker 2023)** has the closest reconstruction pairs. It does not vary the region.

## Conclusion

1. **The broad question is not new.** "Does anatomical exclusion matter?" would be judged as known practice.
2. **The narrower question can be defended:** *How often does exclusion change the result of a single patient by a meaningful amount or move it across 5 %, and how much of that is caused by mistakes in the masks?*
3. **It may be too small for a full paper.** In our pilot data the change is far smaller than the kernel effect. The bias between programs in S06 is of similar or larger size, in another population.
4. **Recommendation:** go on to the feasibility stage. Decide there between a full paper, a technical note, or a part of a larger validation paper.
5. **Allowed wording:** "we did not identify a study that…, using the search in Appendix X". Never "the first study".
