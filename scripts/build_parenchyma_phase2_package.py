"""Text-only review package for the parenchyma Phase 2 checkpoint (docs/CHECKPOINT_REPORT_STANDARD.md layout).

review_packages/parenchyma_phase2/ : 01-05, docs/, results/ (aggregates only), local_only/ (per-scan tables by research code;
NOT zipped). ZIP review_packages/parenchyma_phase2_shareable_<date>.zip = everything except local_only/. No CT image, page,
screenshot, scan id, reader name or credential is copied. The builder stops if the identifier scan finds anything.
Usage: .venv/Scripts/python.exe scripts/build_parenchyma_phase2_package.py --run runs/PQ2_... --bench runs/PV2_... --viewer runs/PV1_...
       --tests runs/PV1_test_... [more] --hu-audit runs/PH1_...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from collections import Counter
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "review_packages" / "parenchyma_phase2"
DOCS = ["00_README.md", "10_phase2_existing_mask_evaluation.md", "11_component_operations.md", "12_visual_qa_workflow.md",
        "13_native_hu_precision_audit.md", "14_quantitative_viewer.md", "15_compression_benchmark.md", "16_institutional_dicom_readiness.md",
        "17_phase2_open_questions.md", "18_phase2_executive_checkpoint.md"]
SCI = DOCS[1:8]
BAD = [re.compile(r"valid_\d+"), re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"), re.compile(r"hf_[A-Za-z0-9]{20,}"),
       re.compile(r"data:image/"), re.compile(r"base64,")]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--bench", type=Path, required=True)
    ap.add_argument("--viewer", type=Path, required=True)
    ap.add_argument("--tests", type=Path, nargs="+", required=True)
    ap.add_argument("--hu-audit", type=Path, required=True)
    a = ap.parse_args()
    R = lambda p: p if p.is_absolute() else ROOT / p
    run, bench, viewer, hu = R(a.run), R(a.bench), R(a.viewer), R(a.hu_audit)
    if PKG.exists():
        shutil.rmtree(PKG)
    (PKG / "docs").mkdir(parents=True)
    (PKG / "results").mkdir()
    (PKG / "local_only").mkdir()
    d = ROOT / "docs" / "parenchyma"
    for f in DOCS:
        shutil.copy2(d / f, PKG / "docs" / f)
    shutil.copy2(d / "18_phase2_executive_checkpoint.md", PKG / "01_EXECUTIVE_CHECKPOINT.md")
    shutil.copy2(d / "17_phase2_open_questions.md", PKG / "03_DECISIONS_REQUIRED.md")
    sci = ["# Parenchyma Phase 2: scientific checkpoint (docs 10-16 concatenated)\n"]
    for f in SCI:
        sci.append(f"\n\n---\n\n<!-- {f} -->\n\n" + (d / f).read_text(encoding="utf-8"))
    (PKG / "02_SCIENTIFIC_CHECKPOINT.md").write_text("".join(sci), encoding="utf-8")
    # results: aggregates only
    for p in sorted((run / "aggregate").glob("*")):
        shutil.copy2(p, PKG / "results" / f"pq2_{p.name}")
    flow = json.loads((run / "eligibility_flow.json").read_text(encoding="utf-8"))
    pub = {k: flow[k] for k in ("flow", "protected_patients_total", "protected_by_category", "excluded_by_requirement", "origin_counts", "phase1_eligible_30_in_frame")}
    pub["failures"] = len(flow["failures"])
    (PKG / "results" / "pq2_eligibility_counts.json").write_text(json.dumps(pub, indent=1), encoding="utf-8")
    repro = json.loads((run / "pq1_reproducibility.json").read_text(encoding="utf-8"))
    (PKG / "results" / "pq2_pq1_reproducibility_counts.json").write_text(json.dumps({"pq1_scans": len(repro), "identical": sum(v["identical"] for v in repro.values())}, indent=1), encoding="utf-8")
    man = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    (PKG / "results" / "pq2_run_manifest.json").write_text(json.dumps({k: v for k, v in man.items() if k != "command"}, indent=1), encoding="utf-8")
    shutil.copy2(bench / "summary.json", PKG / "results" / "pv2_compression_summary.json")
    shutil.copy2(hu / "summary.json", PKG / "results" / "ph1_hu_cast_audit_summary.json")
    for c in ("configs/parenchyma_feasibility_v1.json", "configs/parenchyma_phase2_v1.json"):
        shutil.copy2(ROOT / c, PKG / "results" / Path(c).name)
    tests = []
    for t in a.tests:
        r = json.loads((R(t) / "result.json").read_text(encoding="utf-8"))
        tests.append({"page": Path(r["page"]).name, "browser": r["browser"], "browser_version": r.get("browser_version"), "passed": r["passed"], "failed": r["failed"],
                      "failed_checks": [c["check"] for c in r["checks"] if not c["pass"]],
                      "metrics": {k: r["metrics"].get(k) for k in ("load_s_from_browser_start", "decode", "memory_after_load", "memory_after_interaction", "redraw_ms_1view", "redraw_ms_3view", "layout")}})
    (PKG / "results" / "pv1_viewer_browser_tests.json").write_text(json.dumps(tests, indent=1), encoding="utf-8")
    pages = []
    for sub in [viewer] + [p for p in viewer.iterdir() if p.is_dir()]:
        if (sub / "build_manifest.json").exists():
            for p in json.loads((sub / "build_manifest.json").read_text(encoding="utf-8"))["pages"]:
                pages.append({k: p.get(k) for k in ("mode", "crop", "encoding", "ct_encoding_used", "bytes", "ct_gzip_bytes", "lab_gzip_bytes", "crop_fraction",
                                                    "lossless_roundtrip", "numbers_equal_run", "build_s")} | {"folder": sub.name})
    (PKG / "results" / "pv1_viewer_page_builds_aggregate.json").write_text(json.dumps({"pages": len(pages), "all_lossless": all(p["lossless_roundtrip"] for p in pages),
                                                                                     "all_numbers_equal_run": all(p["numbers_equal_run"] for p in pages),
                                                                                     "by_folder_mode_crop": dict(Counter(f"{p['folder']}/{p['mode']}/{p['crop']}" for p in pages))}, indent=1), encoding="utf-8")
    # local only
    lo = PKG / "local_only"
    for p in sorted((run / "aggregate_local").glob("*")):
        shutil.copy2(p, lo / p.name)
    for p in ("reconciliation.csv", "eligibility_flow.json", "pq1_reproducibility.json"):
        shutil.copy2(run / p, lo / p)
    if (run / "qa").exists():
        for p in (run / "qa").glob("*.csv"):
            shutil.copy2(p, lo / f"qa_{p.name}")
    shutil.copy2(bench / "per_scan_variants.csv", lo / "compression_per_scan_variants.csv")
    (lo / "page_builds.json").write_text(json.dumps(pages, indent=1), encoding="utf-8")
    (lo / "README.txt").write_text("Per-scan tables by research code (PQ-xx). NOT in the shareable ZIP. Patient ids are only in "
                                   f"{run.relative_to(ROOT)}/_study_team_only/. CT pages stay in {viewer.relative_to(ROOT)} (local; contain CT images).\n", encoding="utf-8")
    (PKG / "04_DATA_DICTIONARY.md").write_text(DICT, encoding="utf-8")
    # identifier scan of shareable files
    share = [p for p in sorted(PKG.rglob("*")) if p.is_file() and "local_only" not in p.parts]
    hits = []
    for p in share:
        t = p.read_text(encoding="utf-8", errors="ignore")
        for rx in BAD:
            if rx.search(t):
                hits.append((str(p.relative_to(PKG)), rx.pattern))
    if hits:
        raise SystemExit(f"identifier scan found: {hits}")
    rows = ["| File | Bytes | sha256 (first 12) | In ZIP |", "|---|---:|---|---|"]
    allf = [p for p in sorted(PKG.rglob("*")) if p.is_file()]
    for p in allf:
        rows.append(f"| `{p.relative_to(PKG).as_posix()}` | {p.stat().st_size:,} | `{sha(p)[:12]}` | {'no' if 'local_only' in p.parts else 'yes'} |")
    (PKG / "05_PACKAGE_MANIFEST.md").write_text(
        f"# Package manifest\n\nBuilt {date.today().isoformat()} from run `{run.name}` (and `{bench.name}`, `{viewer.name}`, `{hu.name}`). "
        "`local_only/` holds per-scan tables (research codes) and is NOT in the ZIP. No CT image, page or screenshot is in the package. "
        "Identifier scan of shareable files (scan ids, e-mail addresses, tokens, embedded images): clean.\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    z = ROOT / "review_packages" / f"parenchyma_phase2_shareable_{date.today():%Y%m%d}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(PKG.rglob("*")):
            if p.is_file() and "local_only" not in p.parts:
                zf.write(p, f"parenchyma_phase2/{p.relative_to(PKG).as_posix()}")
    n = len(zipfile.ZipFile(z).namelist())
    print(f"package {PKG.relative_to(ROOT)}; ZIP {z.relative_to(ROOT)} {z.stat().st_size:,} B, {n} files, sha256 {sha(z)}")
    return 0


DICT = """# Data dictionary (shareable results/)

All tables are aggregates over the 33 measured scans of run PQ2 (n, median, q1, q3, min, max), unless stated. No per-scan values, ids or images.

| File | Content |
|---|---|
| `pq2_method_summary.csv` | per method (A-D) and region (lung, RUL, RML, RLL, LUL, LLL): LAA-950 (%), measured volume (mL), removed % of the segmented lung, mean HU, Perc15 (HU) |
| `pq2_paired_differences.csv` | per comparison (B-A, C-A, D-A, D-B, C-B, D-C) and region: absolute LAA-950 difference in points (median, IQR, range, mean with 95 % t-CI, median with 95 % bootstrap CI, scans up / down / unchanged, Wilcoxon p descriptive) and relative difference in % of the reference (scans with reference > 0) |
| `pq2_component_effects.csv` | per named operation set (configs/parenchyma_phase2_v1.json) and region: change of LAA-950 vs A, removed volume, removed volume below -950 HU, LAA-950 of the removed tissue, remaining volume |
| `pq2_shapley_contributions.csv` | order-independent contribution (points of LAA-950) of each operation to A->D, A->C, B->D; mean with 95 % CI, median, range, share of the mean total |
| `pq2_sequential_paths.csv` | change at each step of two fixed orders of operations |
| `pq2_classification_agreement.csv` | research criterion whole-lung LAA-950 > 15 % per method; agreement for each method pair (kappa only when both classes occur) |
| `pq2_lobar_classification.csv` | lobes above 15 % per method; lobes whose class differs between methods |
| `pq2_subgroups.csv` | D-B and C-A by kernel, z spacing, manufacturer, matrix (groups with n >= 5) |
| `pq2_segmentation_qc_summary.csv` | automated mask checks (structure volumes inside the lung, median HU and % below -950 of the masks, components, overlap, dense residual description, HU floor clipping, frozen-method identity) |
| `pq2_summary.json` | sample composition, near-threshold counts, projection (labelled as arithmetic, not observation) |
| `pq2_eligibility_counts.json` | frame and eligibility counts by requirement and origin |
| `pq2_pq1_reproducibility_counts.json` | Phase 1 scans re-measured identically (count) |
| `pq2_run_manifest.json` | versions, config and code hashes, counts |
| `pv2_compression_summary.json` | lossless delivery benchmark: payload sizes (base64 MB) and reductions vs full-field gzip, per variant (full / lung + 10, 20, 40 mm; gzip, shuffle, z-delta + shuffle, auto), lung coverage, context kept, Python decode time |
| `pv1_viewer_browser_tests.json` | browser checks of the viewer pages: pass / fail counts, failed check names, load time, decode times, memory, redraw time, layout fractions per screen size |
| `pv1_viewer_page_builds_aggregate.json` | number of pages built; all lossless; all numbers equal to the run |
| `ph1_hu_cast_audit_summary.json` | header-only audit of all CT-RATE CT files: storage type and scaling counts |
| `parenchyma_feasibility_v1.json`, `parenchyma_phase2_v1.json` | frozen configs (methods, criterion, eligibility, statistics; protected-source paths, no ids) |

Methods:
- A: whole lung (union of lobes);
- B: frozen (lung eroded 1 voxel, minus the airway lumen dilated 1 voxel);
- C: lung minus the segmented airway lumen, airway wall, arteries, veins, trachea, aorta and heart;
- D: B minus the same structures.

LAA-950 = % of measured voxels with HU < -950 (strict).
"""

if __name__ == "__main__":
    raise SystemExit(main())
