"""Technical browser checks for the SC2 comparison page. Not a usability test and not an anatomical review.

  --synthetic     drawn phantom only: identical, shifted, missing and empty masks, storage orders, wrong stored values, damaged data
  --pages FOLDER  the local pages: load, counts, side, no requests to the network
Usage: .venv/Scripts/python.exe scripts/test_sc2_viewer.py --synthetic --browser edge --out local/sc2_viewer_test"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import build_sc2_viewer as B  # noqa: E402
import sc2_compare as S  # noqa: E402
from lung_ct.qct import segcompare as G  # noqa: E402

R: list = []


def ok(name, cond, note=""):
    R.append((name, bool(cond), str(note)[:200]))
    if not cond:
        print("FAIL", name, note)


def cases(out: Path) -> dict:
    hu, lab, aff = S.phantom()
    hu, lab, aff = hu[::2, ::2, ::2].copy(), lab[::2, ::2, ::2].copy(), aff @ np.diag([2, 2, 2, 1])
    hu[hu < -940] = -940
    q = np.argwhere(lab == 1)
    hu[tuple(q[:3000].T)], hu[tuple(q[3000:4000].T)] = -980, -950                    # known low voxels
    hu[100:104, 50:54, 30:34] = 3000                                              # marker on the patient's right (RAS: high x)
    sh, vml = np.roll(lab, -3, 0), float(np.prod([aff[i, i] for i in range(3)]) / 1000)
    st = lambda h, m: G.counts(h[m > 0])  # noqa: E731
    c = lambda i, m, **k: {"id": i, "name": {"NV": "Model N", "LM": "Model L"}[i], "region": "drawn", "status": "ok", "mask": m, "stored": k.pop("stored", None) or st(hu, m), "warnings": ["a warning"], **k}  # noqa: E731
    P = {"main": B.build_page("SYN-1", hu, aff, lab, st(hu, lab), [c("NV", sh), c("LM", lab)], "soft")}
    h2, a2 = S.stored(hu, aff, *S.ORDERS["PRI"])
    l2, s2 = S.stored(lab, aff, *S.ORDERS["PRI"])[0], S.stored(sh, aff, *S.ORDERS["PRI"])[0]
    P["order"] = B.build_page("SYN-1", h2, a2, l2, st(hu, lab), [c("NV", s2, stored=st(hu, sh)), c("LM", l2, stored=st(hu, lab))], "soft")
    P["missing"] = B.build_page("SYN-2", hu, aff, lab, st(hu, lab), [{**c("NV", sh), "status": "failed", "reason": "the program stopped", "mask": None}, {**c("LM", lab), "status": "not evaluable", "reason": "right or left lung empty", "mask": None}], "sharp")
    P["wrong"] = B.build_page("SYN-3", hu, aff, lab, st(hu, lab), [c("NV", sh, stored={**st(hu, sh), "lt": st(hu, sh)["lt"] + 1}), c("LM", lab)], "soft")
    i = P["main"].index('class="hu">') + 400
    P["damaged"] = P["main"][:i] + "AAAA" + P["main"][i + 4:]
    out.mkdir(parents=True, exist_ok=True)
    for k, t in P.items():
        (out / f"{k}.html").write_text(t, encoding="utf-8")
    ok("storage order does not change the page", P["main"] == P["order"])
    return {"base": st(hu, lab), "shift": st(hu, sh), "vml": vml, "overlap": G.overlap(lab > 0, sh > 0, vml)}


def wait(b, s=240, code=None):
    """code: the page must carry this scan name, so that the page before it cannot be mistaken for it."""
    t = time.time()
    while time.time() - t < s:
        r = b.c.js("window.__sc2fail?'fail:'+window.__sc2fail:!!(window.__sc2&&window.__sc2.ready&&document.querySelector('#code'))", 60)
        if r and (code is None or str(r).startswith("fail") or b.c.js("document.querySelector('#code').textContent") == code):
            return r
        time.sleep(.3)
    return "timed out"


def key(b, k, code=None):
    for t in ("keyDown", "keyUp"):
        b.c.call("Input.dispatchKeyEvent", type=t, key=k, code=code or k)
    time.sleep(.12)


def common(b, tag):
    js = b.c.js
    js("window.__sc2.paint()")
    ok(tag + " counts agree with the stored values", js("Object.values(window.__sc2.checked).every(c=>c.same)"))
    ok(tag + " no network request", js("performance.getEntriesByType('resource').length") == 0)
    ok(tag + " connection blocked", js("fetch('https://example.org/').then(()=>false,()=>true)"))
    ok(tag + " states its limits", all(w in js("document.body.innerText") for w in ("Not approved for distribution", "not a diagnosis", "Neither mask is the truth", "not applied for interpretation")))
    for w, h in ((1366, 768), (1920, 1080), (2560, 1440)):
        b.c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
        time.sleep(.35)
        g = js("({w:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,p:window.__sc2.panels()})")
        ok(f"{tag} fits {w}x{h}", g["w"] <= w and g["h"] <= h and len(g["p"]) >= 2 and min(p["h"] for p in g["p"]) > 0.6 * h, g)


def synthetic(a, Browser):
    K = cases(a.out)
    b = Browser(a.browser, "sw", (a.out / "main.html").resolve().as_uri(), a.port)
    try:
        js = b.c.js
        ok("page loads", wait(b) is True)
        common(b, "synthetic")
        ch = js("window.__sc2.checked")
        ok("counts equal the known masks", all(ch["TS"][k] == K["base"][k] and ch["NV"][k] == K["shift"][k] and ch["LM"][k] == K["base"][k] for k in ("n", "lt", "le")), ch)
        cell = lambda r, c: js(f"document.querySelector('#res').rows[{r}].cells[{c}].textContent")  # noqa: E731
        lb, ln = (100 * K[x]["lt"] / K[x]["n"] for x in ("base", "shift"))
        ok("table shows baseline and candidate", (cell(2, 1), cell(2, 2)) == (f"{lb:.2f}", f"{ln:.2f}"), (cell(2, 1), cell(2, 2), lb, ln))
        ok("signed difference", cell(2, 3) == f"{ln - lb:+.3f}", cell(2, 3))
        ok("volume", cell(1, 1) == f"{K['base']['n'] * K['vml']:.0f}", cell(1, 1))
        ok("5 % side from whole counts", cell(4, 1).startswith("at or above 5") == (20 * K["base"]["le"] >= K["base"]["n"]), cell(4, 1))
        p = js("window.__sc2.panels()")
        ok("three linked panels", [x["kind"] for x in p] == ["base", "cand", "dif"] and len({x["slice"] for x in p}) == 1 and len({json.dumps(x["g"]) for x in p}) == 1, p)
        m = js("(()=>{const s=window.__sc2.state.shape,r=[];for(let z=0;z<s[2];z++)for(let y=0;y<s[1];y++)for(let x=0;x<s[0];x++)if(window.__sc2.voxel(x,y,z).hu===3000)r.push([x,y,z]);return r})()", 60)
        ok("marker kept, on the patient's right = left half of the axial image", len(m) == 64 and max(q[0] for q in m) < js("window.__sc2.state.shape[0]") / 2, len(m))
        x, y, z = m[0]
        js(f"(()=>{{const e=document.querySelector('#sl');e.value={z};e.oninput({{target:e}});document.querySelector('#con').checked=false;document.querySelector('#con').onchange({{target:{{checked:false}}}});document.querySelector('#cr').onchange({{target:{{checked:false}}}});window.__sc2.paint()}})()")
        g = js("window.__sc2.panels()[0].g")
        px, py = int(g["x0"] + (x + 1.5) * g["sx"]), int(g["y0"] + (y + 1.5) * g["sy"])
        ok("marker drawn white in every panel", all(min(js(f"window.__sc2.pixel({n},{px},{py})")[:3]) > 240 for n in (0, 1)), (px, py))
        ok("right lung label is on the left of the image", js("(()=>{const s=window.__sc2.state.shape,z=window.__sc2.state.pos[2];let a=0,n=0,b=0,k=0;for(let y=0;y<s[1];y++)for(let x=0;x<s[0];x++){const v=window.__sc2.voxel(x,y,z).mask&3;if(v===1){a+=x;n++}if(v===2){b+=x;k++}}return a/n<b/k})()"))
        js("document.querySelector('#reset').onclick()")
        time.sleep(.2)
        s0 = js("window.__sc2.state")
        d = js("""(()=>{const S=window.__sc2,s=S.state.shape,z=S.state.pos[2],P=S.panels(),g=P[2].g;let bad=0,n=0;for(let y=2;y<s[1]-2;y+=3)for(let x=2;x<s[0]-2;x+=3){const m=S.voxel(x,y,z).mask,a=m&3,b=(m>>2)&3,X=Math.floor(g.x0+(x+.5)*g.sx),Y=Math.floor(g.y0+(y+.5)*g.sy),p=S.pixel(2,X,Y);
          if(Math.abs(x-S.state.pos[0])<3||Math.abs(y-S.state.pos[1])<3||Y<30||Y>P[2].h-40||X<30||X>P[2].w-30)continue;n++;const o=p[0]-p[2]>60,u=p[2]-p[0]>60;if(o!==(a>0&&!b)||u!==(b>0&&!a))bad++}return{bad,n}})()""", 120)
        ok("difference colours match the masks", d["n"] > 200 and d["bad"] == 0, d)
        key(b, "ArrowUp")
        ok("arrow key moves one slice", js("window.__sc2.state.pos[2]") == s0["pos"][2] + 1)
        r = js("(()=>{const r=document.querySelector('.p canvas').getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]})()")
        b.c.call("Input.dispatchMouseEvent", type="mouseWheel", x=r[0], y=r[1], deltaX=0, deltaY=100)
        time.sleep(.3)
        ok("wheel moves back", js("window.__sc2.state.pos[2]") == s0["pos"][2])
        b.c.call("Input.dispatchMouseEvent", type="mouseWheel", x=r[0], y=r[1], deltaX=0, deltaY=-100, modifiers=2)
        time.sleep(.3)
        ok("Ctrl and wheel zoom all panels", js("window.__sc2.state.zoom") > 1.1 and len({json.dumps(q["g"]) for q in js("window.__sc2.panels()")}) == 1)
        for t, bt in (("mousePressed", "left"), ("mouseReleased", "left")):
            b.c.call("Input.dispatchMouseEvent", type=t, x=r[0] + 40, y=r[1] + 20, button=bt, clickCount=1)
        time.sleep(.2)
        q = js("window.__sc2.state.pos")
        ok("click moves the crosshair", q[:2] != s0["pos"][:2])
        for k, pl in (("2", "co"), ("3", "sa"), ("1", "ax")):
            key(b, k)
            ok("plane " + pl + " keeps the position", js("window.__sc2.state.plane") == pl and js("window.__sc2.state.pos") == q)
        key(b, "4")
        ok("all planes: nine panels", len(js("window.__sc2.panels()")) == 9)
        key(b, "d")
        ok("difference panels off", len(js("window.__sc2.panels()")) == 6)
        js("(()=>{const e=document.querySelector('#wl');e.value='40,400';e.onchange({target:e})})()")
        ok("window preset", (js("window.__sc2.state.L"), js("window.__sc2.state.W")) == (40, 400))
        ok("window does not change HU", js("window.__sc2.checked.TS.n") == K["base"]["n"] and js(f"window.__sc2.voxel({x},{y},{z}).hu") == 3000)
        key(b, "m")
        time.sleep(.2)
        ok("identical masks: zero difference", js("window.__sc2.state.cand") == "LM" and (cell(1, 3), cell(2, 3)) == ("0", "0.000"), (cell(1, 3), cell(2, 3)))
        key(b, "r")
        s1 = js("window.__sc2.state")
        ok("reset", all(s1[k] == s0[k] for k in ("pos", "L", "W", "zoom", "pan", "plane", "con", "dif")), s1)
        ok("checklist empty", js("[...document.querySelectorAll('#qa select')].every(e=>e.value==='not reviewed')&&document.querySelectorAll('#qa select').length===8"))
        ok("full screen control", js("!!document.querySelector('#full')&&document.fullscreenEnabled!==undefined"))
        ok("controls are named", js("[...document.querySelectorAll('input,select')].every(e=>e.closest('label')||e.getAttribute('aria-label'))"))
        (a.out / "synthetic.png").write_bytes(__import__("base64").b64decode(b.c.call("Page.captureScreenshot", format="png")["data"]))
        for name in ("missing", "wrong", "damaged"):
            b.c.call("Page.navigate", url=(a.out / f"{name}.html").resolve().as_uri())
            time.sleep(1)
            w = wait(b, 60, {"missing": "SYN-2", "wrong": "SYN-3"}.get(name))
            t = js("document.body.innerText")
            if name == "missing":
                ok("missing mask is stated", w is True and "No mask to compare: the program stopped" in t and "none is replaced by zero" in t and (cell(2, 2), cell(2, 3)) == ("-", "-"), t[:200])
                key(b, "m")
                time.sleep(.2)
                ok("empty mask is stated", "right or left lung empty" in js("document.body.innerText") and cell(4, 3) == "-")
            elif name == "wrong":
                ok("wrong stored value hides the numbers", w is True and "do not agree with the stored measurement" in t and (cell(2, 2), cell(2, 3)) == ("-", "-"), t[:200])
            else:
                ok("damaged data stop the page", str(w).startswith("fail") and "cannot be shown" in t, w)
    finally:
        b.close()


def pages(a, Browser):
    P = [p for p in sorted(a.pages.glob("*.html")) if p.name != "index.html"][a.part::a.parts]
    b = Browser(a.browser, "sw", "about:blank", a.port)
    try:
        for p in P:
            t = time.time()
            b.c.call("Page.navigate", url=p.resolve().as_uri())
            time.sleep(1)
            w = wait(b, 300, p.stem)
            ok(p.stem + " loads", w is True, w)
            if w is not True:
                continue
            common(b, p.stem)
            ok(p.stem + " is the right page", b.c.js("location.pathname.split('/').pop()") == p.name and b.c.js("document.querySelector('#code').textContent") == p.stem)
            ok(p.stem + " two masks compared", len(b.c.js("window.__sc2.checked")) == 3)
            ok(p.stem + " right lung on the left of the image", b.c.js("(()=>{const s=window.__sc2.state.shape,z=window.__sc2.state.pos[2];return[0,2,4].every(q=>{let a=0,n=0,b=0,k=0;for(let y=0;y<s[1];y+=2)for(let x=0;x<s[0];x+=2){const v=(window.__sc2.voxel(x,y,z).mask>>q)&3;if(v===1){a+=x;n++}if(v===2){b+=x;k++}}return a/n<b/k})})()", 60))
            print(p.stem, round(time.time() - t, 1), "s", flush=True)
    finally:
        b.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--pages", type=Path)
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--browser", default="edge", choices=["edge", "chrome"])
    ap.add_argument("--port", type=int, default=9411)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    from test_canvas_viewer import Browser
    synthetic(a, Browser) if a.synthetic else pages(a, Browser)
    (a.out / f"result_{'synthetic' if a.synthetic else 'pages'}_{a.browser}_{a.part}.json").write_text(json.dumps([{"check": n, "passed": c, "note": x} for n, c, x in R], indent=1), encoding="utf-8")
    print(sum(c for _, c, _ in R), "of", len(R), "passed", a.browser)
    return 0 if R and all(c for _, c, _ in R) else 1


if __name__ == "__main__":
    sys.exit(main())
