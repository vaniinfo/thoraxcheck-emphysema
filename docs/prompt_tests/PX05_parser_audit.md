# PX05 first-line parser: correction audit (2026-12-21)

**Scope:** the reader that turns a model's first line into an answer: P2 (Yes / No / Uncertain) and P7 (Fleischner grade).
- Code: `scripts/emphysema_lvlm_probe.py` (`first_line_option`, `read_answer`, `reread`).
- Tests: `tests/test_emphysema_lvlm_reader.py` (16 tests, pass).
- **Frozen version:** `px05_reader_v3`. Any later change needs a new version name, made before looking at any held-out result.

## 1. Versions

| Version | Rule | When used |
|---|---|---|
| px05_reader_v1 | option alone, or followed by a space or a comma | run-time reader of the NV-Reason-CT dev12 run only |
| px05_reader_v2 | also accepts ".", ":" or ";" after the option. **Purely syntactic**: no wording is interpreted | run-time reader of the MedGemma dev12 and NV-Reason-CT recon runs (both started after the fix); re-read of dev12 |
| px05_reader_v3 | as v2. A first line that also names a *different* option of the same list is "ambiguous" and not forced to either option. "no" and "none" are not counted as a second option, because they are ordinary negation words | re-read of all three runs |

## 2. What is kept for every run

Raw text, original parse, corrected parse, version, reason and affected cases are all preserved:

| Item | Where |
|---|---|
| Raw responses (never rewritten) | `<case>/<prompt>_raw.txt` |
| Answers table as first written at run time | `answers_before_reread.csv` |
| Answers table per parser version | `answers_px05_reader_v3.csv` (`answers.csv` = current version) |
| Every earlier reading of each answer | `<case>/<prompt>.json` → `reading_history` |
| Each re-read: version, time, changed answers with their first line | `reread_log.json` |

## 3. Answers changed

| Run | v1 → v2 | v2 → v3 |
|---|---|---|
| NV-Reason-CT dev12 (`runs/PX05_nvreason_emphysema_dev12_20261221_134726`) | 4: P2 case010_a_2, case051_a_2, case002_a_2 unreadable → yes ("Yes. Diffuse emphysematous change…", "Yes. Emphysema is present…", "Yes. Emphysematous changes are present…"); P7 case033_a_2 unreadable → mild ("mild; emphysema is seen…") | 0 |
| MedGemma dev12 (`runs/PX05_medgemma_emphysema_dev12_20261221_140214`) | read with v2 at run time. Under v1, P7 would have been unreadable on 12/12 ("Trace: …") | 12: P7 trace → **ambiguous** on all 12 ("Trace: Mild centrilobular emphysema") |
| NV-Reason-CT recon (`runs/PX05_nvreason_emphysema_recon_20261221_144815`) | read with v2 at run time. Under v1: P2 3 and P7 5 unreadable | 0 |

**Was the v1 → v2 correction syntactic?**
- **Yes.** Each of the 4 first lines starts with exactly one option word followed by punctuation, and names no other option.
- No answer was inferred from the rest of the text.

**Was any answer genuinely ambiguous?**
- **Yes, the 12 MedGemma P7 lines.** "Trace" is the stated category, but the same line calls the finding "mild" centrilobular emphysema, a different Fleischner category.
- Under v3 these are kept as "ambiguous" rather than "trace".
- No NV-Reason-CT first line named two options.

## 4. Metrics before and after

Recomputed from the saved raw text with each version. "Matches report" counts the 8 development scans with report labels (4 positive, 4 negative).

| Run | Metric | v1 | v2 | v3 |
|---|---|---|---|---|
| NV-Reason-CT dev12 | P2 yes / no / unreadable | 1 / 8 / 3 | 4 / 8 / 0 | 4 / 8 / 0 |
| | P2 matches report (8 development scans) | 4/8 | **7/8** | 7/8 |
| | P7 mild / moderate / unreadable | 10 / 1 / 1 | 11 / 1 / 0 | 11 / 1 / 0 |
| MedGemma dev12 | P2 yes | 12/12 | 12/12 | 12/12 |
| | P7 | 12 unreadable | 12 trace | **12 ambiguous** |
| NV-Reason-CT recon | P2 yes / no / unreadable | 1 / 26 / 3 | 4 / 26 / 0 | 4 / 26 / 0 |
| | P7 mild / moderate / unreadable | 23 / 2 / 5 | 27 / 3 / 0 | 27 / 3 / 0 |

**The "7 of 8" NV-Reason-CT result depends on the v2 correction.** With the run-time reader it was 4 of 8, because 3 correct
answers were unreadable. The correction recovers what the model wrote. It does not improve what the model saw.

## 5. Changes to earlier write-ups

- `PX05_emphysema_lvlm_RESULT.md` said "4 P2 answers". It was 3 P2 and 1 P7; corrected.
- MedGemma P7 is now reported as "ambiguous" on 12/12.
