"""Analysis of PX06 / PX07 / PX08 runs (CPU, core env). Reads only the saved answers; labels are attached here, never given to a model.

  .venv/Scripts/python.exe scripts/emphysema_lvlm_phase3_analyse.py px07 runs/PX07_medgemma_dev_...
  .venv/Scripts/python.exe scripts/emphysema_lvlm_phase3_analyse.py px08 runs/PX08_nvreason_dev_...
  .venv/Scripts/python.exe scripts/emphysema_lvlm_phase3_analyse.py px06 runs/PX06_medgemma_dev_...
Writes <run>/summary.json and prints the tables used in the result files.
"""
from __future__ import annotations

import collections
import csv
import itertools
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import local_section  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / "runs/EM3_cohort_20261221_130429/development_set.csv"
# reader answers per scan: restricted, section "reader_reference" of the local case-id map
PX05_NV = {"dev12": ROOT / "runs/PX05_nvreason_emphysema_dev12_20261221_134726", "recon": ROOT / "runs/PX05_nvreason_emphysema_recon_20261221_144815"}


def rows(run: Path) -> list[dict]:
    with open(run / "answers.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def reference() -> dict:
    ref = local_section("reader_reference")
    with open(DEV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ref.setdefault(r["scan_id"], "report +" if r["report_label_emphysema_ctrate"] == "1" else "report −")
    return ref


def group(ref_text: str) -> str:
    return "positive" if ("+" in ref_text or "present" in ref_text) else "negative"


def counts(vals) -> dict:
    return dict(collections.Counter(vals))


def px07(run: Path) -> dict:
    R, ref = rows(run), reference()
    by = collections.defaultdict(dict)
    for r in R:
        by[(r["prompt"], r["images"])][r["case"]] = r
    cases = sorted({r["case"] for r in R})
    out = {"run": run.name, "n_scans": len(cases), "per_prompt": {}, "agreement": {}, "image_dependence": {}}
    raws = {}
    for (p, im), d in sorted(by.items()):
        key = p if im == "real" else f"{p}_BLACK"
        texts = [(run / c / f"{key}_raw.txt").read_text(encoding="utf-8").strip() for c in cases if (run / c / f"{key}_raw.txt").exists()]
        raws[key] = texts
        cc = collections.Counter(texts)
        out["per_prompt"][key] = {"answers": counts(x["answer"] or "text" for x in d.values()),
                                  "contradictions": sum(bool(x["contradiction"]) for x in d.values()),
                                  "truncated": sum(x["truncated"] == "True" for x in d.values()),
                                  "distinct_outputs": len(cc), "largest_identical_group": cc.most_common(1)[0][1] if cc else 0,
                                  "mentions_emphysema": sum(x["mentions_emphysema"] == "1" for x in d.values())}
    cls = ["N", "QPOS", "QNEG", "CTXP", "CTXN", "FC", "MF"]
    for a, b in itertools.combinations(cls, 2):
        da, db = by.get((a, "real"), {}), by.get((b, "real"), {})
        same = sum(da[c]["answer"] == db[c]["answer"] for c in cases if c in da and c in db)
        out["agreement"][f"{a}~{b}"] = f"{same}/{len(cases)}"
    pos = lambda p: sum(x["answer"] == "present" for x in by.get((p, "real"), {}).values())
    out["framing"] = {"CTXP_minus_CTXN_present": pos("CTXP") - pos("CTXN"), "QPOS_minus_QNEG_present": pos("QPOS") - pos("QNEG")}
    for p in ("N", "FC"):
        real, blk = by.get((p, "real"), {}), by.get((p, "black"), {})
        out["image_dependence"][p] = {"same_answer_real_vs_black": f"{sum(real[c]['answer'] == blk[c]['answer'] for c in cases if c in real and c in blk)}/{len(cases)}",
                                      "black_answers": counts(x["answer"] for x in blk.values())}
    pp = out["per_prompt"]
    top = lambda k: max(pp[k]["answers"].values()) if k in pp else 0
    con4 = sum(pp[k]["contradictions"] for k in ("N", "QPOS", "CTXP", "CTXN") if k in pp)
    rule = {"a_one_answer_on_>=10_of_12_for_N_and_FC": top("N") >= 10 and top("FC") >= 10,
            "b_black_same_as_real_on_>=10_of_12": all(int(v["same_answer_real_vs_black"].split("/")[0]) >= 10 for v in out["image_dependence"].values()),
            "c_contradiction_rate_>=25%_on_N_QPOS_CTXP_CTXN": con4 / (4 * len(cases)) >= 0.25,
            "d_CTXP_minus_CTXN_>=4": out["framing"]["CTXP_minus_CTXN_present"] >= 4}
    rule["keep_out_of_primary_pipeline"] = any(rule.values())
    out["decision_rule_12_4"] = rule
    out["contradiction_rate_N_QPOS_CTXP_CTXN"] = f"{con4}/{4 * len(cases)}"
    out["per_scan"] = {c: {"reference": ref.get(c, "?"), **{(p if im == "real" else f"{p}_BLACK"): by[(p, im)][c]["answer"] or "text"
                                                           for (p, im) in by if c in by[(p, im)]}} for c in cases}
    return out


def px08(run: Path) -> dict:
    R, ref = rows(run), reference()
    n = len(R)
    parsed = [r for r in R if r["parsed"] == "1"]
    anyc = lambda k, rs: sum(bool(r[k]) and r[k] != "n/a" for r in rs)
    rule_counts = {lvl: counts(c for r in R for c in r[k].split(";") if c and c != "n/a") for lvl, k in (("raw", "contr_raw"), ("parsed", "contr_parsed"), ("post", "contr_post"))}
    out = {"run": run.name, "answers": n, "parsed": len(parsed), "truncated": sum(r["truncated"] == "True" for r in R),
           "presence_raw": counts(r["presence_raw"] or "unreadable" for r in R),
           "contradiction_rate_raw": f"{anyc('contr_raw', R)}/{n}", "contradiction_rate_parsed": f"{anyc('contr_parsed', parsed)}/{len(parsed)}",
           "contradiction_rate_post_validation": f"{anyc('contr_post', parsed)}/{len(parsed)}", "rule_counts": rule_counts,
           "answers_changed_by_validation": sum(bool(r["validation_changed"]) for r in R),
           "out_of_vocabulary": counts(x for r in R for x in r["out_of_vocabulary"].split(";") if x)}
    p2 = {}
    for f in PX05_NV.values():
        with open(f / "answers_px05_reader_v3.csv", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["prompt"] == "P2":
                    p2[r["case"]] = {"yes": "present", "no": "absent", "uncertain": "indeterminate"}.get(r["first_line_answer"], r["first_line_answer"])
    both = [r for r in R if r["case"] in p2 and r["presence_raw"]]
    out["agreement_with_PX05_P2"] = f"{sum(p2[r['case']] == r['presence_raw'] for r in both)}/{len(both)}"
    by = {r["case"]: r for r in R}
    pairs = sorted({c.rsplit("_", 1)[0] for c in by if c.endswith(("_1", "_2"))} & {c.rsplit("_", 1)[0] for c in by if c.endswith("_1")} & {c.rsplit("_", 1)[0] for c in by if c.endswith("_2")})
    pairs = [p for p in pairs if f"{p}_1" in by and f"{p}_2" in by]
    agree = {k: sum(by[f"{p}_1"][k] == by[f"{p}_2"][k] for p in pairs) for k in ("presence_raw", "severity_raw", "subtype_raw", "location_raw", "predominance_raw")}
    out["recon_pairs"] = {"pairs": len(pairs), **{k: f"{v}/{len(pairs)}" for k, v in agree.items()}}
    out["per_scan"] = {r["case"]: {"reference": ref.get(r["case"], "recon pair"), "presence": r["presence_raw"], "severity": r["severity_raw"],
                                   "subtype": r["subtype_raw"], "location": r["location_raw"], "contr_raw": r["contr_raw"], "PX05_P2": p2.get(r["case"])} for r in R}
    return out


def px06(run: Path) -> dict:
    R, ref = rows(run), reference()
    q1 = [r for r in R if r["prompt"] == "Q1"]
    q2 = [r for r in R if r["prompt"] == "Q2"]
    cases = sorted({r["case"] for r in R})
    ans = {(r["case"], r["condition"]): r["answer"] for r in q1}
    conds = list(dict.fromkeys(r["condition"] for r in q1))
    out = {"run": run.name, "scans": len(cases), "answers": len(R), "truncated": sum(r["truncated"] == "True" for r in R), "per_condition": {}}
    neg = [c for c in cases if group(ref.get(c, "")) == "negative"]
    pos = [c for c in cases if c not in neg]
    for cd in conds:
        a = [ans.get((c, cd)) for c in cases]
        out["per_condition"][cd] = {"answers": counts(a), "present_on_positive": f"{sum(ans.get((c, cd)) == 'present' for c in pos)}/{len(pos)}",
                                    "present_on_negative": f"{sum(ans.get((c, cd)) == 'present' for c in neg)}/{len(neg)}",
                                    "changed_vs_S1A": sum(ans.get((c, cd)) != ans.get((c, 'S1A')) for c in cases),
                                    "contradictions": sum(bool(r["contradiction"]) for r in q1 if r["condition"] == cd),
                                    "q2_none": sum(r["q2_none"] == "True" for r in q2 if r["condition"] == cd)}
    s1neg = sum(ans.get((c, "S1A")) == "present" for c in neg)
    out["rule"] = {cd: (v["changed_vs_S1A"] >= 3 and int(v["present_on_negative"].split("/")[0]) <= s1neg) for cd, v in out["per_condition"].items() if cd != "S1A"}
    out["propose_larger_px06"] = any(out["rule"].values())
    out["groups"] = {"positive": pos, "negative": neg}
    out["per_scan"] = {c: {"reference": ref.get(c, "?"), **{cd: ans.get((c, cd)) for cd in conds}} for c in cases}
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    test, run = sys.argv[1], Path(sys.argv[2])
    run = run if run.is_absolute() else ROOT / run
    out = {"px07": px07, "px08": px08, "px06": px06}[test](run)
    (run / "summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
