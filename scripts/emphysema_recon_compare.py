"""EM4 reconstruction robustness: paired comparison of two reconstructions of the same acquisition (descriptive only).

Input: an EM1 run measured on both reconstructions of each pair (runs/test_logs/cases_em_recon_pairs15.json), CT-RATE
metadata, and optionally model outputs (PX04 scores_long.csv files; PX05 answers.csv files). Per pair:
  - acquisition identity check: same StudyDate, tube current, CTDIvol, exposure time, pitch, data-collection centre
  - pair type: 'kernel only' (identical geometry) or 'kernel + geometry' (pixel size / slice spacing also differ)
  - kernel, inferred slice thickness, voxel spacing, coverage, contrast, noise, segmentation differences (lobe volumes, valid
    voxels, lobes missing)
  - LAA-950, LAA-910, Perc15, lobar LAA-950: absolute and relative differences (sharp minus soft)
  - model outputs if given: paired score differences per target (ens_embed), presence / subtype / distribution answers and
    whether they agree
No threshold, no test statistic beyond descriptive summaries (15 pairs).

Usage: .venv/Scripts/python.exe scripts/emphysema_recon_compare.py --em1 runs/EM1_quant_recon_pairs15_<time>
       [--px04 runs/PX04_colipri_.../scores_long.csv runs/PX04_ctclip_.../scores_long.csv] [--px05 runs/PX05_*/answers.csv ...]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from emphysema_quant import ctrate_tables  # noqa: E402

ACQ = ["StudyDate", "XRayTubeCurrent", "CTDIvol", "ExposureTime", "SpiralPitchFactor", "DataCollectionCenterPatient", "TotalCollimationWidth"]
GEO = ["XYSpacing", "ZSpacing", "NumberofSlices", "ReconstructionDiameter"]
LOBES = ["RUL", "RML", "RLL", "LUL", "LLL"]


def rel(a, b):
    return None if a is None or b is None or b == 0 else round(100.0 * (a - b) / abs(b), 1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--em1", required=True, type=Path)
    ap.add_argument("--px04", nargs="*", default=[])
    ap.add_argument("--px05", nargs="*", default=[])
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    em1 = a.em1 if a.em1.is_absolute() else ROOT / a.em1
    meta, lab = ctrate_tables()
    recs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (em1 / "scans").glob("*.json")}
    groups = {}
    for cid in recs:
        groups.setdefault(cid.rsplit("_", 1)[0], []).append(cid)
    scores = {}
    for f in a.px04:
        for r in csv.DictReader(open(ROOT / f, encoding="utf-8")):
            if r["prompt"] == "ens_embed":
                scores.setdefault((r["model"], r["target"]), {})[r["scan"]] = float(r["score"])
    answers = {}
    for f in a.px05:
        model = "NV-Reason-CT" if "nvreason" in f else "MedGemma"
        for r in csv.DictReader(open(ROOT / f, encoding="utf-8")):
            answers.setdefault((model, r["prompt"]), {})[r["case"]] = r
    rows, pairs_out = [], []
    for g, ids in sorted(groups.items(), key=lambda x: int(x[0].split("_")[1])):
        if len(ids) != 2:
            continue
        kc = {c: recs[c]["acquisition"]["kernel_class"] for c in ids}
        sharp = [c for c in ids if kc[c].startswith("sharp")]
        soft = [c for c in ids if kc[c].startswith("soft")]
        if len(sharp) != 1 or len(soft) != 1:
            pairs_out.append({"pair": g, "skipped": f"kernel classes {kc}"})
            continue
        s, o = sharp[0], soft[0]
        ms, mo = meta.get(s, {}), meta.get(o, {})
        same_acq = {k: ms.get(k) == mo.get(k) for k in ACQ}
        geo_diff = {k: (ms.get(k), mo.get(k)) for k in GEO if ms.get(k) != mo.get(k)}
        ptype = "kernel only" if not geo_diff else "kernel + geometry"
        R = {c: recs[c]["densitometry"]["regions"] for c in ids}
        U = {c: recs[c]["densitometry"]["lung_unreduced"] for c in ids}
        g_ = lambda c, reg, t: R[c][reg]["laa_pct"][str(t)]
        row = {"pair": g, "pair_type": ptype, "same_acquisition_fields": all(same_acq.values()),
               "acq_fields_differing": ";".join(k for k, v in same_acq.items() if not v), "geometry_differs": json.dumps(geo_diff),
               "sharp_scan": s, "soft_scan": o, "sharp_kernel": recs[s]["acquisition"]["kernel_metadata"], "soft_kernel": recs[o]["acquisition"]["kernel_metadata"],
               "sharp_thickness_inferred": recs[s]["acquisition"]["slice_thickness_mm_inferred"], "soft_thickness_inferred": recs[o]["acquisition"]["slice_thickness_mm_inferred"],
               "sharp_z_mm": recs[s]["acquisition"]["z_spacing_mm"], "soft_z_mm": recs[o]["acquisition"]["z_spacing_mm"],
               "sharp_pixel_mm": recs[s]["acquisition"]["pixel_mm"], "soft_pixel_mm": recs[o]["acquisition"]["pixel_mm"],
               "sharp_noise": recs[s]["acquisition"]["noise_sd_hu"], "soft_noise": recs[o]["acquisition"]["noise_sd_hu"],
               "contrast": f"{recs[s]['acquisition']['contrast']} / {recs[o]['acquisition']['contrast']}",
               "coverage_cut": f"{recs[s]['acquisition']['coverage']} / {recs[o]['acquisition']['coverage']}",
               "report_label": f"{(lab.get(s) or {}).get('Emphysema')} / {(lab.get(o) or {}).get('Emphysema')}",
               "lung_ml_sharp": U[s]["volume_ml"], "lung_ml_soft": U[o]["volume_ml"], "lung_ml_rel_diff_pct": rel(U[s]["volume_ml"], U[o]["volume_ml"]),
               "valid_voxel_ml_sharp": R[s]["lung"]["volume_ml"], "valid_voxel_ml_soft": R[o]["lung"]["volume_ml"],
               "lobes_missing": f"{recs[s]['densitometry']['lobes_missing']} / {recs[o]['densitometry']['lobes_missing']}"}
        for name, t in (("laa950", -950), ("laa910", -910)):
            a_, b_ = g_(s, "lung", t), g_(o, "lung", t)
            row.update({f"{name}_sharp": a_, f"{name}_soft": b_, f"{name}_abs_diff": round(a_ - b_, 3), f"{name}_rel_diff_pct": rel(a_, b_)})
        p_s, p_o = R[s]["lung"]["perc15_hu"], R[o]["lung"]["perc15_hu"]
        row.update({"perc15_sharp": p_s, "perc15_soft": p_o, "perc15_abs_diff_hu": round(p_s - p_o, 1)})
        for lb in LOBES:
            row[f"laa950_{lb}_abs_diff"] = None if g_(s, lb, -950) is None or g_(o, lb, -950) is None else round(g_(s, lb, -950) - g_(o, lb, -950), 3)
            row[f"lobe_ml_{lb}_rel_diff_pct"] = rel(R[s][lb]["volume_ml"], R[o][lb]["volume_ml"])
        lob_s = np.array([g_(s, lb, -950) or 0 for lb in LOBES])
        lob_o = np.array([g_(o, lb, -950) or 0 for lb in LOBES])
        row["most_affected_lobe_sharp"], row["most_affected_lobe_soft"] = LOBES[int(lob_s.argmax())], LOBES[int(lob_o.argmax())]
        row["most_affected_lobe_agrees"] = row["most_affected_lobe_sharp"] == row["most_affected_lobe_soft"]
        ul = lambda c: (g_(c, "upper", -950) or 0) - (g_(c, "lower", -950) or 0)
        row["upper_minus_lower_sharp"], row["upper_minus_lower_soft"] = round(ul(s), 3), round(ul(o), 3)
        for (model, target), d in scores.items():
            if s in d and o in d:
                row[f"{model}_{target}_sharp"], row[f"{model}_{target}_soft"] = d[s], d[o]
                row[f"{model}_{target}_diff"] = round(d[s] - d[o], 4)
        for (model, pid), d in answers.items():
            if s in d and o in d:
                if pid in ("P2", "P7"):
                    row[f"{model}_{pid}_sharp"], row[f"{model}_{pid}_soft"] = d[s]["first_line_answer"], d[o]["first_line_answer"]
                    row[f"{model}_{pid}_agree"] = d[s]["first_line_answer"] == d[o]["first_line_answer"]
                if pid == "P4":
                    ks = lambda r: ",".join(k for k in ("centrilobular", "paraseptal", "panlobular") if r[f"kw_{k}"] == "1")
                    row[f"{model}_P4_sharp"], row[f"{model}_P4_soft"] = ks(d[s]), ks(d[o])
                    row[f"{model}_P4_agree"] = ks(d[s]) == ks(d[o])
                if pid == "P5":
                    ks = lambda r: ",".join(k for k in ("upper", "lower") if r[f"kw_{k}"] == "1")
                    row[f"{model}_P5_sharp"], row[f"{model}_P5_soft"] = ks(d[s]), ks(d[o])
                    row[f"{model}_P5_agree"] = ks(d[s]) == ks(d[o])
                if pid == "P0":
                    row[f"{model}_P0_mentions_emph"] = f"{d[s]['kw_emphysema']} / {d[o]['kw_emphysema']}"
        rows.append(row)
    out = ROOT / "runs" / f"EM4_recon_compare_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "pairs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys, restval="")
        w.writeheader()
        w.writerows(rows)
    summ = {}
    for t in ("kernel only", "kernel + geometry", "all"):
        sel = [r for r in rows if t == "all" or r["pair_type"] == t]
        if not sel:
            continue
        d = np.array([r["laa950_abs_diff"] for r in sel])
        summ[t] = {"pairs": len(sel), "laa950_abs_diff_median": round(float(np.median(d)), 3), "laa950_abs_diff_min_max": [round(float(d.min()), 3), round(float(d.max()), 3)],
                   "sharp_higher_in": int((d > 0).sum()), "perc15_diff_median_hu": float(np.median([r["perc15_abs_diff_hu"] for r in sel])),
                   "laa910_abs_diff_median": round(float(np.median([r["laa910_abs_diff"] for r in sel])), 3),
                   "most_affected_lobe_agrees": int(sum(r["most_affected_lobe_agrees"] for r in sel)),
                   "upper_vs_lower_sign_agrees": int(sum(np.sign(r["upper_minus_lower_sharp"]) == np.sign(r["upper_minus_lower_soft"]) for r in sel))}
    man = {"run_id": out.name, "purpose": "EM4 reconstruction robustness, descriptive", "em1_run": str(em1.relative_to(ROOT)), "px04": a.px04, "px05": a.px05,
           "created_utc": datetime.now(timezone.utc).isoformat(), "pairs": len(rows), "skipped": [p for p in pairs_out if "skipped" in p], "summary": summ,
           "note": "consistency is not correctness; no physician reference exists for these pairs"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
