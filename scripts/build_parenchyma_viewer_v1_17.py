"""Build viewer page type v1.17 (docs/parenchyma/73): v1.16 data and page, with the acquisition check of lung_ct.qct.criterion_v2.
The frozen v1.15 builder and the v1.16 functions are called unchanged. No segmentation, no model, nothing sent.

Usage: .venv/Scripts/python.exe scripts/build_parenchyma_viewer_v1_17.py --run runs/PQ2_... --codes PQ-05 --out runs/PV17_..."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import build_parenchyma_viewer as B  # noqa: E402  (frozen v1.15 builder)
import build_parenchyma_viewer_v1_16 as B16  # noqa: E402
import parenchyma_viewer_assets_v1_16 as A16  # noqa: E402
import parenchyma_viewer_assets_v1_17 as A17  # noqa: E402
from lung_ct.emphysema.quality import thickness_from_description  # noqa: E402
from lung_ct.qct import criterion as K1  # noqa: E402
from lung_ct.qct import criterion_v2 as K  # noqa: E402

CRITERION = ROOT / "configs/research_criterion_v2.json"
POOL = ROOT / "runs/EM3_cohort_pool_20261221_120948/pool_measurements.csv"
FLAGS = ROOT / "configs/scan_quality_flags_v2.json"


def _num(x):
    try:
        return float(x) if str(x or "").strip().lower() not in ("", "nan", "none", "null") else None
    except ValueError:
        return str(x)                       # kept as it is: an unreadable number must not look like a missing one


def acquisition(case: str, rec: dict, grid_mm: float) -> tuple[dict, list]:
    """Items with sources, from records that exist already. Missing stays missing."""
    m, meta = B.ctrate_meta(case), rec.get("meta") or {}
    pool = {}
    if POOL.exists():
        with open(POOL, encoding="utf-8", newline="") as f:
            pool = next(({k: r[k] for k in ("contrast", "poor_inflation_flag")} for r in csv.DictReader(f) if r["case"] == case), {})
    e, ind = K.entry, K.INDIRECT
    acq = {"kernel_group": [e(meta.get("kernel_class"), "project rule applied to the recorded kernel name")],
           "slice_spacing_mm": [e(grid_mm, "stored image grid"), e(_num(m.get("ZSpacing")), "CT-RATE scan metadata")],
           "slice_thickness_mm": [e(_num(meta.get("slice_thickness_mm")), "CT-RATE scan metadata"), e(thickness_from_description(m.get("SeriesDescription")), "number in the series name", ind)],
           "contrast": [e({"contrast": True, "non_contrast": False}.get(pool.get("contrast")), "brightness of the aorta in the image", ind)],
           "inspiration": [e({"True": "inadequate", "False": "adequate"}.get(pool.get("poor_inflation_flag")), "lung volume and median HU, provisional limits", ind)],
           "geometry_valid": [e(True, "measurement run and page builder")]}
    geo, bad = rec.get("geometry") or {}, []
    if (geo.get("lung_reliability") or {}).get("reliable") is False:
        bad.append("lung mask not plausible")
    if (geo.get("acquisition_cut") or {}).get("cut_head_foot"):
        bad.append("lung cut off at the first or last image")
    if flagged(case):
        bad.append("scan is on the list of excluded scans")
    return acq, bad


def flagged(case: str) -> bool:
    from _case_ids import real
    return any(real(str(x)) == case for x in _strings(json.loads(FLAGS.read_text(encoding="utf-8"))["flags"]))


def _strings(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)
    elif isinstance(o, str) and len(o) < 40:
        yield o


def upgrade(data: dict, crit: dict, check: dict) -> dict:
    """v1.16 page data -> v1.17 page data. Measurements, histograms and voxels are not touched."""
    data["suitability"] = check
    data["criterion"] = {k: crit[k] for k in ("id", "metric", "voxel_hu", "voxel_rule", "scan_rule", "value_pct", "applies_to", "reference_method", "status", "source")}
    data["criterion_sha256"] = K.criterion_sha256(crit)
    data["scan_info"] = list(data["scan_info"]) + K.info_rows(check)
    data["build"] = str(data.get("build", "")).replace("v1.16", A17.VERSION)
    return data


def finish(h: str) -> str:
    """v1.15 page text with placeholders for the image data -> v1.17 page text."""
    S = B.ASSETS["v1.15"]
    return A17.apply(A16.apply(h, [(S.JS, A17.JS), (S.CSS, A17.CSS), *A16.PAGE_CHANGES]), A17.PAGE_CHANGES)


def build(run: Path, code: str, case: str, mode: str, out: Path, crit: dict) -> dict:
    rec = json.loads((run / "cases" / f"{code}.json").read_text(encoding="utf-8"))
    crit1 = K1.load_criterion(B16.CRITERION)
    original = B.page_html

    def page_html(code_, mode_, data, ct_b64, ct_meta, lab_b64, lab_meta, ver):
        nx, ny, nz = data["dims"]
        hu, lab = (B.decode(base64.b64decode(b), mt, (nz, ny, nx)) for b, mt in ((ct_b64, ct_meta), (lab_b64, lab_meta)))
        B16.add_v116(data, hu, lab, rec, crit1)
        upgrade(data, crit, K.assess(crit, *acquisition(case, rec, float(data["spacing_mm"][2]))))
        h = finish(original(code_, mode_, data, "@@CT@@", ct_meta, "@@LAB@@", lab_meta, "v1.15"))
        return A17.apply(h, [("@@CT@@", ct_b64), ("@@LAB@@", lab_b64)])
    B.page_html = page_html
    try:
        info = B.build_one(run, code, case, mode, "lung", 20.0, "auto", out, "v1.15")
    finally:
        B.page_html = original
    info["page_version"] = A17.VERSION
    return info


def write_manifest(out: Path, run: Path) -> None:
    pages = [json.loads(q.read_text(encoding="utf-8")) for q in sorted(out.glob("*.build.json"))]
    (out / "build_manifest.json").write_text(json.dumps({"page_type": B.PAGE_TYPE, "format_version": A17.VERSION, "run": str(run.relative_to(ROOT)),
                                                         "note": "local candidate pages; not sent; no scan id in any page", "pages": pages}, indent=1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--codes", nargs="+", required=True)
    ap.add_argument("--mode", choices=["clinical", "qc"], default="clinical")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    run, out = (p if p.is_absolute() else ROOT / p for p in (a.run, a.out))
    out.mkdir(parents=True, exist_ok=True)
    crit = K.load_criterion(CRITERION)
    ids = {r["code"]: r["case"] for r in csv.DictReader(open(run / "_study_team_only/reconciliation_with_ids.csv", encoding="utf-8"))}
    h = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()  # noqa: E731
    for code in a.codes:
        info = build(run, code, ids[code], a.mode, out, crit)
        info.update(built_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), criterion_id=crit["id"], criterion_sha256=K.criterion_sha256(crit),
                    status="candidate; human QA and physician reading of the texts pending; not frozen, not sent",
                    code_sha256={p: h(p) for p in ("scripts/parenchyma_viewer_assets_v1_17.py", "scripts/build_parenchyma_viewer_v1_17.py", "scripts/parenchyma_viewer_assets_v1_16.py", "scripts/build_parenchyma_viewer_v1_16.py",
                                                   "scripts/build_parenchyma_viewer.py", "scripts/parenchyma_viewer_assets_v1_15.py", "src/lung_ct/qct/criterion.py", "src/lung_ct/qct/criterion_v2.py", "configs/research_criterion_v2.json")})
        (out / f"{code}_{a.mode}.build.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(f"{info['file']}: {info['bytes'] / 1e6:.1f} MB, {info['build_s']} s", flush=True)
    write_manifest(out, run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
