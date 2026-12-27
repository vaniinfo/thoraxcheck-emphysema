"""Descriptive 5 % research reference for viewer v1.18 (configs/viewer_reference_display_v1.json). Presentation only, not a diagnosis.

Reads stored whole-lung counts and the finished acquisition check of criterion_v2. It measures nothing and never changes the check: an
incomplete or unsuitable scan stays so, and the page says that the criterion is not applied for interpretation."""
from __future__ import annotations

import json
import math
from numbers import Integral, Real
from pathlib import Path

MEASURED, NOT_MEASURABLE, UNAVAILABLE = "measured", "not measurable", "unavailable"
METHODS = "ABCD"
FAILED = "known failed check: "                       # prefix written by criterion_v2.assess
FIELDS = {"<=": ("n_le_950", "laa950_le"), "<": ("n_below_950", "laa950")}


def load(path, criterion: dict) -> dict:
    c = json.loads(Path(path).read_text(encoding="utf-8"))
    same = [(c["criterion_id"], criterion["id"]), (c["value_pct"], criterion["value_pct"]), (c["voxel_hu"], criterion["voxel_hu"]),
            (c["primary_count_rule"], criterion["voxel_rule"]), (c["scan_rule"], criterion["scan_rule"])]
    if any(a != b for a, b in same) or c["scan_rule"] != ">=" or isinstance(c["value_pct"], bool) or not isinstance(c["value_pct"], Integral):
        raise ValueError("reference display and research criterion do not describe the same reference")
    return c


def relation(n_low: int, n: int, value_pct: int) -> str:
    """'below', 'equal' or 'above', from whole counts only."""
    a, b = 100 * n_low, value_pct * n
    return "below" if a < b else "equal" if a == b else "above"


def _count(x) -> bool:
    return isinstance(x, Integral) and not isinstance(x, bool)


def whole_lung(rec: dict | None, cfg: dict, blocked: str = "") -> dict:
    """One method. rec = stored whole-lung record of the page."""
    def none(status, reason):
        return {"status": status, "reason": reason, "n": None, "primary": None, "alternative": None}
    if blocked:
        return none(UNAVAILABLE, blocked)
    if not rec:
        return none(UNAVAILABLE, "no stored measurement")
    n, lt, le = rec.get("voxels"), rec.get("n_below_950"), rec.get("n_le_950")
    if not all(map(_count, (n, lt, le))):
        return none(UNAVAILABLE, "whole voxel counts are missing or not valid")
    if n == 0 and lt == 0 and le == 0:
        return none(NOT_MEASURABLE, "no lung voxels were measured")
    if n <= 0 or not 0 <= lt <= le <= n:
        return none(UNAVAILABLE, "stored voxel counts are not possible")
    out = {"status": MEASURED, "reason": "", "n": n}
    for name, rule in (("primary", cfg["primary_count_rule"]), ("alternative", cfg["alternative_count_rule"])):
        key, pct = FIELDS[rule]
        p = rec.get(pct)
        if isinstance(p, bool) or not isinstance(p, Real) or not math.isfinite(p) or abs(p - 100 * rec[key] / n) > 0.001:
            return none(UNAVAILABLE, "stored percentage and voxel counts do not agree")
        out[name] = {"n_low": rec[key], "relation": relation(rec[key], n, cfg["value_pct"])}
    return out


def differ(rows: dict, count: str) -> bool | None:
    """True when measured methods lie on both sides. None when fewer than two methods were measured."""
    sides = [r[count]["relation"] != "below" for r in rows.values() if r["status"] == MEASURED]
    return None if len(sides) < 2 else len(set(sides)) == 2


def describe(measurements: dict, check: dict, cfg: dict) -> dict:
    """Everything the page shows and exports about the reference. `check` is copied, never judged again."""
    failed = [x.removeprefix(FAILED) for x in check["reasons"] if x.startswith(FAILED)]
    if (check["items"].get("geometry_valid") or {}).get("state") == "unsuitable":
        failed.append("image geometry not valid")
    rows = {m: whole_lung((measurements.get(m) or {}).get("lung"), cfg, "; ".join(failed)) for m in METHODS}
    return {**{k: cfg[k] for k in ("id", "value_pct", "voxel_hu", "primary_count_rule", "alternative_count_rule", "scan_rule", "labels", "differ", "differ_note", "limitation")},
            "acquisition_state": check["state"], "notice": cfg["notice_confirmed" if check["state"] == "confirmed" else "notice_not_confirmed"],
            "methods": rows, "methods_differ": differ(rows, "primary"), "methods_differ_alternative": differ(rows, "alternative")}
