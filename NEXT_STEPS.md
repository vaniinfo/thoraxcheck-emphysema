# Next steps — ThoraxCheck Emphysema

*Updated 2026-12-26. The migration is closed. Reasons and decisions: `docs/parenchyma/48_research_readiness.md`.*

## Research, in order

1. **PQ-05 human checks**: technical and anatomical QA, and usability (`docs/parenchyma/44`–`46`).
2. **One supervised demonstration** of PQ-05, once the lead authorises it and decides how it is shown.
3. **DICOM loader:** correct the two gaps with synthetic tests, then download and test the approved series (`docs/parenchyma/47`, O-2).
4. **Anatomical QA of the other 37 scans**, then repeat the method A–D comparison without scans that fail.
5. **Decide what the 15 % criterion is measured on** (Q-C1), with physician input.
6. **Kernel and vessel exclusion together**, on the 60 existing pairs. Needs approval because Cohort B is protected.
7. **Scans near 15 %, the blinded physician pilot, and external data**: each needs its own decision.

## Engineering, in parallel; blocks nothing local

Licence for the project code (O-4); pinned NiiVue file; manual cleanup; which aggregate results enter `results/` (O-3).

## Not to do without a new instruction

Cohort C, new segmentation, VLM inference, training, downloads, physician distribution, viewer changes (v1.15 is frozen), further restructuring.
