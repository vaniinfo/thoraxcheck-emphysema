"""Build the clinical demonstration pages (quantitative CT, segmentation, 3D) for the project lead's review. NOT a physician
reading page and never part of the blinded pilot. Nothing is sent; no model is run.

Case rule: a demonstration case must have saved outputs (TotalSegmentator masks + an EM1 quantitative CT run with overlays) and its
patient must NOT be in: the physician pilot (EM19 study-team manifest), Cohort A (EM3 cohort manifest), the EM3 reserve, the Cohort B
sample, or the Cohort C pool. Only patient ids are read from those files; no label is read. The build stops if a requested case
fails the rule. Default cases were chosen on technical grounds only (soft kernel, low noise, adequate inflation):
  DEMO-1 = primary demonstration (higher low-attenuation share), DEMO-2 = limitation example (atypical anatomy), DEMO-3 = low-value
  comparison (see the local map section "qct_demo_roles" and the run manifest; the scan ids stay in the local manifest).
Usage: .venv/Scripts/python.exe scripts/build_qct_demo.py [--cases valid_90001_a_1 valid_90002_a_2]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import local_section, real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_qct_demo_page as P  # noqa: E402

QRUNS = [ROOT / "runs/EM1_quant_pilot11_20261221_101538", ROOT / "runs/EM1_quant_emph15_20261221_134734"]
# Roles after the lead's review (2026-12-24) and the read-only segmentation check (scripts/inspect_demo_segmentation.py, runs/QD2_segcheck_*)
# The page texts describe single scans, so they are in the local case-id map (section "qct_demo_roles").
EXCLUDE = {"physician pilot (EM19)": "runs/EM19_pilot_pack_v3_20261222_001025/_study_team_only/pilot_manifest_NOT_FOR_READERS.csv",
           "Cohort A (EM3)": "runs/EM3_cohort_20261221_130429/cohort_manifest_NOT_FOR_READERS.csv",
           "EM3 reserve": "runs/EM3_cohort_20261221_130429/reserve_model_error_enrichment.csv",
           "Cohort B sample": "runs/EM11_cohortB_manifest_20261221_191632/sample.csv",
           "Cohort C pool": "runs/test_logs/cohortC_pool_unimaged.json"}


def patients(path: Path) -> set[str]:
    return set(re.findall(r"valid_\d+(?!\d)", path.read_text(encoding="utf-8")))


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="+", default=["case014_a_1", "case046_a_2", "case067_a_2"])
    a = ap.parse_args(argv)
    a.cases = real(a.cases)
    excl = {k: patients(ROOT / v) for k, v in EXCLUDE.items()}
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / "runs" / f"QD1_qct_demo_{ts}"
    recs = []
    for i, case in enumerate(a.cases, start=1):
        pid = re.match(r"valid_\d+", case).group(0)
        hit = [k for k, s in excl.items() if pid in s]
        if hit:
            sys.exit(f"{case}: not eligible for a demonstration ({', '.join(hit)})")
        qrun = next((r for r in QRUNS if (r / "scans" / f"{case}.json").exists()), None)
        if qrun is None:
            sys.exit(f"{case}: no saved quantitative CT run")
        qj = qrun / "scans" / f"{case}.json"
        ovf = qrun / "overlays" / f"{case}_valid1_laa950_2.nii.gz"
        ct = json.loads((qrun / "run_manifest.json").read_text(encoding="utf-8"))
        inputs = ct["inputs"] if isinstance(ct["inputs"], dict) else None
        ct_file = ROOT / "data/raw/ct_rate/volumes" / f"{case}.nii.gz"
        seg = ROOT / "data/derived" / case / "segmentation"
        demo_id = f"DEMO-{i}"
        role, note = local_section("qct_demo_roles").get(case, ("", ""))
        info = P.build(ct_file, seg, qj, ovf, demo_id, f"saved development outputs: quantitative CT run {qrun.name}; TotalSegmentator masks (data/derived)",
                       out / f"{demo_id}.html", role=role, case_note=note)
        if inputs and case in inputs and inputs[case].get("ct_sha256") and inputs[case]["ct_sha256"] != sha(ct_file):
            sys.exit(f"{case}: CT file differs from the one the saved run measured")
        info.update(scan_id=case, qct_run=str(qrun.relative_to(ROOT)), qct_json_sha256=sha(qj), overlay_sha256=sha(ovf), ct_sha256=sha(ct_file),
                    excluded_sets_checked=list(EXCLUDE))
        info["file"] = str(Path(info["file"]).relative_to(ROOT))
        recs.append(info)
        print(demo_id, case, info["bytes"] // 1_000_000, "MB", "triangles", sum(info["triangles"].values()), "points", info["points_shown"], "/", info["points_total"], flush=True)
    man = {"run_id": out.name, "kind": "clinical demonstration (quantitative CT, segmentation, 3D) - NOT a blinded reading page",
           "status": "BUILT FOR THE LEAD'S REVIEW - NOT SENT", "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "build": P.DEMO_BUILD,
           "no_model_run": True, "primary_method_unchanged": "configs/emphysema_quant_v1.json (values copied from the saved run)",
           "vessels": "not removed (current method); vessel exclusion needs the lead's approval", "case_rule": __doc__.split("Case rule:")[1].split("Usage:")[0].strip(),
           "excluded_set_sizes": {k: len(v) for k, v in excl.items()}, "pages": recs,
           "separation": "built by scripts/build_qct_demo.py into runs/QD1_*; shares no file with the physician packs (EM32 / EM33)"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    (out / "NOT_SENT_README.txt").write_text("Clinical demonstration pages for the lead's review. NOT for the blinded physician pilot. Nothing has been sent.\n"
                                             "run_manifest.json holds the scan ids: keep it local.\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
