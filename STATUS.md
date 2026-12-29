# Status — ThoraxCheck Emphysema

> **STOP FOR REVIEW: the ten-scan pilot SC2 is finished. No other research execution is authorized** (2026-12-29, `docs/parenchyma/93_sc2_results_checkpoint_2026-12-29.md`)

## 2026-12-29 — Pilot SC2: other programs draw the lung (SC2-01 to SC2-07)

**Ten development scans, feasibility only. No accuracy result and no clinical validation.**

- **Two programs** ran on the ten scans of the software comparison: NV-Segment-CT (already installed) and LungMask R231 (installed with the lead's approval, D58). 20 of 20 runs worked.
- **LAA-950** differed from Method A by less than 0.05 points in nine of ten scans, for each program. In one scan the programs differed strongly and in opposite directions, through the lung volume. **A person has to look at it.**
- No scan changed side of the 5 % reference, but none was close to it, and half of the scans had almost no low-density lung.
- **New local comparison page** (`94`), a proposal, not reviewed by a person.
- **Checks:** 841 unit tests; 78 page checks with drawn data, 110 on the ten local pages; engines and viewers unchanged.

**Pending, unchanged:** PQ-05 review, 38 anatomical and 31 usability items, clinical answers (`75`), faculty sponsor (`84`), decisions of P01 and P02 (`docs/studies/91` §7). New: decisions in `93` §9.

## 2026-12-29 — Explanatory documents, text only

- **Faculty note** (`docs/studies/03_faculty_discussion_note.md`, draft 3): medical and AI background, reasons for the ten decisions, likely questions, word list. The study results are unchanged. The general medical background has not been checked by a physician. Not sent.
- **Pipeline talk** (`docs/presentations/pipeline_slides.md`): slide text and speaker notes, from CT file to viewer. It states that no DICOM scan has gone through the whole pipeline.
- No research measurement, model run or segmentation; no code, configuration, engine or viewer changed.

## 2026-12-27 — Study plans version 0.2, documents only (S07–S12)

**Drafts; not frozen, not registered, not approved by a physician. Nothing was measured and no model was run.**

- **Viewer v1.18:** the lead accepted one behavior (D56): no 5 % comparison after a failed technical check. The viewer is still a candidate.
- **P01:** formula corrected (factor 100). New focus: mask errors and the change in the single patient. Recommendation: feasibility stage, after approval.
- **P02:** a supervised emphysema model with public weights exists and becomes a conditional comparator. P01 patients are no longer allowed in P02. Recommendation: postpone.
- **Literature:** 8 new entries (S46–S53), exact queries, two corrections.
- **Checks:** 821 unit tests passed; privacy audit 0 errors; links in `docs/studies/` resolve; planning numbers recalculated. Only documents changed, so the browser suites were not repeated.

**Pending, unchanged:** PQ-05 review, 38 anatomical and 31 usability items, clinical answers (`75`), faculty sponsor (`84`), decisions in checkpoint `91` §7.

## 2026-12-27 — Two study plans, documents only (S01–S06)

Index: `docs/studies/README.md`. **Drafts; not frozen, not registered, not approved by a physician. Nothing was measured and no model was run.**

- **P01, lung region and reconstruction:** continue to a feasibility stage with a narrower question. Leaving out vessels and airways is already standard practice.
- **P02, quantitative CT plus a vision-language model:** plan only. A preprint of December 2026 is close, and our own data did not show a gain over the best single model.
- **Literature:** 45 numbered sources, mostly abstracts, one screener.
- **Checks:** 821 unit tests passed; privacy audit 0 errors; links in `docs/studies/` resolve; no code, configuration, engine or viewer file changed. The browser suites were not repeated, because no page changed.

**Pending, unchanged:** PQ-05 review, 38 anatomical and 31 usability items, clinical answers (`75`), faculty sponsor (`84`). New: the decisions to freeze P01 and P02 (checkpoint §8). Viewer v1.18 is still a candidate.

## 2026-12-27 — Viewer v1.18, display change only (V01–V03)

- **Viewer v1.18** (`88`): shows how Methods A–D compare with the 5 % research reference, always marked "for comparison only". **Proposed candidate; not accepted, not frozen, not sent.**
- All measured values equal v1.17. The acquisition check and the engines are unchanged.
- **Start of the review:** `local/human_review/START_HERE_v1_18.html`, sheet `89`.

**Pending:** PQ-05 review, 38 anatomical and 31 usability items, clinical answers (`75`), faculty sponsor (`84`).

## 2026-12-26 — Correction round (R01–R04)

- **Unused DICOM bits** (`86`): the rule in our proposed high-HU check was wrong; corrected in a version 2 of the design. The existing decoder was right.
- **NIfTI scaling** (`86`): the earlier check could not fail. Recheck: identity scaling in 21 of 21 files.
- **Open:** the same ineffective check was used for 584 files in `13`. A recheck needs approval.
- No measurement, engine, viewer or limit changed. All 21 scans stay refused.

**Pending:** PQ-05 review, 38 anatomical and 31 usability items, clinical answers (`75`), faculty sponsor (`84`).

## 2026-12-26 — Third review round (Q01–Q06)

Checkpoint: `docs/parenchyma/85_checkpoint_2026-12-26c.md`.

**Completed**
- **Very high HU, design** (`81`): a more detailed check with 46 synthetic tests. **Not in force.** The limit of 4095 HU is unchanged.
- **Very high HU, audit** (`82`): in 18 of the 21 refused scans the high values lie away from the lung mask. Their origin is not confirmed in any scan. **All 21 stay refused.**
- **Wording corrected** in `73`, `76`–`80` and the claim registry. No number changed.
- **Drafts, not sent:** talking sheet (`83`), faculty proposal and access table (`84`).

**Pending:** all human QA (PQ-05 review, 38 rows, 31 usability items), clinical answers, faculty sponsor. Viewer v1.17 is still a candidate; its criterion is applied to no present scan.

## 2026-12-26 — Second review round (P01–P08)

Checkpoint: `docs/parenchyma/80_checkpoint_2026-12-26b.md`.

**Completed**
- **Viewer v1.17, engine 1.2.0** (`73`): the 5 % criterion is applied only when all scan information is recorded and suitable. **Candidate; not frozen, not sent.** It is not applied to any present scan.
- **Kernel and vessel exclusion** (`77`, 45 of 60 pairs, exploratory): leaving out vessels and airways did **not** reduce the measured gap; the median contrast within patients is +0.29 points.
- **Scans near 5 %** (`76`): the scans measured so far do **not** fill the groups (1 of 79 between 3 and 8 %).
- **Phantom** (`78`): 3 of 5 limits passed; **2 failed**.
- **Drafts, not sent:** one-case review (`74`), questions for the clinical lead (`75`), benchmark inquiry and COPDGene summary (`79`).

**Pending:** all human QA (38 rows, 31 usability items, PQ-05 review); all anatomical and clinical validation. The section below about v1.16 is history.

## 2026-12-26 — Checkpoint published; review workflow set

- The lead approved publishing the checkpoint below on `main` (D40). No new experiment was run.
- Later rounds follow the review workflow in `CLAUDE.md` (D41): approved work is pushed when all checks pass, then work stops for review.
- **Waiting for:** the next scientific review, human QA, and the decisions in `docs/parenchyma/72_checkpoint_2026-12-26.md` §9 (number 10, the push, is answered).

## 2026-12-26 — Independent review: amendments and technical checks

Checkpoint: `docs/parenchyma/72_checkpoint_2026-12-26.md`.

**Completed**
- **Amendments** (`71`): earlier results are technical verification only. No value lies between 4.13 and 10.22 % under any method or rule. B to D: 28 up, 5 unchanged (exact counts).
- **Viewer v1.16, engine 1.1.0** (`65`): built and tested; 5 % criterion from exact counts, hidden for sharp or unknown kernels. **Candidate; not frozen, not sent.**
- **Lung edge, synthetic** (`66`): the targeted method **failed 2 of 5 criteria**. No method is adopted.
- **Independent software** (`67`): Slicer and CIP give the same counts and volumes in 14 of 14 cases.
- **DICOM** (`68`): DCMTK agrees on every voxel of 11 series. The GE padding is explained but stays refused.

**On paper only:** study of scans near 5 % (`69`), benchmark access (`70`), PACS additions (`58` §11).

**Pending:** all human QA (38 rows, 31 usability items, v1.16 pages and texts); all anatomical and clinical validation.

## 2026-12-26 — Phase 2: quantitative validation

**Completed**
- **5 % analysis** (`docs/parenchyma/60`): 3 of 33 scans at or above 5 %, all three with a sharp kernel; 0 of 5 in the addendum. No scan changed side between methods or counting rules. **No scan between 4.2 and 10.5 %, so borderline behaviour is untested.**
- **Real DICOM** (`61`): 11 of 13 suitable series loaded, every voxel identical to an independent reader; 7 of 7 unsuitable series refused. Two phantoms were refused because of inconsistent headers.
- **Numbers** (`61`): counts, volumes, LAA-950, Perc15 and histograms agree with an independent calculation on synthetic masks.
- Loader: two new warnings about padding. Lossless JPEG now readable.

**Proposed only:** next viewer (`62`), software comparison (`63`), lung-edge experiment (`64`).

**Pending:** human QA (38 rows), usability (31 items), all clinical validation. Viewer v1.15 and engine 1.0.0 unchanged. Nothing sent to physicians.

## 2026-12-26 — clinical feedback: planning and evidence checkpoint

**Planning is complete. No new experiment was run at this point.** Documents: `docs/parenchyma/49`–`59`.

- **Criterion:** the proposed research criterion is now 5 % (was 15 %). Not validated for our measured region. Viewer v1.15 and engine 1.0.0 are frozen and still name 15 %.
- **5 % analysis:** design frozen, **not run** (`55`).
- **Region:** Method D only partly matches the clinical request; its lung-edge trim can remove real edge emphysema. A new edge method is a concept only (`54`).
- **Software:** no vendor source read states that vessels inside the lung are removed, so vendors should be compared with Method A first (`52`, `56`).
- **DICOM loader:** the two gaps are corrected, synthetic tests only. **No real DICOM read yet.**
- **New workstream R06:** student project (`57`). No institutional data until ethics, data agreement and storage are settled.
- **PACS:** proposal only (`58`).

**Waiting for:** the decisions in `59`. Human QA (38 rows) and usability (31 items) are still open. Nothing was sent to physicians.

## 2026-12-26 — migration closed; research phase

**Migration: COMPLETE and accepted by the lead (D16).** Baseline: local commit `f567a73` (423 files). No further restructuring. Public GitHub repository approved on 2026-12-26 (D19). All new emphysema work happens in this repository; lung_ct stays unchanged as the archive.

**Outstanding engineering items. None of them blocks local research.**

| Item | State |
|---|---|
| GitHub repository | public by the lead's decision (D19): `github.com/vaniinfo/thoraxcheck-emphysema` |
| Licensing | no general licence chosen yet (O-4); the CT-CLIP parts are CC BY-NC-SA 4.0 (`THIRD_PARTY.md` section 5) |
| NiiVue 0.69.0 | used by two older page builders, not in this repository; needs a pinned copy with its hash (`docs/BLINDED_VIEWER_VERSIONS.md`) |
| Temporary acceptance files | three items to delete by hand (listed in the migration hand-over) |

**Prepared on 2026-12-26 (nothing sent to physicians, downloaded or reviewed by a person)**
- Research-readiness report: `docs/parenchyma/48_research_readiness.md`.
- First demonstration, PQ-05: `docs/parenchyma/44`. Page and freeze hashes unchanged (22 / 22).
- Anatomical QA guide and local index: `docs/parenchyma/45`. Answers go to `local/human_review/`, not to the archive.
- Usability walkthrough, all 31 items: `docs/parenchyma/46`.
- Real-DICOM plan, 20 public series, 1.6 GB: `docs/parenchyma/47`. Two loader gaps found (projection series accepted; padding tag read from the first file only); corrected later the same day, see above.
- Research portfolio R01–R05: `RESEARCH_TOPICS.md`.

**Unchanged:** viewer v1.15 FROZEN; demonstration NOT SENT; anatomical QA 38 rows PENDING; usability 31 items NOT TESTED; no real DICOM read; the 15 % criterion is proposed, not validated.

## 2026-12-25 — migration complete; first local commit

- The final checks passed and the first commit was made locally as `vaniinfo`: 423 files. **No remote, nothing pushed.**
- Evidence: `docs/migration/MIGRATION_REPORT.md` §14.
- Blinded viewer: sanitised successor in Git, pages identical to the frozen builder's (`docs/BLINDED_VIEWER_VERSIONS.md`).
- Licensing: private, no licence. CT-CLIP parts reviewed (`THIRD_PARTY.md` section 5). Sharing waits for the lead (D7, D15).
- Research blockers are unchanged: `NEXT_STEPS.md`.

The entry below is the record of the extraction, before this commit.

## 2026-12-25 — repository extracted from lung_ct (local only)

**Implemented**
- Local extraction (D1–D7):
  - 372 files copied from the lung_ct working tree plus 17 supplement configs, all sha256-verified;
  - 13 scripts adapted to configured dataset paths;
  - read-only junctions to the lung_ct archive (data, 252 run folders; Cohort C never linked);
  - separate `.venv`;
  - continuity files: README, CLAUDE, HANDOFF, NEXT_STEPS, RESEARCH_TOPICS, DECISIONS, THIRD_PARTY,
    `scripts/INDEX.md`, `docs/migration/`.
- Isolation tooling (`tools/migration/`, `tests/isolation/`) and a privacy audit (`scripts/privacy_audit.py`).

**Accepted with the independent environment** (`docs/migration/MIGRATION_REPORT.md` §12)
- Own `.venv` with the pinned packages; nothing borrowed. pytest 373 passed, isolation 4 / 4.
- QCT regression 33 / 33 with 0 differences; v1.15 pages 5 / 5 byte-identical; frozen hashes 22 / 22.

**Tested during the extraction, with borrowed packages** (details and numbers: `docs/migration/MIGRATION_REPORT.md`)
- pytest: 372 passed, 1 failed by design (interim borrowed packages).
- 33-scan QCT engine regression: 33 / 33 with 0 differences; byte-identical to the archived regression
  run apart from timings.
- 5-scan addendum: identical case results, code tables and exclusion audit.
- Viewer v1.15: 5 / 5 pages rebuilt byte-identical. v1.10–v1.14: identical apart from the
  `<span class="lng">` wrappers added to the shared builder with v1.15 (a pre-existing gap; O-6).
- Browser suites: all passed (v1.15 113 / 113 on 2 pages, ROI, projections, regions, display, regression).
- Frozen hashes: v1.15 freeze record 22 / 22; blinded viewer files unchanged.
- lung_ct archive: 0 files changed or removed; lung_ct sources unchanged (389 / 389); lung_ct HEAD a6addd8.
- Privacy audit: 0 errors. 77 files held back in the D4 block.

**Privacy remediation** (`docs/migration/MIGRATION_REPORT.md` §13)
- The premature local commit was removed. No Git repository, remote or push exists.
- Scan ids replaced by case labels; audit rewritten; three missing tests migrated; clean clone verified.
- 98 of the 102 reviewed files are now commit candidates; 4 stay out.

**Blocked / waiting for the lead**
- Answered by the "Final Git Approval" (`DECISIONS.md` D12–D15).

**Unchanged research state (carried over)**
- Viewer v1.15 FROZEN.
- Physician demonstration package NOT SENT.
- Anatomical QA 38 rows PENDING; usability 31 items NOT TESTED.
- DICOM loader: synthetic tests only.
- 15 % whole-lung criterion: proposed research criterion, not validated.

**Next actions:** `NEXT_STEPS.md`.

History before the extraction: `docs/history/lung_ct_STATUS_extract.md` (local only, D4 block).
