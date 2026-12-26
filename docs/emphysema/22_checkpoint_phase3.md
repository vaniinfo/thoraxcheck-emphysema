# Emphysema research: Phase 3 checkpoint (2026-12-21)

Brief: "Emphysema Research — Phase 2 Review and Phase 3 Authorization", §19 checkpoint items.

- Nothing was sent to readers and nothing is committed.
- No fine-tuning and no final held-out evaluation.
- All numbers are exploratory: development scans, report labels or one reader's opinion as reference. None is a clinical claim.

## 1. Actual results

| Brief § | Result | Where |
|---|---|---|
| §2 wording | Corrected in STATUS, docs 09 / 18: AUROCs are exploratory report-label rankings; MedGemma all-"Yes" is a failure; stable CLIP scores = consistency, not correctness | STATUS Phase 3 entry |
| §3 statistics (EM6, dev278) | Bootstrap and DeLong CIs; 7 unadjusted paired comparisons. COLIPRI − LAA-950 +0.123 (95 % CI +0.009 to +0.234); COLIPRI − CT-CLIP +0.076 (−0.010 to +0.158). Not evidence of superiority: exploratory, unadjusted, and the reference is report text from the hospital whose reports trained COLIPRI | 19 |
| COLIPRI score scale | Our script multiplied by the temperature; the package divides. Fixed and re-scored: ranks and AUROC unchanged (ρ = 1.000) | PX04 RESULT, 19 |
| §4 checklist v3_14 | 6 % rule removed from decisions; measured value shown beside it. RS01 46: no status change; emph15: 1 change (present → cannot tell). M20 pack: 46 / 46 pages carry the policy sentence, 0 show the 6 % text | 12 §6 |
| §5 minimal case, sharp reconstruction | Same grid, 41 / 44 metadata fields equal. LAA-950 0.015 % (soft) vs 16.7 % (sharp), even in every lobe: a kernel effect, not a location and not evidence of emphysema. Models across kernels: see §1a below | 15 §8 |
| §6 token | Token in env var or git-ignored `.venv/hf_token.txt` (lead's rule, 2026-12-21); never printed or logged. Source check now 11 / 11 voxel-identical | DATA_ACCESS, 13 |
| §7 reconstruction robustness (EM7, 15 pairs) | ICC sharp vs soft: LAA-950 0.11, COLIPRI 0.93, CT-CLIP 0.98. Agreement mostly on negatives (3 of 15 pairs report-positive) | 20 |
| §8 cohorts | A = 60-patient exploratory cohort (33 used to fit the TR02 cut-off); B = 15 recon pairs + EM9 reading order; C pool = 726 never-imaged validation patients (184 with no report passage used) | 14, 21 |
| §9 form v1 and pilot | Study page (viewer v9: Emphysema window, region marks, stages A / M); EM8 pilot pack EMP01–12 + EMM01 (soft) + EMM02 (sharp), page checks 13 / 13 and 12 / 12. **Not sent** | REVIEW_PAGE_FORMAT 4a, EM8 run |
| §10–11 PX06 | MedGemma "present" on all 144 Q1 inputs; selection and evidence presentation changed 0 answers. Q2 (post-hoc reading): the −950 overlay raised low-attenuation descriptions on negative and positive scans | PX06 RESULT |
| §12 MedGemma | PX07: the answer follows the wording (present 12 / 12 or absent 12 / 12 by prompt); black images give the same answers. **Removed from the primary pipeline.** All 14 PX05 truncations are repetition loops | PX07 RESULT |
| §13 NV-Reason-CT structured | 0 / 42 JSON, 0 / 42 labelled lines followed. Raw cross-prompt contradiction (P2 "no" with P7 "mild") 34 / 42 = 81 %. Presence stable across kernels 15 / 15 | PX08 RESULT |
| §14 subtype | No subtype claim. Severity and subtype not shown on any page | PX08 RESULT, 09 |
| §15 parser audit | px05_reader_v3 frozen; phase3_reader_v2 for MF (first "Classification:" line; 8 contradictions → 0, answers unchanged) | PX05_parser_audit |
| §16–17 RQ1–RQ6, architecture | Protocol v0.3 | 07 |

### 1a. Minimal case: model scores across reconstructions

| Model | Soft a_2 (Br40f) | Sharp a_1 (Bl56f) | Rank among 480 other PX04 scans |
|---|---|---|---|
| *4 individual-scan row(s) withheld (D5)* |

The kernel changes LAA-950 by three orders of magnitude but moves the CLIP scores only a little. Neither model ranks the scan high in either reconstruction. One patient; descriptive only.

## 2. Negative findings

- MedGemma answered "present" on all 144 PX06 presence questions, and the slice-selection strategies did not change its answers (PX06). In PX07 the answer followed the question framing ("Yes" to both "is there emphysema" and "are these lungs free of emphysema"), and all-black images gave the same answer as the scans under the neutral prompt. [Wording corrected in Phase 4 per brief §2: this does not show that MedGemma ignores all image information.]
- NV-Reason-CT does not follow structured formats, and its severity grade is nearly constant ("mild" 38 / 42).
- No method flagged the reader's minimal case on the soft scan. The sharp scan's high LAA-950 is a kernel effect.
- PX06: no selection or presentation effect on presence with this model; a larger PX06 is not proposed.
- LAA-950 does not agree across kernels (ICC 0.11).

## 3. Failed experiments (all kept, with notes in their run folders)

| Run | Failure | Fix |
|---|---|---|
| `PX07_medgemma_dev_20261221_165926` | aborted at load: config passed in place of the model block (`ABORTED.json`) | fixed; rerun `…_170046` |
| `PX06_medgemma_dev_20261221_181040` | 12 / 12 failed: no scipy in the vlm env (`FAILED_NOTE.json`) | mask and selection moved to a core-env prep step; rerun `…_181503` |
| PX08 / PX08b | model ignored the JSON and labelled-line formats (0 / 42 each) | reported as a result; fallback reading of PX05 answers |
| PX06 truncations | 50 / 288 answers hit the token limit | kept; Q1 read from the first line |
| M20 seg check case029 | timed out at load during GPU contention (0 / 1); passed 8 / 8 earlier | rerun when the GPU is idle |

## 4. Tests executed

- Full pytest suite: **466 passed, 4 xfailed** (`runs/test_logs/pytest_phase3_checkpoint.log`).
- New tests:

| File | What it covers |
|---|---|
| `tests/test_v3_14.py` | v3_14 decisions |
| `tests/test_emphysema_lvlm_reader.py` | parser v3 |
| `tests/test_lvlm_phase3_reading.py` | phase-3 readers, slice selection on a 230 mm phantom |

- Browser checks (Edge, iGPU):

| Pages | Result |
|---|---|
| Study pages | EMP01–12 and EMM01 13 / 13; EMM02 12 / 12; dev stage M 12 / 12 |
| M20 pack | slab and segmentation checks per page in `runs/test_logs/M20_page_checks_*.log`; still running at the time of writing |

## 5. Files modified

- Uncommitted on branch e17-pleural-comparison (`git status`).
- New scripts:
  - `scripts/emphysema_lvlm_phase3.py`, `emphysema_lvlm_phase3_analyse.py`;
  - `emphysema_stats.py`, `emphysema_recon_robustness.py`, `emphysema_pilot_pack.py`;
  - `study_page.py`, `viewer_v9.py`, `test_study_page.py`.
- Changed scripts:
  - `scripts/emphysema_clip_scores.py` (score convention, rescore, follow-up folder);
  - `scripts/ctrate_fetch_calibration.py` (token file);
  - `src/lung_ct/agent/checklist.py`, `scripts/build_viewer_page.py` (v3_14).
- Configs:
  - `checklist_v3_14.json`, `emphysema_lvlm_phase3_v1.json`, `emphysema_lvlm_px08b_v1.json`;
  - `emphysema_review_form_v1_draft.json`.
- Docs:
  - `docs/emphysema` 07, 09–15, 19–22;
  - `docs/prompt_tests` PX06–PX08b plans and results;
  - REVIEW_PAGE_FORMAT v1.4, DATA_ACCESS, PROJECT_GUIDELINES (token rule), README, STATUS.

## 6. Decisions made without explicit guidance (please confirm or change)

Listed in 11, items 12–19. In short:
1. Cohort C pool = "never imaged or listed".
2. Numeric thresholds for the PX07 and PX06 rules written by us.
3. PX08b added after PX08 failed.
4. Reader v2 for MF.
5. PX06 prep in the core env.
6. Laterality of the sharp minimal case carried over from the soft scan.
7. Token file on the lead's instruction.
8. EMM02 added to the pilot pack.
9. Also: the Q2 "describes / none" reading in PX06 was added after the run and is labelled post-hoc.

## 7. Missing physician annotations

- No physician has seen form v1, the EM8 pilot or any Cohort A / B page.
- No region marks exist, so PX06 S6 was not run.
- The minimal-case reference is still one reader's opinion on the soft scan.

## 8. Data access limitations

- CT-RATE access is granted. Only the 7 follow-up volumes (1.9 GB) were fetched; new Cohort B pairs are not fetched (needs the lead).
- CT-RATE has no acquisition id, so "same acquisition" for reconstruction pairs is inferred from grid and metadata.
- No external emphysema cohort with physician reads is available locally.

## 9. Training-data overlap concerns

- CT-CLIP, COLIPRI and NV-Reason-CT trained on the CT-RATE training split from the same hospital. Their authors state the validation patients were held out; patient IDs are not public, so we cannot verify this (06b).
- The validation split is COLIPRI's published test set, and CT-CLIP chose its prompt template on it. It is not untouched.
- NV-Reason-CT shares COLIPRI's encoder, so their errors are probably correlated.
- MedGemma: CT-RATE marked "not seen" in the tech report, but the card wording conflicts and the proprietary sources are not itemised (Unknown).
- Cohort A: 33 of 60 were used to fit the TR02 cut-off.
- Report labels of nearly the whole validation set have been read in aggregate (limitation 18).

## 10. Remaining blockers (all need the lead)

1. Approve form v1 and sending the EM8 pilot (12 + EMM01 / EMM02) to the readers.
2. Choose the Cohort C option: (a) 726, (b) 184, (c) external.
3. Decide whether to fetch new Cohort B pairs.
4. Decide whether to rebuild E27 with v3_14.
5. Decide whether any generative model stays in the pipeline for emphysema (MedGemma removed; NV-Reason presence only).

Stopping here as the brief requires; no further experiments until the lead reviews.
