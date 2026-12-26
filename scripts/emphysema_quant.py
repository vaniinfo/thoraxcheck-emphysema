"""Phase 1 quantitative CT engine for the emphysema research extension (core env, CPU only).

For each scan: QC record and CT hash check, TotalSegmentator lobe + airway masks on the original grid (no resampling),
densitometry (LAA at -970..-910 HU, LAV, Perc15, mean / median / SD, volumes; per lobe, right / left, upper / lower,
middle lobe, whole lung), scan suitability with reasons, an overlay NIfTI (1 = valid lung, 2 = below -950 HU) on the
CT's own affine, and timings.

Reference labels (CT-RATE report-derived label, reader grades) are copied into the scan table as CONTEXT ONLY; no
calculation reads them.

Usage: .venv/Scripts/python.exe scripts/emphysema_quant.py --cases runs/test_logs/cases_em_pilot.json --label pilot
Cases file: [{"case": "valid_90001_a_1", "run": "A1_agent_valid_90001_a_1_..."}, ...] (the run holds qc.json).
Writes runs/EM1_quant_<label>_<time>/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from lung_ct.agent.conditions import _load, image_noise  # noqa: E402
from lung_ct.emphysema import densitometry as D  # noqa: E402
from lung_ct.emphysema import quality as Q  # noqa: E402

LOBE_FILES = {"RUL": "total/lung_upper_lobe_right", "RML": "total/lung_middle_lobe_right", "RLL": "total/lung_lower_lobe_right",
              "LUL": "total/lung_upper_lobe_left", "LLL": "total/lung_lower_lobe_left"}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ctrate_tables():
    snap = next((ROOT / "data/raw/ct_rate/hf_cache").glob("datasets--ibrahimhamamci--CT-RATE/snapshots/*/dataset"))
    meta = {r["VolumeName"].replace(".nii.gz", ""): r for r in csv.DictReader(open(snap / "metadata/validation_metadata.csv", encoding="utf-8"))}
    lab = {r["VolumeName"].replace(".nii.gz", ""): r for r in csv.DictReader(open(snap / "multi_abnormality_labels/valid_predicted_labels.csv", encoding="utf-8"))}
    return meta, lab


def reader_grades() -> dict:
    """{case: [{'reader': 'reader N', 'grade', 'severity', 'confidence', 'comment'}]} for the emphysema row of each
    AUTHENTICATED export (runs/grades_received/AUTHENTICATED_EXPORTS.json, SHA-256 checked). Reader names are never copied."""
    out, d = {}, ROOT / "runs" / "grades_received"
    af = d / "AUTHENTICATED_EXPORTS.json"
    if not af.exists():
        return out
    files = json.loads(af.read_text(encoding="utf-8")).get("files", [])
    readers = {}
    for e in files:
        f = d / e["file"]
        if not f.exists() or sha(f) != e["sha256"]:
            continue
        rid = readers.setdefault(e.get("reviewer"), f"reader {len(readers) + 1}")
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            if r["condition_key"] == "emphysema":
                out.setdefault(r["case_id"], []).append({"reader": rid, "grade": r["doctor_answer"], "severity": r["severity"],
                                                         "confidence": r["confidence"], "comment": r["comment"], "file_sha256": e["sha256"]})
    return out


def kernel_name(meta_row: dict) -> str | None:
    """First kernel name in the CT-RATE ConvolutionKernel field, e.g. "['Br40f', '3']" -> 'Br40f' (as scripts/ctrate_fetch.py)."""
    import re
    k = re.sub(r"[\[\]' ]", "", str((meta_row or {}).get("ConvolutionKernel", ""))).split(",")[0]
    return k or None


def slice_axis(aff: np.ndarray) -> int:
    return int(np.argmax(np.abs(aff[2, :3])))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cases", required=True, type=Path)
    ap.add_argument("--label", required=True)
    ap.add_argument("--config", default="configs/emphysema_quant_v1.json")
    ap.add_argument("--checklist-config", default="configs/checklist_v3_13.json", help="source of the noise and inflation limits (not duplicated)")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cfg = json.loads((ROOT / args.config).read_text(encoding="utf-8"))
    ck = json.loads((ROOT / args.checklist_config).read_text(encoding="utf-8"))
    infl = ck["measurements"]["lung_inflation"]
    cases = json.loads((args.cases if args.cases.is_absolute() else ROOT / args.cases).read_text(encoding="utf-8"))
    t0 = datetime.now(timezone.utc)
    out = ROOT / "runs" / f"EM1_quant_{args.label}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    (out / "scans").mkdir(parents=True)
    (out / "overlays").mkdir()
    meta, lab = ctrate_tables()
    grades = reader_grades()
    scans, longrows, curve, failures, inputs = [], [], [], [], {}
    for c in cases:
        cid, run = c["case"], ROOT / "runs" / c["run"]
        t = time.time()
        tracemalloc.start()
        try:
            qc = json.loads((run / "qc.json").read_text(encoding="utf-8"))
            ct_path = ROOT / qc["ct"]["file"]
            ct_sha = sha(ct_path)
            if qc["ct"].get("sha256") and ct_sha != qc["ct"]["sha256"]:
                raise RuntimeError("CT file differs from the one QC checked")
            img = nib.load(str(ct_path))
            hu = np.asanyarray(img.dataobj)
            hu = hu.astype(np.int16) if np.issubdtype(hu.dtype, np.integer) or np.all(np.mod(hu[::7, ::7, ::7], 1) == 0) else hu.astype(np.float32)
            seg = ROOT / "data" / "derived" / cid / "segmentation"
            lobes = {k: _load(seg, rel, img) for k, rel in LOBE_FILES.items()}
            aw = _load(seg, "lung_vessels/lung_airways", img)
            spacing = np.sqrt((img.affine[:3, :3] ** 2).sum(axis=0))
            t_seg = time.time()
            dens = D.measure(hu, lobes, aw, spacing, cfg["thresholds_hu"])
            t_dens = time.time()
            masks = dens.pop("masks")
            lung = np.any([m for m in lobes.values() if m is not None], axis=0)
            ax = slice_axis(img.affine)
            hu_t, lung_t = (hu, lung) if ax == 2 else (np.moveaxis(hu, ax, 2), np.moveaxis(lung, ax, 2))
            oair = Q.outside_air_in_lung(hu_t, lung_t)
            cov = Q.coverage_cut(lung, ax)
            _, _, ninfo = image_noise(hu, img, seg, ck)
            m = meta.get(cid, {})
            thk = Q.thickness_from_description(m.get("SeriesDescription"))
            qa = Q.assess(qc, dens, cfg["suitability"], ninfo["sd_hu"] if ninfo else None, infl, coverage=cov, outside_air_voxels=oair,
                          thickness_mm=thk, thickness_source="inferred from SeriesDescription" if thk else None,
                          contrast=(qc.get("contrast_measured") or {}).get("status"), kernel=kernel_name(m))
            ov = np.zeros(hu.shape, np.uint8)
            ov[masks["valid"]] = 1
            ov[masks["low_primary"]] = 2
            nib.save(nib.Nifti1Image(ov, img.affine), str(out / "overlays" / f"{cid}_valid1_laa950_2.nii.gz"))
            del ov, masks, hu, hu_t, lung, lung_t
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            acq = {"kernel_class": Q.kernel_class(qc.get("reconstruction"), kernel_name(m)), "reconstruction": qc.get("reconstruction"),
                   "kernel_metadata": m.get("ConvolutionKernel"), "series_description": m.get("SeriesDescription"),
                   "slice_thickness_mm_inferred": thk, "z_spacing_mm": round(float(spacing[ax]), 4), "pixel_mm": round(float(spacing[0]), 4),
                   "manufacturer": m.get("Manufacturer"), "model": m.get("ManufacturerModelName"), "ctdivol": m.get("CTDIvol"),
                   "noise_sd_hu": ninfo["sd_hu"] if ninfo else None, "contrast": (qc.get("contrast_measured") or {}).get("status"),
                   "inspiration": "not recorded in metadata; inspiratory acquisition assumed for routine chest CT, checked indirectly by E95/E96 limits",
                   "outside_air_lung_voxels": oair, "coverage": cov}
            ref = {"ctrate_report_label_emphysema": (lab.get(cid) or {}).get("Emphysema"), "reader_grades": grades.get(cid, [])}
            rec = {"case_id": cid, "agent_run": c["run"], "status": qa["status"], "reasons": qa["reasons"], "acquisition": acq,
                   "densitometry": dens, "reference_context_not_used_in_calculation": ref,
                   "timing_s": {"load": round(t_seg - t, 1), "densitometry": round(t_dens - t_seg, 1), "total": round(time.time() - t, 1)},
                   "peak_python_heap_mb": round(peak / 1e6)}
            (out / "scans" / f"{cid}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
            R = dens["regions"]
            g = lambda reg, t: R[reg]["laa_pct"][str(t)]
            scans.append({"case": cid, "status": qa["status"], "reasons": "; ".join(r["code"] for r in qa["reasons"]),
                          "kernel": acq["kernel_class"], "thickness_mm_inferred": thk, "noise_sd_hu": acq["noise_sd_hu"],
                          "lung_volume_ml": dens["lung_unreduced"]["volume_ml"], "median_lung_hu": dens["lung_unreduced"]["median_hu"],
                          "valid_volume_ml": R["lung"]["volume_ml"], "removed_pct": dens["exclusions"]["removed_pct_of_lung"],
                          "laa950_pct": g("lung", -950), "laa950_le_pct": R["lung"]["laa950_le_pct"], "laa910_pct": g("lung", -910), "lav950_ml": R["lung"]["lav_ml"]["-950"],
                          "perc15_hu": R["lung"]["perc15_hu"], "mean_hu": R["lung"]["mean_hu"],
                          "laa950_without_exclusions": dens["exclusions"]["laa950_pct_without_exclusions"],
                          **{f"laa950_{r}": g(r, -950) for r in ("right", "left", "upper", "lower", "middle", *D.LOBES)},
                          "ref_ctrate_label": ref["ctrate_report_label_emphysema"],
                          "ref_reader": "; ".join(f"{x['reader']}: {x['grade']}" + (f" ({x['severity']})" if x["severity"] else "") for x in ref["reader_grades"])})
            for reg, s in R.items():
                longrows.append({"case": cid, "region": reg, **{k: s[k] for k in ("voxels", "volume_ml", "mean_hu", "median_hu", "sd_hu", "perc15_hu")},
                                 **{f"laa{abs(int(k))}_pct": v for k, v in s["laa_pct"].items()}, **{f"lav{abs(int(k))}_ml": v for k, v in s["lav_ml"].items()}})
            curve += [{"case": cid, "status": qa["status"], **p} for p in dens["threshold_curve"]]
            inputs[cid] = {"ct": qc["ct"]["file"], "ct_sha256": ct_sha,
                           "masks_sha256": {k: sha(seg / f"{rel}.nii.gz") for k, rel in {**LOBE_FILES, "airway": "lung_vessels/lung_airways", "aorta": "total/aorta"}.items()
                                            if (seg / f"{rel}.nii.gz").exists()}}
            print(f"[{cid}] {qa['status']}: LAA-950 {g('lung', -950)} %, Perc15 {R['lung']['perc15_hu']} HU, reasons: {[r['code'] for r in qa['reasons']]} "
                  f"({rec['timing_s']['total']} s)", flush=True)
        except Exception as e:  # reported, never dropped
            if tracemalloc.is_tracing():
                tracemalloc.stop()
            failures.append({"case": cid, "error": f"{type(e).__name__}: {e}"})
            print(f"[{cid}] FAILED: {e}", flush=True)

    def wcsv(name, rows):
        if not rows:
            return
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, keys, restval="")
            w.writeheader()
            w.writerows(rows)
    wcsv("scan_summary.csv", scans)
    wcsv("regions_long.csv", longrows)
    wcsv("threshold_curve.csv", curve)
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    except Exception:
        commit, dirty = None, None
    import scipy
    man = {"run_id": out.name, "purpose": "Phase 1 quantitative CT engine pilot (emphysema research extension); research measurements, not diagnoses",
           "command": " ".join(sys.argv), "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(),
           "git_commit": commit, "git_dirty": dirty, "python": platform.python_version(),
           "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "nibabel": nib.__version__},
           "config": cfg, "config_sha256": sha(ROOT / args.config), "checklist_config_for_limits": args.checklist_config,
           "inflation_limits": infl, "cases_file": str(args.cases), "measured": len(scans), "requested": len(cases), "failures": failures,
           "inputs": inputs,
           "code_sha256": {p: sha(ROOT / p) for p in ["src/lung_ct/emphysema/densitometry.py", "src/lung_ct/emphysema/quality.py", "scripts/emphysema_quant.py"]},
           "reference_labels": "CT-RATE valid_predicted_labels.csv (labels derived from report text by the dataset authors) and authenticated reader exports; "
                               "copied as context only, not used by any calculation; reader names replaced by 'reader N'"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    print(f"done: {len(scans)} of {len(cases)} measured, {len(failures)} failed -> {out.relative_to(ROOT)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
