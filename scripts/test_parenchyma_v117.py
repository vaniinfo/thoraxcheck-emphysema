"""Browser tests of viewer v1.17 (headless Edge; docs/parenchyma/73). Technical checks, not a usability test.

Synthetic pages (no patient data) with known answers for every acquisition state, and optional real pages (--pages).
Every expected number is counted here from the page's decoded voxels; the expected state is stated here, not read from the page.

Usage: .venv/Scripts/python.exe scripts/test_parenchyma_v117.py --out DIR [--pages P=state ...] [--v116-dir DIR] [--port 9981] [--no-synthetic]"""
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
from test_parenchyma_v116 import BITS, FORBIDDEN, GROUPS, LOBES, TXT  # noqa: E402

GOOD = {"kernel_group": "soft", "slice_spacing_mm": 2.5, "slice_thickness_mm": 2.5, "contrast": False, "inspiration": "adequate", "geometry_valid": True}
# name: (scenario of the voxels, changed items, known failures, expected state, words expected in the panel)
SYN = {"exact": ("exact", {}, (), "confirmed", []),
       "rounded": ("rounded", {}, (), "confirmed", []),
       "no_contrast_entry": ("exact", {"contrast": None}, (), "incomplete", ["contrast not recorded"]),
       "nothing_recorded": ("exact", dict.fromkeys(GOOD), (), "incomplete", ["contrast not recorded", "depth of inspiration not recorded", "reconstruction kernel not recorded"]),
       "contrast_given": ("exact", {"contrast": True, "inspiration": None}, (), "unsuitable", ["contrast given", "depth of inspiration not recorded"]),
       "thick_and_shallow": ("exact", {"slice_thickness_mm": 3.0004, "inspiration": "inadequate"}, (), "unsuitable", ["slice thickness above 3 mm", "inspiration not adequate"]),
       "bad_number": ("exact", {"slice_thickness_mm": -1.0}, (), "unsuitable", ["slice thickness is not a valid number"]),
       "failed_check": ("exact", {}, ("lung cut off at the first or last image",), "unsuitable", ["lung cut off"]),
       "empty_refined": ("empty_refined", {}, (), "confirmed", [])}


def volume(kind: str):
    """Known answers for method A. exact: 5 % only when the voxel at -950 counts. rounded: shown as 5.00 % but one voxel short of the line."""
    from test_parenchyma_roi import BIT, synthetic
    hu, lab, aff, sp = synthetic()
    lung = np.argwhere(lab >> 7 > 0)
    extra = len(lung) % 20 - (1 if kind == "rounded" else 0)
    for i, j, k in lung[:extra % 20]:
        lab[i, j, k] = 0
    lung = np.argwhere(lab >> 7 > 0)
    N, hu2 = len(lung), hu.copy()
    hu2[lab >> 7 > 0] = np.clip(hu[lab >> 7 > 0], -940, None)
    order = np.random.default_rng(90001).permutation(N)
    k = N // 20
    for q, (a, b, c) in enumerate(lung[order[:k]]):
        hu2[a, b, c] = -950 if (q == 0 and kind != "rounded") else -970
    if kind == "empty_refined":
        lab[lab >> 7 > 0] |= BIT["L"]
    return hu2, lab, aff, sp


def make(name: str, folder: Path) -> Path:
    import build_parenchyma_viewer as BV
    import build_parenchyma_viewer_v1_16 as B16
    import build_parenchyma_viewer_v1_17 as B17
    from lung_ct.qct import criterion as K1
    from lung_ct.qct import criterion_v2 as K
    from test_parenchyma_roi import fake_data_v115
    kind, change, failures, *_ = SYN[name]
    hu, lab, aff, sp = volume(kind)
    data, vml = fake_data_v115(hu, lab, aff, sp), float(np.prod(sp)) / 1000
    data["mode"] = "clinical"
    for m, bits in BITS.items():
        keep = (lab >> 7 > 0) & ((lab & bits) == 0)
        for g, ls in GROUPS.items():
            v = hu[keep & np.isin(lab >> 7, [LOBES.index(x) + 1 for x in ls])]
            n, lt, le = v.size, int((v < -950).sum()), int((v <= -950).sum())
            data["measurements"][m][g].update(voxels=n, n_below_950=lt, volume_ml=n * vml, lav950_ml=lt * vml, laa950=100 * lt / n if n else None, laa950_le=round(100 * le / n, 3) if n else None)
    crit = K.load_criterion(B17.CRITERION)
    B16.add_v116(data, hu, lab, {"voxel_ml": vml, "meta": {}}, K1.load_criterion(B16.CRITERION))
    B17.upgrade(data, crit, K.assess(crit, {k: [K.entry(v, "synthetic record")] for k, v in {**GOOD, **change}.items()}, failures))
    (cb, cm), (lb, lm) = (BV.encode(x.transpose(2, 1, 0), zdelta=False, shuffle=True) for x in (hu, lab))
    h = B17.finish(BV.page_html("SYN-1", "clinical", data, "@@CT@@", cm, "@@LAB@@", lm, "v1.15"))
    h = h.replace("@@CT@@", base64.b64encode(cb).decode()).replace("@@LAB@@", base64.b64encode(lb).decode())
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"synthetic_{name}.html"
    p.write_text(h, encoding="utf-8")
    return p


def check_page(page: Path, state: str, words: list, port: int, v116: Path | None = None) -> list:
    from parenchyma_viewer_quality import PV_READY, decode_page, open_page, wait
    data, hu, lab, _ = decode_page(page.resolve())
    out = []

    def ok(name, cond, detail=None):
        out.append({"check": name, "pass": bool(cond), "detail": None if cond else str(detail)[:600]})
        print(("PASS " if cond else "FAIL ") + f"{page.stem}: {name}" + ("" if cond else f"  {str(detail)[:400]}"), flush=True)
    lobe, low = lab >> 7, {"<=": hu <= -950, "<": hu < -950}
    vml = float(np.prod(data["spacing_mm"])) / 1000
    cnt = {}
    for m, bits in BITS.items():
        keep = (lobe > 0) & ((lab & bits) == 0)
        cnt[m] = {"n": int(keep.sum()), "keep": keep, **{r: int((keep & low[r]).sum()) for r in low}}
    b = open_page(page.resolve(), port, 1920, 1080, 1.0)
    try:
        c = b.c
        wait(c, PV_READY)
        ok("opens as v1.17 without page error", c.js("[window.__pv.ready, window.__pv.version, window.__pv.rule(), window.__pv.err || null]") == [True, "v1.17", "<=", None], c.js("window.__pv.err"))
        cz = int(np.argwhere(lobe > 0).mean(0)[2])
        for r in ("<=", "<"):
            c.js(f"window.__pv.setRule({json.dumps(r)}); window.__pv.setOverlay('below950', true)")
            for m, e in cnt.items():
                c.js(f"window.__pv.setMethod('{m}')")
                crit, cmp_, head = (c.js(f"document.getElementById('{i}').textContent") for i in ("crit", "cmp", "headline"))
                n = e["n"]
                want = {q: "not measurable" if not x["n"] else "not applied" if state != "confirmed" else "at or above" if 100 * x[r] >= 5 * x["n"] else "below" for q, x in cnt.items()}
                got = [t.split("|")[-1] for t in json.loads(c.js("JSON.stringify([...document.querySelectorAll('#cmp tr')].slice(1).map(t => [...t.children].map(x => x.textContent).join('|')))"))]
                ok(f"{r} {m}: result of all methods in the table", got == list(want.values()), [got, want])
                if not n:
                    ok(f"{r} {m}: no voxels, no result", "There is no result" in crit and "at or above the" not in crit and "below the proposed" not in crit, crit)
                elif state == "confirmed":
                    ok(f"{r} {m}: panel shows counts, rule and result", f"{e[r]:,} of {n:,}" in crit and TXT[r] in crit and f"{want[m]} the proposed research criterion" in crit and "does not show that the scan is suitable for clinical use" in crit, crit)
                else:
                    ok(f"{r} {m}: criterion not applied, reasons named", "not applied" in crit and all(w in crit for w in words) and (("Known problem" in crit) == (state == "unsuitable")) and "the proposed research criterion" not in crit, crit)
                ok(f"{r} {m}: mask review stated separately", "not reviewed by a person" in crit and "separate from the technical check" in crit, crit)
                if n:
                    pct = float(re.search(r"\)([\d.]+) %", head).group(1))
                    vol = float(re.search(r"HU\)([\d,]+) mL", head[head.index("Low-attenuation"):]).group(1).replace(",", ""))
                    ok(f"{r} {m}: continuous values stay visible", TXT[r] in head and abs(pct - 100 * e[r] / n) <= 0.0056 and abs(vol - e[r] * vml) <= 0.51, [head, 100 * e[r] / n])
                    ok(f"{r} {m}: histogram share", abs(c.js(f"window.__pv.lowShare('{m}', 'lung')") - 100 * e[r] / n) < 1e-9)
                ok(f"{r} {m}: overlay voxels", c.js(f"window.__pv.countSlice('ax', {cz}, 'below950')") == int((e["keep"] & low[r])[:, :, cz].sum()))
                rows = list(csv.reader(io.StringIO(c.js("window.__pv.csvText()"))))
                res = {q[1]: q[5] for q in rows if q[4] == "research_criterion_result"}
                suit = [q for q in rows if q[4] == "research_criterion_suitability"]
                info = [q for q in rows if q[0] == "acquisition" and q[4].startswith("Criterion check: ")]
                ok(f"{r} {m}: CSV result, state, item rows with sources, configuration", res == want and len(suit) == 1 and f"state: {state}" in suit[0][7] and all(w in suit[0][7] for w in words) and len(info) >= 7 and all(q[7] for q in info)
                   and any(q[4] == "mask_review" and q[5] == "not reviewed by a person" for q in rows) and any("laa950_ge_5pct_v2" in q for q in rows) and any(data["criterion_sha256"] in q[7] for q in rows), [res, want, suit, len(info)])
                nv = {q[3]: int(q[5]) for q in rows if q[0] == "region" and q[1] == m and q[4].startswith("Voxels, selected rule")}
                ok(f"{r} {m}: CSV voxel count", nv.get(data["regions"]["name"]["lung"]) == e[r], nv)
            c.js("window.__pv.setMethod('A')")
            nx, ny, _ = hu.shape
            z = json.loads(c.js(f"JSON.stringify(window.__pv.roiSet('ax', {cz}, {nx / 2}, {ny / 2}, 6))"))
            box = c.js("window.__pv.roiBoxText()")
            ok(f"{r}: ROI has a share and no criterion", z["all_valid"]["n"] > 0 and z["all_valid"]["rule"] == r and "the research criterion does not apply to an ROI" in box and not re.search("at or above the|below the proposed", box), box)
            c.js("window.__pv.roiClear(); window.__pv.roiMode(false)")
        ok("exact line in the page code; empty and impossible counts give no result",
           c.js("[[50000,1000000],[49999,1000000],[499960,10000000],[0,0],[1,0],[5,-1],[-1,10],[11,10],[NaN,10],[1.5,10]].map(x => window.__pv.critCompare(...x))") == [True, False, False] + [None] * 7)
        vis = c.js("document.querySelectorAll('details').forEach(d => d.open = true), document.body.innerText")
        ok("no diagnostic wording, no scan identifier", not FORBIDDEN.search(vis) and "valid_" not in vis and "train_" not in vis, FORBIDDEN.findall(vis))
        ok("no criterion input on the page", c.js("document.querySelectorAll('#crit input, #crit select, #crit button').length") == 0)
        ok("scan information shows the checks", all(f"Criterion check: {w}" in vis for w in ("contrast", "slice thickness", "depth of inspiration", "result")))
        if v116:
            d0 = decode_page((v116 / page.name).resolve())
            ok("measurements, histograms, CT and mask voxels equal v1.16", data["measurements"] == d0[0]["measurements"] and data["histograms"] == d0[0]["histograms"] and np.array_equal(hu, d0[1]) and np.array_equal(lab, d0[2]))
    finally:
        b.close() if hasattr(b, "close") else None
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pages", nargs="*", default=[], help="real pages as FILE=expected state")
    ap.add_argument("--v116-dir", type=Path)
    ap.add_argument("--port", type=int, default=9981)
    ap.add_argument("--no-synthetic", action="store_true")
    ap.add_argument("--only", nargs="*", choices=list(SYN), help="synthetic pages to test (several processes can share the work)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a.out.mkdir(parents=True, exist_ok=True)
    R = {}
    if not a.no_synthetic:
        for name, (kind, _, _, state, words) in SYN.items():
            if a.only and name not in a.only:
                continue
            p = make(name, a.out.resolve())
            R[name] = check_page(p, state, words, a.port)
            if kind in ("exact", "rounded"):
                hu, lab, *_ = volume(kind)
                v = hu[lab >> 7 > 0]
                N, le, lt = v.size, int((v <= -950).sum()), int((v < -950).sum())
                good = (100 * le == 5 * N and 100 * lt < 5 * N) if kind == "exact" else (100 * le < 5 * N and f"{100 * le / N:.2f}" == "5.00")
                R[name].append({"check": "synthetic volume has the intended known answer", "pass": bool(good), "detail": [N, le, lt]})
    for x in a.pages:
        p, state = x.rsplit("=", 1)
        R[Path(p).stem] = check_page(Path(p), state, [], a.port, a.v116_dir)
    fails = [f"{k}: {q['check']}" for k, v in R.items() for q in v if not q["pass"]]
    tot = sum(map(len, R.values()))
    (a.out / f"v117_{'real' if a.no_synthetic else 'synthetic'}_{a.port}.json").write_text(json.dumps({"passed": tot - len(fails), "failed": len(fails), "pages": R}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{tot - len(fails)} passed, {len(fails)} failed")
    return int(bool(fails))


if __name__ == "__main__":
    sys.exit(main())
