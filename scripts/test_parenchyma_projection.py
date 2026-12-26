"""Numerical and browser regression tests of the display modes (v1.14; v1.15 = same modes behind one Display selector): Native slice, Average 2.5 / 3 / 5 mm, MIP 10 mm, MinIP 10 mm.

Every displayed plane (the HU values the page windows and draws, pv.planeB64) is compared with an independent numpy reference
computed from the voxel volume: slab plan n = max(1, floor(T / spacing + 0.5)) along the viewing axis, centred, shortened at the
volume edge; mean rounded half up, maximum, minimum. Part 1 uses a synthetic anisotropic page (0.7 x 0.9 x 2.5 mm). Part 2 (optional
--pages) uses real pages: the reference volume is decoded from the page's own embedded data. Also checked: the display badge (mode,
images, mm), automatic return to native slices for overlays and for the ROI tool, and that the panel numbers and embedded data
are byte-identical after every display change. Writes runs/test_logs/parenchyma_projection_<time>.json. Exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_parenchyma_viewer as BV  # noqa: E402
from test_canvas_viewer import Browser  # noqa: E402
from test_parenchyma_roi import fake_data, fake_data_v115, synthetic  # noqa: E402

MODES = [("mean", 2.5), ("mean", 3.0), ("mean", 5.0), ("mip", 10.0), ("minip", 10.0)]
AX = {"ax": (0, 1, 2), "co": (0, 2, 1), "sa": (1, 2, 0)}     # (column axis, row axis, slice axis); radiological: both flipped


def ref_plane(hu, sp, view, s, kind, mm):
    ca, ra, sa = AX[view]
    d = sp[sa]
    n = max(1, int(np.floor(mm / d + 0.5)))
    a = s - (n - 1) // 2
    k0, k1 = max(0, a), min(hu.shape[sa] - 1, a + n - 1)
    sl = [slice(None)] * 3
    sl[sa] = slice(k0, k1 + 1)
    blk = np.moveaxis(hu[tuple(sl)].astype(np.int64), (sa, ra, ca), (0, 1, 2))[:, ::-1, ::-1]   # (k, row, col), rows / cols flipped
    if kind == "mip":
        v = blk.max(0)
    elif kind == "minip":
        v = blk.min(0)
    else:
        v = np.floor(blk.sum(0) / blk.shape[0] + 0.5)
    return v.astype(np.int16), k1 - k0 + 1, (k1 - k0 + 1) * d, n


def js_fixed1(x):
    """Number.prototype.toFixed(1): the exact binary value, ties rounded up (Python's format rounds ties to even)."""
    from decimal import ROUND_HALF_UP, Decimal
    return str(Decimal(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def page_plane(c, view, shape):
    b = base64.b64decode(c.js(f"window.__pv.planeB64('{view}')"))
    return np.frombuffer(b, dtype="<i2").reshape(shape)


def run_page(c, hu, sp, tag, ok, rng, n_random=2):
    bad = []
    badge_bad = []
    for view in ("ax", "co", "sa"):
        c.js(f"window.__pv.setView('{view}')")
        ca, ra, sa = AX[view]
        N = hu.shape[sa]
        slices = sorted({0, 1, N // 2, N - 2, N - 1} | {int(x) for x in rng.integers(0, N, n_random)})
        for kind, mm in MODES:
            c.js(f"window.__pv.setProjection('{kind}', {mm})")
            for s in slices:
                c.js(f"window.__pv.setSlice('{view}', {s})")
                exp, used, umm, planned = ref_plane(hu, sp, view, s, kind, mm)
                got = page_plane(c, view, (hu.shape[ra], hu.shape[ca]))
                if not np.array_equal(got, exp):
                    bad.append([view, kind, mm, s, int(np.abs(got.astype(int) - exp).max())])
                badge = c.js(f"window.__pv.displayBadge('{view}')")
                name = {"mean": "Average", "mip": "MIP", "minip": "MinIP"}[kind] + f" {mm:g} mm"
                if planned > 1:   # a slab (possibly shortened to fewer images at the edge of the stored volume)
                    good = name in badge and (f"{used} images" if used > 1 else "1 image,") in badge and (used == planned or "shortened at the scan edge" in badge) and f"{js_fixed1(umm)} mm" in badge and "display only" in badge
                else:
                    good = "native slice" in badge and "not possible here" in badge
                if not good:
                    badge_bad.append([view, kind, mm, s, badge])
    ok(f"{tag}: every displayed plane equals the numpy reference (3 views x Average 2.5/3/5, MIP 10, MinIP 10 x first/edge/middle/random images)", not bad, json.dumps(bad[:3]) if bad else None)
    ok(f"{tag}: display badge names the mode, the images used and the slab thickness actually used", not badge_bad, json.dumps(badge_bad[:2]) if badge_bad else None)
    c.js("window.__pv.setProjection('native')")
    c.js("window.__pv.setView('ax')")
    got = page_plane(c, "ax", (hu.shape[1], hu.shape[0]))
    s = c.js("window.__pv.S.cur[2]")
    ok(f"{tag}: Native slice = the stored HU", np.array_equal(got, hu[::-1, ::-1, s].T.astype(np.int16)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--browser", default="edge")
    ap.add_argument("--pages", nargs="*", default=[])
    ap.add_argument("--port", type=int, default=9441)
    ap.add_argument("--page-version", default="v1.15", choices=["v1.14", "v1.15"], help="page code of the synthetic page")
    a = ap.parse_args()
    out = ROOT / "runs" / "test_logs" / f"parenchyma_projection_{datetime.now():%Y%m%d_%H%M%S}.json"
    R = {"checks": [], "browser": a.browser}
    fails = []
    rng = np.random.default_rng(20261225)

    def ok(name, cond, detail=None):
        R["checks"].append({"check": name, "pass": bool(cond), "detail": detail})
        print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)
        if not cond:
            fails.append(name)

    def wait(c, n=600):
        for _ in range(n):
            if c.js("window.__pv && (window.__pv.ready || !!window.__pv.err)"):
                break
            time.sleep(0.5)

    # ---------- part 1: synthetic page
    hu, lab, aff, sp = synthetic()
    cb, cm = BV.encode(hu.transpose(2, 1, 0), zdelta=False, shuffle=True)
    lb, lm = BV.encode(lab.transpose(2, 1, 0), zdelta=False, shuffle=True)
    data = fake_data_v115(hu, lab, aff, sp) if a.page_version == "v1.15" else fake_data(hu, lab, aff, sp)
    data["mode"] = "clinical"
    page = BV.page_html("SYN-1", "clinical", data, base64.b64encode(cb).decode(), cm, base64.b64encode(lb).decode(), lm, a.page_version)
    syn = ROOT / "runs" / "test_logs" / f"synthetic_projection_page_{a.page_version.replace('.', '')}.html"
    syn.write_text(page, encoding="utf-8")
    b = Browser(a.browser, "sw", syn.as_uri(), a.port)
    try:
        c = b.c
        wait(c)
        ok(f"synthetic page loads ({a.page_version})", c.js("window.__pv.ready") is True and c.js("window.__pv.version") == a.page_version, c.js("window.__pv.err"))
        R["browser_version"] = b.version
        six = ["Native slice", "Average 2.5 mm", "Average 3 mm", "Average 5 mm", "MIP 10 mm", "MinIP 10 mm"]
        ok("six display options, in order (v1.14 buttons / v1.15 Display selector)", c.js("[...document.querySelectorAll('button[data-slab], #dsel option')].map(b => b.textContent)") == six)
        run_page(c, hu, sp, "synthetic 0.7 x 0.9 x 2.5 mm", ok, rng, n_random=4)
    finally:
        b.close()

    # ---------- part 2: real pages
    for i, pg in enumerate(a.pages):
        p = Path(pg) if Path(pg).is_absolute() else ROOT / pg
        tag = p.stem
        txt = p.read_text(encoding="utf-8")
        m = re.search(r'<script type="application/octet-stream" id="ct" data-meta=\'([^\']*)\'>([^<]*)</script>', txt)
        dm = json.loads(re.search(r'<script type="application/json" id="pvdata">(.*?)</script>', txt, re.S).group(1))
        meta, blob = json.loads(m.group(1)), base64.b64decode(m.group(2))
        nx, ny, nz = dm["dims"]
        vol = BV.decode(blob, meta, (nz, ny, nx)).transpose(2, 1, 0)       # (i, j, k) RAS+
        del txt, blob
        b = Browser(a.browser, "sw", p.as_uri(), a.port + 1 + i)
        try:
            c = b.c
            wait(c)
            ver = c.js("window.__pv.version")
            ok(f"{tag}: page ready ({ver})", c.js("window.__pv.ready") is True and ver in ("v1.14", "v1.15"), c.js("window.__pv.err"))
            snap_js = ("(() => ({head: document.getElementById('headline').innerHTML, mtab: document.getElementById('mtab').innerHTML, cmp: document.getElementById('cmp').innerHTML,"
                       " removed: document.getElementById('removed').innerHTML, crit: document.getElementById('crit').innerHTML, data: document.getElementById('pvdata').textContent,"
                       " hist: ['A','B','C','D'].map(m => window.__pv.histShareBelow950(m, 'lung')), counts: ['ax','co','sa'].map(v => window.__pv.countSlice(v, 20, 'below950', 'B'))}))()")
            before = c.js(snap_js)
            mode = c.js("window.__pv.defaults().mode")
            ok(f"{tag}: opens on the mode default ({'Average 2.5 mm' if mode == 'clinical' else 'Native slice'})",
               c.js("JSON.stringify(window.__pv.projection())") == json.dumps({"slab": 2.5 if mode == "clinical" else 0, "proj": "mean"}, separators=(",", ":")))
            run_page(c, vol, dm["spacing_mm"], tag, ok, rng, n_random=1)
            # overlays and ROI return to native slices
            c.js("window.__pv.setProjection('minip', 10)")
            c.js("window.__pv.setOverlay('below950', true)")
            ok(f"{tag}: ticking an overlay on MinIP returns to the native slice (message)", c.js("JSON.stringify(window.__pv.projection())") == '{"slab":0,"proj":"mean"}'
               and "native" in c.js("window.__pv.messages[window.__pv.messages.length-1]"))
            c.js("window.__pv.setOverlay('below950', false)")
            c.js("window.__pv.setProjection('mip', 10)")
            c.js("document.getElementById('bRoi').click()")
            ok(f"{tag}: Measure ROI on MIP returns to the native slice (message)", c.js("JSON.stringify(window.__pv.projection())") == '{"slab":0,"proj":"mean"}'
               and "native" in c.js("window.__pv.messages[window.__pv.messages.length-1]"))
            c.js("window.__pv.roiSet('ax', window.__pv.S.cur[2], 100, 100, 12)")
            c.js("window.__pv.setProjection('minip', 10)")
            ok(f"{tag}: choosing MinIP closes the ROI (ROI is native-only)", c.js("window.__pv.roiCircle()") is None)
            c.js("window.__pv.setProjection('native')")
            if ver == "v1.15":   # one Display selector
                seen = []
                for val in ("10:mip", "10:minip", "2.5:mean"):
                    c.js(f"(() => {{ const s = document.getElementById('dsel'); s.value = '{val}'; s.dispatchEvent(new Event('change')); }})()")
                    time.sleep(0.2)
                    seen.append(c.js("JSON.stringify(window.__pv.projection())"))
                ok(f"{tag}: the Display selector selects the modes and shows the active one", seen == ['{"slab":10,"proj":"mip"}', '{"slab":10,"proj":"minip"}', '{"slab":2.5,"proj":"mean"}']
                   and c.js("document.getElementById('dsel').selectedOptions[0].textContent") == "Average 2.5 mm", seen)
            else:
                for b_ in ("mip", "minip", "mean"):
                    c.js(f"document.querySelector('button[data-proj=\"{b_}\"]') ? document.querySelector('button[data-proj=\"{b_}\"]').click() : document.querySelector('button[data-slab=\"2.5\"]').click()")
                    time.sleep(0.2)
                ok(f"{tag}: the toolbar buttons select the modes and show which is on", c.js("JSON.stringify(window.__pv.projection())") == '{"slab":2.5,"proj":"mean"}'
                   and c.js("[...document.querySelectorAll('button[data-slab].on')].map(b => b.textContent).join()") == "Average 2.5 mm")
            c.js("window.__pv.setProjection('native')")
            after = c.js(snap_js)
            ok(f"{tag}: headline, lobar table, comparison, histogram shares, overlay voxel counts and embedded data identical after all display changes",
               json.dumps(before, sort_keys=True) == json.dumps(after, sort_keys=True))
        finally:
            b.close()
    R["n_pass"] = sum(x["pass"] for x in R["checks"])
    R["n_checks"] = len(R["checks"])
    out.write_text(json.dumps(R, indent=1), encoding="utf-8")
    print(f"{R['n_pass']}/{R['n_checks']} passed -> {out}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
