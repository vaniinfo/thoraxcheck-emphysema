# 38 Physician pilot readiness (D5): final local package and approval checklist

Phase 5 brief §8.
- **Status:** NOT distributed. Nothing has been sent to any reader.
- **Pilot purpose:** workflow, feasibility, inter-reader agreement and localisation. It does not measure diagnostic performance.

## 1. Final local package

| Item | Path |
|---|---|
| **Package to send, after approval** | `runs/EM19_pilot_pack_v3_20261222_001025/` |
| Session 1 (send first) | `session1/` — index.html (instructions) + EMR01–EMR14 (stage A) |
| Session 2 (send only after session 1 CSVs are received) | `session2_after_session1/` — index.html + EMC01–EMC02 (stage C) |
| Never send | `_study_team_only/` (reading-id → scan key, historical annotation, disclosure audit) |
| Preserved originals (Phase 4, not sent) | `runs/EM10_pilot_pack_v2_20261221_190321/` (14 + 2 pages, unchanged) |
| Superseded intermediate build (never sent; may be deleted) | `runs/EM19_pilot_pack_v3_20261221_235359_SUPERSEDED/` |
| External-review screenshots (synthetic phantom, no patient image) | `runs/EM22_synthetic_screens_20261222_000941/*.png` |
| Reader instructions (source) | `docs/emphysema/23_reader_instructions.md` |

- **Same cases as EM10:** the same 14 + 2 scans and the same reading-id mapping (verified: identical reading id → scan list). The same seed is used. Nothing was re-drawn.
- **Form:** `emphysema_fleischner_v1_1` (approved in principle).
- **Page format:** v1.6, **PROPOSED** (`docs/REVIEW_PAGE_FORMAT.md` change log).

## 2. What changed from EM10 and why (brief §8)

| Brief requirement | EM10 | EM19 |
|---|---|---|
| Stage A responses saved and locked before stage C | not enforced | save locks the page; stage C opens only after the reader confirms session 1 is saved (time recorded); session 2 is distributed only after the session 1 CSVs arrive |
| Readers cannot accidentally overwrite independent responses | Clear needed only one confirm | Clear unavailable after the first save; changing answers needs an explicit unlock, recorded in the next CSV (save number, unlock time); every save is a new file name with its save number; stage A and stage C answers are stored under different keys |
| Contradiction check that permits uncertainty | none | warning only, never blocking; "indeterminate" never triggers it; warning ids written to the CSV |
| Required and indeterminate options | worked | worked, **plus a defect fixed**: answers hidden under a hidden parent question (e.g. dominant subtype after changing to "absent") were still saved and could be marked required |
| Persistence | answers survived reload; **marks did not** (defect) | marks survive a reload (viewer v9.1) |

The consistency checks:

| Check id | Condition |
|---|---|
| absent_but_centrilobular_graded | presence absent, centrilobular grade not absent/indeterminate |
| absent_but_paraseptal_graded | presence absent, paraseptal grade not absent/indeterminate |
| absent_but_panlobular_present | presence absent, panlobular present |
| absent_but_emphysema_region_marked | presence absent, a mark labelled with an emphysema pattern |
| present_but_every_subtype_absent | presence present, all three subtypes absent and bullae not present |
| dominant_subtype_answered_absent | the dominant subtype is itself answered absent |
| one_subtype_but_several_graded | "one subtype only" with two or more subtypes graded |
| none_plus_other_* | "none" with another option, in alternatives or image quality |
| stage C | absent on this page vs "seen on this page"; present vs "not seen on this page" |

## 3. Verification done (technical checks; not reader usability feedback)

- **Browser tests:** `scripts/test_study_page.py` on every page, Edge, software rendering. **16 of 16 pages passed** (19 checks per stage A page, 18 per stage C page).
- **Checks include:**
  - file:// opening, full volume, window presets (Emphysema W 700 / L −750);
  - CT value equal to the source NIfTI at 4 positions;
  - marks by mouse and their geometry; MIP refusal; Delete last;
  - stage-specific fields; required and conditional fields;
  - CSV content with no scan id; reload persistence of answers and marks;
  - consistency warnings, including "indeterminate" not triggering one;
  - hidden answers neither required nor saved;
  - lock after save (click and set refused, Clear/Save/Mark disabled); lock kept after reload;
  - unlock needs a confirm and is recorded (save no. 2);
  - stage C gate.
- **Disclosure audit** (`scripts/audit_reader_pages.py`): 18 html files, **0 findings**. Stage A pages are identical apart from payload, id, hash and geometry.
- **Local visual review** (local screenshots, contain CT): stage A and stage C layout, R/L labels, gate, lock card and warning box looked as intended. Two presentation issues were found and fixed before the final build: the gate box sat below the fold, and the Mark bar said "saved and locked" while the page was only gated.
- **Model output:** none on any page. NV-Reason-CT severity is excluded from physician-facing views (D7); the pilot pages carry no model output at all.

## 4. Reading time (estimate)

- About 10–15 minutes per scan; about 3 hours for session 1 (14 scans) and about 15 minutes for session 2.
- **This is an estimate, not a measurement.** The pilot will measure it (the CSV saved_utc times give only a rough bound; corrected 2026-12-22: the interval between consecutive saves is an upper, not a lower, bound when pages are read in one sitting; see doc 44 §5).

## 5. Approval checklist for the project lead (tick before distribution)

- [ ] Approve page format v1.6: lock after save, stage C gate, consistency warnings, hidden-answer rule, viewer v9.1.
- [ ] Approve the consistency check list in §2 (wording on the page: "Please check … if it is what you see, keep it").
- [ ] Approve the reader instruction sheet (doc 23, including "Saving, locking and checks" and the reading-time estimate).
- [ ] Confirm the readers (by role) and the delivery channel. Pages are ~60–160 MB each and contain CT images from CT-RATE; check that the channel is consistent with the CT-RATE terms and the institution's rules.
- [ ] Confirm that session 2 is sent only after the session 1 CSVs are received.
- [ ] Confirm the browser (Edge or Chrome) and that readers open pages from a local folder.
- [ ] Optional: delete the superseded intermediate build.
- [ ] After approval: send `session1/` only; never `_study_team_only/`.
