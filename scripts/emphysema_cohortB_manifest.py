"""EM11: Cohort B reconstruction-pair manifest and frozen sampling (Phase 4 brief section 6). Core env, CPU, no network.

Reads only the CT-RATE validation metadata, the EM3 cohort files, the Cohort C pool list, the existing 15 pairs and the file
lists on disk. It never reads a model output, a measurement or a report label for selection; the report label is copied into
the study-team manifest only, after the sample is fixed, for later stratified reporting.

ELIGIBILITY (frozen in this file before any new pair is downloaded or measured; docs/emphysema/24_cohortB_protocol.md):
  E1  one CT-RATE patient-scan id (valid_<patient>_<scan letter>) with >= 1 soft reconstruction (scripts/ctrate_fetch.py
      SOFT_KERNELS) and >= 1 reconstruction with a CONFIRMED sharp lung kernel (SHARP_CONFIRMED). Other non-soft kernels
      (L, EA, D, E, UB, LungB, ...) are listed as 'kernel class uncertain' and analysed separately, never pooled.
  E2  acquisition equivalence: 'probable' when every acquisition field recorded in both (EM7 SAME_ACQ_FIELDS) is identical;
      otherwise 'uncertain' (listed, analysed separately, not in the primary sample). CT-RATE has no acquisition identifier,
      so no pair can be 'confirmed'.
  E3  one pair per patient: the first scan letter, then the first sharp and first soft volume by name.
  E4  excluded: patients of the Cohort C pool (runs/test_logs/cohortC_pool_unimaged.json, 726 never-imaged patients; this
      includes the 184 candidate evaluation patients); EM3 reserve patients (kept for later physician work); case047
      (laterality not verified).
SAMPLING (frozen): the existing 15 pairs, plus the first N_NEW eligible 'probable' + confirmed-sharp pairs among EM3
  DEVELOPMENT patients in ascending patient number (consecutive; no outcome, label or measurement used). Development first,
  so no new patient becomes image-exposed (doc 20, section 5).
Writes runs/EM11_cohortB_manifest_<time>/{all_pairs.csv,sample.csv,download_volumes.json,_NOT_FOR_READERS note,run_manifest.json}.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import emphysema_recon_robustness as R  # noqa: E402
from ctrate_fetch import SOFT_KERNELS  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

SHARP_CONFIRMED = ["YA", "YB", "Bl56f", "Bl57d", "Br60f", "Bl64f"]
N_NEW = 45
COHORT_C = ROOT / "runs/test_logs/cohortC_pool_unimaged.json"
EXISTING = ROOT / "runs/test_logs/cases_em_recon_pairs15.json"
VOL_DIRS = [ROOT / "data/raw/ct_rate/volumes", CTRATE_DATASETS]


def pnum(p: str) -> int:
    return int(re.findall(r"\d+", p)[0])


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    meta = {r["VolumeName"].replace(".nii.gz", ""): r for r in R.rcsv(R.META)}
    labels = {r["VolumeName"].replace(".nii.gz", ""): r.get("Emphysema") for r in R.rcsv(R.LABELS)}
    em3 = {}
    for fn, tag in (("cohort_manifest_NOT_FOR_READERS.csv", "cohort A"), ("reserve_model_error_enrichment.csv", "reserve"),
                    ("development_set.csv", "development")):
        for r in R.rcsv(R.EM3 / fn):
            em3[r["deid_patient_id"]] = tag
    for r in R.rcsv(R.EM3 / "excluded.csv"):
        why = r["reason"]
        em3.setdefault(r["patient"], "reader-seen" if why.startswith("readers already") else
                       "used in Phase 2" if why.startswith("used in") else "QC failed")
    cohort_c = set(json.loads(COHORT_C.read_text(encoding="utf-8"))["patients"])
    existing = {c["case"].rsplit("_", 2)[0] for c in json.loads(EXISTING.read_text(encoding="utf-8"))}
    on_disk = set()
    for d in VOL_DIRS:
        on_disk |= {p.name.replace(".nii.gz", "") for p in d.rglob("valid_*.nii.gz")}
    groups = {}
    for name in meta:
        groups.setdefault(name.rsplit("_", 1)[0], []).append(name)
    per_patient = {}
    for scan in sorted(groups, key=lambda s: (pnum(s), s)):
        names = sorted(groups[scan])
        ks = {n: R.kernel_token(meta[n].get("ConvolutionKernel", "")) for n in names}
        soft = [n for n in names if ks[n] in SOFT_KERNELS]
        sharp_c = [n for n in names if ks[n] in SHARP_CONFIRMED]
        other = [n for n in names if ks[n] not in SOFT_KERNELS and ks[n] not in SHARP_CONFIRMED]
        if not soft or not (sharp_c or other):
            continue
        s = sharp_c[0] if sharp_c else other[0]
        o = soft[0]
        recorded = [f for f in R.SAME_ACQ_FIELDS if meta[s].get(f) and meta[o].get(f)]
        differ = [f for f in recorded if meta[s][f] != meta[o][f]]
        patient = scan.rsplit("_", 1)[0]
        row = {"patient_id": patient, "study_id": scan, "acquisition_id": "not available (CT-RATE has no Study/Series/Acquisition UID)",
               "acquisition_equivalence": "probable" if not differ else "uncertain",
               "acq_fields_identical": f"{len(recorded) - len(differ)} of {len(recorded)} recorded",
               "acq_fields_differing": "; ".join(f"{f}: {meta[s][f]} vs {meta[o][f]}" for f in differ),
               "sharp_volume": s, "soft_volume": o, "sharp_kernel": ks[s], "soft_kernel": ks[o],
               "sharp_kernel_class": "confirmed sharp" if ks[s] in SHARP_CONFIRMED else "uncertain (non-soft, not confirmed sharp)",
               "manufacturer": meta[o].get("Manufacturer"), "scanner_model": meta[o].get("ManufacturerModelName"),
               "slice_thickness": "not in CT-RATE metadata (z spacing below; thickness inferred later from QC)",
               "sharp_z_spacing_mm": meta[s].get("ZSpacing"), "soft_z_spacing_mm": meta[o].get("ZSpacing"),
               "sharp_xy_spacing_mm": meta[s].get("XYSpacing"), "soft_xy_spacing_mm": meta[o].get("XYSpacing"),
               "sharp_matrix": f"{meta[s].get('Rows')}x{meta[s].get('Columns')}x{meta[s].get('NumberofSlices')}",
               "soft_matrix": f"{meta[o].get('Rows')}x{meta[o].get('Columns')}x{meta[o].get('NumberofSlices')}",
               "contrast_status": "not in CT-RATE metadata; aorta attenuation to be measured at QC",
               "lung_coverage": "pending image QC (lung mask touching the first or last slice)",
               "hu_per_metadata": f"RescaleSlope {meta[o].get('RescaleSlope')}, Intercept {meta[o].get('RescaleIntercept')} (soft); "
                                  f"{meta[s].get('RescaleSlope')}, {meta[s].get('RescaleIntercept')} (sharp); voxel HU verified at QC",
               "other_reconstructions": ";".join(n for n in names if n not in (s, o)),
               "sharp_on_disk": s in on_disk, "soft_on_disk": o in on_disk,
               "prior_exposure": "Cohort C pool (never imaged)" if patient in cohort_c else em3.get(patient, "not in EM3 pool, imaged or listed elsewhere"),
               "physician_annotations": "RS01 reader grades exist" if em3.get(patient) == "reader-seen" else "none",
               "existing_cohort_B_pair": patient in existing}
        per_patient.setdefault(patient, row)          # E3: first scan letter only
    rows = list(per_patient.values())
    for r in rows:
        excl = []
        if r["prior_exposure"] == "Cohort C pool (never imaged)":
            excl.append("Cohort C pool")
        if r["prior_exposure"] == "reserve":
            excl.append("EM3 reserve")
        if r["patient_id"] == real("case047"):
            excl.append("laterality not verified")
        r["excluded"] = "; ".join(excl)
        r["eligible_primary"] = (not excl and r["acquisition_equivalence"] == "probable" and r["sharp_kernel_class"] == "confirmed sharp")
    frame = sorted([r for r in rows if r["eligible_primary"] and not r["existing_cohort_B_pair"] and r["prior_exposure"] == "development"],
                   key=lambda r: pnum(r["patient_id"]))
    new = frame[:N_NEW]
    for r in rows:
        r["in_sample"] = "existing 15" if r["existing_cohort_B_pair"] else ("new (consecutive development)" if r in new else "")
    sample = [r for r in rows if r["in_sample"]]
    for r in sample:                                    # copied after the sample is fixed; never used to select
        r["report_label_emphysema_TEAM_ONLY"] = labels.get(r["soft_volume"], "")
    download = sorted({v for r in sample for v, d in ((r["sharp_volume"], r["sharp_on_disk"]), (r["soft_volume"], r["soft_on_disk"])) if not d})
    out = ROOT / "runs" / f"EM11_cohortB_manifest_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    R.wcsv(out / "all_pairs.csv", rows)
    R.wcsv(out / "sample.csv", sample)
    (out / "download_volumes.json").write_text(json.dumps([v + ".nii.gz" for v in download], indent=1), encoding="utf-8")
    cnt = lambda rs, k: dict(Counter(str(r[k]) for r in rs).most_common())   # noqa: E731
    summ = {"patients_with_soft_and_nonsoft_pair": len(rows),
            "by_acquisition_equivalence": cnt(rows, "acquisition_equivalence"), "by_sharp_kernel_class": cnt(rows, "sharp_kernel_class"),
            "by_prior_exposure": cnt(rows, "prior_exposure"), "eligible_primary": sum(r["eligible_primary"] for r in rows),
            "eligible_primary_development_new": len(frame), "sample": len(sample), "sample_new": len(new),
            "sample_by_kernel_pair": dict(Counter(f"{r['sharp_kernel']} / {r['soft_kernel']}" for r in sample).most_common()),
            "sample_report_positive_TEAM_ONLY": sum(r["report_label_emphysema_TEAM_ONLY"] == "1" for r in sample),
            "volumes_to_download": len(download)}
    man = {"run_id": out.name, "created_utc": datetime.now(timezone.utc).isoformat(), "script": "scripts/emphysema_cohortB_manifest.py",
           "script_sha256": R.sha(Path(__file__)), "metadata_sha256": R.sha(R.META), "cohort_c_pool_sha256": R.sha(COHORT_C),
           "sharp_confirmed": SHARP_CONFIRMED, "soft_kernels": SOFT_KERNELS, "n_new": N_NEW, "summary": summ,
           "selection_inputs": "metadata, EM3 membership files, Cohort C pool list, file lists; no model output, measurement or report label"}
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    print("->", out.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
