# P02 novelty matrix

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S10, S11).

*Source numbers (S01–S53), access level and DOIs are in the [literature record](../00_literature_search_2026-12-27.md) and its [update](../04_literature_update_2026-12-27.md). Targeted search of 2026-12-27; "not identified" is not proof of absence.*

| Aspect | Label | Earlier work | What is left for P02 |
|---|---|---|---|
| AI detects or grades emphysema on CT | Established | S36–S39 | Nothing |
| A supervised grading model with public weights | **Established** | S46 (MIT) | Use as conditional comparator P2-E10 |
| A learned method follows visual grading better than LAA | Established for supervised networks | S35 (0.77 versus 0.47, partly the same patients as fine-tuning), S36 (AUROC 0.85 versus 0.49) | Whether a general VLM without emphysema training does too |
| VLM emphysema scores against radiologist labels | **Established in part, by a preprint** | S34: several models, presence and severity | Comparison with QCT on the same patients |
| Visual and density assessment disagree | Established | S05, S23–S28 | Nothing |
| Patients with visible disease and low LAA (and the reverse) | Established as groups | S27 | What a VLM score adds inside these groups: P2-RQ2, P2-RQ3 |
| Combining an image network with QCT | Established for lung function and COPD | S41, S47 | Physician-graded emphysema as the target |
| Combining image features with LAA for emphysema | **Uncertain:** the published result is circular | S40: labels were computed from LAA | A reference independent of LAA |
| Combination beats the **best** single method | **Uncertain; our pilot did not show a gain** | [49](../../emphysema/49_cv_complementarity_audit.md): +0.007 (−0.012 to 0.046) | **Main question, P2-RQ1** |
| Learned method is stable across dose and kernel | Established for one supervised method | S35 | VLM scores, **with** accuracy: P2-RQ4 |
| VLM stable across kernels | Uncertain | Our 60 pairs, no reference. S34 names kernels as a limitation | P2-RQ4 |
| Stability means correctness | **Contradicted in principle** | A constant score is perfectly stable | Always report both |
| VLM results on report labels hold for physicians | **Contradicted in part** | S34: lower values for the same models with radiologist labels, other population | A physician reference is required |
| Generative models give a usable grade | Contradicted by our probes; S34 reports weak exact agreement (0.462) for its own model | PX05–PX08 | Not part of the core design |

## Closest studies

- **S34 (preprint, 2026-12-04)** overlaps most. It compares many models, including COLIPRI and CT-CLIP, against radiologist labels, and grades severity. It is still version 1. We found no LAA comparator, no combination with QCT and no reconstruction test. Its severity scale is not the Fleischner scale. The number of emphysema positives and the reader design were not found, and overlap with training data cannot be checked. It is not peer reviewed. **Read it in full again before any freeze; a later version may close the gap.**
- **S35** already shows accuracy against visual scores together with robustness for a learned method against LAA. Reviewers will ask why a VLM is needed.
- **S41** already shows that adding QCT to a 3D network can help. The gain was small inside the training source and larger in COPDGene.
- **S40** must not be used as support for our idea, because its label is derived from its input.

## Two gaps in the present design that reviewers will notice

1. **Supervised comparator.** A network trained on visual grades (S35–S37, S46) may well be a stronger single method. S46 has public weights. *Proposal:* include it as P2-E10 only under the conditions of the [protocol](02_protocol_DRAFT.md) §2. Otherwise name the omission and limit every claim to the tested methods. S37 and S46 used COPDGene, so COPDGene is not an unseen test for them.
2. **COLIPRI may not be the best VLM at the time of the freeze.** In S34, RadFinder (0.786), NV-Reason-CT (0.771) and FlexiCT (0.744) scored higher in other patients. The list of candidates should be checked again shortly before the freeze, on documents only.

## Conclusion

1. **"Can AI detect emphysema?" and "Do AI and LAA differ?" are answered.** They are not our questions.
2. **Defensible question:** *Does QCT add to a frozen 3D VLM, or the VLM to QCT, beyond the strongest tested single method, against blinded physicians, in patients whose exposure was checked?*
3. **A null result is likely enough to plan for.** It would be useful only if the study is large enough to rule out a relevant gain.
4. **Recommendation:** keep P02 as a separate plan, start it later than P01, and stop it if no independent test source is found. If only a small reference set becomes available, a descriptive analysis without a claim about added value is possible, after review and as a new version.
5. **Allowed wording:** "we did not identify a study that…". Never "the first study".
