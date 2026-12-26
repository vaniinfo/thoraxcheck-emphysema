"""Lung-edge experiment, stage 1: synthetic lungs only (docs/parenchyma/64, configs/edge_experiment_v1.json, frozen before the run).

  develop   choose the E3 setting on the development objects            -> <run>/development.json
  evaluate  all arms on the evaluation objects, setting fixed           -> <run>/evaluation_rows.csv, evaluation.json
No CT, no mask and no patient data is read. Usage: .venv/Scripts/python.exe scripts/edge_boundary_experiment.py develop|evaluate --run runs/EB1_... [--workers 8]"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "configs/edge_experiment_v1.json"
FACE = ndi.generate_binary_structure(3, 1)


def load_cfg() -> tuple[dict, str]:
    raw = CONFIG.read_bytes().replace(b"\r\n", b"\n")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


# ------------------------------------------------------------------ object (fine grid, exact truth)
class Lung:
    """Ellipsoid in tissue; signed distance to its surface to first order (negative inside), exact at the surface."""

    def __init__(self, semi, cfg):
        o = cfg["object"]
        self.a, self.d = np.array(semi, float), np.array(o["fine_mm"], float)
        n = [2 * int(np.ceil((s + o["margin_mm"]) / f / 2)) for s, f in zip(semi, self.d)]
        n[2] = int(np.ceil(n[2] / 60) * 60)                                          # whole slices of 3, 4, 6, 12 and 20 fine layers
        self.x = [((np.arange(k) + 0.5) - k / 2) * f for k, f in zip([2 * n[0], 2 * n[1], 2 * n[2]], self.d)]
        X, Y, Z = np.meshgrid(*[c.astype(np.float32) for c in self.x], indexing="ij", sparse=True)
        a = self.a.astype(np.float32)
        rho = np.sqrt((X / a[0]) ** 2 + (Y / a[1]) ** 2 + (Z / a[2]) ** 2)
        grad = np.sqrt((X / a[0] ** 2) ** 2 + (Y / a[1] ** 2) ** 2 + (Z / a[2] ** 2) ** 2) / np.maximum(rho, 1e-3)
        self.sd = (rho - 1) / np.maximum(grad, 1e-6)
        self.shape = self.sd.shape

    def cap(self, u, half_deg):
        """Directions within half_deg of unit vector u."""
        u = np.asarray(u, np.float32) / np.linalg.norm(u)
        X, Y, Z = np.meshgrid(*[c.astype(np.float32) for c in self.x], indexing="ij", sparse=True)
        r = np.sqrt(X * X + Y * Y + Z * Z)
        return (X * u[0] + Y * u[1] + Z * u[2]) > np.cos(np.radians(half_deg)) * np.maximum(r, 1e-3)

    def ball(self, target, c, r):
        lo = [max(0, int(np.searchsorted(x, c[i] - r))) for i, x in enumerate(self.x)]
        hi = [int(np.searchsorted(x, c[i] + r)) for i, x in enumerate(self.x)]
        s = tuple(slice(p, q) for p, q in zip(lo, hi))
        g = np.meshgrid(*[x[q] for x, q in zip(self.x, s)], indexing="ij", sparse=True)
        target[s] |= sum((v - k) ** 2 for v, k in zip(g, c)) <= r * r

    def surface(self, u):
        u = np.asarray(u, float) / np.linalg.norm(u)
        p = u / np.sqrt(((u / self.a) ** 2).sum())
        nrm = p / self.a ** 2
        return p, nrm / np.linalg.norm(nrm)


def near(rng, u, deg):
    v = np.asarray(u, float) / np.linalg.norm(u) + rng.normal(size=3) * np.tan(np.radians(deg)) * 0.6
    return v / np.linalg.norm(v)


def build(obj: dict, feats: list[str], cfg: dict) -> dict:
    """Fine-grid HU, and boolean truth: lung, low (planted low-density lung), scar, false (planted false inclusions of the mask)."""
    o, L, rng = cfg["object"], Lung(obj["semi_axes_mm"], cfg), np.random.default_rng(obj["seed"])
    lung = L.sd <= 0
    low, bul, scar, false, air = (np.zeros(L.shape, bool) for _ in range(5))
    k = [np.random.default_rng([obj["seed"], i]) for i in range(6)]                 # a feature is identical in every scenario of one object
    if "central" in feats:
        for _ in range(14):
            u, r = near(k[0], k[0].normal(size=3), 1), k[0].uniform(2, 6)
            p, _n = L.surface(u)
            L.ball(low, p * k[0].uniform(0.15, 0.62), r)
    if "paraseptal" in feats:                                                        # touching balls below the pleura, septa under 1 mm
        done, tries = [], 0
        while len(done) < 45 and tries < 6000:
            tries += 1
            r = k[1].uniform(1.5, 5.0)
            p, nrm = L.surface(near(k[1], (0.25, 0.5, 1.0), 38))
            c = p - nrm * (r + 0.2)
            if all(np.linalg.norm(c - q) > r + s + 0.4 for q, s in done):
                done.append((c, r))
                L.ball(low, c, r)
    if "bulla" in feats:
        r = k[2].uniform(11, 14)
        p, nrm = L.surface((-1.0, 0.35, 0.45))
        L.ball(bul, p - nrm * (r - 1.0), r)
    if "scar" in feats:
        p, nrm = L.surface((1.0, -0.6, 0.2))
        L.ball(scar, p, 8.0)
        p, nrm = L.surface((0.4, -1.0, -0.4))
        L.ball(scar, p, 5.0)
    walls = {"wall1": ((1, 0.35, -0.1), 1.0, 22), "wall2": ((-1, -0.5, -0.1), 2.0, 20), "wall4": ((0.1, 1, -0.3), 4.0, 18), "diaphragm4": ((0, 0, -1), 4.0, 26)}
    for f, (u, t, deg) in walls.items():
        if f in feats:
            false |= (L.sd > 0) & (L.sd <= t) & L.cap(u, deg)
    if "external_air" in feats:                                                      # air just outside the lung, taken into the mask (skin fold, bowel gas)
        c = L.cap((-0.2, -1.0, 0.35), 14)
        air = (L.sd > 0.8) & (L.sd <= 4.0) & c
        false |= (L.sd > 0) & (L.sd <= 4.0) & c
    low &= lung
    bul &= lung
    scar &= lung & ~low & ~bul
    hu = np.full(L.shape, o["wall_hu"], np.float32)
    tex = ndi.zoom(rng.normal(size=[int(np.ceil(s * f / o["lung_texture_mm"])) + 2 for s, f in zip(L.shape, L.d)]).astype(np.float32),
                   [o_ / (int(np.ceil(o_ * f / o["lung_texture_mm"])) + 2) for o_, f in zip(L.shape, L.d)], order=1)[tuple(slice(s) for s in L.shape)]
    hu[lung] = o["lung_hu"] + o["lung_texture_sd_hu"] * tex[lung]
    for m, h in ((low, "emphysema_hu"), (bul, "bulla_hu"), (scar, "scar_hu"), (air, "external_air_hu")):
        hu[m] = o[h]
    return {"hu": hu, "lung": lung, "low": low | bul, "scar": scar, "false": false, "fine": L.d}


# ------------------------------------------------------------------ image
def zmean(a, n):
    return a.reshape(a.shape[0], a.shape[1], -1, n).mean(3, dtype=np.float32)


def xymean(a):
    return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, a.shape[2]).mean((1, 3), dtype=np.float32)


def image(hz, kern: str, noise: str, dz: float, seed, cfg) -> np.ndarray:
    """In-plane blur (and sharpening) on the fine grid of slice-averaged HU, then 0.7 mm pixels, noise and whole HU."""
    s, f = cfg["simulation"][kern], cfg["object"]["fine_mm"][0]
    g = lambda a, mm: ndi.gaussian_filter(a, (mm / f, mm / f, 0), mode="nearest", truncate=3.0)  # noqa: E731
    v = g(hz, s["psf_sigma_mm"])
    if s["sharpen"]:
        v = v + s["sharpen"] * (v - g(v, s["sharpen_sigma_mm"]))
    v = xymean(v)
    n = np.random.default_rng(seed).normal(size=v.shape).astype(np.float32)
    if s["noise_corr_mm"]:
        n = ndi.gaussian_filter(n, (s["noise_corr_mm"] / cfg["object"]["voxel_xy_mm"],) * 2 + (0,))
        n /= n.std()
    return np.clip(np.rint(v + n * s["noise_sd_hu"][noise] / np.sqrt(dz)), -1024, 3071).astype(np.int16)


# ------------------------------------------------------------------ arms: each returns the voxels REMOVED from the mask
def arm_e1(mask):
    return mask & ~ndi.binary_erosion(mask, FACE)


def arm_e2(dist, mask, d, dz):
    return (mask & (dist <= d + 1e-6)) if dz <= d + 1e-6 else np.zeros_like(mask)


def arm_e3(hu, mask, dist, sp, p, band=1.0):
    s = ndi.gaussian_filter(hu.astype(np.float32), [p["smooth_mm"] / x for x in sp]) if p["smooth_mm"] else hu
    dense = s > p["dense_hu"]
    cand = mask & dense & (dist <= p["depth_mm"])
    seed = ndi.binary_dilation(dense & ~mask, FACE) & cand                           # touches dense tissue outside the mask
    rem = ndi.binary_propagation(seed, FACE, mask=cand)
    left = mask & ~rem
    return rem | (left & (edt(left, sp) <= band + 1e-6) & (s > p["mixed_hu"]))


def edt(mask, sp):
    return ndi.distance_transform_edt(mask, sampling=sp)


def laa(hu, m):
    n = int(m.sum())
    return {"n": n, "le": int((hu[m] <= -950).sum()), "lt": int((hu[m] < -950).sum())}


def score(rem, mask, hu, F, vml):
    """Exact fractional volumes; F = voxel fractions of lung, low, scar."""
    k = mask & ~rem
    o = {"nonlung_in_mask_ml": float((1 - F["lung"][mask]).sum() * vml), "nonlung_removed_ml": float((1 - F["lung"][rem]).sum() * vml), "nonlung_residual_ml": float((1 - F["lung"][k]).sum() * vml),
         "lung_removed_ml": float(F["lung"][rem].sum() * vml), "low_removed_ml": float(F["low"][rem].sum() * vml), "scar_removed_ml": float(F["scar"][rem].sum() * vml),
         "low_planted_ml": float(F["low"].sum() * vml), "scar_planted_ml": float(F["scar"].sum() * vml), "lung_true_ml": float(F["lung"].sum() * vml), "volume_ml": float(k.sum() * vml)}
    r, ref = laa(hu, k), laa(hu, F["lung"] >= 0.5)
    back = laa(hu, k | (rem & (F["lung"] >= 0.5)))
    for q in ("le", "lt"):
        o[f"laa_{q}"], o[f"laa_{q}_region"] = 100 * r[q] / r["n"], 100 * ref[q] / ref["n"]
        o[f"dense_bias_{q}"] = o[f"laa_{q}"] - 100 * back[q] / back["n"]
        o[f"lav_{q}_ml"] = r[q] * vml
    o["laa_true"] = 100 * o["low_planted_ml"] / o["lung_true_ml"]
    return o


def job(a):
    obj, scen, dzs, noises, params, mode, cfg = a
    T, sp0, rows = build(obj, cfg["scenarios"][scen], cfg), cfg["object"]["voxel_xy_mm"], []
    for dz in dzs:
        nz, sp = int(round(dz / T["fine"][2])), (sp0, sp0, dz)
        F = {q: xymean(zmean(T[q], nz)) for q in ("lung", "low", "scar", "false")}
        hz, vml = zmean(T["hu"], nz), sp0 * sp0 * dz / 1000
        mask = (F["lung"] >= 0.5) | ((F["lung"] + F["false"]) >= 0.5)
        dist = edt(mask, sp)
        fixed = {"E0": np.zeros_like(mask), "E1": arm_e1(mask), **{f"E2_{d}": arm_e2(dist, mask, d, dz) for d in cfg["arms"]["E2"]["distance_mm"]}} if mode == "evaluate" else {}
        for ki, kern in enumerate(("smooth", "sharp")):
            for ni, noise in enumerate(noises):
                hu = image(hz, kern, noise, dz, [obj["seed"], sorted(cfg["scenarios"]).index(scen), int(dz * 100), ki, ni], cfg)
                base = {"seed": obj["seed"], "scenario": scen, "slice_mm": dz, "kernel": kern, "noise": noise}
                arms = {**fixed, **{(f"E3_{i}" if mode == "develop" else "E3"): arm_e3(hu, mask, dist, sp, p, cfg["arms"]["E3"]["band_mm"]) for i, p in enumerate(params)}}
                rows += [{**base, "arm": n, **score(r, mask, hu, F, vml)} for n, r in arms.items()]
    return rows


def run(kind, params, cfg, workers):
    c = cfg["development" if kind == "develop" else "evaluation"]
    scen = list(cfg["scenarios"]) if c["scenarios"] == "all" else c["scenarios"]
    dz = c.get("slice_mm", cfg["slice_mm"])
    # each slice spacing is its own job in evaluation, so that the work spreads evenly
    jobs = [(o, s, z, c["noise"], params, kind, cfg) for o in c["objects"] for s in scen for z in ([[dz[0], dz[4]], [dz[1], dz[3]], [dz[2]]] if kind == "evaluate" else [[x] for x in dz])]
    with ProcessPoolExecutor(workers) as ex:
        return [r for rr in ex.map(job, jobs) for r in rr]


def grid(cfg):
    g = cfg["arms"]["E3"]["grid"]
    return [dict(zip(g, v)) for v in itertools.product(*g.values())]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["develop", "evaluate"])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    cfg, sha = load_cfg()
    out = a.run if a.run.is_absolute() else ROOT / a.run
    out.mkdir(parents=True, exist_ok=True)
    code = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if a.stage == "develop":
        P = grid(cfg)
        rows = run("develop", P, cfg, a.workers)
        res = []
        for i, p in enumerate(P):
            q = [r for r in rows if r["arm"] == f"E3_{i}"]
            lost = float(np.mean([r["lung_removed_ml"] for r in q]))
            res.append({"setting": p, "images": len(q), "residual_nonlung_ml": float(np.mean([r["nonlung_residual_ml"] for r in q])), "lung_removed_ml": lost})
            res[-1]["objective_ml"] = res[-1]["residual_nonlung_ml"] + lost
        best = min(res, key=lambda r: (round(r["objective_ml"], 6), r["lung_removed_ml"]))
        (out / "development.json").write_text(json.dumps({"config_sha256": sha, "script_sha256": code, "chosen": best, "all": res}, indent=1), encoding="utf-8")
        print(json.dumps(best), "\n", *[json.dumps(r) + "\n" for r in sorted(res, key=lambda r: r["objective_ml"])[1:4]])
        return 0
    dev = json.loads((out / "development.json").read_text(encoding="utf-8"))
    if dev["config_sha256"] != sha or dev["script_sha256"] != code:
        raise SystemExit("STOP: configuration or script changed after development")
    if (out / "evaluation.json").exists():
        raise SystemExit("STOP: evaluation is opened once")
    rows = run("evaluate", [dev["chosen"]["setting"]], cfg, a.workers)
    with open(out / "evaluation_rows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    (out / "evaluation.json").write_text(json.dumps({"config_sha256": sha, "script_sha256": code, "E3": dev["chosen"]["setting"], "rows": len(rows)}, indent=1), encoding="utf-8")
    print(len(rows), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
