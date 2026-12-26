"""EM6: statistical audit of saved Phase 2 presence predictions on the development set (core env, CPU only).

Exploratory report-label prediction on the EM3 development set (278 patients). Not clinical performance, not a
prespecified test: every p-value written here is labelled exploratory.

Inputs (read only): runs/EM3_cohort_*/development_set.csv, PX04 scores_long.csv for COLIPRI and CT-CLIP.
Computes (brief 2026-12-21, sections 3 and 14):
  - prevalence; AUROC with patient-bootstrap 95 % CI and DeLong CI; average precision (PR-AUC) with bootstrap CI
  - paired AUROC differences (bootstrap CI; DeLong paired p, exploratory)
  - score distributions by label; Spearman correlations (overall and within label); missingness
  - incremental value: L2 logistic models (fixed C = 1.0, standardised features, log1p for LAA), repeated stratified
    5-fold CV (50 repeats), out-of-fold AUROC; paired differences within the same folds
  - subset AUROCs (soft kernel; local full-mode masks vs calib400 fast-mode proxy)
  - subtype prompts: correlations with presence and among subtypes, margins, prompt-variant stability, argmax changes
Writes runs/EM6_stats_dev278_<time>/: stats.json, per_patient.csv, figures, run_manifest.json.

Usage: .venv/Scripts/python.exe scripts/emphysema_stats.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy import optimize, stats

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / "runs/EM3_cohort_20261221_130429/development_set.csv"
SCORES = {"COLIPRI": ROOT / "runs/PX04_colipri_emphysema_20261221_124830/scores_long.csv",
          "CT-CLIP": ROOT / "runs/PX04_ctclip_emphysema_20261221_124916/scores_long.csv"}
SEED = 20261221
NBOOT = 2000
NREP = 50
C_L2 = 1.0
SUBTYPES = ["centrilobular", "paraseptal", "panlobular", "bullous", "upper_predominance", "lower_predominance"]
MENTIONS = {"centrilobular": 0, "paraseptal": 5, "panlobular": 0, "bullous": 1, "upper_predominance": 8, "lower_predominance": 2}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------- metrics ----------

def auroc(y, s):
    y = np.asarray(y, bool)
    r = stats.rankdata(s)
    n1, n0 = y.sum(), (~y).sum()
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def avg_precision(y, s):
    y = np.asarray(y, bool)
    o = np.argsort(-np.asarray(s), kind="mergesort")
    yo = y[o]
    tp = np.cumsum(yo)
    prec = tp / np.arange(1, len(yo) + 1)
    return float((prec * yo).sum() / yo.sum())


def _structural(y, s):
    y = np.asarray(y, bool)
    x, z = np.asarray(s)[y], np.asarray(s)[~y]
    psi = (x[:, None] > z[None, :]) + 0.5 * (x[:, None] == z[None, :])
    return psi.mean(1), psi.mean(0), psi.mean()


def delong(y, s_list):
    """AUCs and covariance (DeLong 1988)."""
    y = np.asarray(y, bool)
    m, n = y.sum(), (~y).sum()
    v10, v01, a = [], [], []
    for s in s_list:
        p, q, auc = _structural(y, s)
        v10.append(p); v01.append(q); a.append(auc)
    v10, v01 = np.array(v10), np.array(v01)
    cov = np.cov(v10) / m + np.cov(v01) / n
    return np.array(a), np.atleast_2d(cov)


def boot_idx(y, rng):
    """Patient bootstrap, stratified by label so every replicate has both classes."""
    y = np.asarray(y, bool)
    pos, neg = np.where(y)[0], np.where(~y)[0]
    return np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])


def ci(a):
    return [round(float(np.percentile(a, 2.5)), 4), round(float(np.percentile(a, 97.5)), 4)]


# ---------- L2 logistic regression (scikit-learn is not installed in the core env) ----------

def fit_logreg(X, y, C=C_L2):
    Xb = np.c_[np.ones(len(X)), X]
    lam = 1.0 / C

    def f(w):
        z = Xb @ w
        ll = np.sum(np.logaddexp(0, z) - y * z)
        return ll + 0.5 * lam * np.sum(w[1:] ** 2)

    def g(w):
        p = 1 / (1 + np.exp(-(Xb @ w)))
        gr = Xb.T @ (p - y)
        gr[1:] += lam * w[1:]
        return gr
    return optimize.minimize(f, np.zeros(Xb.shape[1]), jac=g, method="L-BFGS-B").x


def strat_folds(y, k, rng):
    y = np.asarray(y, bool)
    f = np.empty(len(y), int)
    for cls in (True, False):
        idx = np.where(y == cls)[0]
        rng.shuffle(idx)
        f[idx] = np.arange(len(idx)) % k
    return f


def oof_scores(X, y, folds):
    out = np.empty(len(y))
    for k in np.unique(folds):
        tr, te = folds != k, folds == k
        mu, sd = X[tr].mean(0), X[tr].std(0)
        sd[sd == 0] = 1
        w = fit_logreg((X[tr] - mu) / sd, y[tr].astype(float))
        out[te] = np.c_[np.ones(te.sum()), (X[te] - mu) / sd] @ w
    return out


# ---------- data ----------

def load():
    dev = list(csv.DictReader(open(DEV, encoding="utf-8")))
    sc = {}
    for m, p in SCORES.items():
        for r in csv.DictReader(open(p, encoding="utf-8")):
            sc.setdefault(m, {}).setdefault(r["target"], {}).setdefault(r["prompt"], {})[r["scan"]] = float(r["score"])
    return dev, sc


def main() -> int:
    rng = np.random.default_rng(SEED)
    dev, sc = load()
    run = ROOT / "runs" / f"EM6_stats_dev278_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run.mkdir(parents=True)
    scans = [r["scan_id"] for r in dev]
    y = np.array([r["report_label_emphysema_ctrate"] == "1" for r in dev])

    def num(r, k):
        try:
            return float(r[k])
        except (ValueError, TypeError):
            return np.nan
    feats = {"LAA-950": np.array([num(r, "proxy_laa950_pct") for r in dev]),
             "LAA-910": np.array([num(r, "proxy_laa910_pct") for r in dev]),
             "Perc15 (negated)": -np.array([num(r, "proxy_perc15_hu") for r in dev]),
             "COLIPRI": np.array([sc["COLIPRI"]["emphysema"]["ens_embed"].get(s, np.nan) for s in scans]),
             "CT-CLIP": np.array([sc["CT-CLIP"]["emphysema"]["ens_embed"].get(s, np.nan) for s in scans])}
    missing = {k: int(np.isnan(v).sum()) for k, v in feats.items()}
    complete = ~np.any(np.isnan(np.c_[tuple(feats.values())]), axis=1)
    out = {"n_patients": len(dev), "n_positive": int(y.sum()), "prevalence": round(float(y.mean()), 4),
           "missing_per_feature": missing, "complete_cases": int(complete.sum()),
           "reference": "CT-RATE report-derived label (valid_predicted_labels.csv); not a physician reading",
           "status": "EXPLORATORY report-label prediction on the development set; not clinical performance; no prespecified test"}
    y_c = y[complete]
    F = {k: v[complete] for k, v in feats.items()}

    # --- single features ---
    names = list(F)
    aucs, cov = delong(y_c, [F[k] for k in names])
    boot = {k: [] for k in names}
    bap = {k: [] for k in names}
    bdiff = {}
    pairs = [("COLIPRI", "LAA-950"), ("CT-CLIP", "LAA-950"), ("COLIPRI", "CT-CLIP"), ("COLIPRI", "Perc15 (negated)"),
             ("CT-CLIP", "Perc15 (negated)"), ("LAA-950", "Perc15 (negated)"), ("LAA-950", "LAA-910")]
    for a, b in pairs:
        bdiff[(a, b)] = []
    for _ in range(NBOOT):
        i = boot_idx(y_c, rng)
        a_ = {k: auroc(y_c[i], F[k][i]) for k in names}
        for k in names:
            boot[k].append(a_[k])
            bap[k].append(avg_precision(y_c[i], F[k][i]))
        for a, b in pairs:
            bdiff[(a, b)].append(a_[a] - a_[b])
    single = {}
    for j, k in enumerate(names):
        se = np.sqrt(cov[j, j])
        single[k] = {"auroc": round(auroc(y_c, F[k]), 4), "auroc_boot_ci": ci(boot[k]),
                     "auroc_delong_ci": [round(aucs[j] - 1.96 * se, 4), round(aucs[j] + 1.96 * se, 4)],
                     "pr_auc_average_precision": round(avg_precision(y_c, F[k]), 4), "pr_auc_boot_ci": ci(bap[k]),
                     "pr_auc_baseline_prevalence": round(float(y_c.mean()), 4)}
    out["single_feature"] = single
    paired = {}
    for a, b in pairs:
        ia, ib = names.index(a), names.index(b)
        d = aucs[ia] - aucs[ib]
        var = cov[ia, ia] + cov[ib, ib] - 2 * cov[ia, ib]
        z = d / np.sqrt(var) if var > 0 else np.nan
        paired[f"{a} minus {b}"] = {"diff": round(float(d), 4), "boot_ci": ci(bdiff[(a, b)]),
                                    "delong_p_two_sided_EXPLORATORY": round(float(2 * stats.norm.sf(abs(z))), 4),
                                    "ci_excludes_0": bool(ci(bdiff[(a, b)])[0] > 0 or ci(bdiff[(a, b)])[1] < 0)}
    out["paired_auroc_differences"] = paired

    # --- distributions and correlations ---
    out["distributions_by_label"] = {k: {lab: {"median": round(float(np.median(v[sel])), 4),
                                                "q1": round(float(np.percentile(v[sel], 25)), 4),
                                                "q3": round(float(np.percentile(v[sel], 75)), 4), "n": int(sel.sum())}
                                         for lab, sel in (("report_positive", y_c), ("report_negative", ~y_c))}
                                     for k, v in F.items()}
    corr = {}
    for lab, sel in (("all", np.ones_like(y_c)), ("report_positive", y_c), ("report_negative", ~y_c)):
        corr[lab] = {f"{a} ~ {b}": round(float(stats.spearmanr(F[a][sel], F[b][sel])[0]), 3)
                     for i, a in enumerate(names) for b in names[i + 1:]}
    out["spearman"] = corr

    # --- incremental value (out-of-fold, repeated stratified 5-fold) ---
    tf = {"LAA-950": np.log1p(F["LAA-950"]), "Perc15": F["Perc15 (negated)"], "COLIPRI": F["COLIPRI"], "CT-CLIP": F["CT-CLIP"]}
    models = {"1 LAA-950": ["LAA-950"], "2 Perc15": ["Perc15"], "3 COLIPRI": ["COLIPRI"], "4 CT-CLIP": ["CT-CLIP"],
              "5 LAA-950 + COLIPRI": ["LAA-950", "COLIPRI"], "6 LAA-950 + CT-CLIP": ["LAA-950", "CT-CLIP"],
              "7 LAA-950 + COLIPRI + CT-CLIP": ["LAA-950", "COLIPRI", "CT-CLIP"]}
    res = {m: [] for m in models}
    for _ in range(NREP):
        folds = strat_folds(y_c, 5, rng)
        for m, cols in models.items():
            res[m].append(auroc(y_c, oof_scores(np.c_[tuple(tf[c] for c in cols)], y_c, folds)))
    res = {m: np.array(v) for m, v in res.items()}
    inc = {m: {"oof_auroc_mean": round(float(v.mean()), 4), "oof_auroc_min": round(float(v.min()), 4),
               "oof_auroc_max": round(float(v.max()), 4)} for m, v in res.items()}
    for comb, base in (("5 LAA-950 + COLIPRI", "1 LAA-950"), ("5 LAA-950 + COLIPRI", "3 COLIPRI"),
                       ("6 LAA-950 + CT-CLIP", "1 LAA-950"), ("6 LAA-950 + CT-CLIP", "4 CT-CLIP"),
                       ("7 LAA-950 + COLIPRI + CT-CLIP", "1 LAA-950"), ("7 LAA-950 + COLIPRI + CT-CLIP", "3 COLIPRI")):
        d = res[comb] - res[base]
        inc[f"{comb} minus {base}"] = {"mean_diff_same_folds": round(float(d.mean()), 4),
                                       "range_over_repeats": [round(float(d.min()), 4), round(float(d.max()), 4)],
                                       "repeats_with_gain": int((d > 0).sum())}
    # Bootstrap CI for the combined-minus-single gain: refit within each bootstrap replicate (one 5-fold split each)
    gains = {("5 LAA-950 + COLIPRI", "1 LAA-950"): [], ("5 LAA-950 + COLIPRI", "3 COLIPRI"): []}
    for _ in range(300):
        i = boot_idx(y_c, rng)
        folds = strat_folds(y_c[i], 5, rng)
        o = {m: auroc(y_c[i], oof_scores(np.c_[tuple(tf[c][i] for c in models[m])], y_c[i], folds))
             for m in ("1 LAA-950", "3 COLIPRI", "5 LAA-950 + COLIPRI")}
        for k in gains:
            gains[k].append(o[k[0]] - o[k[1]])
    for k, v in gains.items():
        inc[f"{k[0]} minus {k[1]}"]["bootstrap_ci_300_refits"] = ci(v)
    # logistic coefficients on all data (standardised), descriptive
    X = np.c_[tf["LAA-950"], tf["COLIPRI"], tf["CT-CLIP"]]
    w = fit_logreg((X - X.mean(0)) / X.std(0), y_c.astype(float))
    inc["model7_standardised_coefficients_all_data_descriptive"] = {"intercept": round(float(w[0]), 3), "LAA-950 (log1p)": round(float(w[1]), 3),
                                                                     "COLIPRI": round(float(w[2]), 3), "CT-CLIP": round(float(w[3]), 3)}
    inc["method"] = (f"L2 logistic regression, C = {C_L2} fixed in advance (no tuning), features standardised on the training folds, LAA-950 as log1p; "
                     f"repeated stratified 5-fold CV, {NREP} repeats, out-of-fold AUROC; differences within the same folds; "
                     "bootstrap CI: 300 stratified patient resamples, one 5-fold split each, models refitted inside. Exploratory, 32 positives.")
    out["incremental_value"] = inc

    # --- subsets ---
    soft = np.array([r["kernel_class"].startswith("soft") for r in dev])[complete]
    local = np.array([r["pool_source"] == "local" for r in dev])[complete]
    sub = {}
    for nm, sel in (("soft_kernel", soft), ("sharp_kernel", ~soft), ("local_full_mode_masks", local), ("calib400_fast_mode_proxy", ~local)):
        if y_c[sel].sum() >= 3 and (~y_c[sel]).sum() >= 3:
            sub[nm] = {"n": int(sel.sum()), "n_positive": int(y_c[sel].sum()),
                       **{k: round(auroc(y_c[sel], F[k][sel]), 4) for k in ("LAA-950", "Perc15 (negated)", "COLIPRI", "CT-CLIP")}}
        else:
            sub[nm] = {"n": int(sel.sum()), "n_positive": int(y_c[sel].sum()), "note": "fewer than 3 in a class: not computed"}
    out["subsets"] = sub

    # --- subtype prompts (section 14) ---
    st = {}
    for m in SCORES:
        pres = np.array([sc[m]["emphysema"]["ens_embed"][s] for s in scans])
        e = {"presence_vs_subtype_spearman": {}, "subtype_vs_subtype_spearman": {}, "distribution": {}, "margin_subtype_minus_presence": {},
             "prompt_variant_stability_spearman": {}}
        S = {t: np.array([sc[m][t]["ens_embed"][s] for s in scans]) for t in SUBTYPES}
        for t in SUBTYPES:
            e["presence_vs_subtype_spearman"][t] = round(float(stats.spearmanr(pres, S[t])[0]), 3)
            e["distribution"][t] = {"median": round(float(np.median(S[t])), 4), "q1": round(float(np.percentile(S[t], 25)), 4),
                                    "q3": round(float(np.percentile(S[t], 75)), 4), "sd": round(float(S[t].std()), 4)}
            mg = S[t] - pres
            e["margin_subtype_minus_presence"][t] = {"median": round(float(np.median(mg)), 4), "sd": round(float(mg.std()), 4),
                                                     "sd_ratio_margin_to_presence": round(float(mg.std() / pres.std()), 3)}
            pv = sorted(p for p in sc[m][t] if p.startswith("pair"))
            rs = [stats.spearmanr([sc[m][t][a][s] for s in scans], [sc[m][t][b][s] for s in scans])[0]
                  for i, a in enumerate(pv) for b in pv[i + 1:]]
            e["prompt_variant_stability_spearman"][t] = {"pairs": len(pv), "min": round(float(min(rs)), 3), "max": round(float(max(rs)), 3)}
        for i, a in enumerate(SUBTYPES):
            for b in SUBTYPES[i + 1:]:
                e["subtype_vs_subtype_spearman"][f"{a} ~ {b}"] = round(float(stats.spearmanr(S[a], S[b])[0]), 3)
        # argmax among the three morphological subtypes: per prompt variant vs ens_embed
        morph = ["centrilobular", "paraseptal", "panlobular"]
        am = np.argmax(np.c_[tuple(S[t] for t in morph)], 1)
        e["argmax_morph_subtype_ens_embed_counts"] = {t: int((am == j).sum()) for j, t in enumerate(morph)}
        ch = []
        for k in ("pair0", "pair1", "pair2"):
            amk = np.argmax(np.c_[tuple(np.array([sc[m][t][k][s] for s in scans]) for t in morph)], 1)
            ch.append(round(float((amk != am).mean()), 3))
        e["share_scans_argmax_changes_vs_ens_embed_by_variant"] = dict(zip(("pair0", "pair1", "pair2"), ch))
        e["presence_partial_out"] = {}
        for t in SUBTYPES:   # how much of the subtype score is left after removing a linear presence fit (rank-based)
            rp, rt = stats.rankdata(pres), stats.rankdata(S[t])
            resid = rt - np.polyval(np.polyfit(rp, rt, 1), rp)
            e["presence_partial_out"][t] = {"residual_sd_share_of_rank_sd": round(float(resid.std() / rt.std()), 3)}
        st[m] = e
    out["subtype_prompts"] = st
    out["subtype_reference"] = {"report_mention_positives_in_development": MENTIONS,
                                "note": "no subtype reference labels; no subtype accuracy is computed"}

    # --- per-patient table and figures ---
    with open(run / "per_patient.csv", "w", newline="", encoding="utf-8") as f:
        w_ = csv.writer(f)
        w_.writerow(["scan_id", "report_label", "kernel_class", "pool_source"] + names)
        for j, r in enumerate(dev):
            w_.writerow([r["scan_id"], r["report_label_emphysema_ctrate"], r["kernel_class"], r["pool_source"]] + [feats[k][j] for k in names])
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1, 5, figsize=(16, 3.6))
        for ax, k in zip(axs, names):
            v = np.log1p(F[k]) if k.startswith("LAA") else F[k]
            ax.boxplot([v[~y_c], v[y_c]], showfliers=True)
            ax.set_xticks([1, 2], [f"report −\n(n={int((~y_c).sum())})", f"report +\n(n={int(y_c.sum())})"])
            ax.set_title(k + (" (log1p %)" if k.startswith("LAA") else ""), fontsize=10)
        fig.suptitle("EM6 development set: score distributions by report-derived label (exploratory)", fontsize=10)
        fig.tight_layout()
        fig.savefig(run / "distributions_by_label.png", dpi=130)
        plt.close(fig)
        fig, axs = plt.subplots(1, 2, figsize=(9, 4))
        for ax, (a, b) in zip(axs, (("LAA-950", "COLIPRI"), ("LAA-950", "CT-CLIP"))):
            ax.scatter(np.log1p(F[a][~y_c]), F[b][~y_c], s=10, c="#7a8699", label="report −")
            ax.scatter(np.log1p(F[a][y_c]), F[b][y_c], s=16, c="#c8442f", marker="^", label="report +")
            ax.set_xlabel("LAA-950 (log1p %)")
            ax.set_ylabel(b + " presence score")
            ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(run / "scatter_laa_vs_vlm.png", dpi=130)
        plt.close(fig)
        out["figures"] = ["distributions_by_label.png", "scatter_laa_vs_vlm.png"]
    except Exception as ex:  # reported, not silent
        out["figures_error"] = f"{type(ex).__name__}: {ex}"

    (run / "stats.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    man = {"run_id": run.name, "script": "scripts/emphysema_stats.py", "created_utc": datetime.now(timezone.utc).isoformat(),
           "seed": SEED, "n_boot": NBOOT, "n_cv_repeats": NREP, "C": C_L2,
           "inputs": {str(p.relative_to(ROOT)): sha(p) for p in [DEV, *SCORES.values()]},
           "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": __import__("scipy").__version__},
           "status": out["status"]}
    (run / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("n_patients", "n_positive", "missing_per_feature", "single_feature", "paired_auroc_differences")}, indent=1))
    print(f"-> {run.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
