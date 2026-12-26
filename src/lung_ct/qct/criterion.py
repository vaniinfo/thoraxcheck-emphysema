"""Research criterion for whole-lung LAA-950 (engine 1.1.0, configs/research_criterion_v1.json). Not a diagnosis.

Two counting rules for a voxel, always named: "<" (HU strictly below -950) and "<=" (HU at or below -950).
The scan is compared with the criterion from whole voxel counts, never from a rounded percentage. The criterion is hidden
when the acquisition is unsuitable (sharp or unknown kernel, thick slices, recorded contrast); continuous values stay."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

VOXEL_RULES = ("<=", "<")
AT_OR_ABOVE, BELOW, NOT_APPLIED = "at_or_above_proposed_criterion", "below_proposed_criterion", "not_applied"


def load_criterion(path) -> dict:
    c = json.loads(Path(path).read_text(encoding="utf-8"))
    if c["voxel_rule"] not in VOXEL_RULES or c["scan_rule"] not in (">=", ">"):
        raise ValueError("criterion: unknown rule")
    if not isinstance(c["value_pct"], int) or not isinstance(c["voxel_hu"], int):
        raise ValueError("criterion: value_pct and voxel_hu must be whole numbers (exact arithmetic)")
    return c


def criterion_sha256(c: dict) -> str:
    return hashlib.sha256(json.dumps(c, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def compare(n_low: int, n_total: int, c: dict) -> str:
    if n_total <= 0 or not 0 <= n_low <= n_total:
        raise ValueError("criterion: impossible counts")
    a, b = 100 * int(n_low), int(c["value_pct"]) * int(n_total)
    return AT_OR_ABOVE if (a >= b if c["scan_rule"] == ">=" else a > b) else BELOW


def suitability(c: dict, kernel_group: str | None, slice_spacing_mm: float | None, contrast: bool | None = None,
                slice_thickness_mm: float | None = None) -> dict:
    """{'suitable', 'reasons', 'not_recorded'}. None = not recorded; nothing is inferred from the image."""
    s, why, na = c["suitability"], [], []
    k = (kernel_group or "").strip().lower()
    if k in ("", "unknown", "none", "nan"):
        why.append("reconstruction kernel not recorded or not recognised")
    elif k not in s["kernel_groups_allowed"]:
        why.append(f"{k} reconstruction kernel")
    lim = float(s["max_slice_spacing_mm"])
    if slice_spacing_mm is None:
        why.append("slice spacing not recorded")
    elif round(float(slice_spacing_mm), 3) > lim:
        why.append(f"slice spacing above {lim:g} mm")
    if slice_thickness_mm is None:
        na.append("slice thickness")
    elif round(float(slice_thickness_mm), 3) > lim:
        why.append(f"slice thickness above {lim:g} mm")
    if contrast is None:
        na.append("contrast")
    elif contrast:
        why.append("contrast given")
    na.append("depth of inspiration")
    return {"suitable": not why, "reasons": why, "not_recorded": na}


def evaluate(counts: dict, c: dict, suit: dict) -> dict:
    """counts: {'n', 'lt', 'le'} of the whole lung. One result per counting rule, or not_applied with the reasons."""
    if not suit["suitable"]:
        return {"result": {r: NOT_APPLIED for r in VOXEL_RULES}, "reasons": suit["reasons"]}
    return {"result": {"<=": compare(counts["le"], counts["n"], c), "<": compare(counts["lt"], counts["n"], c)}, "reasons": []}
