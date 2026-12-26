"""Stage the frozen EM19 physician pilot pages into reading batches (Phase 6 brief section 5). Nothing is sent.

- Pages are NOT rebuilt: each batch file is a hard link (or, if linking fails, a byte copy) of the EM19 page, and its
  SHA-256 is checked against the EM19 run manifest.
- Reader texts are extracted from docs/emphysema/pilot_materials/ (study-team notes removed) and written as .txt.
- The output folder is marked NOT SENT; distribution follows docs/emphysema/pilot_materials/06_lead_checklist.md.

Usage: python scripts/emphysema_pilot_staging.py [--b0 EMR01 EMR03] [--pack runs/EM32_pilot_pack_v4_ui2_<ts> --pages-only]
--pack: stage another pack in the same format (default: the frozen EM19 pack). --pages-only: no reader .txt texts (the texts in
pilot_materials 02-05 describe the v1 page controls; for study UI v2 pages the one-page START_HERE is written per delivery).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "runs" / "EM19_pilot_pack_v3_20261222_001025"
MAT = ROOT / "docs" / "emphysema" / "pilot_materials"
STAGE_A_ORDER = [f"EMR{i:02d}" for i in range(1, 15)]
STAGE_C = ["EMC01", "EMC02"]
FORBIDDEN = ("valid_", "train_", "LAA", "-950", "COLIPRI", "CT-CLIP", "NV-Reason", "MedGemma", "report label", "stratum",
             "proxy", "Study-team", "study-team")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def batches(b0: list[str]) -> dict[str, list[str]]:
    rest = [r for r in STAGE_A_ORDER if r not in b0]
    return {"B0_usability": b0, "B1": rest[0:4], "B2": rest[4:8], "B3": rest[8:12], "S2_stageC": STAGE_C}


def reader_text(name: str) -> str:
    s = (MAT / name).read_text(encoding="utf-8")
    m = re.search(r"<!-- reader text starts -->(.*?)<!-- reader text ends -->", s, re.S)
    if m:
        s = m.group(1)
    lines = [ln for ln in s.splitlines() if not ln.startswith("*(")]
    return "\n".join(lines).strip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--b0", nargs=2, default=["EMR01", "EMR03"])
    ap.add_argument("--run-prefix", default="EM25_pilot_staging", help="run folder prefix, e.g. EM28_pilot_delivery_final")
    ap.add_argument("--pack", type=Path, default=PACK)
    ap.add_argument("--pages-only", action="store_true")
    ap.add_argument("--inspection-copies", action="store_true", help="also write byte copies of the B0 pages for the lead's inspection")
    a = ap.parse_args(argv)
    if any(r not in STAGE_A_ORDER for r in a.b0):
        sys.exit("B0 must be two stage A reading ids")
    PACK_ = a.pack.resolve()
    man = json.loads((PACK_ / "run_manifest.json").read_text(encoding="utf-8"))
    pages = {p["reading_id"]: p for p in man["pages"]}
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / "runs" / f"{a.run_prefix}_{ts}"
    texts = {"QUICK_START.txt": "02_quick_start_guide.md", "READER_INSTRUCTIONS.txt": "03_reader_instructions_full_v1_7_PROPOSED.md",
             "HOW_TO_SEND_RESPONSES.txt": "04_response_submission_guide.md", "FEEDBACK_FORM.txt": "05_usability_feedback_form.md"}
    rec = {"run_id": out.name, "status": "STAGED - NOT SENT (needs the lead's checklist, docs/emphysema/pilot_materials/06_lead_checklist.md)",
           "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "source_pack": str(PACK_.relative_to(ROOT)),
           "source_manifest_sha256": sha(PACK_ / "run_manifest.json"), "pages_only": a.pages_only, "b0_rule": "first two stage A ids in the frozen order not shown in stage C (default); override recorded here",
           "b0": a.b0, "batches": {}, "texts": {}, "audit": []}
    for bname, rids in batches(a.b0).items():
        d = out / bname
        d.mkdir(parents=True)
        files = []
        for rid in rids:
            p = pages[rid]
            src = Path(p["file"])
            dst = d / src.name
            try:
                os.link(src, dst); how = "hardlink"
            except OSError:
                shutil.copy2(src, dst); how = "copy"
            h = sha(dst)
            if h != p["file_sha256"]:
                sys.exit(f"hash mismatch for {rid}")
            files.append({"reading_id": rid, "stage": p["stage"], "file": dst.name, "sha256": h, "bytes": dst.stat().st_size, "how": how})
        for tname, src in ({} if a.pages_only else texts).items():
            if tname == "FEEDBACK_FORM.txt" and bname != "B0_usability":
                continue
            t = reader_text(src)
            (d / tname).write_text(t, encoding="utf-8")
            hits = [f for f in FORBIDDEN if f in t]
            rec["audit"].append({"file": f"{bname}/{tname}", "forbidden_strings": hits})
            rec["texts"][src] = hashlib.sha256((MAT / src).read_bytes()).hexdigest()
        rec["batches"][bname] = files
    if a.inspection_copies:
        ic = out / "inspection_copies_DO_NOT_SEND"
        ic.mkdir()
        for x in rec["batches"]["B0_usability"]:
            shutil.copyfile(out / "B0_usability" / x["file"], ic / x["file"])
        rec["inspection_copies"] = "byte copies of the B0 pages for the lead's local inspection (docs/emphysema/pilot_materials/07); never sent"
    (out / "NOT_SENT_README_STUDY_TEAM.txt").write_text(
        "Staged pilot batches. NOTHING HAS BEEN SENT.\nSend only per docs/emphysema/pilot_materials/06_lead_checklist.md.\n"
        "Send a batch folder's contents, never this README or run_manifest.json.\nS2_stageC only after the stage C gate (doc 43 section 6).\n",
        encoding="utf-8")
    (out / "run_manifest.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    bad = [x for x in rec["audit"] if x["forbidden_strings"]]
    print(out)
    for b, f in rec["batches"].items():
        print(b, [x["reading_id"] for x in f], sum(x["bytes"] for x in f) // 1_000_000, "MB")
    print("text audit findings:", bad or 0)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
