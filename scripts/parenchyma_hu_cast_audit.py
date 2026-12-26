"""Header-only audit: could the frozen float->int16 casts have changed any historical HU value? (brief section 4)

The frozen code casts CT data to int16 in two places: scripts/emphysema_quant.py (if a 1-in-343 subsample is integral) and
scripts/emphysema_cohort.py (unconditionally). A cast can only change a value if the array nibabel returns is not already
integer-valued: float storage, or a non-integer scl_slope / scl_inter. This script reads every CT-RATE CT header on disk
(no voxel data) and counts storage types and scaling. Nothing is modified.

Writes runs/PH1_hu_cast_audit_<time>/summary.json (counts only) and _study_team_only/headers.csv (file names).
Usage: .venv/Scripts/python.exe scripts/parenchyma_hu_cast_audit.py
"""
from __future__ import annotations

import csv
import glob
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import nibabel as nib
import numpy as np
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = [str(ROOT / "data/raw/ct_rate/volumes/*.nii.gz"), str(CTRATE_DATASETS / "*/volumes/*.nii.gz")]


def main() -> int:
    out = ROOT / "runs" / f"PH1_hu_cast_audit_{datetime.now():%Y%m%d_%H%M%S}"
    (out / "_study_team_only").mkdir(parents=True)
    files = sorted({p for pat in PATTERNS for p in glob.glob(pat)})
    rows, kinds = [], Counter()
    for f in files:
        h = nib.load(f).header
        dt = str(h.get_data_dtype())
        sl, it = h.get_slope_inter()
        sl = None if sl is None or not np.isfinite(sl) else float(sl)
        it = None if it is None or not np.isfinite(it) else float(it)
        integer_storage = np.issubdtype(h.get_data_dtype(), np.integer)
        integral_scaling = (sl is None or float(sl).is_integer()) and (it is None or float(it).is_integer())
        can_change = not (integer_storage and integral_scaling)
        kinds[(dt, sl, it)] += 1
        rows.append({"file": f, "dtype": dt, "scl_slope": sl, "scl_inter": it, "cast_could_change_values": can_change})
    with open(out / "_study_team_only/headers.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    used = Counter()
    for m in glob.glob(str(ROOT / "data/derived/valid_*/segmentation/seg_manifest.json")) + glob.glob(str(CTRATE_DATASETS / "*/derived/valid_*/segmentation/seg_manifest.json")):
        ct = json.loads(Path(m).read_text(encoding="utf-8")).get("ct_file", "")
        p = Path(ct) if Path(ct).is_absolute() else ROOT / ct
        used["segmented_ct_files"] += 1
        used["segmented_ct_files_found_in_audit"] += int(str(p).replace("\\", "/").lower() in {r["file"].replace("\\", "/").lower() for r in rows})
    summ = {"files_audited": len(rows), "by_dtype_slope_inter": {f"{k[0]} slope={k[1]} inter={k[2]}": v for k, v in kinds.most_common()},
            "files_where_a_cast_could_change_values": sum(r["cast_could_change_values"] for r in rows), "coverage": dict(used),
            "note": "header-only; a file with integer storage and integer (or absent) scaling yields integer HU, so an int16 cast of in-range values changes nothing"}
    (out / "summary.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
