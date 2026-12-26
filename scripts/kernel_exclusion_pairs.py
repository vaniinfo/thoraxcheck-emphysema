"""KX1: does leaving out segmented airways and vessels change the sharp - soft gap in LAA-950? (configs/kernel_exclusion_pairs_v1.json,
docs/parenchyma/77). 60 existing Cohort B pairs, saved CTs and masks only. CPU only; no segmentation, no model, no resampling, no
report label, no threshold on the percentage. Values per patient stay in runs/KX1_* (git-ignored).

  run    checks inputs, measures Methods A-D per scan with the frozen engine, common-mask arms where both grids are identical
  stats  stops unless Method B (strict) reproduces the earlier stored values; then the frozen contrasts -> aggregate.json

Usage: .venv/Scripts/python.exe scripts/kernel_exclusion_pairs.py run --out runs/KX1_<name> [--workers 6]
       .venv/Scripts/python.exe scripts/kernel_exclusion_pairs.py stats --out runs/KX1_<name>"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
CONFIG = ROOT / "configs/kernel_exclusion_pairs_v1.json"
MASKS = ROOT / "configs/parenchyma_feasibility_v1.json"
ENGINE_CFG = ROOT / "configs/qct_engine_v1.json"
CODE = ("configs/kernel_exclusion_pairs_v1.json", "configs/qct_engine_v1.json", "configs/parenchyma_feasibility_v1.json", "scripts/kernel_exclusion_pairs.py",
        "src/lung_ct/qct/engine.py", "src/lung_ct/qct/paired.py", "src/lung_ct/parenchyma/components.py")
METHODS = "ABCD"


class Excluded(Exception):
    pass


def sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def engine_config() -> dict:
    from lung_ct.qct import engine as E
    return {k: v for k, v in E.load_config(ENGINE_CFG).items() if k != "research_criterion"}


def crop_box(lung: np.ndarray, margin: int = 2) -> tuple:
    """Smallest box around the lung plus a margin. One-voxel erosion and dilation inside the lung are unchanged by this crop."""
    out = []
    for ax in range(3):
        i = np.flatnonzero(lung.any(axis=tuple(a for a in range(3) if a != ax)))
        out.append(slice(max(0, int(i[0]) - margin), min(lung.shape[ax], int(i[-1]) + 1 + margin)))
    return tuple(out)


def counts(hu, affine, lobes: dict, structures: dict) -> dict:
    """Whole-lung counts for A-D from the frozen engine; the component table must give the same counts."""
    from lung_ct.parenchyma import components as C
    from lung_ct.qct import engine as E
    res = E.measure(hu, affine, lobes, structures, engine_config())
    if res["status"] != "measured":
        raise Excluded(f"X5 engine: {res['reason']}")
    idx, _, _ = E.lobe_index(lobes, hu.shape)
    code, _ = C.voxel_codes(idx, structures)
    t = C.code_table(hu, idx, code)
    out = {"voxel_ml": res["geometry"]["voxel_ml"], "methods": {}, "structures": {}}
    for m in METHODS:
        s = res["methods"][m]["regions"]["lung"]
        if s["status"] != "measured":
            raise Excluded(f"X5 method {m}: {s['reason']}")
        k = C.totals(t, C.METHOD_SETS[m])
        got = {"n": s["voxels"], "lt": s["n_below"]["-950"], "le": s["n_at_or_below_primary"]}
        if (k["n"], k["below950"], k["le950"]) != (got["n"], got["lt"], got["le"]):
            raise RuntimeError(f"component table differs from the engine, method {m}")
        out["methods"][m] = {**got, "removed": {c: s[f"{c}_voxels"] for c in E.ATTRIBUTION}, "strict_pct_3": s["laa_pct"]["-950"]}
    for b, bit in C.BITS.items():
        sel = np.array([(c & bit) > 0 for c in range(C.NCODE)])
        out["structures"][b] = {"n": int(t["n"][sel].sum()), "lt": int(t["below950"][sel].sum()), "le": int(t["le950"][sel].sum())}
    return out


def load_scan(scan: str) -> dict:
    import nibabel as nib
    from lung_ct.emphysema import coverage as COV
    from lung_ct.emphysema import quality as Q
    from lung_ct.qct import engine as E
    m = json.loads(MASKS.read_text(encoding="utf-8"))
    seg = ROOT / "data/derived" / scan / "segmentation"
    lp, sp = ({k: seg / f"{v}.nii.gz" for k, v in m[g].items()} for g in ("lobes", "structures"))
    man = json.loads((seg / "seg_manifest.json").read_text(encoding="utf-8"))
    ct = Path(str(man["ct_file"]).replace("\\", "/"))
    ct = ct if ct.is_absolute() else ROOT / ct
    miss = [p.name for p in (ct, *lp.values(), *sp.values()) if not p.exists()]
    if miss:
        raise Excluded(f"X1 missing file: {len(miss)}")
    if sha(ct) != man["ct_sha256"]:
        raise Excluded("X1 CT checksum differs from the segmentation record")
    cfg = engine_config()
    try:
        hu, aff, lobes, st = E.load_nifti_inputs(ct, lp, sp, cfg)
        E._check_inputs(hu, aff, lobes, st, cfg)
    except E.EngineFailure as e:
        raise Excluded(f"X2 {e}") from e
    lung = np.any(list(lobes.values()), axis=0)
    empty = [k for k, v in lobes.items() if not v.any()] + [k for k in ("airway_lumen", "pulmonary_arteries", "pulmonary_veins") if not (st[k] & lung).any()]
    if empty:
        raise Excluded(f"X3 empty: {empty}")
    spacing = np.sqrt((aff[:3, :3] ** 2).sum(axis=0))
    rel = COV.mask_reliability(lobes, aff, spacing)
    if any("patient's left" in r for r in rel["reasons"]):
        raise Excluded("X4 laterality")
    cut = Q.coverage_cut(lung, COV.head_foot_axis(aff))
    box = crop_box(lung)
    qc = {"cut": bool(cut["first_slice"] or cut["last_slice"]), "plausible": bool(rel["reliable"]), "volume_ml": float(lung.sum()) * float(np.prod(spacing)) / 1000}
    return {"shape": hu.shape, "affine": aff, "box": box, "hu": hu[box].copy(), "lobes": {k: v[box].copy() for k, v in lobes.items()},
            "structures": {k: v[box].copy() for k, v in st.items()}, "full": (hu, lobes, st), "qc": qc,
            "masks_affine_equal": all(np.allclose(nib.load(str(p)).affine, aff, atol=1e-3) for p in (*lp.values(), *sp.values()))}


def one_pair(row: dict) -> dict:
    t0 = time.time()
    out = {"patient_id": row["patient_id"], "status": "complete", "reasons": [], "scans": {}, "seconds": None}
    try:
        L = {}
        for role in ("sharp", "soft"):
            try:
                L[role] = load_scan(row[f"{role}_volume"].replace(".nii.gz", ""))
                out["scans"][role] = {**counts(L[role]["hu"], L[role]["affine"], L[role]["lobes"], L[role]["structures"]), "qc": L[role]["qc"]}
            except Excluded as e:
                out["reasons"].append(f"{role}: {e}")
        if out["reasons"]:
            out["status"] = "excluded"
        else:
            S, O = L["sharp"], L["soft"]
            same = S["shape"] == O["shape"] and np.allclose(S["affine"], O["affine"], atol=1e-3) and S["masks_affine_equal"] and O["masks_affine_equal"]
            out["same_grid"] = bool(same)
            if same:                       # both images with one mask set; no resampling
                out["common"], out["mask_dice"] = {}, {}
                for owner, src in (("soft", O), ("sharp", S)):
                    lob, st = src["full"][1], src["full"][2]
                    box = src["box"]
                    a = [{k: v[box] for k, v in g.items()} for g in (lob, st)]
                    out["common"][f"{owner}_masks"] = {role: counts(L[role]["full"][0][box], src["affine"], *a)["methods"] for role in ("sharp", "soft")}
                for g, i in (("lobes", 1), ("structures", 2)):
                    A, B = S["full"][i], O["full"][i]
                    if g == "lobes":
                        A, B = ({"lung": np.any(list(x.values()), axis=0)} for x in (A, B))
                    for k in A:
                        n = int(A[k].sum()) + int(B[k].sum())
                        out["mask_dice"][k] = 2 * int((A[k] & B[k]).sum()) / n if n else None
    except Exception as e:  # reported, never dropped
        out.update(status="failed", reasons=[f"{type(e).__name__}: {e}"])
    out["seconds"] = round(time.time() - t0, 1)
    return out


def sample_rows() -> list[dict]:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))["data"]
    with open(ROOT / cfg["sample"], encoding="utf-8", newline="") as f:
        rows = [{k: r[k] for k in cfg["columns_read"]} for r in csv.DictReader(f)]          # the label column is never kept
    if len(rows) != 60 or len({r["patient_id"] for r in rows}) != 60 or {r["acquisition_equivalence"] for r in rows} != {"probable"}:
        raise RuntimeError("sample is not 60 different patients with probable common acquisition")
    return rows


def provenance() -> dict:
    g = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    if g("status", "--porcelain", "--", *CODE):
        raise SystemExit("design or code is not committed; the design must be frozen in Git before the run")
    return {"git_commit": g("rev-parse", "HEAD"), "code_sha256": {p: sha(ROOT / p) for p in CODE}}


def cmd_run(a) -> int:
    prov, rows = provenance(), sample_rows()
    a.out.mkdir(parents=True, exist_ok=True)
    pf = a.out / "pairs.jsonl"
    done = {json.loads(x)["patient_id"] for x in pf.read_text(encoding="utf-8").splitlines()} if pf.exists() else set()
    todo = [r for r in rows if r["patient_id"] not in done]
    t0 = datetime.now(timezone.utc)
    with mp.get_context("spawn").Pool(a.workers, maxtasksperchild=4) as pl, open(pf, "a", encoding="utf-8") as f:
        for i, r in enumerate(pl.imap_unordered(one_pair, todo), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(f"{i}/{len(todo)} {r['status']} {r['seconds']} s", flush=True)
    (a.out / "run_manifest.json").write_text(json.dumps({**prov, "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(),
                                                         "workers": a.workers, "gpu": "not used"}, indent=1), encoding="utf-8")
    return 0


def rnd(o, k=4):
    if isinstance(o, dict):
        return {x: rnd(y, k) for x, y in o.items()}
    if isinstance(o, list):
        return [rnd(x, k) for x in o]
    return round(o, k) if isinstance(o, float) else o


def cmd_stats(a) -> int:
    from lung_ct.qct import paired as P
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    R = {r["patient_id"]: r for r in map(json.loads, (a.out / "pairs.jsonl").read_text(encoding="utf-8").splitlines())}
    rows = {r["patient_id"]: r for r in sample_rows()}
    if set(R) != set(rows):
        raise SystemExit("not every pair has a result")
    with open(ROOT / cfg["data"]["earlier_measurement"], encoding="utf-8", newline="") as f:
        old = {r["patient_id"]: {k: r[k] for k in cfg["data"]["earlier_columns_read"]} for r in csv.DictReader(f)}
    bad = [1 for p, r in R.items() for s, x in r["scans"].items() if abs(x["methods"]["B"]["strict_pct_3"] - float(old[p][f"laa950_A_{s}"])) > 0.001 + 1e-9]
    n_rep = sum(len(r["scans"]) for r in R.values())
    if bad:
        raise SystemExit(f"STOP RULE: Method B does not reproduce the earlier values in {len(bad)} of {n_rep} scans")
    ok = [p for p, r in R.items() if r["status"] == "complete"]
    b = cfg["statistics"]["bootstrap"]
    summ = lambda v: P.summary(list(v), b["resamples"], b["seed"])  # noqa: E731

    def pair(p, rule, src=None):
        s = src or {k: x["methods"] for k, x in R[p]["scans"].items()}
        return {role: {m: {"n": s[role][m]["n"], "low": s[role][m][rule]} for m in METHODS} for role in ("sharp", "soft")}

    def concerns(p):
        s, v = R[p]["scans"], [x["qc"]["volume_ml"] for x in R[p]["scans"].values()]
        return [q for q, c in (("Q1", old[p]["map_mapping_validated"] != "True"), ("Q2", any(x["qc"]["cut"] for x in s.values())),
                               ("Q3", not all(x["qc"]["plausible"] for x in s.values())), ("Q4", abs(v[0] - v[1]) / min(v) > 0.05)) if c]

    def group(p):
        r = rows[p]
        same = all(r[f"sharp_{k}"] == r[f"soft_{k}"] for k in ("z_spacing_mm", "xy_spacing_mm", "matrix"))
        return "kernel_only" if same and R[p].get("same_grid") else "kernel_and_geometry"

    def block(ps, rule):
        D = {p: pair(p, rule) for p in ps}
        o = {"n": len(ps), "primary_C_minus_A": summ(P.contrast(D[p], "C", "A") for p in ps)}
        o["secondary"] = {k: summ(P.contrast(D[p], *v) for p in ps) for k, v in cfg["secondary_contrasts"].items()}
        o["gap"] = {m: summ(P.gap(D[p], m) for p in ps) for m in METHODS}
        o["absolute_gap_median"] = {m: float(np.median([abs(float(P.gap(D[p], m))) for p in ps])) for m in METHODS}
        o["laa"] = {role: {m: summ(P.laa(D[p][role][m]) for p in ps) for m in METHODS} for role in ("soft", "sharp")}
        o["C_minus_A_within"] = {role: summ(P.laa(D[p][role]["C"]) - P.laa(D[p][role]["A"]) for p in ps) for role in ("soft", "sharp")}
        dec = {p: {role: P.decompose(D[p][role]["A"], D[p][role]["C"]) for role in ("sharp", "soft")} for p in ps}
        o["primary_decomposition"] = {k: summ(dec[p]["sharp"][k] - dec[p]["soft"][k] for p in ps) for k in ("denominator", "removed_low")}
        return o
    grp = {p: group(p) for p in ok}
    con = {p: concerns(p) for p in ok}
    clean = [p for p in ok if not con[p]]
    KO = [p for p in ok if grp[p] == "kernel_only"]
    KG = [p for p in ok if grp[p] != "kernel_only"]
    out = {"config_id": cfg["config_id"], "status": "exploratory; reused development pairs; masks not reviewed by a person",
           "pairs": len(R), "complete": len(ok), "not_complete": Counter(x.split(":")[1].strip()[:2] if r["status"] == "excluded" else "failed" for r in R.values() for x in r["reasons"]),
           "reproduction_method_B_strict": f"{n_rep - len(bad)} of {n_rep} scans", "qc_concerns": Counter(q for c in con.values() for q in c), "pairs_with_any_concern": len(ok) - len(clean),
           "groups": Counter(grp.values()), "inclusive": block(ok, "le"), "strict": block(ok, "lt"), "without_concerns": block(clean, "le"),
           "kernel_only": block(KO, "le"), "kernel_and_geometry": block(KG, "le")}
    ml = {role: {p: R[p]["scans"][role]["voxel_ml"] for p in ok} for role in ("soft", "sharp")}
    S = lambda p, role: R[p]["scans"][role]  # noqa: E731
    med = lambda f: {role: float(np.median([f(p, role) for p in ok])) for role in ("soft", "sharp")}  # noqa: E731
    out["volumes_ml_median"] = {m: {"measured": med(lambda p, r: S(p, r)["methods"][m]["n"] * ml[r][p]), "low": med(lambda p, r: S(p, r)["methods"][m]["le"] * ml[r][p]),
                                    **{f"removed_{c}": med(lambda p, r: S(p, r)["methods"][m]["removed"][c] * ml[r][p]) for c in ("erosion", "airway", "vessel", "mediastinal")}} for m in METHODS}
    out["structures_median"] = {b_: {"ml": med(lambda p, r: S(p, r)["structures"][b_]["n"] * ml[r][p]), "low_ml": med(lambda p, r: S(p, r)["structures"][b_]["le"] * ml[r][p])} for b_ in ("E", "L", "R", "W", "Ar", "V", "M")}
    out["structure_volume_sharp_minus_soft_ml"] = {b_: summ(Fraction(S(p, "sharp")["structures"][b_]["n"] * ml["sharp"][p] - S(p, "soft")["structures"][b_]["n"] * ml["soft"][p]) for p in ok) for b_ in ("L", "W", "Ar", "V")}
    CM = [p for p in ok if R[p].get("common")]
    if CM:
        arms = {n: summ(P.contrast(pair(p, "le", R[p]["common"][n]), "C", "A") for p in CM) for n in ("soft_masks", "sharp_masks")}
        own = {p: P.contrast(pair(p, "le"), "C", "A") for p in CM}
        out["common_masks"] = {"n": len(CM), "own_masks": summ(own[p] for p in CM), **arms,
                               "own_minus_soft_masks": summ(own[p] - P.contrast(pair(p, "le", R[p]["common"]["soft_masks"]), "C", "A") for p in CM),
                               "gap_A": {n: summ(P.gap(pair(p, "le", R[p]["common"][n]), "A") for p in CM) for n in ("soft_masks", "sharp_masks")},
                               "gap_C": {n: summ(P.gap(pair(p, "le", R[p]["common"][n]), "C") for p in CM) for n in ("soft_masks", "sharp_masks")},
                               "mask_dice_median": {k: float(np.median([R[p]["mask_dice"][k] for p in CM if R[p]["mask_dice"][k] is not None])) for k in R[CM[0]]["mask_dice"]}}
    else:
        out["common_masks"] = "not available"
    out["seconds_sum"] = sum(r["seconds"] for r in R.values())
    (a.out / "aggregate.json").write_text(json.dumps(rnd(out), indent=1), encoding="utf-8")
    print(json.dumps(rnd({k: out[k] for k in ("complete", "not_complete", "reproduction_method_B_strict", "qc_concerns", "groups")})))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run", "stats"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    a.out = a.out if a.out.is_absolute() else ROOT / a.out
    return {"run": cmd_run, "stats": cmd_stats}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
