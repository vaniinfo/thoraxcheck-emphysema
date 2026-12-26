"""Browser tests of the v1.16 changes (headless Edge, docs/parenchyma/62 section 5). Technical checks, not a usability test.
Expected values are recomputed here from the page's decoded voxels and the run JSON, not taken from the page code.

Usage: .venv/Scripts/python.exe scripts/test_parenchyma_v116.py --page <v1.16 page> [--v115 <v1.15 page of the same scan>] [--port 9971] [--out DIR]"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
LOBES = ["RUL", "RML", "RLL", "LUL", "LLL"]
GROUPS = {"lung": LOBES, "right": LOBES[:3], "left": LOBES[3:], "upper": ["RUL", "LUL"], "lower": ["RLL", "LLL"], **{k: [k] for k in LOBES}}
BITS = {"A": 0, "B": 7, "C": 2 | 8 | 16 | 32 | 64, "D": 127}
FORBIDDEN = re.compile(r"\b(normal|abnormal|positive|negative)\b|emphysema\s+(is\s+)?(present|absent)", re.I)
TXT = {"<=": "at or below −950 HU", "<": "below −950 HU"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", type=Path, required=True)
    ap.add_argument("--v115", type=Path)
    ap.add_argument("--run", type=Path, default=ROOT / "runs/PQ2_parenchyma_existing_masks_20261225_074000")
    ap.add_argument("--port", type=int, default=9971)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from parenchyma_viewer_quality import PV_READY, decode_page, open_page, wait
    data, hu, lab, _ = decode_page(a.page.resolve())
    rec = json.loads((a.run / "cases" / f"{data['code']}.json").read_text(encoding="utf-8"))
    crit, checks = json.loads((ROOT / "configs/research_criterion_v1.json").read_text(encoding="utf-8")), []

    def ok(name, cond, detail=None):
        checks.append({"check": name, "pass": bool(cond), "detail": None if cond else str(detail)[:600]})
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {str(detail)[:400]}"), flush=True)
    vml, lobe, low = rec["voxel_ml"], lab >> 7, {"<=": hu <= -950, "<": hu < -950}
    exp = {}
    for m, bits in BITS.items():
        keep = (lobe > 0) & ((lab & bits) == 0)
        n = np.bincount(lobe[keep], minlength=6)
        k = {r: np.bincount(lobe[keep & low[r]], minlength=6) for r in low}
        for g, ls in GROUPS.items():
            j = [LOBES.index(x) + 1 for x in ls]
            exp[m, g] = {"n": int(n[j].sum()), **{r: int(k[r][j].sum()) for r in low}}
    kernel, soft = rec["meta"]["kernel_class"], rec["meta"]["kernel_class"] == "soft"
    b = open_page(a.page.resolve(), a.port, 1920, 1080, 1.0)
    try:
        c = b.c
        wait(c, PV_READY)
        ok("page opens as v1.16, default counting rule from the configuration", c.js("[window.__pv.ready, window.__pv.version, window.__pv.rule()]") == [True, "v1.16", crit["voxel_rule"]])
        ok("run counts = decoded page voxels", all(exp[m, "lung"]["n"] == rec["methods"][m]["lung"]["voxels"] and exp[m, "lung"]["<"] == rec["methods"][m]["lung"]["n_below_950"] for m in BITS))
        c.js("window.__pv.setSlab(0, true); window.__pv.setOverlay('below950', true)")
        cen = [int(x) for x in np.argwhere(lobe > 0).mean(0)]
        nx, ny, nz = hu.shape
        sp = data["spacing_mm"]
        for r in ("<", "<="):                                                     # real change event on the selector
            c.js(f"(() => {{ const s = document.getElementById('rsel'); s.value = {json.dumps(r)}; s.dispatchEvent(new Event('change')); }})()")
            for m in BITS:
                c.js(f"window.__pv.setMethod('{m}')")
                e = exp[m, "lung"]
                head = c.js("document.getElementById('headline').textContent")
                pct, ml = 100 * e[r] / e["n"], e[r] * vml
                num = float(re.search(r"\)([\d.]+) %", head).group(1))
                vol = float(re.search(r"HU\)([\d,]+) mL", head[head.index("Low-attenuation"):]).group(1).replace(",", ""))
                other = "below −950 HU" in head.replace("at or below −950 HU", "")
                ok(f"{r} {m}: headline label, percentage and volume", TXT[r] in head and (other if r == "<" else not other) and abs(num - pct) <= 0.00501 + 5e-4 and abs(vol - ml) <= 0.51, [head, pct, ml])
                rows = json.loads(c.js("JSON.stringify([...document.querySelectorAll('#mtab tr[data-r]')].map(t => [t.dataset.r, ...[...t.children].map(x => x.textContent)]))"))
                bad = [q for q in rows if abs(float(q[3]) - 100 * exp[m, q[0]][r] / exp[m, q[0]]["n"]) > 0.0056 or abs(float(q[4]) - exp[m, q[0]][r] * vml) > 0.51]
                ok(f"{r} {m}: ten regions follow the rule", len(rows) == 10 and not bad, bad)
                keep = (lobe[:, :, cen[2]] > 0) & ((lab[:, :, cen[2]] & BITS[m]) == 0)
                want = int((keep & low[r][:, :, cen[2]]).sum())
                ok(f"{r} {m}: overlay voxels on a native slice", c.js(f"window.__pv.countSlice('ax', {cen[2]}, 'below950')") == want, want)
                c.js(f"window.__pv.setSlice('ax', {cen[2]})")
                al = np.frombuffer(base64.b64decode(c.js("window.__pv.ovAlphaB64('ax')")), np.uint8)
                ok(f"{r} {m}: painted overlay pixels", int((al > 0).sum()) == want, [int((al > 0).sum()), want])
                txt, cmp_ = c.js("document.getElementById('crit').textContent"), c.js("document.getElementById('cmp').textContent")
                up = 100 * e[r] >= 5 * e["n"]
                if soft:
                    word = "at or above the proposed research criterion" if up else "below the proposed research criterion"
                    ok(f"{r} {m}: criterion from counts, rule in words", word in txt and TXT[r] in txt and f"{e[r]:,} of {e['n']:,}" in txt and ("not the published" in txt) == (r == "<")
                       and ("not been validated for this refined region" in txt) == (m != "A"), txt)
                else:
                    ok(f"{r} {m}: criterion hidden for a {kernel} kernel, values stay", "not applied" in txt and kernel in txt and "at or above the" not in txt and "below the proposed" not in txt and cmp_.count("not applied") == 4 and num > 0, [txt, cmp_])
                rows = list(csv.reader(io.StringIO(c.js("window.__pv.csvText()"))))
                g = {(q[1], q[3], q[4]): q[5] for q in rows if q[0] == "region"}
                asc = TXT[r].replace("−", "-")
                bad = [x for (mm, reg), v in exp.items() for x in [g.get((mm, data["regions"]["name"][reg], f"Voxels, selected rule ({asc})"))] if x is None or int(x) != v[r]]
                bad += [x for (mm, reg), v in exp.items() for x in [g.get((mm, data["regions"]["name"][reg], f"LAA-950, selected rule ({asc})"))] if x is None or abs(float(x) - 100 * v[r] / v["n"]) > 0.000501]
                res = {q[1]: q[5] for q in rows if q[4] == "research_criterion_result"}
                want_res = {mm: ("not applied" if not soft else "at or above" if 100 * exp[mm, "lung"][r] >= 5 * exp[mm, "lung"]["n"] else "below") for mm in BITS}
                ok(f"{r} {m}: CSV follows the rule and carries rule, criterion id and hash", not bad and res == want_res and any(q[4].startswith("counting_rule") and q[5] == f"HU {r} -950" for q in rows)
                   and any(crit["id"] in q for q in rows) and any(data["criterion_sha256"] in q[7] for q in rows), [bad[:3], res, want_res])
            c.js("window.__pv.setMethod('A'); window.__pv.setLayout(1)")
            fc, fr, rad = nx - 1 - cen[0] + 0.5 + 60, ny - 1 - cen[1] + 0.5, 25.0
            z = c.js(f"JSON.stringify(window.__pv.roiSet('ax', {cen[2]}, {fc}, {fr}, {rad}))")
            z = json.loads(z)
            I, J = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
            sel = ((nx - 1 - I + 0.5 - fc) * sp[0]) ** 2 + ((ny - 1 - J + 0.5 - fr) * sp[1]) ** 2 <= rad ** 2
            sl = hu[:, :, cen[2]]
            v = sl[sel & (sl >= -1500)]
            w = int((v <= -950).sum() if r == "<=" else (v < -950).sum())
            ok(f"{r}: ROI share and label follow the rule", z["all_valid"]["n"] == v.size and z["all_valid"]["n_low950"] == w and ("At or below −950" in c.js("window.__pv.roiBoxText()")) == (r == "<="), [z["all_valid"], v.size, w])
            c.js("window.__pv.setRule(" + json.dumps("<" if r == "<=" else "<=") + ")")
            z2 = c.js("window.__pv.roiStats().all_valid.n_low950")
            ok(f"{r}: an open ROI is recomputed when the rule changes", z2 == int((v < -950).sum() if r == "<=" else (v <= -950).sum()), z2)
            c.js("window.__pv.roiClear(); window.__pv.roiMode(false)")
        ok("exact boundary: 5 % is at or above, one voxel fewer is below, 4.9996 % is below",
           c.js("[window.__pv.critCompare(50000,1000000), window.__pv.critCompare(49999,1000000), window.__pv.critCompare(499960,10000000)]") == [True, False, False])
        vis = c.js("document.querySelectorAll('details').forEach(d => d.open = true), document.body.innerText")
        ok("no diagnostic label in the page text", not FORBIDDEN.search(vis), FORBIDDEN.findall(vis))
        ok("15 % appears only in the information panel", "15 %" not in re.sub(r"It was 15 % until 2026-12-26", "", vis), [vis[max(0, i.start() - 60):i.end() + 30] for i in re.finditer("15 %", vis)])
        ok("methods in two groups", c.js("[...document.querySelectorAll('#msel optgroup')].map(o => o.label + ':' + o.children.length).join('|')") == "Whole-lung measurement:1|Refined measurement:3")
        ok("criterion value cannot be edited on the page", c.js("document.querySelectorAll('#crit input, #crit select, #crit button').length") == 0)
        ok("page text names no scan identifier", "valid_" not in vis and "train_" not in vis)
        if a.v115:
            d0 = decode_page(a.v115.resolve())
            same = all(data["measurements"][m][r][k] == v for m, x in d0[0]["measurements"].items() for r, y in x.items() for k, v in y.items())
            ok("continuous values, histograms and voxels equal v1.15", same and data["histograms"] == d0[0]["histograms"] and np.array_equal(hu, d0[1]) and np.array_equal(lab, d0[2]))
    finally:
        b.close() if hasattr(b, "close") else None
    a.out.mkdir(parents=True, exist_ok=True)
    s = {"page": a.page.name, "passed": sum(x["pass"] for x in checks), "failed": sum(not x["pass"] for x in checks), "checks": checks}
    (a.out / f"v116_{a.page.stem}.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{s['passed']} passed, {s['failed']} failed")
    return int(s["failed"] > 0)


if __name__ == "__main__":
    sys.exit(main())
