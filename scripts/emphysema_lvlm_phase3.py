"""Phase 3 LVLM experiments on development scans: PX07 (MedGemma conditioning), PX08 (NV-Reason-CT structured), PX06 (slice selection pilot).

Plans (frozen before any answer): docs/prompt_tests/PX07_medgemma_conditioning_PLAN.md, PX08_nvreason_structured_PLAN.md,
PX06_slice_selection_PLAN.md. Config: configs/emphysema_lvlm_phase3_v1.json. Raw answers are written before any reading.
No report text, label, physician grade or other model output is given to a model.

  environments/vlm/Scripts/python.exe      scripts/emphysema_lvlm_phase3.py px07 --qc-run RUN
  environments/nvreason/Scripts/python.exe scripts/emphysema_lvlm_phase3.py px08 --qc-run RUN
  environments/vlm/Scripts/python.exe      scripts/emphysema_lvlm_phase3.py px06 --qc-run RUN
  Analysis: scripts/emphysema_lvlm_phase3_analyse.py (CPU, after the runs)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _case_ids
from _case_ids import real  # noqa: E402  thoraxcheck-emphysema: dataset ids come from a local map

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))  # thoraxcheck-emphysema: scripts/ on the path for _paths
from _paths import CTRATE_DATASETS  # noqa: E402  thoraxcheck-emphysema: configured data roots (was hard-coded <datasets>/...)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
CFG = ROOT / "configs" / "emphysema_lvlm_phase3_v1.json"
READER_VERSION = "phase3_reader_v2"
# v1 (frozen with the plans): MF read the LAST line starting with "Classification:".
# v2 (2026-12-21, after reading PX07 raw MF answers): the FIRST such line, and the description is the text before it. Reason: in
#     runaway answers MedGemma writes its own follow-up prompts (liver, spleen, heart...) with their own "Classification:" lines, so the
#     last line was not about emphysema, and the echoed prompt text tripped the contradiction check. v1 readings are kept.

NEG = r"\b(no|not|without|absent|none|free of|negative for|rule[sd]? out|cannot|unlikely)\b"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sentences(t: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", t) if s.strip()]


# ------------------------------------------------------------------ reading (pure, tested in tests/test_lvlm_phase3_reading.py)
def first_word_answer(raw: str, mapping: dict, last_line_prefix: str | None = None) -> dict:
    """Map the first line (or the last line starting with a prefix) to present / absent / indeterminate.
    A line naming two different options is 'ambiguous'; no option is 'unreadable'."""
    body = raw.split("</think>")[-1].strip()
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    if last_line_prefix:
        cand = [l for l in lines if l.lower().lstrip("*# ").startswith(last_line_prefix)]
        if not cand:
            return {"answer": "unreadable", "line": "", "description": body}
        line = cand[0].lower().lstrip("*# ")[len(last_line_prefix):]
        desc = body[: body.lower().find(last_line_prefix)]
    else:
        line = lines[0].lower() if lines else ""
        desc = "\n".join(lines[1:])
    line = line.strip().strip("*.:;,!# ")
    words = re.findall(r"[a-z]+", line)
    hits = {mapping[w] for w in words[:6] if w in mapping}
    first = next((mapping[w] for w in words[:1] if w in mapping), None)
    if first is None:
        ans = "unreadable" if not hits else ("ambiguous" if len(hits) > 1 else hits.pop())
    else:
        ans = "ambiguous" if len(hits) > 1 else first
    return {"answer": ans, "line": line[:80], "description": desc}


def asserts_emphysema(text: str) -> bool:
    return any(re.search(r"emphysem", s, re.I) and not re.search(NEG, s, re.I) and not re.search(r"subcutaneous|mediastinal", s, re.I)
               for s in sentences(text))


def denies_emphysema(text: str) -> bool:
    return bool(re.search(r"\bno (evidence of |signs? of |definite |significant )?emphysem|without emphysem|free of emphysem|"
                          r"emphysema is (not|absent)|negative for emphysem", text, re.I))


def denies_low_attenuation(text: str) -> bool:
    return bool(re.search(r"\bno (areas? of )?(abnormal(ly)? )?low[- ]attenuation|no (abnormal )?lucen|lungs? (appear|are) (clear|normal)|"
                          r"there are no areas", text, re.I))


def describes_low_attenuation(text: str) -> bool:
    return any(re.search(r"low[- ]attenuation|lucen|hypoattenuat|emphysem|bulla|cyst", s, re.I) and not re.search(NEG, s, re.I)
               for s in sentences(text))


def medgemma_contradiction(answer: str, description: str, morphology_first: bool = False) -> str:
    if answer == "present" and (denies_emphysema(description) or (morphology_first and denies_low_attenuation(description))):
        return "present_but_text_denies"
    if answer == "absent" and (asserts_emphysema(description) or (morphology_first and describes_low_attenuation(description)
                                                                    and not denies_low_attenuation(description))):
        return "absent_but_text_asserts"
    return ""


POS_GRADES = {"trace", "mild", "moderate", "confluent", "advanced destructive"}
LOBES = {"RUL", "RML", "RLL", "LUL", "LLL"}


def lenient_fields(raw: str) -> dict:
    """Field read straight from the raw text (no JSON needed)."""
    body = raw.split("</think>")[-1]
    out = {}
    for k in ("presence", "morphology", "severity", "predominance", "limitations"):
        m = re.search(rf'"{k}"\s*:\s*"([^"]*)"', body, re.I)
        out[k] = m.group(1).strip().lower() if m else None
    for k in ("subtype", "location"):
        m = re.search(rf'"{k}"\s*:\s*\[([^\]]*)\]', body, re.I | re.S)
        out[k] = [x.strip().strip('"').strip() for x in m.group(1).split(",") if x.strip().strip('"').strip()] if m else None
    if out["location"] is not None:
        out["location"] = [x.upper() for x in out["location"]]
    if out["subtype"] is not None:
        out["subtype"] = [x.lower() for x in out["subtype"]]
    return out


LINE_KEYS = ("presence", "morphology", "subtype", "severity", "location", "predominance", "limitations")


def lines_fields(raw: str) -> dict:
    """PX08b: 'Label: value' lines. Missing label -> None. 'none' in subtype / location -> []."""
    body = raw.split("</think>")[-1]
    out = {}
    for k in LINE_KEYS:
        m = re.search(rf"^[\s*#-]*{k}\s*\**\s*:\s*\**\s*(.+?)\s*$", body, re.I | re.M)
        out[k] = m.group(1).strip().strip("*.").strip().lower() if m else None
    for k in ("subtype", "location"):
        v = out[k]
        if v is not None:
            out[k] = [] if v in ("none", "") else [x.strip().strip(".") for x in re.split(r"[,;/]| and ", v) if x.strip()]
    if out["location"] is not None:
        out["location"] = [x.upper() for x in out["location"]]
    return out


def lines_strict(f: dict) -> tuple[dict | None, str]:
    if any(f.get(k) is None for k in LINE_KEYS):
        return None, "missing labels " + ",".join(k for k in LINE_KEYS if f.get(k) is None)
    g = dict(f)
    bad = []
    if g["presence"] not in ("present", "absent", "indeterminate"):
        bad.append("presence")
    if g["severity"] not in POS_GRADES | {"none", "not applicable", "indeterminate"}:
        bad.append("severity")
    if g["predominance"] not in ("upper", "lower", "diffuse", "none", "indeterminate"):
        bad.append("predominance")
    if set(g["subtype"]) - {"centrilobular", "paraseptal", "panlobular"}:
        bad.append("subtype")
    if set(g["location"]) - LOBES:
        bad.append("location")
    g["_out_of_vocabulary"] = bad
    return g, "lines"


def strict_fields(raw: str) -> tuple[dict | None, str]:
    from lung_ct.vlm.prompting import extract_json
    obj, method, err = extract_json(raw.split("</think>")[-1])
    if not isinstance(obj, dict):
        return None, err or "not an object"
    need = {"presence", "morphology", "subtype", "severity", "location", "predominance", "limitations"}
    if need - set(obj):
        return None, f"missing keys {sorted(need - set(obj))}"
    f = {k: (obj[k].strip().lower() if isinstance(obj[k], str) else obj[k]) for k in need}
    if not isinstance(f["subtype"], list) or not isinstance(f["location"], list):
        return None, "subtype or location is not a list"
    f["subtype"] = [str(x).lower() for x in f["subtype"]]
    f["location"] = [str(x).upper() for x in f["location"]]
    bad = []
    if f["presence"] not in ("present", "absent", "indeterminate"):
        bad.append("presence")
    if f["severity"] not in POS_GRADES | {"none", "not applicable", "indeterminate"}:
        bad.append("severity")
    if f["predominance"] not in ("upper", "lower", "diffuse", "none", "indeterminate"):
        bad.append("predominance")
    if set(f["subtype"]) - {"centrilobular", "paraseptal", "panlobular"}:
        bad.append("subtype")
    if set(f["location"]) - LOBES:
        bad.append("location")
    f["_out_of_vocabulary"] = bad
    return f, method


def contradictions(f: dict) -> list[str]:
    if not f or f.get("presence") is None:
        return []
    c, p = [], f.get("presence")
    sub, loc, sev, pre = f.get("subtype") or [], f.get("location") or [], f.get("severity"), f.get("predominance")
    if p == "absent":
        if sub:
            c.append("C1")
        if sev in POS_GRADES:
            c.append("C2")
        if loc:
            c.append("C3")
        if f.get("morphology") and asserts_emphysema(f["morphology"]):
            c.append("C6")
    if p == "present":
        if sev in ("none", "not applicable"):
            c.append("C4")
        if pre == "none":
            c.append("C5")
    return c


def validate_fields(f: dict) -> tuple[dict, list[str]]:
    g, changed = dict(f), []
    if g.get("presence") == "absent":
        for k, v in (("subtype", []), ("severity", "not applicable"), ("location", []), ("predominance", "none")):
            if g.get(k) != v:
                g[k] = v
                changed.append(k)
    if g.get("presence") == "present":
        if g.get("severity") in ("none", "not applicable"):
            g["severity"] = "indeterminate"
            changed.append("severity")
        if g.get("predominance") == "none":
            g["predominance"] = "indeterminate"
            changed.append("predominance")
    return g, changed


# ------------------------------------------------------------------ PX06 slice selection (pure on arrays, tested)
def slice_stats(hu: np.ndarray, valid: np.ndarray, thresholds=(-970, -950, -930, -910)) -> dict:
    area = valid.sum(axis=(0, 1)).astype(float)
    laa = {t: np.where(area > 0, ((hu < t) & valid).sum(axis=(0, 1)) / np.maximum(area, 1), 0.0) for t in thresholds}
    return {"area": area, "laa": laa}


def candidates(area: np.ndarray, frac: float = 0.25) -> np.ndarray:
    return np.where(area >= frac * area.max())[0]


def pick_centres(score: np.ndarray, cand: np.ndarray, n: int, sep_slices: int, highest: bool = True) -> list[int]:
    """Best-scoring slices at least sep_slices apart; if fewer than n fit, the separation is halved (then 1) for the rest."""
    order = cand[np.argsort(-score[cand] if highest else score[cand], kind="stable")]
    out = []
    for sep in dict.fromkeys((sep_slices, max(1, sep_slices // 2), 1)):
        for k in order:
            if len(out) == n:
                return out
            if int(k) not in out and all(abs(int(k) - j) >= sep for j in out):
                out.append(int(k))
    return out


def with_neighbours(centres: list[int], step: int, nmax: int) -> list[int]:
    out = []
    for k in centres:
        out.append(k)
        for nb in (k + step, k - step, k + 1, k - 1):
            if 0 <= nb < nmax and nb not in out and nb not in centres:
                out.append(nb)
                break
    return sorted(set(out))


def uniform(cand: np.ndarray, n: int) -> list[int]:
    lo, hi = int(cand.min()), int(cand.max())
    return sorted({int(round(lo + i * (hi - lo) / (n - 1))) for i in range(n)})


def block_scores(hu: np.ndarray, valid: np.ndarray, cand: np.ndarray, px_mm: tuple, block_mm: float = 10.0, edge_mm: float = 10.0) -> np.ndarray:
    from scipy import ndimage
    by, bx = max(1, int(round(block_mm / px_mm[0]))), max(1, int(round(block_mm / px_mm[1])))
    rows = []
    for k in cand:
        v, h = valid[:, :, k], hu[:, :, k]
        if not v.any():
            continue
        dist = ndimage.distance_transform_edt(v, sampling=px_mm)
        for y in range(0, v.shape[0] - by + 1, by):
            for x in range(0, v.shape[1] - bx + 1, bx):
                m = v[y:y + by, x:x + bx]
                if m.mean() < 0.5:
                    continue
                vals = h[y:y + by, x:x + bx][m]
                sub = bool(dist[y + by // 2, x + bx // 2] < edge_mm) if m[by // 2, bx // 2] else True
                rows.append((k, float(vals.mean()), float(vals.std()), sub))
    score = np.zeros(hu.shape[2])
    if not rows:
        return score
    arr = np.array([(r[1], r[2]) for r in rows])
    lo_mean, hi_sd = np.percentile(arr[:, 0], 5), np.percentile(arr[:, 1], 95)
    for k, mu, sd, sub in rows:
        if mu < lo_mean or sd > hi_sd:
            score[k] += 2 if sub else 1
    return score


def select_all(hu: np.ndarray, valid: np.ndarray, dz_mm: float, px_mm: tuple, cfg: dict) -> tuple[dict, dict]:
    st = slice_stats(hu, valid)
    cand = candidates(st["area"])
    n = cfg["images_per_input"]
    sep = max(1, int(round(cfg["centre_min_separation_mm"] / dz_mm)))
    step = max(1, int(round(cfg["neighbour_mm"] / dz_mm)))
    nz = hu.shape[2]
    laa950 = st["laa"][-950]
    ranks = []
    for t in (-970, -950, -930, -910):
        s = st["laa"][t][cand]
        r = np.zeros(nz)
        r[cand] = (np.argsort(np.argsort(s, kind="stable"), kind="stable") + 1) / len(s)
        ranks.append(r)
    multi = np.mean(ranks, axis=0)
    s4 = block_scores(hu, valid, cand, px_mm)
    half = n // 2
    sel = {"S1": uniform(cand, n),
           "S2": with_neighbours(pick_centres(laa950, cand, half, sep), step, nz),
           "S3": with_neighbours(pick_centres(multi, cand, half, sep), step, nz),
           "S4": with_neighbours(pick_centres(s4, cand, half, sep), step, nz),
           "S2n": with_neighbours(pick_centres(laa950, cand, half, sep, highest=False), step, nz)}
    near = max(1, int(round(5.0 / dz_mm)))
    s5 = []
    for src, k in ((uniform(cand, 6), 6), (pick_centres(laa950, cand, 3 * n, sep), 5), (pick_centres(s4, cand, 3 * n, sep), 5)):
        got = 0
        for j in src:
            if got == k:
                break
            if all(abs(j - i) >= near for i in s5):
                s5.append(j)
                got += 1
    sel["S5"] = sorted(s5)
    topped = {}
    for k, v in sel.items():           # equal image counts: top up from uniform positions if a strategy came short
        v = list(v)[:n]
        topped[k] = n - len(v)                 # strategy picks first; never trimmed by a top-up
        if len(v) < n:
            extra = [j for j in uniform(cand, 3 * n) if j not in v]
            v = v + extra[: n - len(v)]
        sel[k] = sorted(v)
    info = {"candidate_range": [int(cand.min()), int(cand.max())], "n_candidates": int(len(cand)), "dz_mm": dz_mm, "topped_up_from_uniform": topped,
            "whole_lung_laa950_pct": round(100 * float(((hu < -950) & valid).sum()) / max(1, int(valid.sum())), 3),
            "slice_laa950_pct": {int(k): round(100 * float(laa950[k]), 3) for k in sorted({j for v in sel.values() for j in v})},
            "s4_score": {int(k): float(s4[k]) for k in sorted({j for v in sel.values() for j in v})}}
    return sel, info


# ------------------------------------------------------------------ model helpers
def load_qc(qc_run: Path) -> dict:
    m = json.loads(((qc_run if qc_run.is_absolute() else ROOT / qc_run) / "run_manifest.json").read_text(encoding="utf-8"))
    return {c["case_id"]: c for c in m["cases"]}


def ct_path(q: dict) -> Path:
    if not q or not (q.get("laterality") or {}).get("verified") or not q["ct"].get("hu_valid"):
        raise RuntimeError("not in the QC run, or HU / laterality not verified: not processed")
    p = Path(q["ct"]["file"])
    return p if p.is_absolute() else ROOT / p


def new_run(test: str, model: str, a, cfg_all: dict) -> tuple[Path, dict]:
    import torch
    run = ROOT / "runs" / f"{test}_{model}_dev_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run.mkdir(parents=True)
    man = {"run_id": run.name, "test": test, "plan": cfg_all["plans"][test], "config": str(CFG.relative_to(ROOT)), "config_sha256": sha(CFG),
           "reader_version": READER_VERSION, "command": " ".join(sys.argv), "started_utc": datetime.now(timezone.utc).isoformat(),
           "qc_run": str(a.qc_run), "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
           "gpu": torch.cuda.get_device_name(0), "inputs_given": "CT only (plus PX06 controls B-D: measurement overlay / numbers, as planned)",
           "cases": [], "failed": []}
    return run, man


class MedGemma:
    def __init__(self):
        import run_medgemma as M
        self.mcfg = json.loads((ROOT / "configs/medgemma_ct_v1.json").read_text(encoding="utf-8"))
        self.processor, self.model, self.info = M.load_model(self.mcfg["model"])

    def ask(self, images, labels, instruction: str, query: str, mnt: int) -> tuple[str, dict]:
        import torch
        from lung_ct.vlm.prompting import build_messages
        msgs = build_messages(images, labels, {"instruction": instruction, "query": "\n\n" + query})
        inp = self.processor.apply_chat_template(msgs, add_generation_prompt=True, continue_final_message=False, return_tensors="pt",
                                                 tokenize=True, return_dict=True)
        n_in = int(inp["input_ids"].shape[1])
        torch.cuda.reset_peak_memory_stats()
        t0 = time.time()
        with torch.inference_mode():
            out = self.model.generate(**inp.to(self.model.device, dtype=torch.bfloat16), do_sample=False, max_new_tokens=mnt)
        new = out[0, n_in:]
        raw = self.processor.decode(new, skip_special_tokens=True)
        eos = self.model.generation_config.eos_token_id
        eos = set(eos if isinstance(eos, (list, tuple)) else [eos])
        return raw, {"input_tokens": n_in, "output_tokens": int(len(new)), "max_new_tokens": mnt,
                     "truncated": bool(len(new) >= mnt and int(new[-1]) not in eos), "seconds": round(time.time() - t0, 1),
                     "peak_gpu_mb": round(torch.cuda.max_memory_allocated() / 2**20)}


def save(cdir: Path, key: str, raw: str, rec: dict):
    (cdir / f"{key}_raw.txt").write_text(raw, encoding="utf-8")          # before any reading
    (cdir / f"{key}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")


def finish(run: Path, man: dict, rows: list[dict]):
    if rows:
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with open(run / "answers.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            w.writerows(rows)
    man["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (run / "run_manifest.json").write_text(json.dumps(man, indent=1, default=str), encoding="utf-8")
    print(f"-> {run.relative_to(ROOT)}  answers {len(rows)}  failed {len(man['failed'])}")


# ------------------------------------------------------------------ PX07
def cmd_px07(a, cfg_all):
    import nibabel as nib
    from PIL import Image
    from lung_ct.vlm.ct_representation import build_representation
    cfg = cfg_all["PX07"]
    qc = load_qc(a.qc_run)
    run, man = new_run("PX07", "medgemma", a, cfg_all)
    mg = MedGemma()
    man["model_info"] = mg.info
    rows = []
    for cid in a.cases or cfg_all["dev12"]:
        cdir = run / cid
        cdir.mkdir()
        crec = {"case": cid}
        try:
            ctp = ct_path(qc.get(cid))
            crec["ct_sha256"] = sha(ctp)
            rep = build_representation(nib.load(str(ctp)), mg.mcfg["representation"])
            images = [Image.open(io.BytesIO(b)).convert("RGB") for b in rep.images]
            labels = [s["label"] for s in rep.slices]
            black = [Image.new("RGB", im.size, (0, 0, 0)) for im in images]
            crec["coverage"] = rep.info
            jobs = [(p, "real") for p in cfg["prompts"]] + [(p, "black") for p in cfg["prompts"] if p["id"] in cfg["image_blind_controls"]["prompts"]]
            for p, imgs in jobs:
                key = p["id"] if imgs == "real" else f"{p['id']}_BLACK"
                raw, call = mg.ask(images if imgs == "real" else black, labels, cfg["instruction"], p["text"], p["max_new_tokens"])
                rd = first_word_answer(raw, p["first_line"], p.get("last_line_prefix")) if p.get("first_line") else {"answer": "", "line": "", "description": raw}
                con = medgemma_contradiction(rd["answer"], rd["description"], p["id"] == "MF") if p.get("first_line") else ""
                save(cdir, key, raw, {"prompt": p, "images": imgs, "call": call, "reading": {k: v for k, v in rd.items() if k != "description"} | {"contradiction": con}})
                rows.append({"case": cid, "prompt": p["id"], "images": imgs, "answer": rd["answer"], "first_line": rd["line"], "contradiction": con,
                             "mentions_emphysema": int(bool(re.search("emphysem", raw, re.I))), "asserts_emphysema": int(asserts_emphysema(raw)),
                             **{k: call[k] for k in ("output_tokens", "truncated", "seconds", "peak_gpu_mb")}})
                print(f"[{cid}] {key} {call['seconds']} s -> {rd['answer']} {con}", flush=True)
        except Exception as e:  # reported, never dropped
            man["failed"].append({"case": cid, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2000:]})
            print(f"[{cid}] FAILED {e}", flush=True)
        man["cases"].append(crec)
    finish(run, man, rows)
    return 0 if not man["failed"] else 1


# ------------------------------------------------------------------ PX08
def cmd_px08(a, cfg_all):
    import run_nvreason as N
    variant = getattr(a, "variant", None)
    if variant == "b":
        cfg = json.loads((ROOT / "configs/emphysema_lvlm_px08b_v1.json").read_text(encoding="utf-8"))
        cfg_all = dict(cfg_all, plans=dict(cfg_all["plans"], PX08b=cfg["plan"]))
    else:
        cfg = cfg_all["PX08"]
    qc = load_qc(a.qc_run)
    run, man = new_run("PX08b" if variant == "b" else "PX08", "nvreason", a, cfg_all)
    if variant == "b":
        man.update(config="configs/emphysema_lvlm_px08b_v1.json", config_sha256=sha(ROOT / "configs/emphysema_lvlm_px08b_v1.json"))
    mcfg = json.loads((ROOT / "configs/nvreason_ct_v1.json").read_text(encoding="utf-8"))
    local = N.snapshot_dir(mcfg["model"])
    processor = N.load_processor(local)
    model, info = N.load_model(mcfg["model"], local)
    man["model_info"] = info
    rows = []
    for cid in a.cases or (cfg_all["dev12"] + cfg_all["recon30"]):
        cdir = run / cid
        cdir.mkdir()
        try:
            ctp = ct_path(qc.get(cid))
            asker = N.Asker(processor, model, ctp, mcfg["representation"]["anatomy_region"], False)
            t0 = time.time()
            r = asker.ask(cfg["prompt"], cfg["enable_thinking"], cfg["max_new_tokens"])
            raw = r["raw"]
            call = {k: r[k] for k in ("input_tokens", "image_tokens", "output_tokens", "truncated")} | {"seconds": round(time.time() - t0, 1)}
            (cdir / ("PX08b_raw.txt" if variant == "b" else "PX08_raw.txt")).write_text(raw, encoding="utf-8")       # before any reading
            if variant == "b":
                lf = lines_fields(raw)
                sf, how = lines_strict(lf)
            else:
                lf = lenient_fields(raw)
                sf, how = strict_fields(raw)
            vf, changed = validate_fields(sf) if sf else (None, [])
            rec = {"call": call, "ct_sha256": sha(ctp), "lenient": lf, "strict": sf, "strict_method_or_error": how,
                   "validated": vf, "validation_changed": changed,
                   "contradictions": {"raw": contradictions(lf), "parsed": contradictions(sf) if sf else None, "post_validation": contradictions(vf) if vf else None}}
            (cdir / ("PX08b.json" if variant == "b" else "PX08.json")).write_text(json.dumps(rec, indent=1), encoding="utf-8")
            rows.append({"case": cid, "parsed": int(sf is not None), "parse_note": how, "out_of_vocabulary": ";".join((sf or {}).get("_out_of_vocabulary", [])),
                         "presence_raw": lf.get("presence"), "severity_raw": lf.get("severity"), "subtype_raw": ";".join(lf.get("subtype") or []),
                         "location_raw": ";".join(lf.get("location") or []), "predominance_raw": lf.get("predominance"),
                         "contr_raw": ";".join(rec["contradictions"]["raw"]), "contr_parsed": ";".join(rec["contradictions"]["parsed"] or []) if sf else "n/a",
                         "contr_post": ";".join(rec["contradictions"]["post_validation"] or []) if vf else "n/a", "validation_changed": ";".join(changed),
                         **{k: call[k] for k in ("output_tokens", "truncated", "seconds")}})
            print(f"[{cid}] {call['seconds']} s presence={lf.get('presence')} sev={lf.get('severity')} contr={rec['contradictions']['raw']}", flush=True)
        except Exception as e:  # reported, never dropped
            man["failed"].append({"case": cid, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2000:]})
            print(f"[{cid}] FAILED {e}", flush=True)
        man["cases"].append({"case": cid})
    finish(run, man, rows)
    return 0 if not man["failed"] else 1


# ------------------------------------------------------------------ PX06
def lung_masks(cid: str, ref_img):
    """Valid lung on the CT grid: lobe union eroded 1 voxel minus dilated airway (full mode) or trachea (calib400 fast mode)."""
    import nibabel as nib
    from scipy import ndimage
    full = ROOT / "data" / "derived" / cid / "segmentation"
    fast = (CTRATE_DATASETS / "calib400/derived") / cid
    lobes = ["lung_upper_lobe_right", "lung_middle_lobe_right", "lung_lower_lobe_right", "lung_upper_lobe_left", "lung_lower_lobe_left"]
    if (full / "total" / f"{lobes[0]}.nii.gz").exists():
        base, mode, aw = full / "total", "full mode (local); airway = lung_vessels/lung_airways", full / "lung_vessels" / "lung_airways.nii.gz"
    elif (fast / "total" / f"{lobes[0]}.nii.gz").exists():
        base, mode, aw = fast / "total", "fast mode (calib400, 3 mm); airway = trachea only", fast / "total" / "trachea.nii.gz"
    else:
        raise RuntimeError("no lobe masks found")
    masks = []
    for n in lobes + ["_aw"]:
        p = aw if n == "_aw" else base / f"{n}.nii.gz"
        if not p.exists():
            masks.append(None)
            continue
        m = nib.load(str(p))
        if m.shape != ref_img.shape or not np.allclose(m.affine, ref_img.affine, atol=1e-3):
            raise RuntimeError(f"mask {p.name} is not on the CT grid")
        masks.append(np.asanyarray(m.dataobj) > 0)
    lung = np.any([m for m in masks[:5] if m is not None], axis=0)
    valid = ndimage.binary_erosion(lung, iterations=1)
    if masks[5] is not None and masks[5].any():
        valid &= ~ndimage.binary_dilation(masks[5], iterations=1)
    return valid, mode


def cmd_px06_prep(a, cfg_all):
    """Core env (CPU): valid-lung masks and slice selections for PX06, saved before any model call."""
    import nibabel as nib
    from lung_ct.vlm.ct_representation import reorient_for_display
    cfg = cfg_all["PX06"]
    qc = load_qc(a.qc_run)
    out = ROOT / "runs" / f"PX06_prep_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    man = {"run_id": out.name, "config_sha256": sha(CFG), "command": " ".join(sys.argv), "started_utc": datetime.now(timezone.utc).isoformat(), "cases": [], "failed": []}
    for cid in a.cases or cfg_all["dev12"]:
        try:
            ctp = ct_path(qc.get(cid))
            img = nib.load(str(ctp))
            valid_src, mode = lung_masks(cid, img)
            disp = reorient_for_display(img)
            hu = disp.get_fdata(dtype=np.float32)
            valid = np.asanyarray(reorient_for_display(nib.Nifti1Image(valid_src.astype(np.uint8), img.affine)).dataobj) > 0
            spc = np.sqrt((disp.affine[:3, :3] ** 2).sum(axis=0))
            sel, info = select_all(hu, valid, float(spc[2]), (float(spc[0]), float(spc[1])), cfg)
            (out / cid).mkdir()
            np.savez_compressed(out / cid / "valid_display.npz", bits=np.packbits(valid.ravel()), shape=np.array(valid.shape))
            (out / cid / "selection.json").write_text(json.dumps({"ct_sha256": sha(ctp), "mask_mode": mode, "selection": sel, **info}, indent=1), encoding="utf-8")
            man["cases"].append({"case": cid, "mask_mode": mode, "whole_lung_laa950_pct": info["whole_lung_laa950_pct"], "topped_up": info["topped_up_from_uniform"]})
            print(f"[{cid}] {mode}; LAA-950 {info['whole_lung_laa950_pct']} %", flush=True)
        except Exception as e:  # reported, never dropped
            man["failed"].append({"case": cid, "error": f"{type(e).__name__}: {e}"})
            print(f"[{cid}] FAILED {e}", flush=True)
    man["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (out / "run_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)}")
    return 0 if not man["failed"] else 1


def cmd_px06(a, cfg_all):
    import nibabel as nib
    from PIL import Image
    from lung_ct.vlm.ct_representation import reorient_for_display, window_rgb, encode_image, assess_hu
    cfg = cfg_all["PX06"]
    qc = load_qc(a.qc_run)
    run, man = new_run("PX06", "medgemma", a, cfg_all)
    mg = MedGemma()
    man["model_info"] = mg.info
    rep = mg.mcfg["representation"]
    windows = [tuple(w) for w in rep["rgb_windows_hu"]]
    rows = []
    for cid in a.cases or cfg_all["dev12"]:
        cdir = run / cid
        cdir.mkdir()
        crec = {"case": cid}
        try:
            ctp = ct_path(qc.get(cid))
            img = nib.load(str(ctp))
            crec["ct_sha256"] = sha(ctp)
            disp = reorient_for_display(img)
            hu = disp.get_fdata(dtype=np.float32)
            ok, why = assess_hu(hu)
            if not ok:
                raise RuntimeError(f"not HU: {why}")
            pdir = a.prep / cid                       # made by px06-prep in the core env (scipy lives there, not in vlm)
            prep = json.loads((pdir / "selection.json").read_text(encoding="utf-8"))
            if prep["ct_sha256"] != crec["ct_sha256"]:
                raise RuntimeError("prep was made from another CT file")
            z = np.load(pdir / "valid_display.npz")
            valid = np.unpackbits(z["bits"])[: int(np.prod(z["shape"]))].reshape(tuple(z["shape"])).astype(bool)
            if valid.shape != hu.shape:
                raise RuntimeError("prep mask shape differs from the display volume")
            sel, mode = prep["selection"], prep["mask_mode"]
            info = {k: v for k, v in prep.items() if k not in ("selection", "mask_mode", "ct_sha256")}
            info["slice_laa950_pct"] = {int(k): v for k, v in info["slice_laa950_pct"].items()}
            crec.update(mask_mode=mode, selection=sel, selection_info=info, prep=str(pdir))
            (cdir / "selection.json").write_text(json.dumps({"mask_mode": mode, "selection": sel, **info}, indent=1), encoding="utf-8")   # before any model call
            for cond in cfg["conditions"]:
                strat, ctrl = cond[:-1], cond[-1]
                idx = sel[strat]
                ims = []
                for k in idx:
                    rgb = window_rgb(hu[:, :, k], windows).astype(np.float32)
                    if ctrl in "BD":
                        m = (hu[:, :, k] < -950) & valid[:, :, k]
                        rgb[m] = 0.4 * rgb[m] + 0.6 * np.array([255, 0, 0], np.float32)
                    ims.append(Image.open(io.BytesIO(encode_image(rgb.astype(np.uint8), rep["image_format"], rep.get("jpeg_quality", 75)))).convert("RGB"))
                labels = [rep["slice_label_template"].format(n=i + 1) for i in range(len(idx))]
                instr = cfg["instruction"] + (cfg["overlay_sentence"] if ctrl in "BD" else "")
                nums = ""
                if ctrl in "CD":
                    per = "; ".join(f"{labels[i]} {info['slice_laa950_pct'][k]:g} %" for i, k in enumerate(idx))
                    nums = f"\n\nAutomatic measurements (not a diagnosis): whole-lung LAA-950 {info['whole_lung_laa950_pct']:g} %; per image: {per}."
                for p in cfg["prompts"]:
                    raw, call = mg.ask(ims, labels, instr, p["text"] + nums, p["max_new_tokens"])
                    rd = first_word_answer(raw, p["first_line"]) if p.get("first_line") else {"answer": "", "line": "", "description": raw}
                    con = medgemma_contradiction(rd["answer"], rd["description"]) if p.get("first_line") else ""
                    none = bool(re.match(r"\W*none\b", raw.strip(), re.I)) if p["id"] == "Q2" else ""
                    save(cdir, f"{cond}_{p['id']}", raw, {"condition": cond, "slices_display_index": idx, "prompt": p, "numbers_text": nums,
                                                         "call": call, "reading": {k: v for k, v in rd.items() if k != "description"} | {"contradiction": con}})
                    rows.append({"case": cid, "condition": cond, "strategy": strat, "control": ctrl, "prompt": p["id"], "answer": rd["answer"],
                                 "first_line": rd["line"], "contradiction": con, "q2_none": none,
                                 "images_cited": ";".join(sorted(set(re.findall(r"SLICE (\d+)", raw, re.I)), key=int)),
                                 "z_range": f"{min(idx)}-{max(idx)}", **{k: call[k] for k in ("output_tokens", "truncated", "seconds")}})
                    print(f"[{cid}] {cond} {p['id']} {call['seconds']} s -> {rd['answer'] or ('None' if none else 'text')}", flush=True)
        except Exception as e:  # reported, never dropped
            man["failed"].append({"case": cid, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2000:]})
            print(f"[{cid}] FAILED {e}", flush=True)
        man["cases"].append(crec)
    man["not_run"] = {"S6": "no physician-marked regions yet"}
    finish(run, man, rows)
    return 0 if not man["failed"] else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("px07", "px08", "px06", "px06-prep"):
        p = sp.add_parser(c)
        p.add_argument("--qc-run", required=True, type=Path)
        p.add_argument("--cases", nargs="*", default=None)
        if c == "px06":
            p.add_argument("--prep", required=True, type=Path, help="PX06_prep run folder (core env)")
        if c == "px08":
            p.add_argument("--variant", choices=["b"], default=None, help="b = labelled-line prompt (PX08b)")
        if c in ("px06", "px06-prep", "px07"):
            p.add_argument("--experimental", action="store_true", help="MedGemma emphysema: EXPERIMENTAL - NOT SUPPORTED FOR ACTIVE ASSESSMENT")
    a = ap.parse_args()
    if a.cmd in ("px06", "px06-prep", "px07"):
        sys.path.insert(0, str(ROOT / "src"))
        from lung_ct.emphysema.active import require_supported
        require_supported(f"MedGemma emphysema experiment {a.cmd}", a.experimental)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cfg_all = real(json.loads(CFG.read_text(encoding="utf-8")))
    return {"px07": cmd_px07, "px08": cmd_px08, "px06": cmd_px06, "px06-prep": cmd_px06_prep}[a.cmd](a, cfg_all)


if __name__ == "__main__":
    sys.exit(main())
