# PX08b — NV-Reason-CT structured answer as labelled lines (PLAN, frozen 2026-12-21)

**Why.** PX08 asked for JSON. NV-Reason-CT ignored the format: one prose sentence per scan ("No emphysematous changes."). Its parse rate
was 0, so the planned contradiction rates could not be computed. The PX08 run is kept and reported as run. PX08b is a **new test**; it does not replace PX08.

Everything is as in `PX08_nvreason_structured_PLAN.md` (question, model, scans dev12 + recon30, reference, measures, rule, claim) except:
- **Prompt:** `configs/emphysema_lvlm_px08b_v1.json`, seven labelled lines (Presence, Morphology, Subtype, Severity, Location, Predominance, Limitations).
- **Reading:** "parsed" = all seven labels found with values in the allowed vocabulary (out-of-vocabulary values recorded, not coerced). "Raw" = labels found leniently.
- **Contradiction rules C1–C6 and the validation rule:** unchanged.
- **Extra measure:** share of answers that follow the format at all.

If PX08b is not followed either, the result is recorded as "NV-Reason-CT does not give structured emphysema fields with these instructions". The
consistency analysis then falls back to the PX05 answers (P2, P4, P5, P7 on the same scans), as already done in PX05.

Run: `environments/nvreason/Scripts/python.exe scripts/emphysema_lvlm_phase3.py px08 --variant b --qc-run runs/P1_qc_verified_em_px05_20261221_130455`.
