# P02 decision gates

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> Version 0.2, 2026-12-27 (S10, S11).
> No gate is open. A gate opens only with the lead's written approval.

| Gate | Before | What must be decided or proven | Who | State |
|---|---|---|---|---|
| **G1 Still worth asking** | P2-S2 | New literature search; S34 read in full; smallest relevant gain | Lead, faculty | **Open** |
| **G2 Reference** | P2-S4 | Form, "trace" rule, two readers and a third | Faculty, radiologists | **Open** |
| **G3 Source** | P2-S4 | Permission; exposure audit written per source and exact model version | Sponsor, institution | **Open** |
| **G4 Reachable size** | P2-S5 | Reading time, agreement and number of positive patients | Statistician, lead | Not reached |
| **G5 Method freeze** | P2-S6 | Prompts, preprocessing, features, QCT region, failure codes, lung coverage minimum, eligibility of P2-E10 | Methods team, lead | Not reached |
| **G6 Test freeze** | P2-E1 to E8 | F\* and S\* named and locked; statistical plan final | Statistician, lead | Not reached |
| **G7 Joining data** | Analysis | Outputs and reference both locked | Statistician | Not reached |
| **G8 Submission** | Manuscript | New search; overlap with P01 disclosed | All authors | Not reached |

## 1. Decisions needed to freeze P02

1. **Go on at all?** Our pilot did not show a gain over the best single model, and a close preprint exists. *Recommendation: plan only, until G2 and G3 are met.*
2. **Smallest relevant gain** in AUROC (0.05 is a placeholder).
3. **"Trace" emphysema:** present or absent in the main analysis?
4. **Test source** with written exposure status.
5. **Number of positive patients.** *For a true gain of 0.05, between 60 and 275 positives are needed, depending on an unknown correlation. Recommendation: set it after feasibility.*
6. **QCT region** for the main model. *Recommendation: Method A, with C as the sensitivity analysis.*
7. **VLM candidate:** keep COLIPRI, or repeat the document review shortly before the freeze? *Recommendation: repeat the review; no new model runs for it.*
8. **Supervised comparator (P2-E10):** try to meet the conditions, or limit the claim? *Recommendation: clarify license and exposure of S46 first.*
9. **Readers and time:** about 250 hours for 450 patients.
10. **Common feasibility group with P01:** wanted or not? *Main cohort and test stay separate in any case.*
11. **Unknown exposure:** leave the source out, or show it as a labeled secondary analysis?
12. **Margin for maintained accuracy** between reconstructions.

P02 can be frozen without P01.

## 2. When to stop or reduce

- A paper answers P2-RQ1 with physician labels and QCT.
- No test source with acceptable exposure.
- Fewer than two independent readers.
- The needed number of positive patients cannot be reached.

**Nothing is reduced automatically.** A smaller, descriptive version needs a review, a new version and approval.
