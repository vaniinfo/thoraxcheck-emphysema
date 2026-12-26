# PX05: NV-Reason-CT and MedGemma 1.5 4B, emphysema feasibility probe, RESULT (2026-12-21)

> **Disposition (2026-12-21, Phase 4 brief §12):** MedGemma emphysema configuration = EXPERIMENTAL — NOT SUPPORTED FOR ACTIVE ASSESSMENT (`configs/emphysema_active_pipeline_v1.json`, doc 27). Results below are kept unchanged as research findings.

**Plan:** `PX05_emphysema_lvlm_PLAN.md`, frozen before any answer was read. This is feasibility only. It makes no accuracy claim.

**Runs:**

| Model | Run | Answers | Failures |
|---|---|---|---|
| NV-Reason-CT | `runs/PX05_nvreason_emphysema_dev12_20261221_134726` | 12 scans × P0–P7 = 96 | 0 |
| MedGemma 1.5 4B | `runs/PX05_medgemma_emphysema_dev12_20261221_140214` | 96 | 0 |
| NV-Reason-CT, reconstruction pairs | `runs/PX05_nvreason_emphysema_recon_20261221_144815` | 30 scans × P0, P2, P4, P5, P7 = 150 | 0 (re-read: 0 changed) |

Raw text is saved before reading (`<case>/<prompt>_raw.txt`).

## Deviation from the plan (reader only, no model rerun)

The first-line reader accepted "Yes" only when followed by a space or a comma. NV-Reason-CT writes "Yes. Emphysema is
present …", so 4 answers (3 P2 and 1 P7: case033_a_2 "mild; ...") were read as "unreadable". The fix also accepts ".", ":" and ";". The saved raw text was
re-read with `emphysema_lvlm_probe.py reread <run>`.

| Run | Answers changed | Log |
|---|---|---|
| NV-Reason-CT | 4 | `reread_log.json` |
| MedGemma | 0 | `reread_log.json` |

The first table is kept as `answers_before_reread.csv`.

**Parser audit (later the same day):** reader v3 also marks a first line naming two options as "ambiguous" (MedGemma P7, 12/12). See `PX05_parser_audit.md`. Without the v2 correction the NV-Reason-CT P2 result would read 4/8 matching the report instead of 7/8.

## 1. Answers

**Key:**
- **E** = the answer contains "emphysema" or "emphysematous".
- **P2** = direct question; first line, with NV-Reason-CT's first-token P(yes).
- **P7** = Fleischner grade, first line.

**References** (not shown to the models):
- **R1** = reader 1 grade (RS01).
- **Rep** = CT-RATE report-derived label.

| Scan | Reference | NV-Reason P0 report | NV-Reason P2 | NV-Reason P7 | MedGemma P0 report | MedGemma P2 | MedGemma P7 |
|---|---|---|---|---|---|---|---|
| *12 individual-scan row(s) withheld (D5)* |

**Notes:**
1. MedGemma's P0 report for one scan says "large amount of subcutaneous emphysema" in the chest wall and neck, along with a large hiatal hernia and effusions. The keyword flag is triggered by subcutaneous emphysema, not lung emphysema. These findings are listed for physician review and are unverified.
2. **The P7 grade carries no information in either model.**
   - NV-Reason-CT answers "mild" on 11/12 scans, including all 7 where it had answered "No" to P2.
   - MedGemma answers "Trace: Mild centrilobular emphysema" on 12/12, which names two grades. Parser v3 keeps it as "ambiguous".
3. **MedGemma agrees with whatever it is asked.**
   - P2 is "Yes" on 12/12, including the 3 reader-absent and 4 report-negative scans.
   - P4 and P6 contain "emphysema" on almost every scan.
   - Without being asked (P0, P1, P3) it does not mention lung emphysema on any scan. On P1 it typically writes "The lung parenchyma appears clear".
4. **NV-Reason-CT answers are short.** P2–P5 are often a single word ("No", "Panlobular.", "Diffuse").
   - P3 (morphology, emphysema not named) is "No" on most scans.
   - On one scan it describes thin-walled cavitary lesions in both upper lobes. This is unverified.

## 2. Questions from the brief (minimal-emphysema track, section 8)

| Question | NV-Reason-CT | MedGemma |
|---|---|---|
| Does it mention emphysema spontaneously on the minimal case? | No (P0, P1, P3) | No; P0 says "Normal chest CT" |
| Does an explicit prompt change the answer? | No: P2 "No", P(yes) 0.00 | Yes: P2 "Yes … increased lucency, particularly in the upper lobes". It also says Yes on every other scan, so this is not evidence of detection |
| Does it flag one reader-absent scan? | Yes on P2 (0.84) and P4 "Panlobular" | Yes on P2, as on all scans |

**On the development scans, against the report label:**
- **NV-Reason-CT:**
  - P0 mentions emphysema in 4/4 report-positive and 1/4 report-negative scans.
  - P2 is Yes in 3/4 report-positive and 0/4 report-negative scans.
- **MedGemma:** does not separate the groups.

## 3. Feasibility measures

| Measure | NV-Reason-CT | MedGemma 1.5 4B |
|---|---|---|
| Readable first line (P2, P7) | 24/24 after the reader fix | 24/24 |
| Truncated answers | 1/96 (case046 P1, 512 tokens) | 14/96 (P3 6, P0 3, P6 3, P1 1, P5 1); mostly repeated sentences |
| GPU time for 96 answers | 813 s (P0 with reasoning 22–39 s; others 5–12 s) | 2647 s (about 21–28 s per answer) |
| Peak GPU memory | 12.5 GB | 17.4 GB |
| Input coverage | 384 mm cube. 6/12 scans have field of view outside it in-plane (16–86 mm total) and 3/12 in head–foot (19–22 mm). Whether lung was cut off is not checked | 85 of 231–541 axial slices (16–37 %), uniformly sampled |

## 4. Reconstruction pairs (NV-Reason-CT; P0, P2, P4, P5, P7)

Run: `runs/PX05_nvreason_emphysema_recon_20261221_144815`. Comparison: `runs/EM4_recon_compare_20261221_151243`.

**Run cost:** 150 answers, 0 truncated, 1320 s, 12.5 GB peak.

**Agreement between the sharp and soft reconstruction of the same acquisition:**

| Prompt | Pairs agreeing |
|---|---|
| P0, spontaneous mention | 15/15 |
| P2, yes/no | 15/15 |
| P4, subtype | 15/15 |
| P5, distribution | 15/15 |
| P7, grade | 14/15 (one pair: sharp moderate, soft mild) |

**Against the report label:**
- P2 is "yes" on both reconstructions of 2 report-positive patients.
- P2 is "no" on the third, although P0 mentions emphysema on both of that patient's scans. The same disagreement appeared in the pipeline run (doc 17).
- P2 is "no" on all 12 report-negative pairs.
- P4 names "panlobular" on 2 report-positive patients and on 1 report-negative patient.

**Comparison with LAA-950:** LAA-950 moves by a median of 8.6 points between the same reconstructions, while NV-Reason-CT's
answers do not change. This is consistency, not correctness. The model was trained on CT-RATE reconstructions of both kinds.

## 5. Conclusions within the plan

- **MedGemma 1.5 4B (this image strategy):**
  - It answers emphysema prompts but agrees with any emphysema question.
  - Its spontaneous reports did not mention lung emphysema on any scan.
  - It truncated 15 % of answers.
  - By the plan's go-forward rule (readable, not truncated) it is borderline. Its P2 and P7 answers are uninformative on this probe.
- **NV-Reason-CT:**
  - Its answers are readable and rarely truncated.
  - Spontaneous mention and the direct question track the report label on these 8 development scans.
  - Its P7 Fleischner grade is uninformative.
- **Neither model reports the minimal emphysema of the minimal case**, except MedGemma's universal "Yes".
- **Evidence-guided image selection** (choosing slices by the densitometry map) is a separate experiment (PX06). It has not been planned or run.
