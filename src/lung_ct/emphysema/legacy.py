"""LEGACY research baseline: the checklist's 6 % LAA-950 emphysema rule, kept only so earlier experiments can be compared.

The checklist configs (configs/checklist_v1.json .. checklist_v3_13.json, condition "emphysema", present_at_least = 6.0)
answer "present" when whole-lung LAA-950 (airways excluded, E31; earlier E30) is >= 6 %. That limit was never validated
against physician grades and is not a clinical cut-off (docs/emphysema/12_legacy_6pct_rule.md).

The emphysema research engine (densitometry.py, quality.py, scripts/emphysema_quant.py) does NOT call this module and
reports low-attenuation burden only. Use this function only to label a comparison column, under its own name.
"""
from __future__ import annotations

LEGACY_RULE_ID = "legacy_checklist_laa950_ge_6pct"
LEGACY_LIMIT_PCT = 6.0
SOURCE = "configs/checklist_v1.json .. checklist_v3_13.json, condition 'emphysema', present_at_least"


def legacy_checklist_answer(laa950_pct: float | None) -> dict:
    """The answer the legacy checklist rule would give for a whole-lung LAA-950 value (strict '<' -950 HU, %)."""
    if laa950_pct is None:
        a = "legacy_rule_not_measured"
    elif laa950_pct >= LEGACY_LIMIT_PCT:
        a = "legacy_rule_present"
    else:
        a = "legacy_rule_below_limit"
    return {"rule": LEGACY_RULE_ID, "answer": a, "limit_pct": LEGACY_LIMIT_PCT, "source": SOURCE,
            "note": "legacy research baseline for comparison with earlier experiments; not a diagnosis and not a validated cut-off"}
