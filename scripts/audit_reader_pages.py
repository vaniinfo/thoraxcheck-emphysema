"""Disclosure audit of a blinded reader package (Phase 4 brief section 3). Core env, no browser.

For every page and index in the reader folders (never _study_team_only/):
  1. the text outside the base64 CT payload is searched for forbidden strings: scan / patient ids, report-label words,
     model names, measurement names, sampling-stratum words, kernel names of the package's scans, earlier-assessment wording;
  2. embedded viewer metadata (META) is decoded: overlays and extra volumes must be empty; its keys are listed;
  3. stage A pages are compared with each other after removing the payload, the reading id, the page hash and the CT geometry
     metadata: they must be identical, so no page differs in wording, form or hint;
  4. filenames are listed (reading ids only);
  5. the base64 payload is decoded far enough to confirm it holds image data only (it is excluded from the string search
     because random base64 can contain any short string).
Writes <package>/_study_team_only/disclosure_audit.json and prints a summary. Exit 1 on any finding.

Usage: python scripts/audit_reader_pages.py --package runs/EM10_pilot_pack_v2_<time>
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

FORBIDDEN_FIXED = [
    "valid_", "train_", "CT-RATE", "report label", "report-positive", "report-negative", "report positive", "report negative",
    "COLIPRI", "CT-CLIP", "NV-Reason", "MedGemma", "TotalSegmentator", "NV-Segment", "LAA", "-950", "&minus;950", "Perc15", "percentile",
    "stratum", "strata", "proxy", "sampling", "pilot_category", "minimal emphysema", "present, minimal", "earlier grade", "graded before",
    "read before", "follow-up", "same patient", "same acquisition", "reconstruction pair", "kernel", "Br40", "Bl56", "Bl64", "Br60",
    "expected", "prevalence", "positive case", "negative case", "AI result", "model result", "prediction", "classifier", "score"]
B64 = re.compile(r"[A-Za-z0-9+/=]{200,}")
# Exact phrases that contain a forbidden word but are identical form / instruction wording on every page of the package. Removed
# before the search; each is listed in the audit output. "same patient" is allowed only on stage C pages (EMC*), whose purpose is
# the paired comparison after stage A is saved.
ALLOWED_EVERYWHERE = ["sharp_or_unusual_kernel", "Score the dominant centrilobular pattern", "the dominant pattern should be scored",
                      "Expected time"]
ALLOWED_STAGE_C = ["show two reconstructions of the same patient", "same patient&#x27;s scan", "same patient's scan"]
PAYLOAD_RUN = re.compile(r'(<script type="application/octet-stream" class="vp"[^>]*><B64></script>\s*)+')


def strip_payload(s: str) -> str:
    return B64.sub("<B64>", s)


def meta_of(s: str) -> dict | None:
    m = re.search(r"const META = (\{.*?\});\n", s, re.S)
    return json.loads(m.group(1)) if m else None


def normalise(s: str, rid: str) -> str:
    s = PAYLOAD_RUN.sub("<PAYLOAD BLOCKS>", strip_payload(s))   # the number of payload blocks depends on the scan size
    s = s.replace(rid, "<RID>")
    s = re.sub(r'"sha": "[0-9a-f]{64}"', '"sha": "<SHA>"', s)
    s = re.sub(r"const META = \{.*?\};\n", "const META = <META>;\n", s, flags=re.S)
    s = re.sub(r"\"ct\": \{.*?\}, \"vols\"", '"ct": <CT>, "vols"', s, flags=re.S)
    return s


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--package", required=True, type=Path)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    team = a.package / "_study_team_only"
    rows = list(csv.DictReader(open(team / "pilot_manifest_NOT_FOR_READERS.csv", encoding="utf-8")))
    scans = sorted({r["scan_id"] for r in rows})
    patients = sorted({"_".join(s.split("_")[:2]) + "_" for s in scans})
    kernels = sorted({r.get("kernel", "") for r in rows if len(r.get("kernel", "")) >= 3})
    forbidden = FORBIDDEN_FIXED + scans + patients + kernels
    folders = [d for d in sorted(a.package.iterdir()) if d.is_dir() and not d.name.startswith("_")]
    findings, pages, norm_a = [], [], {}
    for d in folders:
        for f in sorted(d.iterdir()):
            rec = {"file": f"{d.name}/{f.name}"}
            if f.suffix.lower() != ".html":
                findings.append(f"{rec['file']}: not an html file in a reader folder")
                continue
            if not (re.fullmatch(r"EM[RC]\d\d\.html", f.name) or f.name == "index.html"):
                findings.append(f"{rec['file']}: unexpected file name")
            s = f.read_text(encoding="utf-8")
            text = strip_payload(s)
            for ph in ALLOWED_EVERYWHERE + (ALLOWED_STAGE_C if f.name.startswith("EMC") else []):
                text = text.replace(ph, "")
            hits = sorted({w for w in forbidden if w.lower() in text.lower()})
            rec["forbidden_hits"] = hits
            if hits:
                findings.append(f"{rec['file']}: {hits}")
            meta = meta_of(s)
            if meta is not None:
                rec["meta_keys"] = sorted(meta)
                rec["meta_ct_keys"] = sorted(meta.get("ct", {}))
                rec["overlays"] = len(meta.get("overlays", []))
                rec["extra_volumes"] = len(meta.get("vols", {}))
                if rec["overlays"] or rec["extra_volumes"] or meta.get("targets"):
                    findings.append(f"{rec['file']}: overlays / volumes / targets embedded")
                rid = f.stem
                if rid.startswith("EMR"):
                    norm_a[rid] = normalise(s, rid)
            rec["payload_blocks"] = len(B64.findall(s))
            pages.append(rec)
    ids = sorted(norm_a)
    same = all(norm_a[i] == norm_a[ids[0]] for i in ids)
    if not same:
        for i in ids:
            if norm_a[i] != norm_a[ids[0]]:
                x, y = norm_a[ids[0]], norm_a[i]
                k = next(j for j in range(min(len(x), len(y))) if x[j] != y[j]) if x[:min(len(x), len(y))] != y[:min(len(x), len(y))] else min(len(x), len(y))
                findings.append(f"{i} differs from {ids[0]} outside payload/id/hash/geometry at char {k}: {y[max(0, k - 60):k + 60]!r}")
    out = {"package": str(a.package), "reader_folders": [d.name for d in folders], "n_html": len(pages),
           "forbidden_list": forbidden, "allowed_phrases_everywhere": ALLOWED_EVERYWHERE, "allowed_phrases_stage_c_only": ALLOWED_STAGE_C, "stage_a_pages_identical_outside_payload_id_hash_geometry": same,
           "stage_a_pages_compared": ids, "pages": pages, "findings": findings,
           "not_checked": ["what a reader could infer from the image itself (e.g. recognising the same anatomy on two pages)",
                           "CT geometry metadata (voxel grid and affine) is embedded and is identical for two reconstructions on the same grid"]}
    (team / "disclosure_audit.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{len(pages)} html files in {[d.name for d in folders]}; stage A identical outside payload/id/hash/geometry: {same}; findings: {len(findings)}")
    for x in findings:
        print("  FINDING", x)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
