"""Prototype and benchmark of an offline FOLDER package vs the standalone v1.12 page (Phase 3 section 7). Local only.

From an existing standalone v1.12 page (no rebuild, no new measurement) it writes two folder variants and compares them with
the standalone page in headless Edge:
  standalone   one HTML file; CT and labels embedded as base64 text (current delivery; the fallback)
  folder_js    small viewer HTML + <code>.data.js (the same base64 in a script file, loaded with <script src>; works from
               file:// with no user action)
  folder_bin   small viewer HTML + <code>.ct.gz and <code>.lab.gz (the exact gzip bytes, no base64). Browsers do not let a
               page opened from file:// read neighbouring files by itself (fetch / XHR are blocked), so the person picks or
               drops the two files once; the page checks their SHA-256 against the values written into the HTML.
Checked per variant: total bytes; time to ready; JS decode time; process memory after garbage collection; HU and label
checksums equal to the build record (exact, lossless); overlay voxel counts on one slice equal to the standalone page.
The viewer code itself is the v1.12 page; only the data loading is patched (prototype, not a new page type).

Usage: .venv/Scripts/python.exe scripts/parenchyma_offline_package_prototype.py --pages <v1.12 page> [...]
Writes runs/PV5_offline_delivery_<time>/ (CT data: local only, never sent).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

DECODE_OLD = """  const bin = atob(el.textContent.trim());
  const u8 = new Uint8Array(bin.length);
  for (let i=0;i<bin.length;i++) u8[i] = bin.charCodeAt(i);"""
DECODE_NEW = """  let u8;
  if (window.PV_FILES && window.PV_FILES[id]) { u8 = window.PV_FILES[id]; }
  else { const txt = el.textContent.trim() || ((window.PV_DATA || {})[id] || ''); const bin = atob(txt); u8 = new Uint8Array(bin.length);
         for (let i=0;i<bin.length;i++) u8[i] = bin.charCodeAt(i); }"""
START_OLD = "start();\n})();"
PICKER = """
async function sha256hex(u8){
  if (!(window.crypto && crypto.subtle)) return null;
  const h = new Uint8Array(await crypto.subtle.digest('SHA-256', u8));
  return Array.from(h).map(b => b.toString(16).padStart(2, '0')).join('');
}
function pickFiles(){
  const box = document.createElement('div');
  box.id = 'pvpick';
  box.style.cssText = 'position:fixed;inset:0;z-index:99;background:#111;color:#eee;display:flex;flex-direction:column;align-items:center;justify-content:center;font:16px system-ui;gap:14px';
  const need = {ct: document.getElementById('ct').dataset.file, lab: document.getElementById('lab').dataset.file};
  box.innerHTML = '<div style="font-size:20px">Open the image data</div><div>Choose or drop the two data files from this folder:<br><b>' + need.ct + '</b> and <b>' + need.lab + '</b></div>'
    + '<label style="padding:12px 22px;background:#2563eb;border-radius:6px;cursor:pointer;font-size:18px">Choose files…<input type="file" multiple accept=".gz" style="display:none"></label><div id="pvpickmsg"></div>';
  document.body.appendChild(box);
  const msg = box.querySelector('#pvpickmsg');
  async function use(files){
    const got = {};
    for (const f of files){ for (const k of ['ct', 'lab']) if (f.name === need[k]) got[k] = new Uint8Array(await f.arrayBuffer()); }
    if (!got.ct || !got.lab){ msg.textContent = 'Please choose both files: ' + need.ct + ' and ' + need.lab; return; }
    for (const k of ['ct', 'lab']){
      const want = document.getElementById(k).dataset.sha256, h = await sha256hex(got[k]);
      if (h !== null && h !== want){ msg.textContent = need[k] + ' is not the file this page was made for (checksum differs).'; return; }
      pv.sha256_checked = (h !== null);
    }
    window.PV_FILES = got; box.remove(); start();
  }
  box.querySelector('input').addEventListener('change', e => use(e.target.files));
  box.addEventListener('dragover', e => e.preventDefault());
  box.addEventListener('drop', e => { e.preventDefault(); use(e.dataTransfer.files); });
}
if (!document.getElementById('ct').textContent.trim() && !(window.PV_DATA && window.PV_DATA.ct)) pickFiles(); else start();
})();"""


def blob_re(key):
    return re.compile(r"(<script type=\"application/octet-stream\" id=\"%s\" data-meta='.*?')>(.*?)</script>" % key, re.S)


def make_variants(page: Path, out: Path) -> dict:
    txt = page.read_text(encoding="utf-8")
    code = page.stem.split("_")[0]
    assert DECODE_OLD in txt and txt.rstrip().count(START_OLD) >= 1
    b64 = {k: blob_re(k).search(txt).group(2).strip() for k in ("ct", "lab")}
    raw = {k: base64.b64decode(v) for k, v in b64.items()}
    patched = txt.replace(DECODE_OLD, DECODE_NEW)
    i = patched.rfind(START_OLD)
    patched = patched[:i] + PICKER.lstrip("\n") + patched[i + len(START_OLD):]
    res = {"standalone": {"files": [page], "url": page}}
    # folder_js
    d = out / "folder_js" / code
    d.mkdir(parents=True, exist_ok=True)
    h = patched
    for k in ("ct", "lab"):
        h = blob_re(k).sub(lambda m: m.group(1) + "></script>", h)
    h = h.replace('<script type="application/json" id="pvdata">', f'<script src="{code}.data.js"></script>\n<script type="application/json" id="pvdata">', 1)
    (d / "open_viewer.html").write_text(h, encoding="utf-8")
    (d / f"{code}.data.js").write_text("window.PV_DATA = " + json.dumps(b64) + ";\n", encoding="utf-8")
    res["folder_js"] = {"files": [d / "open_viewer.html", d / f"{code}.data.js"], "url": d / "open_viewer.html"}
    # folder_bin
    d = out / "folder_bin" / code
    d.mkdir(parents=True, exist_ok=True)
    h = patched
    for k in ("ct", "lab"):
        fn = f"{code}.{k}.gz"
        (d / fn).write_bytes(raw[k])
        sh = hashlib.sha256(raw[k]).hexdigest()
        h = blob_re(k).sub(lambda m, fn=fn, sh=sh: m.group(1) + f" data-file='{fn}' data-sha256='{sh}'></script>", h)
    (d / "open_viewer.html").write_text(h, encoding="utf-8")
    (d / "README.txt").write_text("Double-click open_viewer.html, then choose (or drop) the two .gz files of this folder when asked.\n"
                                  "Everything stays on this computer. Local study-team prototype; not for distribution.\n", encoding="utf-8")
    res["folder_bin"] = {"files": [d / "open_viewer.html", d / f"{code}.ct.gz", d / f"{code}.lab.gz", d / "README.txt"], "url": d / "open_viewer.html",
                         "data_files": [str(d / f"{code}.ct.gz"), str(d / f"{code}.lab.gz")]}
    return res


def measure(variant: str, v: dict, port: int, build: dict) -> dict:
    from parenchyma_viewer_quality import wait, PV_READY
    from test_canvas_viewer import Browser
    b = Browser("edge", "sw", "about:blank", port)
    try:
        c = b.c
        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.enable")
        t0 = time.time()
        c.call("Page.navigate", url=Path(v["url"]).resolve().as_uri())
        pick_s = None
        if variant == "folder_bin":
            for _ in range(600):
                time.sleep(0.1)
                try:
                    if c.js("!!document.querySelector('#pvpick input')"):
                        break
                except Exception:
                    pass
            pick_s = round(time.time() - t0, 2)
            doc = c.call("DOM.getDocument")
            node = c.call("DOM.querySelector", nodeId=doc["root"]["nodeId"], selector="#pvpick input")
            c.call("DOM.setFileInputFiles", files=v["data_files"], nodeId=node["nodeId"])
        st = wait(c, PV_READY)
        ready_s = round(time.time() - t0, 2)
        r = {"ready": bool(st.get("ready")), "error": st.get("err"), "ready_s": ready_s, "picker_shown_s": pick_s}
        r["timings"] = c.js("window.__pv.timings")
        r["checksum_equal_build"] = c.js("window.__pv.checksum()") == build["checksum"]
        r["sha256_checked_in_page"] = c.js("window.__pv.sha256_checked === true") if variant == "folder_bin" else None
        r["overlay_counts"] = c.js("(() => { const s = window.__pv.S.cur[2]; const o = {}; for (const k of Object.keys(window.__pv.S.ov)) "
                                   "o[k] = window.__pv.countSlice('ax', s, k, 'D'); return o; })()")
        r["memory_after_load"] = b.gc_mem()
        r["browser"] = b.version
        return r
    finally:
        b.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", nargs="+", required=True, type=Path)
    ap.add_argument("--port", type=int, default=9960)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = ROOT / "runs" / f"PV5_offline_delivery_{datetime.now():%Y%m%d_%H%M%S}"
    out.mkdir(parents=True)
    R = {"kind": "offline delivery prototype benchmark; headless Edge; single run per variant; local only", "pages": {}}
    port = a.port
    for page in a.pages:
        page = page if page.is_absolute() else ROOT / page
        build = json.loads(page.with_suffix(".build.json").read_text(encoding="utf-8"))
        vs = make_variants(page, out)
        rec = {}
        for name, v in vs.items():
            port += 1
            m = measure(name, v, port, build)
            m["total_bytes"] = sum(Path(f).stat().st_size for f in v["files"])
            m["files"] = {Path(f).name: Path(f).stat().st_size for f in v["files"]}
            rec[name] = m
            print(page.stem, name, m["ready"], m["ready_s"], "s", round(m["total_bytes"] / 1e6, 1), "MB", m["memory_after_load"], m["checksum_equal_build"], flush=True)
        oc = rec["standalone"]["overlay_counts"]
        for name in rec:
            rec[name]["overlay_counts_equal_standalone"] = rec[name]["overlay_counts"] == oc
        R["pages"][page.stem] = rec
    (out / "benchmark.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
