# P02 experiment registry

> **DRAFT / PROPOSED — NOT FROZEN OR AUTHORIZED FOR EXECUTION**
> **Every entry is BLOCKED.** Each needs its own approval. Times are planning assumptions for people, after access exists.

## 1. Preparation stages

| ID | Stage | Needs first | Output | Stop if | Assumed time |
|---|---|---|---|---|---|
| P2-S1 | Literature and exposure audit | – | Updated matrix; exposure table per source | A paper answers P2-RQ1 | 2–3 weeks |
| P2-S2 | Reference protocol and permissions | Faculty decisions; readers named by role | Frozen form and rules | Fewer than two readers | 3–4 weeks, plus ethics review |
| P2-S3 | External source | Sponsor | Approved access | No source with acceptable exposure | **Months, uncertain** |
| P2-S4 | Reading feasibility (15–30 patients) | S2, S3 | Time, agreement, share of "cannot decide" | Readers agree too poorly to form a reference | 2–3 weeks |
| P2-S5 | Freeze of preprocessing, prompts and features | S1–S4, development readings | Frozen settings | Failure rate too high | 2–3 weeks |
| P2-S6 | Development fitting | S5 | Frozen models; strongest single method named | See section 3 | 2–3 weeks |
| P2-S7 | Freeze of the statistical plan | S6, statistician | Final sample size | Size not reachable | 1–2 weeks |

## 2. Experiments

| ID | Comparison | Question | Data | Main endpoint | Status |
|---|---|---|---|---|---|
| **P2-E1** | Whole-lung LAA-950 | RQ1, RQ2 | Locked test | AUROC | Blocked |
| **P2-E2** | QCT model | RQ1, RQ3 | Development, then test | AUROC | Blocked |
| **P2-E3** | CT-CLIP | RQ1 | Test | AUROC | Blocked |
| **P2-E4** | COLIPRI | RQ1 | Test | AUROC | Blocked |
| **P2-E5** | QCT + COLIPRI | **RQ1 (primary)** | Development, then test | **ΔAUROC against the strongest single method** | Blocked |
| **P2-E6** | QCT + CT-CLIP | RQ1 | Development, then test | ΔAUROC | Blocked |
| **P2-E7** | Regional QCT | RQ5 | Test | Descriptive, by region | Blocked |
| **P2-E8** | E1–E6 on paired images | RQ4 | 50–100 confirmed pairs | Stability **and** accuracy | Blocked |
| **P2-E9** | Blinded discordance review | RQ5 | Test, after locking | Table of reasons | Blocked |

## 3. Details

**P2-E1, E2.** *Needs:* reviewed masks and suitable scans. *Confounders:* kernel, slice thickness, mask errors. *Success:* value or failure code for every patient. *Resources:* ordinary computer; graphics card for new masks.

**P2-E3, E4.** *Needs:* license check, frozen prompt, frozen input box. *Confounders:* hidden training overlap; lung outside the box; other disease that changes the score. *Success:* score or failure code for every patient, identical on a repeated run. *Stop:* exposure of the test source is confirmed. *Resources:* one graphics card; runs one after the other.

**P2-E5 (primary).** *Success:* the comparison is completed as fixed, whatever its direction. *Would falsify the idea:* upper interval limit below the smallest relevant gain. *Stop before the test:* development shows that the combined model is not usable, for example unstable coefficients; then report the single methods only. *Confounders:* different spectrum in development and test; "trace" rule.

**P2-E6.** As E5, secondary.

**P2-E7.** *Limit:* the VLMs have no checked regional output, so this is QCT only. Not to be mixed with the lobar measurements of P01.

**P2-E8.** *Needs:* one confirmed acquisition per pair. *Would falsify the idea:* small score change with a loss of accuracy. *Stop:* fewer than 50 confirmed pairs; then descriptive only.

**P2-E9.** *Needs:* all results locked. *Limit:* explanations, not proof. No model is changed afterwards.

**Reading load:** about 180 hours for 450 patients at 12 minutes per reading, before the third reader. This assumption is measured in P2-S4.

## 4. Existing work that is not in this list

EM6, EM12, PX04–PX08 and the preprocessing tests are finished development work ([19](../../emphysema/19_statistical_audit.md), [33](../../emphysema/33_cohortB_results.md), [40](../../emphysema/40_D3_preprocessing_RESULT.md)). They used report labels or no reference. They are not repeated and are not stages of P02.
