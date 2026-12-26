# Status — ThoraxCheck Emphysema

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
