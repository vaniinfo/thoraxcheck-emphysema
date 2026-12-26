"""Physician pilot analysis (stage A inter-reader agreement), per docs/emphysema/44_physician_pilot_analysis_plan_DRAFT.md v2.

STATUS: tested on SYNTHETIC responses only (tests/test_emphysema_pilot_analysis.py). It must not be run on real reader
responses until the plan and this script are frozen (hashes recorded) with the lead's approval.

Inputs: the response archive made by scripts/pilot_response_intake.py (ledger.csv + read-only CSVs), the pilot pack manifest
and configs/emphysema_pilot_analysis_v1.json. The archive is re-hashed first; any mismatch stops the analysis.

Value states for every field of every reading and reader (never merged):
  value          an answer on the field's scale
  indeterminate  indeterminate / equivocal / not_assessable / unsure
  not_applicable the field was hidden by the form logic (its condition was false); never treated as "absent"
  missing        the reading was not returned, or the field was shown but left empty

Uncertainty: percentile bootstrap over PATIENT CLUSTERS (both reconstructions of the paired patient are kept together).
Undefined replicates (e.g. kappa when both readers use one category) are counted, not discarded silently; a CI is
reported only when the instability rules of the config are met.

Usage: python scripts/emphysema_pilot_analysis.py --archive <dir> --pack <dir> --out <dir> [--config <json>]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "emphysema_pilot_analysis_v1.json"
UNDEF = None


# ----------------------------------------------------------------------------------------------- loading

def load_archive(archive: Path, manifest_pages: dict, cfg: dict):
    """Return (responses, deviations). responses[(reader, reading_id)] = {field: value} (latest accepted save)."""
    dev = []
    ledger_p = archive / "ledger.csv"
    rows = list(csv.DictReader(ledger_p.open(encoding="utf-8", newline=""))) if ledger_p.exists() else []
    for r in rows:
        p = archive / r["archived_path"]
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != r["file_sha256"]:
            raise RuntimeError(f"archive verification failed for {r['archived_path']}; analysis stopped")
    latest = {}
    for r in rows:
        if r["status"] != "accepted":
            dev.append({"type": "rejected_file", "reader": r["reader"], "reason": r["reason"]})
            continue
        if r["stage"] != cfg["stage"]:
            continue
        if r["form_id"] != cfg["form_id"]:
            dev.append({"type": "incompatible_form_version", "reader": r["reader"], "reading_id": r["reading_id"], "form_id": r["form_id"]})
            continue
        k = (r["reader"], r["reading_id"])
        if k not in latest or int(r["save_no"]) > int(latest[k]["save_no"]):
            latest[k] = r
    resp = {}
    for k, r in latest.items():
        text = (archive / r["archived_path"]).read_bytes().decode("utf-8-sig")
        fields = {row["field"]: row["value"] for row in csv.DictReader(io.StringIO(text))}
        resp[k] = fields
        if int(r["save_no"]) > 1:
            dev.append({"type": "answers_changed_after_save", "reader": k[0], "reading_id": k[1], "save_no": int(r["save_no"])})
        if fields.get("__missing_required", "none") not in ("", "none"):
            dev.append({"type": "saved_with_missing_required", "reader": k[0], "reading_id": k[1], "fields": fields["__missing_required"]})
        if fields.get("__consistency_warnings", "none") not in ("", "none"):
            dev.append({"type": "saved_with_consistency_warning", "reader": k[0], "reading_id": k[1], "warnings": fields["__consistency_warnings"]})
    stage_ids = sorted(rid for rid, p in manifest_pages.items() if p["stage"] == cfg["stage"])
    for reader in cfg["readers"]:
        for rid in stage_ids:
            if (reader, rid) not in resp:
                dev.append({"type": "reading_not_returned", "reader": reader, "reading_id": rid})
    save_times = {k: r["saved_utc"] for k, r in latest.items()}
    batches = {k: r["batch"] for k, r in latest.items()}
    return resp, dev, save_times, batches


# ----------------------------------------------------------------------------------------------- states

def condition_true(cond: str, fields: dict) -> bool:
    m = re.fullmatch(r"\s*(\w+)\s*=\s*(\w+)\s*", cond)
    if m:
        return fields.get(m.group(1)) == m.group(2)
    m = re.fullmatch(r"\s*(\w+)\s+in\s+\(([^)]*)\)\s*", cond)
    if m:
        return fields.get(m.group(1)) in [x.strip() for x in m.group(2).split(",")]
    m = re.fullmatch(r"\s*(\w+)\s+contains\s+(\w+)\s*", cond)
    if m:
        return m.group(2) in (fields.get(m.group(1)) or "").split("|")
    raise ValueError(f"unsupported condition {cond!r}")


def state(fields: dict | None, field: str, cfg: dict) -> tuple[str, object]:
    if fields is None:
        return ("missing", None)
    cond = cfg["conditional_fields"].get(field)
    if cond and not condition_true(cond, fields):
        return ("not_applicable", None)
    v = fields.get(field)
    if v is None or v == "":
        return ("missing", None)
    if v in cfg["indeterminate_values"]:
        return ("indeterminate", v)
    return ("value", v)


# ----------------------------------------------------------------------------------------------- statistics

def pct_agreement(pairs):
    n = len(pairs)
    a = sum(x == y for x, y in pairs)
    return {"agree": a, "n": n, "pct": (100.0 * a / n) if n else UNDEF}


def cohen_kappa(pairs, cats):
    n = len(pairs)
    if n == 0:
        return UNDEF
    po = sum(x == y for x, y in pairs) / n
    pe = sum((sum(x == c for x, _ in pairs) / n) * (sum(y == c for _, y in pairs) / n) for c in cats)
    return UNDEF if math.isclose(pe, 1.0) else (po - pe) / (1 - pe)


def weighted_kappa(pairs, order, kind="quadratic"):
    n, k = len(pairs), len(order)
    if n == 0 or k < 2:
        return UNDEF
    idx = {c: i for i, c in enumerate(order)}
    w = lambda i, j: ((i - j) / (k - 1)) ** 2 if kind == "quadratic" else abs(i - j) / (k - 1)
    obs = sum(w(idx[x], idx[y]) for x, y in pairs) / n
    pa = [sum(idx[x] == i for x, _ in pairs) / n for i in range(k)]
    pb = [sum(idx[y] == i for _, y in pairs) / n for i in range(k)]
    exp = sum(pa[i] * pb[j] * w(i, j) for i in range(k) for j in range(k))
    return UNDEF if math.isclose(exp, 0.0) else 1 - obs / exp


def gwet_ac1(pairs, cats):
    n, q = len(pairs), len(cats)
    if n == 0 or q < 2:
        return UNDEF
    po = sum(x == y for x, y in pairs) / n
    pi = [(sum(x == c for x, _ in pairs) + sum(y == c for _, y in pairs)) / (2 * n) for c in cats]
    pe = sum(p * (1 - p) for p in pi) / (q - 1)
    return UNDEF if math.isclose(pe, 1.0) else (po - pe) / (1 - pe)


def within_one(pairs, order):
    idx = {c: i for i, c in enumerate(order)}
    n = len(pairs)
    a = sum(abs(idx[x] - idx[y]) <= 1 for x, y in pairs)
    return {"agree": a, "n": n, "pct": (100.0 * a / n) if n else UNDEF}


def jaccard(a: set, b: set):
    if not a and not b:
        return UNDEF  # prespecified: both readers selected no lobe -> undefined, counted separately
    return len(a & b) / len(a | b)


def crosstab(pairs, cats):
    return {f"{x}|{y}": sum(1 for p in pairs if p == (x, y)) for x in cats for y in cats if any(p == (x, y) for p in pairs)}


# ----------------------------------------------------------------------------------------------- bootstrap

def cluster_bootstrap(items, stat, cfg):
    """items: list of (cluster, pair). stat: list[pair] -> float|None."""
    b = cfg["bootstrap"]
    rng = np.random.default_rng(b["seed"])
    clusters = sorted({c for c, _ in items})
    by = {c: [p for cc, p in items if cc == c] for c in clusters}
    vals, undefined = [], 0
    if clusters:
        for _ in range(b["resamples"]):
            pick = rng.integers(0, len(clusters), len(clusters))
            sample = [p for i in pick for p in by[clusters[i]]]
            v = stat(sample)
            if v is None:
                undefined += 1
            else:
                vals.append(v)
    rule = cfg["instability_rules"]
    total = b["resamples"] if clusters else 0
    stable = (len(items) >= rule["min_eligible_readings_for_ci"] and total > 0
              and len(vals) / total >= rule["min_valid_replicate_fraction"])
    out = {"replicates": total, "valid_replicates": len(vals), "undefined_replicates": undefined, "clusters": len(clusters)}
    if stable:
        out["ci95"] = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]
    else:
        out["ci95"] = "not reported (unstable)"
    return out


def estimate(items, stat, cfg):
    pairs = [p for _, p in items]
    v = stat(pairs)
    res = {"estimate": v if v is not None else "undefined"}
    res.update(cluster_bootstrap(items, stat, cfg))
    if v is None:
        res["ci95"] = "not reported (point estimate undefined)"
    return res


# ----------------------------------------------------------------------------------------------- analysis

def pair_items(resp, rids, field, cfg, keep=("value", "indeterminate"), transform=None):
    """Eligible (cluster, (a, b)) items and exclusion counts for a field."""
    r1, r2 = cfg["readers"]
    items, excl = [], {}
    for rid in rids:
        s1 = state(resp.get((r1, rid)), field, cfg)
        s2 = state(resp.get((r2, rid)), field, cfg)
        kinds = {s1[0], s2[0]}
        bad = sorted(k for k in kinds if k not in keep)
        if bad:
            key = "+".join(bad)
            excl[key] = excl.get(key, 0) + 1
            continue
        a, b = (s1[1], s2[1]) if transform is None else (transform(s1[1]), transform(s2[1]))
        items.append((cfg["clusters"].get(rid, rid), (a, b)))
    return items, excl


def categorical_block(resp, rids, field, cats, cfg, keep=("value", "indeterminate"), transform=None, kappa=True):
    items, excl = pair_items(resp, rids, field, cfg, keep, transform)
    pairs = [p for _, p in items]
    out = {"field": field, "eligible_readings": len(items), "excluded": excl, "categories": cats,
           "raw_agreement": pct_agreement(pairs), "crosstab": crosstab(pairs, cats)}
    if kappa:
        out["cohen_kappa"] = estimate(items, lambda p: cohen_kappa(p, cats), cfg)
        out["gwet_ac1"] = estimate(items, lambda p: gwet_ac1(p, cats), cfg)
    out["pct_agreement"] = estimate(items, lambda p: pct_agreement(p)["pct"], cfg)
    return out


def ordinal_block(resp, rids, field, order, cfg, kinds=("quadratic", "linear")):
    items, excl = pair_items(resp, rids, field, cfg, keep=("value",))
    pairs = [p for _, p in items]
    out = {"field": field, "eligible_readings": len(items), "excluded": excl, "order": order,
           "raw_agreement": pct_agreement(pairs), "within_one_grade": within_one(pairs, order), "crosstab": crosstab(pairs, order)}
    for k in kinds:
        out[f"weighted_kappa_{k}"] = estimate(items, lambda p, k=k: weighted_kappa(p, order, k), cfg)
    return out


def lobe_sets(fields, cfg):
    v = (fields or {}).get("distribution_lobes", "")
    return {x for x in v.split("|") if x in cfg["lobes"]}


def regional_block(resp, rids, cfg, derive_absent=False):
    """Primary: readings where both readers answered 'present' (field applicable to both).
    Secondary (derive_absent=True): also readings where a reader answered 'absent' -> empty lobe set (justified by the form
    definition: absent = no emphysema in any lobe); readings with presence indeterminate or missing are excluded."""
    r1, r2 = cfg["readers"]
    items, excl, jac, both_empty = [], {}, [], 0
    for rid in rids:
        f1, f2 = resp.get((r1, rid)), resp.get((r2, rid))
        sets = []
        for f in (f1, f2):
            ps = state(f, "emphysema_presence", cfg)
            ls = state(f, "distribution_lobes", cfg)
            if ps == ("value", "present") and ls[0] == "value":
                sets.append(lobe_sets(f, cfg))
            elif derive_absent and ps == ("value", "absent"):
                sets.append(set())
            else:
                reason = "presence_" + (ps[1] if ps[0] in ("value", "indeterminate") else ps[0]) if ps != ("value", "present") else "lobes_" + ls[0]
                sets.append(reason)
        if any(isinstance(s, str) for s in sets):
            key = "+".join(sorted({s for s in sets if isinstance(s, str)}))
            excl[key] = excl.get(key, 0) + 1
            continue
        items.append((cfg["clusters"].get(rid, rid), (frozenset(sets[0]), frozenset(sets[1]))))
        j = jaccard(sets[0], sets[1])
        if j is None:
            both_empty += 1
        else:
            jac.append(j)
    per_lobe = {}
    for lobe in cfg["lobes"]:
        li = [(c, (lobe in a, lobe in b)) for c, (a, b) in items]
        pairs = [p for _, p in li]
        per_lobe[lobe] = {"raw_agreement": pct_agreement(pairs), "crosstab": crosstab(pairs, [True, False]),
                          "cohen_kappa": estimate(li, lambda p: cohen_kappa(p, [True, False]), cfg)}
    return {"population": "both readers present" if not derive_absent else "all readings, absent -> no lobe (secondary)",
            "eligible_readings": len(items), "excluded": excl, "per_lobe": per_lobe,
            "jaccard": {"defined_readings": len(jac), "both_no_lobe_readings_undefined": both_empty,
                        "median": float(np.median(jac)) if jac else "undefined", "min": min(jac) if jac else "undefined",
                        "max": max(jac) if jac else "undefined"}}


def indeterminate_rates(resp, rids, cfg):
    out = {}
    fields = ["emphysema_presence", "visibility", "cle_grade", "pse_grade", "ple", "subtype_mix", "dominant_subtype",
              "predominance", "extent_pattern", "bullae"]
    for reader in cfg["readers"]:
        out[reader] = {}
        for f in fields:
            st = [state(resp.get((reader, rid)), f, cfg)[0] for rid in rids]
            out[reader][f] = {k: st.count(k) for k in ("value", "indeterminate", "not_applicable", "missing")}
    return out


def distribution(resp, rids, field, cfg):
    out = {}
    for reader in cfg["readers"]:
        vals = [state(resp.get((reader, rid)), field, cfg) for rid in rids]
        d = {}
        for kind, v in vals:
            key = v if kind in ("value", "indeterminate") else kind
            d[key] = d.get(key, 0) + 1
        out[reader] = d
    return out


def marks_summary(resp, rids, cfg):
    r1, r2 = cfg["readers"]
    def centres(f):
        out = []
        for k, v in (f or {}).items():
            if k.startswith("representative_region_"):
                try:
                    c = json.loads(v).get("centre_mm")
                except (ValueError, AttributeError):
                    c = None
                if c and len(c) == 3:
                    out.append(np.array(c, float))
        return out
    counts = {r: sum(len(centres(resp.get((r, rid)))) for rid in rids) for r in (r1, r2)}
    dists = []
    for rid in rids:
        a, b = centres(resp.get((r1, rid))), centres(resp.get((r2, rid)))
        if a and b:
            dists += [min(float(np.linalg.norm(x - y)) for y in b) for x in a]
            dists += [min(float(np.linalg.norm(y - x)) for x in a) for y in b]
    return {"marks_per_reader": counts, "nearest_other_reader_mark_mm": {
        "n": len(dists), "median": float(np.median(dists)) if dists else "undefined",
        "note": "descriptive; physical distance between mark centres; lobe assignment of marks is a separate step"}}


def reading_time_proxy(save_times, batches, cfg):
    """Intervals between consecutive first saves of one reader within one batch. An APPROXIMATE PROXY only: it includes
    page loading, breaks and any time between pages, and it equals a reading duration only if pages were read one after
    the other without breaks. It is not a measured reading time."""
    out = {}
    for reader in cfg["readers"]:
        per_batch = {}
        for (r, rid), t in save_times.items():
            if r == reader:
                per_batch.setdefault(batches[(r, rid)], []).append(dt.datetime.fromisoformat(t.replace("Z", "+00:00")))
        iv = []
        for ts in per_batch.values():
            ts.sort()
            iv += [(b - a).total_seconds() / 60 for a, b in zip(ts, ts[1:])]
        out[reader] = {"intervals": len(iv), "median_min": float(np.median(iv)) if iv else "undefined",
                       "min_min": min(iv) if iv else "undefined", "max_min": max(iv) if iv else "undefined"}
    out["note"] = "approximate proxy under the assumption of continuous reading; not a measured duration"
    return out


def analyse(resp, rids, cfg):
    S = cfg["scales"]
    sub = lambda v: "absent" if v == "absent" else "present"
    res = {
        "presence_3cat": categorical_block(resp, rids, "emphysema_presence", S["emphysema_presence"], cfg),
        "presence_binary": categorical_block(resp, rids, "emphysema_presence", ["present", "absent"], cfg, keep=("value",)),
        "visibility": categorical_block(resp, rids, "visibility", S["visibility"], cfg, kappa=False),
        "subtype_presence": {f: categorical_block(resp, rids, f, ["absent", "present"], cfg, keep=("value",), transform=sub)
                             for f in ("cle_grade", "pse_grade", "ple")},
        "cle_severity": ordinal_block(resp, rids, "cle_grade", S["cle_grade"], cfg),
        "pse_severity": ordinal_block(resp, rids, "pse_grade", S["pse_grade"], cfg, kinds=("linear",)),
        "subtype_mix": categorical_block(resp, rids, "subtype_mix", S["subtype_mix"], cfg, kappa=False),
        "dominant_subtype": categorical_block(resp, rids, "dominant_subtype", S["dominant_subtype"], cfg, kappa=False),
        "regional_primary": regional_block(resp, rids, cfg),
        "regional_secondary_all_readings": regional_block(resp, rids, cfg, derive_absent=True),
        "predominance": categorical_block(resp, rids, "predominance", S["predominance"], cfg),
        "extent_pattern": ordinal_block(resp, rids, "extent_pattern", S["extent_pattern"], cfg, kinds=("linear",)),
        "bullae": categorical_block(resp, rids, "bullae", S["bullae"] + ["indeterminate"], cfg),
        "indeterminate_and_state_counts": indeterminate_rates(resp, rids, cfg),
        "reconstruction_limits": distribution(resp, rids, "reconstruction_limits", cfg),
        "image_quality": distribution(resp, rids, "image_quality", cfg),
        "confidence": distribution(resp, rids, "confidence", cfg),
        "marks": marks_summary(resp, rids, cfg),
    }
    return res


def run(archive: Path, pack: Path, out: Path, cfg_path: Path = DEFAULT_CONFIG) -> dict:
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    pages = {p["reading_id"]: p for p in json.loads((pack / "run_manifest.json").read_text(encoding="utf-8"))["pages"]}
    resp, dev, times, batches = load_archive(archive, pages, cfg)
    rids = sorted(r for r, p in pages.items() if p["stage"] == cfg["stage"])
    sens = [r for r in rids if r not in cfg["sensitivity_one_reconstruction_drop"]]
    result = {
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "config": cfg["config_id"], "config_sha256": hashlib.sha256(cfg_path.read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "plan": "docs/emphysema/44_physician_pilot_analysis_plan_DRAFT.md",
        "populations": {"primary_readings": len(rids), "primary_patient_clusters": len({cfg["clusters"].get(r, r) for r in rids}),
                        "sensitivity_readings": len(sens)},
        "primary": analyse(resp, rids, cfg),
        "sensitivity_one_reconstruction_per_patient": analyse(resp, sens, cfg),
        "reading_time_proxy": reading_time_proxy(times, batches, cfg),
        "deviations": dev,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "pilot_agreement.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", required=True); ap.add_argument("--pack", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args(argv)
    run(Path(a.archive), Path(a.pack), Path(a.out), Path(a.config))
    print(f"written {Path(a.out) / 'pilot_agreement.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
