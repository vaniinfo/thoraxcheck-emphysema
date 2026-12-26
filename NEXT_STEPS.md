# Next steps — ThoraxCheck Emphysema

*Updated 2026-12-26 after the clinical feedback. Full backlog and decisions: `docs/parenchyma/59_backlog_and_decisions.md`.*

## Research, in order

1. **PQ-05 human checks**: technical and anatomical QA, and usability (`docs/parenchyma/44`–`46`).
2. **One supervised demonstration** of PQ-05, once the lead authorises it and decides how it is shown.
3. **Real DICOM: done** (`docs/parenchyma/61`). Open: an explicit option for GE scans whose padding tag is wrong.
4. **Anatomical QA of the other 37 scans**, then repeat the method A–D comparison without scans that fail.
5. **5 % criterion: first analysis done** (`docs/parenchyma/60`). Next: smooth-kernel scans between 3 and 8 %, and the clinical lead's choice of measured region.
6. **Kernel and vessel exclusion together**, on the 60 existing pairs. Needs approval because Cohort B is protected.
7. **Independent comparison** with open-source software, then commercial (`docs/parenchyma/63`).
8. **Student project:** ethics, data agreement and storage first (`docs/parenchyma/57`).
9. **Scans near 5 %, the blinded physician pilot, and external data**: each needs its own decision.

## Engineering, in parallel; blocks nothing local

Licence for the project code (O-4); pinned NiiVue file; manual cleanup; which aggregate results enter `results/` (O-3).

## Not to do without a new instruction

Cohort C, new segmentation, VLM inference, training, downloads, physician distribution, viewer changes (v1.15 is frozen), a new measurement method, any PACS connection, further restructuring.
