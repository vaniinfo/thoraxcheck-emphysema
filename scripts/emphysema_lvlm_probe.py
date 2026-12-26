"""Generative-model feasibility probe for emphysema (Phase 2, test PX05; plan docs/prompt_tests/PX05_emphysema_lvlm_PLAN.md).

Image-only: the model gets the CT (in its predefined image strategy) and one prompt from configs/emphysema_lvlm_probe_v1.json;
nothing else. Every prompt is a separate conversation. Raw answers are written before any reading. Records per call: input /
image / output tokens, seconds, peak GPU memory, truncation; per scan: input volume coverage (NV-Reason-CT: share of the scan
outside its 384 mm cube; MedGemma: number of slices of the scan and the 85 sampled).

  environments/nvreason/Scripts/python.exe scripts/emphysema_lvlm_probe.py nvreason --qc-run RUN --cases ... [--prompts P0 P2 ...]
  environments/vlm/Scripts/python.exe     scripts/emphysema_lvlm_probe.py medgemma --qc-run RUN --cases ... [--prompts ...]
  (MedGemma env name as used by scripts/run_medgemma.py)
Writes runs/PX05_<model>_emphysema_<label>_<time>/<case>/<prompt>.json and answers.csv, run_manifest.json.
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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
CFG = ROOT / "configs" / "emphysema_lvlm_probe_v1.json"

KW = {"emphysema": r"emphysem", "centrilobular": r"centri-?lobular", "paraseptal": r"para-?septal", "panlobular": r"pan-?lobular",
      "bulla": r"\bbull(a|ae|ous)", "cyst": r"\bcyst", "uncertain": r"uncertain|cannot (be )?(determin|assess|exclud)|indeterminate|not (clearly )?(seen|visible|assessable)",
      "upper": r"upper", "lower": r"lower"}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# First-line reader. Frozen as px05_reader_v3 on 2026-12-21 (Phase 3 brief section 15); change only with a new version
# name, never after looking at held-out results.
#   v1 (run time): option, alone or followed by " " or ","
#   v2 (2026-12-21, syntactic): also ".", ":" or ";" after the option ("Yes. Emphysema is present ...")
#   v3 (2026-12-21): a first line that names the chosen option AND another option of the same list (e.g. "Trace: mild centrilobular
#       emphysema") is "ambiguous", not forced to either. "no" / "none" are not counted as a second option (ordinary negation words).
PARSER_VERSION = "px05_reader_v3"
_NEGATION_WORDS = {"no", "none"}


def first_line_option(first: str, options: list[str], version: str = PARSER_VERSION) -> str:
    opts = [o.lower() for o in options]
    seps = (" ", ",") if version == "px05_reader_v1" else (" ", ",", ".", ":", ";")
    hit = [o for o in opts if first == o or any(first.startswith(o + s) for s in seps)]
    if len(hit) != 1:
        return "unreadable"
    if version == "px05_reader_v3":
        rest = first[len(hit[0]):]
        others = [o for o in opts if o != hit[0] and o not in _NEGATION_WORDS and re.search(rf"\b{re.escape(o)}\b", rest)]
        if others:
            return "ambiguous"
    return hit[0]


def read_answer(p: dict, raw: str, version: str = PARSER_VERSION) -> dict:
    body = raw.split("</think>")[-1].strip()
    first = body.splitlines()[0].strip().strip("*.: ").lower() if body else ""
    out = {"parser_version": version, "keywords": {k: bool(re.search(rx, body, re.I)) for k, rx in KW.items()}}
    if p.get("first_line"):
        out["first_line_answer"] = first_line_option(first, p["first_line"], version)
        out["first_line_raw"] = first[:80]
    return out


def ct_of(qc_case: dict) -> Path:
    p = Path(qc_case["ct"]["file"])
    return p if p.is_absolute() else ROOT / p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model", choices=["nvreason", "medgemma"])
    ap.add_argument("--qc-run", required=True, type=Path, help="verified QC run (laterality verified) holding the cases")
    ap.add_argument("--cases", nargs="+", required=True)
    ap.add_argument("--prompts", nargs="*", default=None)
    ap.add_argument("--label", default="probe")
    ap.add_argument("--experimental", action="store_true", help="needed for medgemma: EXPERIMENTAL - NOT SUPPORTED FOR ACTIVE ASSESSMENT (configs/emphysema_active_pipeline_v1.json)")
    a = ap.parse_args()
    if a.model == "medgemma":
        sys.path.insert(0, str(ROOT / "src"))
        from lung_ct.emphysema.active import require_supported
        require_supported("MedGemma emphysema probe (PX05)", a.experimental)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    prompts = [p for p in cfg["prompts"] if not a.prompts or p["id"] in a.prompts]
    qcm = json.loads(((a.qc_run if a.qc_run.is_absolute() else ROOT / a.qc_run) / "run_manifest.json").read_text(encoding="utf-8"))
    qc = {c["case_id"]: c for c in qcm["cases"]}
    run = ROOT / "runs" / f"PX05_{a.model}_emphysema_{a.label}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run.mkdir(parents=True)
    import torch
    gen = cfg["generation"]
    man = {"run_id": run.name, "test": "PX05", "parser_version": PARSER_VERSION, "model": a.model, "config": str(CFG.relative_to(ROOT)), "config_sha256": sha(CFG),
           "command": " ".join(sys.argv), "started_utc": datetime.now(timezone.utc).isoformat(), "qc_run": str(a.qc_run),
           "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
           "gpu": torch.cuda.get_device_name(0), "image_strategy": cfg["image_strategies"][a.model],
           "inputs_given": "CT only (no measurement, label, report, grade or other model output)", "cases": [], "failed": []}
    if a.model == "nvreason":
        import run_nvreason as N
        mcfg = json.loads((ROOT / "configs/nvreason_ct_v1.json").read_text(encoding="utf-8"))
        local = N.snapshot_dir(mcfg["model"])
        processor = N.load_processor(local)
        model, info = N.load_model(mcfg["model"], local)
    else:
        import run_medgemma as M
        import nibabel as nib
        from PIL import Image
        from lung_ct.vlm.ct_representation import build_representation
        from lung_ct.vlm.prompting import build_messages
        mcfg = json.loads((ROOT / "configs/medgemma_ct_v1.json").read_text(encoding="utf-8"))
        processor, model, info = M.load_model(mcfg["model"])
    man["model_info"] = info
    rows = []
    for cid in a.cases:
        cdir = run / cid
        cdir.mkdir()
        crec = {"case": cid, "calls": []}
        try:
            q = qc.get(cid)
            if not q or not (q.get("laterality") or {}).get("verified") or not q["ct"].get("hu_valid"):
                raise RuntimeError("not in the QC run, or HU / laterality not verified: not processed")
            ctp = ct_of(q)
            crec["ct_sha256"] = sha(ctp)
            if a.model == "nvreason":
                geo = N.source_geometry(ctp)
                rc = mcfg["representation"]
                cube = processor.image_processor_3d.load_image(str(ctp), normalize_mode=rc["normalize_mode"], anatomy_region=rc["anatomy_region"])
                (cdir / "model_input").mkdir()
                crec["coverage"] = {**geo, "cube": N.save_cube(cube, cdir / "model_input")}
                asker = N.Asker(processor, model, ctp, mcfg["representation"]["anatomy_region"], False)
            else:
                rep = build_representation(nib.load(str(ctp)), mcfg["representation"])
                images = [Image.open(io.BytesIO(b)).convert("RGB") for b in rep.images]
                labels = [s["label"] for s in rep.slices]
                crec["coverage"] = rep.info
            for p in prompts:
                think = gen["nvreason_enable_thinking"].get(p["id"], gen["nvreason_enable_thinking"]["default"])
                mnt = gen["max_new_tokens"].get(p["id"], gen["max_new_tokens"]["default"])
                torch.cuda.reset_peak_memory_stats()
                t0 = time.time()
                if a.model == "nvreason":
                    r = asker.ask(p["text"], think if a.model == "nvreason" else False, mnt, score_yes_no=(p["id"] == "P2"))
                    raw = r["raw"]
                    call = {k: r[k] for k in ("input_tokens", "image_tokens", "output_tokens", "truncated")} | {"enable_thinking": think, "score": r.get("score")}
                else:
                    msgs = build_messages(images, labels, {"instruction": cfg["medgemma_instruction"], "query": "\n\n" + p["text"]})
                    inp = processor.apply_chat_template(msgs, add_generation_prompt=True, continue_final_message=False, return_tensors="pt",
                                                        tokenize=True, return_dict=True)
                    n_in = int(inp["input_ids"].shape[1])
                    with torch.inference_mode():
                        out = model.generate(**inp.to(model.device, dtype=torch.bfloat16), do_sample=False, max_new_tokens=mnt)
                    new = out[0, n_in:]
                    raw = processor.decode(new, skip_special_tokens=True)
                    eos = model.generation_config.eos_token_id
                    eos = set(eos if isinstance(eos, (list, tuple)) else [eos])
                    call = {"input_tokens": n_in, "output_tokens": int(len(new)), "truncated": bool(len(new) >= mnt and int(new[-1]) not in eos)}
                (cdir / f"{p['id']}_raw.txt").write_text(raw, encoding="utf-8")          # before any reading
                call.update(prompt=p["id"], seconds=round(time.time() - t0, 1), peak_gpu_mb=round(torch.cuda.max_memory_allocated() / 2**20))
                rd = read_answer(p, raw)
                (cdir / f"{p['id']}.json").write_text(json.dumps({"prompt": p, "call": call, "reading": rd}, indent=1), encoding="utf-8")
                crec["calls"].append(call)
                rows.append({"case": cid, "prompt": p["id"], "level": p["level"], "mentions_emphysema": p["mentions_emphysema"],
                             "first_line_answer": rd.get("first_line_answer", ""), "p_yes_of_yes_no": (call.get("score") or {}).get("p_yes_of_yes_no", ""),
                             **{f"kw_{k}": int(v) for k, v in rd["keywords"].items()}, "seconds": call["seconds"], "peak_gpu_mb": call["peak_gpu_mb"],
                             "output_tokens": call["output_tokens"], "truncated": call["truncated"]})
                print(f"[{cid}] {p['id']} {call['seconds']} s {rd.get('first_line_answer', '')} emph={rd['keywords']['emphysema']}", flush=True)
        except Exception as e:  # reported, never dropped
            man["failed"].append({"case": cid, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2000:]})
            print(f"[{cid}] FAILED {e}", flush=True)
        man["cases"].append(crec)
        (run / "run_manifest.json").write_text(json.dumps(man, indent=1, default=str), encoding="utf-8")
    if rows:
        with open(run / "answers.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    man["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (run / "run_manifest.json").write_text(json.dumps(man, indent=1, default=str), encoding="utf-8")
    print(f"-> {run.relative_to(ROOT)}")
    return 0 if not man["failed"] else 1


def reread(run: Path, version: str = PARSER_VERSION) -> int:
    """Re-apply the first-line reader to the saved raw text of a finished run (no model call). The answers table of every
    earlier reading is kept (answers_before_reread.csv = run-time reader v1; answers_<version>.csv per version) and each
    re-read is appended to reread_log.json with the answers that changed."""
    run = run if run.is_absolute() else ROOT / run
    old = list(csv.DictReader(open(run / "answers.csv", encoding="utf-8")))
    if not (run / "answers_before_reread.csv").exists():
        (run / "answers_before_reread.csv").write_bytes((run / "answers.csv").read_bytes())
    changed = []
    for r in old:
        jp = run / r["case"] / f"{r['prompt']}.json"
        rec = json.loads(jp.read_text(encoding="utf-8"))
        raw = (run / r["case"] / f"{r['prompt']}_raw.txt").read_text(encoding="utf-8")
        rd = read_answer(rec["prompt"], raw, version)
        if rd.get("first_line_answer", "") != r["first_line_answer"]:
            changed.append({"case": r["case"], "prompt": r["prompt"], "from": r["first_line_answer"], "to": rd.get("first_line_answer", ""),
                            "first_line": rd.get("first_line_raw", "")})
        rec.setdefault("reading_history", []).append(rec.get("reading"))
        rec["reading"] = rd
        jp.write_text(json.dumps(rec, indent=1), encoding="utf-8")
        r["first_line_answer"] = rd.get("first_line_answer", "")
        for k, v in rd["keywords"].items():
            r[f"kw_{k}"] = int(v)
    for name in ("answers.csv", f"answers_{version}.csv"):
        with open(run / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(old[0].keys()))
            w.writeheader()
            w.writerows(old)
    lp = run / "reread_log.json"
    log = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else []
    if isinstance(log, dict):          # first re-read (2026-12-21) wrote a single record; it was reader v2
        log = [dict(log, parser_version="px05_reader_v2")]
    log.append({"when_utc": datetime.now(timezone.utc).isoformat(), "parser_version": version, "changed": changed})
    lp.write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(f"re-read {len(old)} answers with {version}, {len(changed)} changed -> {lp}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) in (3, 4) and sys.argv[1] == "reread":
        sys.exit(reread(Path(sys.argv[2]), *(sys.argv[3:4])))
    sys.exit(main())
