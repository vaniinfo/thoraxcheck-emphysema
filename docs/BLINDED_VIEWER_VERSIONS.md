# Blinded physician viewer: source versions

The project lead approved a sanitised successor of the frozen builder on 2026-12-25 ("Final Git Approval"), because the usage
comment of the original contains a dataset scan id.

| | Original (frozen) | Successor (in Git) |
|---|---|---|
| File | `scripts/build_blinded_viewer.py` | `scripts/build_blinded_viewer_v2s1.py` |
| sha256 | `aef0b0c5cb7ddf753287ad50757c1b3390f28bf2111117f06acc9582709421c0` | `d9931d33d228eef1413f861218aacb2ce12cc1f9a5ed52703e9d2f3cf6551660` |
| Viewer build written into the pages | `blinded_viewer_v2` | `blinded_viewer_v2` (same) |
| Where | restricted local archive (`local/provenance/frozen_blinded_viewer/`) and lung_ct; ignored by Git | this repository |

**Difference:** the module docstring only (a synthetic usage example and a version note). Questions, response options, blinding
rules, viewer behaviour, export schema, measurement visibility, clinical definitions and pilot methodology are unchanged.

**Evidence (2026-12-25):**
- The code after the docstring is identical, as text and as a syntax tree. `tests/test_blinded_viewer_successor.py` checks this.
- All 4 pages of the usability inventory (2026-11-20) were rebuilt from the archived inputs with both builders.
  - The pages of the two builders are identical, and identical to the archived pages, except for the creation time that gzip
    writes into each embedded volume (4 bytes per volume; 6 to 11 volumes per page).
  - For the same reason, two runs of the original builder never give the same file hash.

**Not changed:** pages and packages already built or distributed. They refer to the original builder.

**To build pages:** `scripts/vendor/niivue-0.69.0.umd.js` (NiiVue 0.69.0, BSD-2-Clause) is also needed. It is not in this
repository; it is in the lung_ct archive.
