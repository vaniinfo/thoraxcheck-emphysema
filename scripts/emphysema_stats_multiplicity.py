"""EM6b: multiplicity audit of the seven EM6 paired AUROC comparisons (Phase 4 brief section 14). CPU, core env.

Reproduces EM6's patient bootstrap draw for draw (same seed, same order: the bootstrap is the first use of the generator in
scripts/emphysema_stats.py), checks that the unadjusted 95 % intervals and DeLong p-values equal the stored EM6 values, then adds:
  * Bonferroni-adjusted intervals (1 - 0.05/7 = 99.29 % percentile intervals) and Bonferroni p,
  * Holm step-down adjusted DeLong p (family-wise error),
  * Benjamini-Hochberg adjusted DeLong p (false discovery rate), for information.
No new data, scores or models. Writes runs/EM6b_multiplicity_<time>/{multiplicity.json,run_manifest.json}.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import emphysema_stats as S  # noqa: E402

EM6 = S.ROOT / "runs/EM6_stats_dev278_20261221_163140/stats.json"


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * p[i]))
        adj[i] = run
    return adj


def bh(p):
    p = np.asarray(p, float)
    o = np.argsort(p)[::-1]
    m = len(p)
    adj = np.empty(m)
    run = 1.0
    for r, i in enumerate(o):
        rank = m - r
        run = min(run, p[i] * m / rank)
        adj[i] = run
    return adj


def main() -> int:
    rng = np.random.default_rng(S.SEED)
    dev, sc = S.load()
    scans = [r["scan_id"] for r in dev]
    y = np.array([r["report_label_emphysema_ctrate"] == "1" for r in dev])
    num = lambda r, k: float(r[k]) if r[k] not in ("", None) else np.nan   # noqa: E731
    F = {"LAA-950": np.array([num(r, "proxy_laa950_pct") for r in dev]),
         "LAA-910": np.array([num(r, "proxy_laa910_pct") for r in dev]),
         "Perc15 (negated)": -np.array([num(r, "proxy_perc15_hu") for r in dev]),
         "COLIPRI": np.array([sc["COLIPRI"]["emphysema"]["ens_embed"].get(s, np.nan) for s in scans]),
         "CT-CLIP": np.array([sc["CT-CLIP"]["emphysema"]["ens_embed"].get(s, np.nan) for s in scans])}
    assert not any(np.isnan(v).any() for v in F.values())
    names = list(F)
    pairs = [("COLIPRI", "LAA-950"), ("CT-CLIP", "LAA-950"), ("COLIPRI", "CT-CLIP"), ("COLIPRI", "Perc15 (negated)"),
             ("CT-CLIP", "Perc15 (negated)"), ("LAA-950", "Perc15 (negated)"), ("LAA-950", "LAA-910")]
    bd = {p: [] for p in pairs}
    for _ in range(S.NBOOT):
        i = S.boot_idx(y, rng)
        a_ = {k: S.auroc(y[i], F[k][i]) for k in names}
        for a, b in pairs:
            bd[(a, b)].append(a_[a] - a_[b])
    aucs, cov = S.delong(y, [F[k] for k in names])
    em6 = json.loads(EM6.read_text(encoding="utf-8"))["paired_auroc_differences"]
    m = len(pairs)
    alpha_b = 0.05 / m
    rows, praw = [], []
    for a, b in pairs:
        ia, ib = names.index(a), names.index(b)
        d = aucs[ia] - aucs[ib]
        var = cov[ia, ia] + cov[ib, ib] - 2 * cov[ia, ib]
        z = d / np.sqrt(var)
        p = float(2 * stats.norm.sf(abs(z)))
        praw.append(p)
        arr = np.array(bd[(a, b)])
        key = f"{a} minus {b}"
        ci95 = [round(float(np.percentile(arr, 2.5)), 4), round(float(np.percentile(arr, 97.5)), 4)]
        cib = [round(float(np.percentile(arr, 100 * alpha_b / 2)), 4), round(float(np.percentile(arr, 100 * (1 - alpha_b / 2))), 4)]
        rows.append({"comparison": key, "diff": round(float(d), 4), "ci95_unadjusted": ci95,
                     "reproduces_em6": ci95 == em6[key]["boot_ci"] and round(p, 4) == em6[key]["delong_p_two_sided_EXPLORATORY"],
                     "ci_bonferroni_99_29": cib, "bonferroni_ci_excludes_0": bool(cib[0] > 0 or cib[1] < 0),
                     "delong_p_unadjusted": round(p, 4)})
    ph, pb = holm(praw), bh(praw)
    for r, h, q, p in zip(rows, ph, pb, praw):
        r["p_bonferroni"] = round(min(1.0, p * m), 4)
        r["p_holm"] = round(float(h), 4)
        r["p_bh_fdr"] = round(float(q), 4)
    out = S.ROOT / "runs" / f"EM6b_multiplicity_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    res = {"status": "EXPLORATORY; report-derived labels; development set (278 patients, 32 report-positive); no comparison was prespecified",
           "family": "the seven paired AUROC comparisons of EM6", "n_comparisons": m, "rows": rows,
           "all_reproduce_em6": all(r["reproduces_em6"] for r in rows)}
    (out / "multiplicity.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (out / "run_manifest.json").write_text(json.dumps({"run_id": out.name, "created_utc": datetime.now(timezone.utc).isoformat(),
        "script": "scripts/emphysema_stats_multiplicity.py", "em6_stats": str(EM6.relative_to(S.ROOT)), "em6_sha256": S.sha(EM6),
        "seed": S.SEED, "nboot": S.NBOOT}, indent=1), encoding="utf-8")
    for r in rows:
        print(r)
    print("reproduces EM6:", res["all_reproduce_em6"], "->", out.relative_to(S.ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
