"""Configured local paths for thoraxcheck-emphysema (new in this repository; replaces hard-coded <datasets>/... paths).

External locations are DATA only and are used read-only:
- ctrate_datasets   CT-RATE downloads outside the repository (calib400, cohortB, em_followup, derived_* folders)
- patchchestct      PatchChestCT copy (only listed by the Cohort C exposure audit; never read as images here)
They come from config/paths.local.toml (git-ignored; copy config/paths.example.toml) or from environment variables
THORAXCHECK_CTRATE_DATASETS / THORAXCHECK_PATCHCHESTCT. An unset path resolves to a non-existent folder under
local/UNSET/, so a script finds no data instead of silently reading another location.

Repository-internal links (data/derived, data/raw/ct_rate, runs/<historical run>) are made by scripts/link_external_data.py
from the same config. Source code is never taken from outside this repository (tests/isolation checks this).
"""
from __future__ import annotations

import os
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / "config" / "paths.local.toml"


def load_config() -> dict:
    if CONFIG.exists():
        with open(CONFIG, "rb") as fh:
            return tomllib.load(fh)
    return {}


_CFG = load_config()


def external(key: str, env: str) -> Path:
    v = os.environ.get(env) or (_CFG.get("external_data") or {}).get(key)
    return Path(v) if v else REPO / "local" / "UNSET" / key


CTRATE_DATASETS = external("ctrate_datasets", "THORAXCHECK_CTRATE_DATASETS")
PATCHCHESTCT = external("patchchestct", "THORAXCHECK_PATCHCHESTCT")
