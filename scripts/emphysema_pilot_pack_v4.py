"""Physician pilot pack v4: every page of the frozen pack EM19 rebuilt with study UI v2 / viewer v10.1 (lead's final interface
approval, 2026-12-24, section 4). Development pages: NOT sent without the lead's final approval.

Same 16 readings as EM19, same reading ids, same CT files (SHA-256 checked against the EM19 manifest), same stage C pairing
(EMC01 <-> EMC02, checked against the frozen pages), same form (configs/emphysema_review_form_v1_1.json, unchanged). Nothing is
re-drawn. EM19 (pages, manifest, study-team folder) is not touched and stays the previous manifest.
Writes runs/EM32_pilot_pack_v4_ui2_<time>/{session1, session2_after_session1, _study_team_only}/ + run_manifest.json
(same page-record format as EM19, so pilot_response_intake.py and emphysema_pilot_analysis.py take it with --pack).
Usage: .venv/Scripts/python.exe scripts/emphysema_pilot_pack_v4.py [--contact "..."]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "runs" / "EM19_pilot_pack_v3_20261222_001025"
FORM = "configs/emphysema_review_form_v1_1.json"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--contact", default="[study contact]")
    a = ap.parse_args(argv)
    fman = json.loads((FROZEN / "run_manifest.json").read_text(encoding="utf-8"))
    fpages = {p["reading_id"]: p for p in fman["pages"]}
    team = {r["reading_id"]: r for r in csv.DictReader(open(FROZEN / "_study_team_only/pilot_manifest_NOT_FOR_READERS.csv", encoding="utf-8"))}
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / "runs" / f"EM32_pilot_pack_v4_ui2_{ts}"
    (out / "session1").mkdir(parents=True)
    (out / "session2_after_session1").mkdir()
    (out / "_study_team_only").mkdir()
    for f in (FROZEN / "_study_team_only").iterdir():          # the study-team key, unchanged (byte copies)
        shutil.copyfile(f, out / "_study_team_only" / f.name)
    recs = []
    for rid, fp in fpages.items():
        t = team[rid]
        scan, ct, stage = t["scan_id"], Path(t["ct_file"]), fp["stage"]
        if sha(ct) != fp["ct_sha256"]:
            sys.exit(f"{rid}: CT file differs from the frozen page's")
        folder = out / ("session1" if stage == "A" else "session2_after_session1")
        cmd = [sys.executable, str(ROOT / "scripts/build_viewer_page.py"), "--study-form", FORM, "--reading-id", rid, "--ct-file", str(ct), "--stage", stage,
               "--forbid", scan, "_".join(scan.split("_")[:2]) + "_", "--study-ui", "v2", "--contact", a.contact, "--out", str(folder / f"{rid}.html")]
        if stage == "C":
            frozen_text = Path(fp["file"]).read_text(encoding="utf-8")
            pair = re.search(r"This page and page <b>(EMC\d\d)</b>", frozen_text).group(1)
            cmd += ["--pair-with", pair]
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if res.returncode:
            sys.exit(f"{rid}: build failed\n{res.stdout}\n{res.stderr}")
        info = json.loads(res.stdout.strip().splitlines()[-1])
        info.update(ct_sha256=fp["ct_sha256"], frozen_page_file_sha256=fp["file_sha256"], frozen_page_sha256_before_stamp=fp["page_sha256_before_stamp"])
        if not all(info["logic_identical_to_frozen"].values()):
            sys.exit(f"{rid}: response logic differs from the frozen page")
        recs.append(info)
        print(rid, stage, info.get("pair_with") or "", info["bytes"] // 1_000_000, "MB", flush=True)
    man = {"run_id": out.name, "test": "pilot pack v4: all EM19 pages rebuilt with study UI v2 / viewer v10.1",
           "status": "BUILT - NOT SENT. Interface approved by the lead 2026-12-24; these page hashes become the approved manifest only after the lead's final approval",
           "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "previous_manifest": str((FROZEN / "run_manifest.json").relative_to(ROOT)),
           "previous_manifest_sha256": sha(FROZEN / "run_manifest.json"), "form": FORM, "form_sha256": sha(ROOT / FORM),
           "contact": a.contact, "selection": "unchanged: the 16 readings of EM19 (same reading ids, CT files and stage C pairing)", "pages": recs,
           "send": "B0 as the single physician ZIP only; remaining batches staged internally; never _study_team_only/"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    (out / "NOT_SENT_README_STUDY_TEAM.txt").write_text("Pilot pack v4 (study UI v2). NOTHING HAS BEEN SENT. Never send _study_team_only/ or this README.\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
