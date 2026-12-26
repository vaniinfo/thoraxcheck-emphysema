"""Physician pilot package v2 (Phase 4 brief sections 4-5). Development pages: NOT sent without the lead's approval.

Session 1 (stage A, independent blinded reading), 14 pages:
  * the same 12 pilot scans as EM8 (read from that pack's study-team manifest; not re-drawn), and
  * the minimal-emphysema case's two reconstructions (case900_a_2 soft, case900_a_1 sharp) as two ordinary stage A pages.
  All 14 get reading ids EMR01..EMR14 in a seeded random order with the two case900 pages at least MIN_GAP positions apart.
  Nothing on a page tells the reader that two pages are one patient, that a case was read before, or anything about its selection.
Session 2 (stage C, optional paired comparison, given only after the session 1 answers are saved): EMC01 / EMC02, one page per
  case900 reconstruction (which is EMC01 is seeded), each naming the other page.

Every page: scripts/build_viewer_page.py --study-form configs/emphysema_review_form_v1_1.json, then scripts/test_study_page.py in Edge.
The reader instructions (docs/emphysema/23_reader_instructions.md) become session1/index.html and session2/index.html.
Writes runs/EM10_pilot_pack_v2_<time>/{session1,session2_after_session1,_study_team_only}/ + run_manifest.json.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import random
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import local_section, real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
EM8 = ROOT / "runs/EM8_pilot_pack_20261221_164420/_study_team_only/pilot_manifest_NOT_FOR_READERS.csv"
FORM = "configs/emphysema_review_form_v1_1.json"
INSTR = ROOT / "docs/emphysema/23_reader_instructions.md"
SEED = 2026122102
MIN_GAP = 4
MINIMAL = [{"scan_id": "case900_a_2", "ct": ROOT / "data/raw/ct_rate/volumes/case900_a_2.nii.gz", "recon": "soft (Br40f)"},
           {"scan_id": "case900_a_1", "ct": (CTRATE_DATASETS / "em_followup/volumes/case900_a_1.nii.gz"), "recon": "sharp (Bl56f)"}]


def ct_path(scan: str) -> Path:
    for p in ((CTRATE_DATASETS / "calib400/volumes") / f"{scan}.nii.gz", ROOT / "data/raw/ct_rate/volumes" / f"{scan}.nii.gz",
              (CTRATE_DATASETS / "em_followup/volumes") / f"{scan}.nii.gz"):
        if p.exists():
            return p
    raise SystemExit(f"{scan}: CT not on disk")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def order(items: list[dict]) -> list[dict]:
    """Seeded shuffle; redraw (deterministically) until the two case900 pages are >= MIN_GAP apart."""
    rng = random.Random(SEED)
    for attempt in range(1000):
        cand = items[:]
        rng.shuffle(cand)
        pos = [i for i, x in enumerate(cand) if x["scan_id"].startswith(real("case900_"))]
        if abs(pos[0] - pos[1]) >= MIN_GAP:
            return cand, attempt + 1
    raise SystemExit("no order found")


def md_to_html(md: str) -> str:
    """Minimal markdown (headings, bullets, numbered lists, bold, paragraphs) for the instruction page."""
    out, lst = [], None
    for line in md.splitlines():
        t = html.escape(line.strip())
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        kind = "ul" if t.startswith("- ") else "ol" if re.match(r"\d+\. ", t) else None
        if lst and kind != lst:
            out.append(f"</{lst}>")
            lst = None
        if kind:
            if not lst:
                out.append(f"<{kind}>")
                lst = kind
            out.append("<li>" + re.sub(r"^(- |\d+\. )", "", t) + "</li>")
        elif t.startswith("#"):
            n = len(t) - len(t.lstrip("#"))
            out.append(f"<h{n + 1}>{t.lstrip('#').strip()}</h{n + 1}>")
        elif t:
            out.append(f"<p>{t}</p>")
    if lst:
        out.append(f"</{lst}>")
    return "\n".join(out)


def build_and_test(rid, scan, ct, stage, folder, pair_with=None, gpu_mode="igpu"):
    page = folder / f"{rid}.html"
    cmd = [sys.executable, str(ROOT / "scripts/build_viewer_page.py"), "--study-form", FORM, "--reading-id", rid, "--ct-file", str(ct),
           "--stage", stage, "--forbid", scan, "_".join(scan.split("_")[:2]) + "_", "--out", str(page)]
    if pair_with:
        cmd += ["--pair-with", pair_with]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if res.returncode:
        raise SystemExit(f"{rid}: page build failed\n{res.stdout}\n{res.stderr}")
    info = json.loads(res.stdout.strip().splitlines()[-1])
    tcmd = [sys.executable, str(ROOT / "scripts/test_study_page.py"), "--page", str(page), "--ct", str(ct), "--scan-id", scan, "--stage", stage, "--gpu-mode", gpu_mode]
    if pair_with:
        tcmd += ["--pair-with", pair_with]
    t = subprocess.run(tcmd, cwd=ROOT, capture_output=True, text=True)
    last = (t.stdout.strip().splitlines() or ["?"])[-1]
    print(f"{rid} ({stage}): built {info['bytes'] / 1e6:.0f} MB; test {'PASSED' if t.returncode == 0 else 'FAILED'}: {last}", flush=True)
    return ({"reading_id": rid, "stage": stage, "file": f"{folder.name}/{page.name}", "file_sha256": sha(page), "ct_sha256": sha(ct), **info},
            {"reading_id": rid, "passed": t.returncode == 0, "summary": last})


def instructions(session: int, links: list[str]) -> str:
    md = INSTR.read_text(encoding="utf-8")
    body = md.split("<!-- reader text starts -->", 1)[1].split("<!-- reader text ends -->", 1)[0]
    sess = (f"<h3>Pages for this session</h3><p>" + " &middot; ".join(f"<a href='{l}.html'>{l}</a>" for l in links) + "</p>")
    if session == 2:
        sess = ("<h3>Session 2 (optional): paired comparison</h3><p>Use these pages only after your session 1 answers are saved. "
                "The two pages below show two reconstructions of one patient's scan. Open them side by side (two browser windows) "
                "and answer the questions on each page.</p>" + sess)
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><title>ThoraxCheck emphysema reading - instructions</title></head>"
            "<body style='font:15px/1.45 Segoe UI,Arial;max-width:820px;margin:24px auto;color:#1f2328'>" + md_to_html(body) + sess
            + "<p style='color:#666'>Research use only. Nothing is sent anywhere; answers stay in your browser until you save them.</p></body></html>")


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gpu-mode", default="igpu", help="browser rendering for the page tests (sw = software, no GPU; use while a GPU job runs)")
    ap.add_argument("--run-name", default="EM10_pilot_pack_v2", help="run folder prefix (EM19_pilot_pack_v3: Phase 5 rebuild with study page v1.6)")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    em8 = [r for r in csv.DictReader(open(EM8, encoding="utf-8")) if r["pilot_reading_id"].startswith("EMP")]
    assert len(em8) == 12, len(em8)
    items = [{"scan_id": r["scan_id"], "ct": ct_path(r["scan_id"]), "src": r} for r in em8] + [dict(m, src=None) for m in real(MINIMAL)]
    ordered, attempts = order(items)
    out = ROOT / "runs" / f"{args.run_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    s1, s2, team = out / "session1", out / "session2_after_session1", out / "_study_team_only"
    for d in (s1, s2, team):
        d.mkdir(parents=True)
    pages, tests, rows = [], [], []
    for i, it in enumerate(ordered):
        rid = f"EMR{i + 1:02d}"
        p, t = build_and_test(rid, it["scan_id"], it["ct"], "A", s1, gpu_mode=args.gpu_mode)
        pages.append(p)
        tests.append(t)
        src = it["src"] or {}
        rows.append({"reading_id": rid, "stage": "A", "scan_id": it["scan_id"], "em8_reading_id": src.get("pilot_reading_id", ""),
                     "pilot_category": src.get("pilot_category", "minimal-emphysema case, " + it.get("recon", "")),
                     "report_label_emphysema_ctrate": src.get("report_label_emphysema_ctrate", ""), "proxy_laa950_pct": src.get("proxy_laa950_pct", ""),
                     "kernel": src.get("kernel", ""), "kernel_class": src.get("kernel_class", ""), "ct_file": str(it["ct"])})
    rng = random.Random(SEED + 1)
    pair = real(MINIMAL)
    rng.shuffle(pair)
    cids = ["EMC01", "EMC02"]
    for j, m in enumerate(pair):
        p, t = build_and_test(cids[j], m["scan_id"], m["ct"], "C", s2, pair_with=cids[1 - j], gpu_mode=args.gpu_mode)
        pages.append(p)
        tests.append(t)
        rows.append({"reading_id": cids[j], "stage": "C", "scan_id": m["scan_id"], "pilot_category": "minimal-emphysema case paired comparison, " + m["recon"],
                     "ct_file": str(m["ct"])})
    (s1 / "index.html").write_text(instructions(1, [r["reading_id"] for r in rows if r["stage"] == "A"]), encoding="utf-8")
    (s2 / "index.html").write_text(instructions(2, cids), encoding="utf-8")
    with open(team / "pilot_manifest_NOT_FOR_READERS.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (team / "historical_annotation_NOT_FOR_READERS.json").write_text(json.dumps({
        "scan": real("case900_a_2"), "historical_assessment": local_section("pilot_historical_assessment"),
        "rule": "new readings are compared with it by the study team; a disagreement is documented, the historical annotation is never replaced"}, indent=1),
        encoding="utf-8")
    man = {"run_id": out.name, "test": "EM10 physician pilot package v2" if args.run_name == "EM10_pilot_pack_v2" else f"{args.run_name} physician pilot package (same seed, scans and reading ids as EM10)", "status": "DEVELOPMENT PAGES - NOT SENT (needs the project lead's approval)",
           "created_utc": datetime.now(timezone.utc).isoformat(), "seed": SEED, real("min_gap_case900").replace("valid_", "valid"): MIN_GAP, "order_attempts": attempts,
           "selection": real(f"the 12 EM8 scans ({EM8.relative_to(ROOT)}, sha256 {sha(EM8)}) + case900_a_2 and case900_a_1; nothing re-drawn"),
           "form": FORM, "form_sha256": sha(ROOT / FORM), "instructions": str(INSTR.relative_to(ROOT)), "instructions_sha256": sha(INSTR),
           "pages": pages, "tests": tests,
           "send": "session1/ first; session2_after_session1/ only after session 1 answers are saved; never _study_team_only/"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)}  pages {len(pages)}, tests passed {sum(t['passed'] for t in tests)} of {len(tests)}")
    return 0 if all(t["passed"] for t in tests) else 1


if __name__ == "__main__":
    sys.exit(main())
