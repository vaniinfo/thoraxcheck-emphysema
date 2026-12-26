"""The disclosure audit must catch planted leaks (Phase 4 brief section 3)."""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B64 = "A" * 400


def page(rid, extra=""):
    return (f"<html><title>{rid}</title><div>{rid} reading {extra}</div>"
            f'<script type="application/octet-stream" class="vp" data-vol="ct" data-part="0">{B64}</script>'
            f'<script>\nconst META = {{"build": "x", "case_id": "{rid}", "ct": {{"shape": [1, 2, 3]}}, "vols": {{}}, "overlays": [], "targets": {{}}}};\n</script></html>')


def make(tmp, pages, overlays=False):
    s1, team = tmp / "session1", tmp / "_study_team_only"
    s1.mkdir()
    team.mkdir()
    for name, txt in pages.items():
        (s1 / name).write_text(txt, encoding="utf-8")
    with open(team / "pilot_manifest_NOT_FOR_READERS.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["reading_id", "scan_id", "kernel"])
        w.writeheader()
        w.writerow({"reading_id": "EMR01", "scan_id": "valid_90006_a_2", "kernel": "Br40f"})
        w.writerow({"reading_id": "EMR02", "scan_id": "valid_90011_a_1", "kernel": "Bl56f"})
    return subprocess.run([sys.executable, "scripts/audit_reader_pages.py", "--package", str(tmp)], cwd=ROOT, capture_output=True, text=True)


def test_clean_package_passes(tmp_path):
    r = make(tmp_path, {"EMR01.html": page("EMR01"), "EMR02.html": page("EMR02"), "index.html": "<p>EMR01 EMR02</p>"})
    assert r.returncode == 0, r.stdout


def test_leaks_are_caught(tmp_path):
    r = make(tmp_path, {"EMR01.html": page("EMR01", "valid_90006 Br40f"), "EMR02.html": page("EMR02", "COLIPRI 0.88; LAA-950 0.015 %"),
                        "index.html": "<p>EMR01 is a minimal emphysema follow-up</p>", "notes.txt": "x"})
    assert r.returncode == 1
    for w in ("valid_", "Br40f", "COLIPRI", "LAA", "minimal emphysema", "not an html file", "differs from EMR01"):
        assert w in r.stdout, w


def test_overlay_is_caught(tmp_path):
    p = page("EMR01").replace('"overlays": []', '"overlays": [{"name": "laa"}]')
    r = make(tmp_path, {"EMR01.html": p})
    assert r.returncode == 1 and "overlays" in r.stdout
