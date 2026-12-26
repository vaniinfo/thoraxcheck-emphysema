# 38. Institutional acquisition requirements: what changed (2026-12-25)

*Requirements only. No institutional data was requested, received or accessed.*

| Document | Change |
|---|---|
| `04_pacs_data_requirements.md` (PACS requirements) | New table "Acquisition metadata to keep", with the DICOM attributes for each item. The short request for the PACS administrator was updated. New paragraph: display smoothing does not correct acquisition differences; no correction factors |
| `docs/emphysema/52_institutional_data_requirements.md` §4 | Expanded to the same list |
| `22_image_noise_methodology.md` §6 (research methodology) | Factors recorded and reported by; display processing corrects nothing; no correction factors |
| `29_institutional_research_readiness.md` B2, B5 | Points to the full metadata list and the DICOM validation proposal (`36`) |

**Items now required or requested:**
- reconstruction kernel;
- slice thickness and spacing, with every slice position;
- pixel spacing;
- CTDIvol and the other dose fields available (kVp, mAs / tube current, modulation, DLP);
- contrast status;
- inspiratory status;
- scanner manufacturer, model and software version;
- reconstruction algorithm (filtered back projection, iterative or deep-learning, and its strength), where recorded;
- whether paired soft and sharp reconstructions of the same acquisition exist, with both exported if so;
- rescale slope, intercept and padding value.

**Principles (unchanged):**
- Measurements use the stored native HU.
- The viewer's smoothing and display slabs never change a number and do not correct acquisition-related variability.
- Acquisition factors are recorded and results are reported by them.
- No arbitrary or unvalidated acquisition correction factors are applied.
