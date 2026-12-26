"""Acquisition check and research criterion of engine 1.2.0 (configs/research_criterion_v2.json). Not a diagnosis.

The 5 % rule and its exact arithmetic are those of version 1 (lung_ct.qct.criterion). New: every acquisition item carries its source,
and the criterion is applied only when all required items are recorded and suitable. An indirect check can block, never confirm.
Missing information is never read as a negative finding."""
from __future__ import annotations

import math
from numbers import Integral, Real

from lung_ct.qct import criterion as V1

CONFIRMED, INCOMPLETE, UNSUITABLE = "confirmed", "incomplete", "unsuitable"
NOT_APPLIED, NOT_MEASURABLE = V1.NOT_APPLIED, "not_measurable"
RECORDED, INDIRECT = "recorded", "indirect"
NAMES = {"kernel_group": "reconstruction kernel", "slice_spacing_mm": "slice spacing", "slice_thickness_mm": "slice thickness", "contrast": "contrast",
         "inspiration": "depth of inspiration", "geometry_valid": "image geometry"}
criterion_sha256 = V1.criterion_sha256


def load_criterion(path) -> dict:
    c = V1.load_criterion(path)
    a = c["acquisition"]
    if set(a["required"]) != set(NAMES) or not (isinstance(a["max_slice_mm"], Real) and math.isfinite(a["max_slice_mm"]) and a["max_slice_mm"] > 0):
        raise ValueError("criterion: acquisition block is not valid")
    return c


def entry(value, source: str, kind: str = RECORDED) -> dict:
    if kind not in (RECORDED, INDIRECT):
        raise ValueError("unknown kind of evidence")
    return {"value": value, "source": source, "kind": kind}


def _judge(name: str, v, a: dict) -> tuple[str, str]:
    """(ok | block | unknown, reason) for one value."""
    if name == "kernel_group":
        k = str(v).strip().lower()
        if k in a["kernel_groups_allowed"]:
            return "ok", ""
        return ("block", "sharp reconstruction kernel") if k.startswith("sharp") else ("unknown", "reconstruction kernel not recognised")
    if name in ("slice_spacing_mm", "slice_thickness_mm"):
        if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(float(v)) or float(v) <= 0:
            return "block", f"{NAMES[name]} is not a valid number"
        return ("block", f"{NAMES[name]} above {a['max_slice_mm']:g} mm") if float(v) > float(a["max_slice_mm"]) else ("ok", "")
    if name == "contrast":
        return ("block", "contrast given") if v is True else ("ok", "") if v is False else ("unknown", "contrast entry not understood")
    if name == "inspiration":
        return {"adequate": ("ok", ""), "inadequate": ("block", "inspiration not adequate")}.get(v if isinstance(v, str) else None, ("unknown", "inspiration entry not understood"))
    return ("ok", "") if v is True else ("block", "image geometry not valid") if v is False else ("unknown", "geometry entry not understood")


def assess(c: dict, acquisition: dict, known_failures=(), anatomical_review: str = "not reviewed by a person") -> dict:
    """acquisition: {item: [entry, ...]}. known_failures: texts of failed technical checks (mask on wrong grid, lung cut off, ...)."""
    a = c["acquisition"]
    extra = set(acquisition) - set(NAMES)
    if extra:
        raise ValueError(f"unknown acquisition items {sorted(extra)}")
    reasons, missing, items = [f"known failed check: {x}" for x in known_failures], [], {}
    for name in a["required"]:
        es = [e for e in (acquisition.get(name) or []) if e["value"] is not None]
        got = [(e, *_judge(name, e["value"], a)) for e in es]
        block = [(e, why) for e, j, why in got if j == "block"]
        rec = [(e, j, why) for e, j, why in got if e["kind"] == RECORDED]
        vals = [e["value"] for e, j, _ in rec if j == "ok"]
        differ = (max(vals) - min(vals) > 0.01) if vals and name.endswith("_mm") else len(set(vals)) > 1
        if block:
            state = UNSUITABLE
            e, why = block[0]
            reasons.append(why + (" (automatic check)" if e["kind"] == INDIRECT else ""))
        elif any(j == "unknown" for _, j, _ in rec):
            state = INCOMPLETE
            missing.append(next(why for _, j, why in rec if j == "unknown"))
        elif differ:
            state = INCOMPLETE
            missing.append(f"{NAMES[name]}: the records disagree")
        elif not rec:
            state = INCOMPLETE
            missing.append(f"{NAMES[name]} not recorded")
        else:
            state = CONFIRMED
        items[name] = {"state": state, "entries": [dict(e) for e in es]}
    state = UNSUITABLE if reasons else INCOMPLETE if missing else CONFIRMED
    return {"state": state, "suitable": state == CONFIRMED, "reasons": reasons, "missing": missing, "items": items, "anatomical_review": anatomical_review}


def evaluate(counts: dict, c: dict, check: dict) -> dict:
    """counts {'n','lt','le'} of the whole lung. Empty or impossible counts are 'not measurable', never a result."""
    n, lt, le = (counts.get(k) for k in ("n", "lt", "le"))
    if any(isinstance(x, bool) or not isinstance(x, Integral) for x in (n, lt, le)) or n <= 0 or not 0 <= lt <= le <= n:
        return {"result": {r: NOT_MEASURABLE for r in V1.VOXEL_RULES}, "reasons": ["no measured voxels or impossible counts"]}
    if check["state"] != CONFIRMED:
        return {"result": {r: NOT_APPLIED for r in V1.VOXEL_RULES}, "reasons": check["reasons"] + check["missing"]}
    return {"result": {"<=": V1.compare(le, n, c), "<": V1.compare(lt, n, c)}, "reasons": []}


def info_rows(check: dict) -> list:
    """[label, value or None, source] for the scan information table and the CSV."""
    def txt(name, v):
        if name == "contrast" and isinstance(v, bool):
            return "given" if v else "not given"
        if name == "geometry_valid" and isinstance(v, bool):
            return "valid" if v else "not valid"
        return f"{v} mm" if name.endswith("_mm") else str(v)
    out = []
    for name, it in check["items"].items():
        lab = f"Criterion check: {NAMES[name]}"
        out += [[lab, txt(name, e["value"]), f"{e['source']} ({'recorded' if e['kind'] == RECORDED else 'indirect check: can block, does not confirm'}); item: {it['state']}"] for e in it["entries"]] or [[lab, None, "not recorded; item: incomplete"]]
    return out + [["Criterion check: result", check["state"], "; ".join(check["reasons"] + check["missing"]) or "all required items recorded and suitable"],
                  ["Review of the masks", check["anatomical_review"], "separate from the technical check above"]]
