"""Active emphysema assessment: component status and the NV-Reason-CT presence-only output (Phase 4 brief sections 12, 13, 15).

configs/emphysema_active_pipeline_v1.json lists which components may produce active outputs. MedGemma's emphysema use is
EXPERIMENTAL - NOT SUPPORTED FOR ACTIVE ASSESSMENT; its commands need an explicit experimental flag (require_supported).

NV-Reason-CT is reduced to a presence answer: present / absent / indeterminate / invalid_response, read from the first line of
prompt P2 by the frozen PX05 reader. Severity (P7) and subtype (P4) answers are not active outputs. A raw contradiction between
P2 and another prompt is reported next to the answer and is never used to change it.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PIPELINE = ROOT / "configs/emphysema_active_pipeline_v1_1.json"   # v1 kept unchanged; v1.1 adds the model input coverage flag
EXPERIMENTAL_LABEL = "EXPERIMENTAL — NOT SUPPORTED FOR ACTIVE ASSESSMENT"
NVREASON_LIMITATIONS = ("Experimental presence comparator. Not clinically validated. Its severity and subtype answers are not used: "
                        "in PX08 / PX08b it graded 'mild' on 38 of 42 answers, including scans where it answered 'no' to presence.")
_P2 = {"yes": "present", "no": "absent", "uncertain": "indeterminate"}
_P7_POSITIVE = {"trace", "mild", "moderate", "confluent", "advanced destructive"}


def require_supported(what: str, experimental_flag: bool) -> None:
    """Refuse an emphysema command that the active pipeline marks as not supported, unless the caller asked for an experimental run."""
    if not experimental_flag:
        raise SystemExit(f"{what}: {EXPERIMENTAL_LABEL} (configs/emphysema_active_pipeline_v1.json). "
                         "Historical results are kept. Re-run only for a specific, approved protocol, with --experimental.")


def nvreason_presence(first_line_answers: dict[str, str]) -> dict:
    """first_line_answers: prompt id -> first_line_answer from the PX05 reader (e.g. {'P2': 'no', 'P7': 'mild'})."""
    p2 = (first_line_answers.get("P2") or "").strip().lower()
    presence = _P2.get(p2, "invalid_response")
    contradictions = []
    p7 = (first_line_answers.get("P7") or "").strip().lower()
    if presence == "absent" and p7 in _P7_POSITIVE:
        contradictions.append(f"P2 '{p2}' with P7 grade '{p7}'")
    if presence == "present" and p7 == "none":
        contradictions.append(f"P2 '{p2}' with P7 grade 'none'")
    return {"presence": presence, "raw_p2_first_line": p2 or None, "parse_failure": presence == "invalid_response",
            "raw_contradiction": bool(contradictions), "contradictions": contradictions,
            "limitations": NVREASON_LIMITATIONS, "severity_or_subtype_output": None}


def pipeline() -> dict:
    return json.loads(PIPELINE.read_text(encoding="utf-8"))
