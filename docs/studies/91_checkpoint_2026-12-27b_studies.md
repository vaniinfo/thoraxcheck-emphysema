# Supervisor checkpoint, 2026-12-27, second round: study plans version 0.2

> **STOP FOR SCIENTIFIC/FACULTY REVIEW — PLANNING ONLY / NO RESEARCH EXECUTION AUTHORIZED.**

*For the scientific reviewer and the project lead. Handoff commit `bf4d011`, tasks S07–S12. Documents, public literature and arithmetic only. The [first checkpoint](90_checkpoint_2026-12-27_studies.md) is kept unchanged as history.*

## 1. Summary

- **P01:** the question moved from "how much does the average change?" to "how often do masks err, and what does this do to a single patient?". The formula was corrected. Recommendation: feasibility stage, after approval.
- **P02:** a supervised emphysema model with public weights was found (S46). It becomes a conditional comparator. Recommendation: postpone; plan only.
- **Viewer:** one narrow behavior of v1.18 is accepted (D56). The viewer as a whole is still a candidate.
- **Both studies are blocked** by the same missing items: sponsor, permission, new patients, reviewed masks, readers, statistician.

## 2. Tasks

| Task | State | Main result |
|---|---|---|
| S07 Viewer decision | Done, records only | D56; note in [parenchyma/90](../parenchyma/90_checkpoint_2026-12-27.md) §4 with limits of the implementation |
| S08 P01 rigor | Done, draft | [Protocol 0.2](P01_anatomical_exclusion_reconstruction/02_protocol_DRAFT.md): formula, exact conditions, single-patient outcome, mask reference |
| S09 P01 sampling and size | Done, draft | [Statistical plan 0.2](P01_anatomical_exclusion_reconstruction/03_statistical_analysis_plan_DRAFT.md): narrow strata, weights, precision |
| S10 P02 comparator, literature | Done, draft | [Literature update](04_literature_update_2026-12-27.md); conditional P2-E10; choice rule for the primary comparison |
| S11 Contradictions | Done, draft | Section 5 |
| S12 Faculty material, checkpoint | Done, **not sent** | [Note](03_faculty_discussion_note.md), sheets [P01](05_concept_sheet_P01.md) and [P02](06_concept_sheet_P02.md) |

## 3. Checked arithmetic (algebra and invented numbers, no findings)

- C − A = 100 [L/(N − n) − L/N] − 100 l/(N − n), in percentage points.
- C − A/(1 − f) = −100 l/(N − n) is an **identity**. It is not evidence about anatomy.
- Up across 5 %: N − n + 20 l ≤ 20 L < N. Down: N ≤ 20 L < N − n + 20 l.
- These conditions agreed with direct comparison in 200,000 random invented cases. The worked examples were recalculated.
- Removing only dense tissue at f = 6 % adds at most 0.32 points to a scan just below 5 %.
- If 1 % of suitable patients lie in one narrow stratum, 2,500 must be measured to find 25.
- P02, true gain of 0.05: 60 to 275 positives (and as many negatives) for 80 % power. The span comes from an unknown correlation.
- Reading time at an assumed 12 minutes: about 111 hours (P01) and 250 hours (P02). P01 mask reference: 240–480 hours for 60 cases.

**No statistician has reviewed these numbers.**

## 4. Literature: what was read and what was not

| Item | State |
|---|---|
| S34 (closest preprint) | Still version 1. Relevant parts read. **Not found:** number of emphysema positives, interval for emphysema, number and blinding of readers, source names |
| S35, S36, S46 | Full text |
| S37 | Automatic extraction, not checked line by line |
| S47–S51, S53 | Abstract only |
| COLIPRI | About 89 % of the paper and the model card. Proceedings page not reachable |
| Exact queries | All PubMed queries of both rounds recovered. One web query of the first round was not |
| Corrected | S20: "6.2 %" is not certainly in points. S36 and S37 access levels raised |

One screener, an AI agent. A second pass by the same agent is not an independent check.

## 5. Contradictions resolved in the drafts

| Before | Now |
|---|---|
| Formula without the factor 100 | Corrected |
| "Effect beyond arithmetic" as a contribution | Dropped; the residual is an identity |
| D minus A components read as C minus A | Separated |
| Test of the direction of crossings | Removed from the tests; described with counts |
| P02 data plan allowed P01 patients in P02 development; the shared plan did not | **Not allowed.** Two narrow exceptions, only with earlier approval |
| "Exposure not possible if never published" | Withdrawn. Unknown stays unknown |
| E5 both fixed and chosen on development data | One rule on development data chooses F\* and S\*; both locked; nothing replaced after the test |
| Lung cut off by the model box: failure code or flag? | Below a fixed coverage: not evaluable. Above: kept and flagged |
| "Interval excludes +0.05" as proof against a gain | Only an **upper limit below** 0.05 counts |
| P02 shrinks to a part of P01 automatically | Only after review and as a new version |

## 6. Observed, concluded, supposed

**Observed earlier (exploratory, separate analyses, no new results)**
- C minus A: median −0.009 points; 11 scans up, 22 down (33 scans, "at or below").
- Sharp minus soft: median +9.06 points in 60 pairs. Exclusion changed the gap by a median of +0.29 points in 45 pairs.
- Adding LAA-950 to COLIPRI: +0.007 AUROC (−0.012 to 0.046), report labels, with a known fault in the bootstrap.

These use different scans, methods and counting rules. They are not steps of one causal test.

**Concluded:** an average alone is a poor main message for P01; the drafts cannot claim superiority over supervised tools; near 5 %, screening effort may decide whether P01 is feasible.

**Supposed, not tested:** mask errors matter more than the denominator; a VLM adds evidence when LAA-950 is low.

**Negative:** no gain of the combination shown; exclusion did not reduce the kernel effect.

## 7. Decisions requested (none is approved)

1. **P01:** the 13 points in its [decision list](P01_anatomical_exclusion_reconstruction/06_decision_gates.md). First: region, important difference, primary outcome, mask reference.
2. **P02:** the 12 points in its [decision list](P02_qct_vlm_complementarity/06_decision_gates.md). First: go on, postpone or stop.
3. **Reference rules:** "trace", third reader, one-step differences ([shared plan](01_shared_reader_reference_plan.md) §5).
4. **Viewer v1.18 as a whole.**

## 8. Next steps for people

1. Review PQ-05, then the other anatomical rows (38) and the usability items (31).
2. Discuss the faculty note. The lead decides whether and to whom it goes.
3. Find a statistician and a sponsor.
4. Ask a second person to repeat the literature screening.

## 9. Not done, and limits

- No scan opened; no measurement, segmentation, fitting, inference, download, contact or application. No viewer, engine, test, configuration or page changed.
- Limits of v1.18 were recorded, not repaired: an empty structure mask gives no warning.
- Numbers from earlier work were compared with released documents, not with run files.
- Physicians and faculty have not seen these drafts.

Test, privacy and frozen-item results: [STATUS](../../STATUS.md).

> **STOP FOR SCIENTIFIC/FACULTY REVIEW — PLANNING ONLY / NO RESEARCH EXECUTION AUTHORIZED.**
