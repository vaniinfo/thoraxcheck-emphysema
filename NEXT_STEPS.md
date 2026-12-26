# Next steps — ThoraxCheck Emphysema

In order. Each step waits on the decision it names in `DECISIONS.md`.

The migration is complete (first local commit, 2026-12-25). What is left is research work and three open decisions.

## Research work

1. **Human anatomical QA** (38 rows) and the **usability test** (31 items) of viewer v1.15. These are human tasks; their
   entries stay PENDING until the review actually happens.
2. **Clinical feedback** on the physician demonstration package. It is NOT SENT; sending it needs authorization.
3. **Real-DICOM validation** of `src/lung_ct/ingest/dicom_series.py` and the padding safeguards (O-2 dataset selection; plan
   in `docs/parenchyma/36`). Until then: synthetic tests only.
4. **Open decisions from the parenchyma checkpoints** (Q-C1, Q-P2-x, Q-P3-x; see `docs/parenchyma/30`, `32`). This includes
   which measurement method the proposed 15 % whole-lung criterion applies to.

## Open decisions outside the research

5. **Remote:** the GitHub repository was public (and empty) when last checked. It must be private, with its contents
   and history reviewed, before any push.
6. **Licensing (D7, D15):** the CT-CLIP parts are CC BY-NC-SA 4.0. This limits any future licence for the whole repository
   (`THIRD_PARTY.md` section 5). To resolve before anything is shared.
7. **O-3:** which reviewed aggregate results go into `results/`.

## Not to do without a new instruction

Cohort C, new segmentation, VLM inference, training, downloads, physician distribution, viewer features
(v1.15 is frozen), remote repository.
