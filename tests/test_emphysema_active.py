"""Active emphysema pipeline (Phase 4 brief sections 12, 13, 15): component status, MedGemma guard, NV-Reason-CT presence schema."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from lung_ct.emphysema.active import EXPERIMENTAL_LABEL, nvreason_presence, pipeline, require_supported

ROOT = Path(__file__).resolve().parents[1]


def test_pipeline_order_and_status():
    p = pipeline()
    names = [c["name"] for c in sorted(p["components"], key=lambda c: c["order"])]
    assert len(names) == 7 and names[0].startswith("CT acquisition") and names[-1].startswith("Physician review")
    nv = [c for c in p["components"] if c["name"].startswith("NV-Reason")][0]
    assert nv["status"] == "experimental_comparator"
    assert set(nv["active_output_schema"]) == {"present", "absent", "indeterminate", "invalid_response"}
    assert "P7 severity grade" in nv["removed_from_active"]
    mg = [e for e in p["experimental_not_supported"] if e["name"].startswith("MedGemma")][0]
    assert mg["status"] == EXPERIMENTAL_LABEL
    assert not any("MedGemma" in c["name"] for c in p["components"])


def test_require_supported():
    with pytest.raises(SystemExit, match="NOT SUPPORTED"):
        require_supported("x", False)
    require_supported("x", True)


@pytest.mark.parametrize("p2,expect", [("yes", "present"), ("no", "absent"), ("uncertain", "indeterminate"),
                                       ("unreadable", "invalid_response"), ("ambiguous", "invalid_response"), ("", "invalid_response")])
def test_nvreason_presence_mapping(p2, expect):
    r = nvreason_presence({"P2": p2})
    assert r["presence"] == expect
    assert r["parse_failure"] == (expect == "invalid_response")
    assert r["severity_or_subtype_output"] is None


def test_contradiction_reported_not_resolved():
    r = nvreason_presence({"P2": "no", "P7": "mild"})
    assert r["presence"] == "absent" and r["raw_contradiction"] and "P7" in r["contradictions"][0]
    r = nvreason_presence({"P2": "yes", "P7": "none"})
    assert r["presence"] == "present" and r["raw_contradiction"]
    r = nvreason_presence({"P2": "no", "P7": "none"})
    assert not r["raw_contradiction"]


@pytest.mark.parametrize("cmd", [["scripts/emphysema_lvlm_phase3.py", "px07", "--qc-run", "x"],
                                 ["scripts/emphysema_lvlm_phase3.py", "px06", "--qc-run", "x", "--prep", "y"],
                                 ["scripts/emphysema_lvlm_probe.py", "medgemma", "--qc-run", "x", "--cases", "c"]])
def test_medgemma_commands_refuse_without_flag(cmd):
    r = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode != 0 and "NOT SUPPORTED FOR ACTIVE ASSESSMENT" in (r.stderr + r.stdout)
