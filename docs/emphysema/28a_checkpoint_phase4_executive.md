# ThoraxCheck emphysema research: Phase 4 checkpoint, executive summary (2026-12-21)

**Scope:**
- Exploratory research on public CT-RATE development data.
- Models: COLIPRI, CT-CLIP (zero-shot), NV-Reason-CT (LVLM); quantitative densitometry (LAA-950, Perc15).
- No clinical claim, no fine-tuning, no held-out evaluation, no Cohort C inference.
- Nothing sent to readers, nothing committed.
- Detailed report: doc 28. Evidence: `runs/CHECKPOINT_P4_evidence_20261221/`.

## Main results

| Question | Result |
|---|---|
| **Does each model see the whole lung?** (EM16, 527 scored scans) | Measured on the 229 with lung masks. COLIPRI and CT-CLIP lose a large part of the lung on 3 scans (22.8 %, 46.3 %, 48.6 % kept by COLIPRI; upper lobes lost on two, lower on one). NV-Reason-CT, which centres on the lungs, keeps ≥ 94.7 % on all reliable scans. **298 scans have unknown coverage.** |
| **What is wrong with case068_a_3?** | Two acquisitions stacked in one volume (lower one in reversed order). Flagged unreliable; label-independent detector + regression test added. A second scan (case059_a_2) has a suspected spacing problem, unresolved. |
| **Can lung-aware preprocessing fix coverage?** (EM18, 12 scans) | Technically yes (11 / 12, 0 failures; full coverage restored). But both alternatives **change scores even when no lung was missing**: lung-centred crop up to ±0.9 development SD; lung-fit raises CT-CLIP on all 10 fully covered scans (median +0.65 SD). Not a neutral fix. |
| **Do the models respond to fine texture?** (EM17, 6 pairs) | COLIPRI: yes, to edge-enhancing sharpening (dose-dependent +0.09 / +0.22 / +0.57 SD), not to added noise. CT-CLIP: all changes within ±0.16 SD (not proof of insensitivity). COLIPRI's 2 mm resampling removes much of the real kernel texture difference. |
| **How robust is each method to reconstruction kernel?** (EM12, 60 sharp/soft pairs of the same acquisition) | LAA-950 is +9.1 points higher on the sharp kernel in **60 / 60** pairs, **unchanged when the lung region is held fixed** (the gap persists with a common mask; in the 22 same-geometry Siemens pairs the kernel is the only recorded difference). In development-SD units: LAA-950 +2.76, COLIPRI +0.22, CT-CLIP +0.01. Absolute agreement ICC(A,1) 0.12 / 0.94 / 0.98; rank association (Spearman) 0.79 / 0.96 / 0.98. COLIPRI classifier: 59 / 60 same class. NV-Reason-CT presence: 56 / 60 same. |
| **NV-Reason-CT behaviour** | Its severity answer contradicts its own presence answer in 46–48 of 60 scans per reconstruction (e.g. "no emphysema" then grade "mild"). Presence-only use stays the rule. |
| **Reader pages and QA** | 46 / 46 checklist pages pass after fixing a test defect (the left/right test looked at a slice below the lungs; replaced with a stronger multi-slice + world-coordinate check, 8 regression tests). Pilot pages (form v1.1, format v1.5 proposed) pass in Edge and Chrome; disclosure audit 0 findings. 505 tests pass. |
| **External data** | NLST is not independent (COLIPRI pre-trained on it; NV-Reason-CT built on COLIPRI). Recommended: COPDGene and MESA. |

## Key limitations

- Report labels or no reference at all. Consistency is not correctness.
- Most Cohort B pairs are report-negative (48 / 60).
- Small sets: EM17 has 6 pairs, EM18 has 12 scans, EM12 has 12 positives. All results are descriptive and unadjusted.
- COLIPRI and NV-Reason-CT have training overlap with CT-RATE and NLST, so there is no external validation yet.
- Cohort C is image-clean but not label-clean.

## Decisions requested

1. Crop rule: keep the original preprocessing plus a coverage flag for now (recommended), and decide on B/C after an expanded comparison.
2. Segment about 300 scored scans without lung masks (8–9 GPU h). Recommended.
3. Expanded A-vs-B comparison on the 278 development scans (about 1 GPU h after step 2). Recommended.
4. Exclude case068_a_3 now (a split fix later if needed); investigate case059_a_2.
5. Final approval of page format v1.5. Screenshots are prepared and await approval to share.
6. External datasets: apply for COPDGene and MESA.
7. Drop NV-Reason-CT severity from any reader-facing view.
