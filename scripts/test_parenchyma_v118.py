"""Browser tests of viewer v1.18 (headless Edge or Chrome; docs/parenchyma/88). Technical checks, not a usability test.

Synthetic pages (no patient data): every expected number is counted here from the decoded voxels, every expected state is stated here.
With --pages FILE --v117-dir DIR the page is also compared with its v1.17 page in the same browser: images, projections, histogram, ROI,
overlays, panel tables and CSV must be equal.

Usage: .venv/Scripts/python.exe scripts/test_parenchyma_v118.py --out DIR [--browser edge|chrome] [--only NAME ...] [--pages P=state ... --v117-dir DIR] [--port 9981]"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import build_parenchyma_viewer_v1_18 as B18  # noqa: E402
import test_parenchyma_v117 as T17  # noqa: E402
from parenchyma_viewer_quality import PV_READY, decode_page, shot, wait  # noqa: E402
from test_parenchyma_v116 import BITS, FORBIDDEN  # noqa: E402

LABEL = {"above": "At or above 5% research reference", "equal": "At or above 5% research reference (exactly 5%)", "below": "Below 5% research reference"}
NOTICE = "Research reference shown for comparison only; acquisition requirements not met or not confirmed. Criterion not applied for interpretation."
CROSS = "Methods differ relative to the 5% research reference"
# name: (voxels, changed acquisition items, failed checks, state, words in the box, relation of method A with the reference count, stored counts to damage)
SYN = {**{k: (*v, {"rounded": "below"}.get(k, "equal"), None) for k, v in T17.SYN.items()},
       "below": ("low2", {}, (), "confirmed", [], "below", None),
       "above_incomplete": ("low8", {"contrast": None}, (), "incomplete", ["contrast not recorded"], "above", None),
       "below_unsuitable": ("low2", {"kernel_group": "sharp"}, (), "unsuitable", ["sharp reconstruction kernel"], "below", None),
       "zero": ("zero", {"contrast": None}, (), "incomplete", ["contrast not recorded"], "below", None),
       "crossing": ("crossing", {"contrast": None}, (), "incomplete", ["contrast not recorded"], "above", None),
       "damaged": ("low8", {}, (), "confirmed", [], "above", {"B": {"n_le_950": 10 ** 9}, "C": {"voxels": None}, "D": {"laa950_le": 1.0}})}
_volume17 = T17.volume


def volume(kind: str):
    if kind not in ("low2", "low8", "zero", "crossing"):
        return _volume17(kind)
    from test_parenchyma_roi import BIT
    hu, lab, aff, sp = _volume17("exact")
    lung = np.argwhere(lab >> 7 > 0)
    hu[lab >> 7 > 0] = np.clip(hu[lab >> 7 > 0], -940, None)
    k = int(len(lung) * {"low2": .02, "low8": .08, "zero": 0, "crossing": .08}[kind])
    for i, (a, b, c) in enumerate(lung[np.random.default_rng(90002).permutation(len(lung))[:k]]):
        hu[a, b, c] = -950 if i % 3 == 0 else -970
        if kind == "crossing":
            lab[a, b, c] |= BIT["V"]                   # low voxels lie in 'vessels': methods C and D leave them out
    return hu, lab, aff, sp


def make(name: str, folder: Path) -> Path:
    """v1.17 synthetic page of the v1.17 test, damaged if asked, then converted by the v1.18 builder."""
    kind, change, failures, state, words, _, damage = SYN[name]
    T17.SYN[name], T17.volume = (kind, change, failures, state, words), volume
    p = T17.make(name, folder / "v117")
    t = p.read_text(encoding="utf-8")
    if damage:
        m = B18.DATA.search(t)
        d = json.loads(m.group(2))
        for q, ch in damage.items():
            d["measurements"][q]["lung"].update(ch)
        t = t[:m.start(2)] + B18.dump(d) + t[m.end(2):]
    q = folder / p.name
    q.write_text(B18.convert(t)[0], encoding="utf-8")
    return q


def open_page(page: Path, port: int, browser: str, w=1920, h=1080):
    from test_canvas_viewer import Browser
    b = Browser(browser, "sw", page.resolve().as_uri(), port)
    b.c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1.0, mobile=False)
    b.c.call("Page.reload", ignoreCache=False)
    time.sleep(1.0)
    wait(b.c, PV_READY)
    return b


def table(c, sel: str) -> list:
    return json.loads(c.js(f"JSON.stringify([...document.querySelectorAll('{sel} tr')].slice(1).map(t => [...t.children].map(x => x.closest('#cmp') ? x.textContent : x.innerText)))"))


def rows(c) -> list:
    return list(csv.reader(io.StringIO(c.js("window.__pv.csvText()"))))


def check_page(page: Path, state: str, words: list, port: int, browser: str, rel_a: str | None = None, damage: dict | None = None, failures=(), picture: Path | None = None) -> list:
    data, hu, lab, _ = decode_page(page.resolve())
    out, damage = [], damage or {}

    def ok(name, cond, detail=None):
        out.append({"check": name, "pass": bool(cond), "detail": None if cond else str(detail)[:600]})
        print(("PASS " if cond else "FAIL ") + f"{page.stem}: {name}" + ("" if cond else f"  {str(detail)[:400]}"), flush=True)
    lobe, vml = lab >> 7, float(np.prod(data["spacing_mm"])) / 1000
    E = {}
    for m, bits in BITS.items():
        v = hu[(lobe > 0) & ((lab & bits) == 0)]
        E[m] = {"n": int(v.size), "<=": int((v <= -950).sum()), "<": int((v < -950).sum())}
    shown = {m: e["n"] > 0 and m not in damage and not failures for m, e in E.items()}

    def rel(e, r):
        a, b = 100 * e[r], 5 * e["n"]
        return "below" if a < b else "equal" if a == b else "above"
    want = {r: {m: rel(e, r) if shown[m] else None for m, e in E.items()} for r in ("<=", "<")}
    if rel_a and shown["A"]:
        ok("synthetic volume has the intended known answer", want["<="]["A"] == rel_a, E["A"])
    sides = {x != "below" for x in want["<="].values() if x}
    crossing = len(sides) == 2

    def fits(text, w, m):
        return text == LABEL[w] if w else text.startswith("Not measurable: " if not failures and E[m]["n"] == 0 else "Unavailable: ") and "reference" not in text
    b = open_page(page, port, browser)
    try:
        c = b.c
        ok("opens as v1.18 without page error", c.js("[window.__pv.ready, window.__pv.version, window.__pv.rule(), window.__pv.err || null]") == [True, "v1.18", "<=", None], c.js("window.__pv.err"))
        cz = int(np.argwhere(lobe > 0).mean(0)[2])
        first = None
        for r in ("<=", "<"):
            c.js(f"window.__pv.setRule({json.dumps(r)}); window.__pv.setOverlay('below950', true)")
            for m, e in E.items():
                c.js(f"window.__pv.setMethod('{m}')")
                box, T, C = c.js("document.getElementById('crit').innerText"), table(c, "#crit table"), table(c, "#cmp")
                good = len(T) == 4 and all(fits(t[3], want["<="][q], q) for t, q in zip(T, "ABCD"))
                ok(f"{r} {m}: box compares all methods with the reference count", good, [T, want["<="]])
                num = True
                for t, q in zip(T, "ABCD"):
                    x = E[q]
                    if shown[q]:
                        ml = [float(z.replace(",", "")) for z in re.search(r"([\d,]+) / ([\d,]+) mL", t[2]).groups()]
                        num &= f"{x['<=']:,} / {x['n']:,} voxels" in t[2] and abs(float(t[1].split()[0]) - 100 * x["<="] / x["n"]) <= .0056 and abs(ml[0] - x["<="] * vml) <= .51 and abs(ml[1] - x["n"] * vml) <= .51
                        num &= ("rounded" in t[1]) == (round(100 * x["<="] / x["n"], 2) == 5 and want["<="][q] != "equal")
                    else:
                        num &= t[1] == "—" == t[2]
                ok(f"{r} {m}: percentages, voxel counts and volumes; rounding is explained", num, T)
                ok(f"{r} {m}: acquisition state, reasons and notice", (NOTICE in box) == (state != "confirmed") and (f"Acquisition information: {state}" in box) == (state != "confirmed") and all(w in box for w in words)
                   and ("does not verify the anatomy, clinical suitability or clinical validity" in box) == (state == "confirmed"), box)
                ok(f"{r} {m}: limitation, mask review, whole lung only", all(w in box for w in ("Not a diagnosis", "is not decided", "has not been validated", "not reviewed by a person", "Not used for lobes, combined regions or an ROI")), box)
                ok(f"{r} {m}: methods differ is stated only when measured methods do", (CROSS in box) == crossing, [crossing, box])
                ok(f"{r} {m}: strict count is named as the alternative, never as the reference", ("not the reference definition" in box) == (r == "<") and ("Alternative count" in c.js("document.getElementById('cmpnote').textContent")) == (r == "<")
                   and ("alternative count" in c.js("document.querySelector('#cmp tr').textContent")) == (r == "<") and all(fits(t[3], want[r][q], q) for t, q in zip(C, "ABCD")), C)
                sel = json.loads(c.js("JSON.stringify([...document.querySelectorAll('#crit tr.sel')].map(t => t.dataset.m))"))
                ok(f"{r} {m}: selected method is marked", sel == [m], sel)
                ok(f"{r} {m}: overlay voxels", c.js(f"window.__pv.countSlice('ax', {cz}, 'below950')") == int((((lobe > 0) & ((lab & BITS[m]) == 0)) & (hu <= -950 if r == "<=" else hu < -950))[:, :, cz].sum()))
                R = [q for q in rows(c) if q[0] == "reference"]
                case, per = {q[4]: q for q in R if not q[1]}, {(q[1], q[4]): q for q in R if q[1]}
                first = first or R
                g = lambda q, k: per[(q, k)][5]  # noqa: E731
                good = len(case) == 9 and len(per) == 28 and len(R) == 37 and case["reference_acquisition_status"][5] == state and case["reference_use"][5] == "comparison only" and (case["reference_use"][7] == NOTICE) == (state != "confirmed")
                good &= case["reference_display_version"][5] == "reference_display_v1" and case["reference_count_rule"][5] == "HU <= -950" and case["reference_mask_review"][5] == "not reviewed by a person"
                good &= all(w in case["reference_acquisition_known_problems"][5] + case["reference_acquisition_missing"][5] for w in words)
                good &= case["reference_methods_differ"][5] == ("not compared" if sum(shown.values()) < 2 else "yes" if crossing else "no")
                for q, x in E.items():
                    good &= ([g(q, "reference_numerator"), g(q, "reference_denominator"), g(q, "alternative_count_numerator"), g(q, "reference_relation"), g(q, "alternative_count_relation")]
                             == ([str(x["<="]), str(x["n"]), str(x["<"]), LABEL[want["<="][q]], LABEL[want["<"][q]]] if shown[q] else ["", "", "", g(q, "reference_measurement_status"), g(q, "reference_measurement_status")]))
                    good &= shown[q] or (g(q, "reference_measurement_status") in ("not measurable", "unavailable") and per[(q, "reference_measurement_status")][7] != "")
                ok(f"{r} {m}: CSV rows of the reference", good, R)
                ok(f"{r} {m}: CSV rows of the reference do not depend on the selection", R == first)
            c.js("window.__pv.setMethod('A')")
            box0 = c.js("document.getElementById('crit').innerHTML")
            for reg in ("RUL", "right", "upper"):
                c.js(f"window.__pv.selectRegion('{reg}')")
                if c.js("window.__pv.region().region") != reg:
                    continue
                ok(f"{r}: region {reg}: the reference box stays whole-lung, no reference in the region values", c.js("document.getElementById('crit').innerHTML") == box0
                   and "research reference" not in c.js("document.getElementById('mtab').innerText + document.getElementById('rdtab').innerText + document.getElementById('regnote').innerText"))
            c.js("window.__pv.clearRegion()")
            nx, ny, _ = hu.shape
            c.js(f"window.__pv.roiSet('ax', {cz}, {nx / 2}, {ny / 2}, 6)")
            t = c.js("window.__pv.roiBoxText()")
            ok(f"{r}: ROI has no reference comparison", "the research criterion does not apply to an ROI" in t and "5%" not in t and not any("reference" in q[4] for q in rows(c) if q[0] in ("roi", "region")), t)
            c.js("window.__pv.roiClear(); window.__pv.roiMode(false)")
        c.js("window.__pv.setRule('<=')")
        fit = "[document.querySelector('#panel').scrollWidth - document.querySelector('#panel').clientWidth, document.querySelector('#crit').scrollWidth - document.querySelector('#crit').clientWidth]"
        ok("box is not clipped at 1920 px", max(c.js(fit)) <= 1, c.js(fit))
        if picture:
            shot(c, picture / f"{page.stem}_{browser}_1920.png")
        c.call("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=1.0, mobile=False)
        time.sleep(.6)
        ok("box is not clipped at 1280 px", max(c.js(fit)) <= 1, c.js(fit))
        if picture:
            shot(c, picture / f"{page.stem}_{browser}_1280.png")
        vis = c.js("document.querySelectorAll('details').forEach(d => d.open = true), document.body.innerText")
        ok("no diagnostic wording, no scan identifier", not FORBIDDEN.search(vis) and "valid_" not in vis and "train_" not in vis, FORBIDDEN.findall(vis))
        ok("neutral colours in the reference box", c.js("""[...document.querySelectorAll('#crit, #crit *')].every(e => { const s = getComputedStyle(e);
          return [s.color, s.backgroundColor, s.borderLeftColor].every(q => { const v = q.match(/[\\d.]+/g).map(Number); if (v.length > 3 && v[3] === 0) return true; return v[2] >= v[0] - 2; }); })"""))
        ok("the reference cannot be edited on the page", c.js("document.querySelectorAll('#crit input, #crit select, #crit button').length") == 0)
    finally:
        b.close()
    return out


SNAP = "JSON.stringify(Object.fromEntries(['headline','mdef','mtab','regnote','rdname','rdtab','hname','hnote','removed','scaninfo','snum','status'].map(i => [i, document.getElementById(i).innerHTML])))"


def session(page: Path, port: int, browser: str) -> dict:
    """The same actions on one page; everything seen is returned as text."""
    out, b = {}, open_page(page, port, browser)
    try:
        c = b.c
        nx, ny, nz = c.js("JSON.parse(document.getElementById('pvdata').textContent).dims")
        out["toolbar"] = c.js("document.getElementById('vwrap').querySelector('.tb').innerHTML")
        out["controls"] = c.js("JSON.stringify([...document.querySelectorAll('button,select,input,summary')].map(e => [e.tagName, e.id, e.textContent, e.title]))")
        out["checksum"] = c.js("JSON.stringify(window.__pv.checksum())")
        box = "JSON.stringify([...document.querySelectorAll('.vp canvas')].map(e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height, e.width, e.height]; }))"
        for v, n in (("ax", nz), ("co", ny), ("sa", nx)):
            c.js(f"window.__pv.setView('{v}')")
            for f in (.35, .6):
                c.js(f"window.__pv.setSlice('{v}', {int(n * f)})")
                for kind, mm in (("native", 0), ("mean", 2.5), ("mean", 5), ("mip", 10), ("minip", 10)):
                    c.js(f"window.__pv.setProjection('{kind}', {mm})")
                    k = f"{v} {f} {kind} {mm}"
                    out[k + " image"], out[k + " badge"], out[k + " size"] = c.js(f"window.__pv.canvasPNG('{v}')", 120), c.js(f"window.__pv.displayBadge('{v}')"), c.js(box)
                    out[k + " setting"] = c.js("JSON.stringify(window.__pv.projection())")
            c.js("window.__pv.setProjection('native', 0)")
        for wl in ((-600, 1500), (50, 350)):
            c.js(f"window.__pv.setView('ax'); window.__pv.setWL({wl[0]}, {wl[1]})")
            out[f"window {wl}"] = c.js("window.__pv.canvasPNG('ax')", 120)
        c.js("window.__pv.resetDisplay()")
        out["after reset"] = c.js("window.__pv.canvasPNG('ax')", 120)
        c.js("window.__pv.full()")
        time.sleep(.6)
        out["full screen size"] = c.js(box)
        c.js("window.__pv.restore()")
        time.sleep(.6)
        out["size after full screen"] = c.js(box)
        c.js(f"window.__pv.setProjection('native', 0); window.__pv.setSlice('ax', {nz // 2})")
        keys = json.loads(c.js("JSON.stringify([...document.querySelectorAll('input[data-k]')].map(e => e.dataset.k))"))
        for r in ("<=", "<"):
            c.js(f"window.__pv.setRule({json.dumps(r)})")
            for m in "ABCD":
                c.js(f"window.__pv.setMethod('{m}')")
                for reg in ("lung", "RUL", "left"):
                    c.js(f"window.__pv.selectRegion('{reg}')")
                    out[f"{r} {m} {reg} panel"], out[f"{r} {m} {reg} histogram"] = c.js(SNAP), c.js("document.getElementById('hist').toDataURL()")
                c.js("window.__pv.clearRegion()")
                out[f"{r} {m} overlay counts"] = c.js("JSON.stringify(" + json.dumps(keys) + f".map(k => window.__pv.countSlice('ax', {nz // 2}, k)))", 120)
                c.js("window.__pv.setOverlay('below950', true)")
                out[f"{r} {m} overlay image"] = c.js("window.__pv.canvasPNG('ax')", 120)
                c.js("window.__pv.clearOverlays()")
                out[f"{r} {m} ROI"] = c.js(f"JSON.stringify(window.__pv.roiSet('ax', {nz // 2}, {nx * .3}, {ny * .5}, 9))")
                out[f"{r} {m} ROI box"] = c.js("window.__pv.roiBoxText()")
                out[f"{r} {m} CSV"] = json.dumps([q for q in rows(c) if q[4] not in ("exported_at_utc", "viewer_page_version") and q[0] != "reference"])
                c.js("window.__pv.roiClear(); window.__pv.roiMode(false)")
    finally:
        b.close()
    return out


def compare(page: Path, old: Path, port: int, browser: str) -> list:
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as ex:
        one = ex.submit(session, page, port + 1, browser)
        time.sleep(3)                                    # the browser profile is named by the time: two at once would share it
        two = ex.submit(session, old, port + 2, browser)
        new, was = one.result(), two.result()
    out = []
    for k in sorted(set(new) | set(was)):
        same = k in new and k in was and new[k] == was[k]
        out.append({"check": "equal to v1.17: " + k, "pass": same, "detail": None if same else f"{str(was.get(k))[:200]} | {str(new.get(k))[:200]}"})
        if not same:
            print(f"FAIL {page.stem}: equal to v1.17: {k}  {out[-1]['detail']}", flush=True)
    out.append({"check": "comparison ran completely", "pass": len(out) >= 150 and all(v not in (None, "", "null") for v in new.values()), "detail": f"{len(out)} {[k for k, v in new.items() if v in (None, '', 'null')]}"})
    print(f"{page.stem}: {sum(q['pass'] for q in out)} of {len(out)} comparisons with v1.17 equal", flush=True)
    return out


def blocks(page: Path, old: Path) -> list:
    """Data blocks of both files, compared as text."""
    a, b = (p.read_text(encoding="utf-8") for p in (page, old))
    f = lambda t, i: re.search(rf'<script type="application/octet-stream" id="{i}".*?</script>', t, re.S).group(0)  # noqa: E731
    da, db = (json.loads(B18.DATA.search(t).group(2)) for t in (a, b))
    da.pop("reference")
    return [{"check": f"{n} equal to v1.17", "pass": bool(x), "detail": None} for n, x in (("CT block", f(a, "ct") == f(b, "ct")), ("mask block", f(a, "lab") == f(b, "lab")), ("all stored values, geometry and acquisition check", da == db))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--browser", choices=["edge", "chrome"], default="edge")
    ap.add_argument("--only", nargs="*", choices=list(SYN), help="synthetic pages to test")
    ap.add_argument("--pages", nargs="*", default=[], help="real pages as FILE=expected state (no synthetic pages then)")
    ap.add_argument("--v117-dir", type=Path)
    ap.add_argument("--pictures", action="store_true", help="screenshots of synthetic pages only")
    ap.add_argument("--port", type=int, default=9981)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = a.out.resolve() / a.browser
    out.mkdir(parents=True, exist_ok=True)
    R = {}
    for x in a.pages:
        p, state = x.rsplit("=", 1)
        p = Path(p)
        R[p.stem] = check_page(p, state, [], a.port, a.browser)
        if a.v117_dir:
            R[p.stem] += blocks(p, a.v117_dir / p.name) + compare(p, a.v117_dir / p.name, a.port, a.browser)
    if not a.pages:
        for name in a.only or SYN:
            _, _, failures, state, words, rel_a, damage = SYN[name]
            p = make(name, out)
            R[name] = check_page(p, state, words, a.port, a.browser, rel_a, damage, failures, out if a.pictures else None)
            R[name] += blocks(p, out / "v117" / p.name) if not damage else []
    fails = [f"{k}: {q['check']}" for k, v in R.items() for q in v if not q["pass"]]
    tot = sum(map(len, R.values()))
    (out / f"v118_{'_'.join(R)[:60]}.json").write_text(json.dumps({"browser": a.browser, "passed": tot - len(fails), "failed": len(fails), "pages": R}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{tot - len(fails)} passed, {len(fails)} failed")
    return int(bool(fails))


if __name__ == "__main__":
    sys.exit(main())
