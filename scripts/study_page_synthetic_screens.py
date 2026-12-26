"""Screenshots of the study reading page for EXTERNAL review, made on a synthetic phantom (no patient image; Phase 5 brief
section 8: "synthetic-image or empty-viewer screenshots").

The phantom is a made-up chest-like volume (body ellipse 0 HU, two lung ellipsoids -850 HU with a few -980 HU holes,
a 'spine' cylinder +400 HU), 1 x 1 x 2.5 mm, RAS affine. It is built locally, the page is built with the same builder as
the pilot pages (build_viewer_page.py --study-form, reading id DEMO01 / DEMOC1), opened in Edge with software rendering
(no GPU use), and captured in these states: open (empty form), consistency warning shown, saved and locked, stage C gate.
Downloads are denied by the test browser. Writes runs/EM22_synthetic_screens_<time>/{*.png, phantom.nii.gz, run_manifest.json}.
"""
from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from test_canvas_viewer import Browser, wait_ready  # noqa: E402


def phantom(path: Path) -> None:
    nx, ny, nz = 320, 260, 120
    x, y, z = np.meshgrid(np.arange(nx) - nx / 2, np.arange(ny) - ny / 2, (np.arange(nz) - nz / 2) * 2.5, indexing="ij")
    v = np.full((nx, ny, nz), -1000, np.int16)
    v[(x / 150) ** 2 + (y / 110) ** 2 <= 1] = 0
    for cx in (-70, 70):
        v[((x - cx) / 55) ** 2 + ((y + 5) / 80) ** 2 + (z / 130) ** 2 <= 1] = -850
    rng = np.random.default_rng(20261222)
    for _ in range(40):
        cx, cy, cz = rng.choice([-70, 70]) + rng.uniform(-35, 35), rng.uniform(-60, 50), rng.uniform(-90, 90)
        v[(x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 <= rng.uniform(16, 64)] = -980
    v[((x) / 14) ** 2 + ((y - 85) / 14) ** 2 <= 1] = 400
    aff = np.diag([1.0, 1.0, 2.5, 1.0])
    nib.save(nib.Nifti1Image(v, aff), str(path))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = ROOT / "runs" / f"EM22_synthetic_screens_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out.mkdir(parents=True)
    ph = out / "phantom.nii.gz"
    phantom(ph)
    shots = {}
    for rid, stage, extra in (("DEMO01", "A", []), ("DEMOC1", "C", ["--pair-with", "DEMOC2"])):
        page = out / f"{rid}.html"
        subprocess.run([sys.executable, str(ROOT / "scripts/build_viewer_page.py"), "--study-form", "configs/emphysema_review_form_v1_1.json",
                        "--reading-id", rid, "--ct-file", str(ph), "--stage", stage, "--out", str(page), *extra], cwd=ROOT, check=True, capture_output=True)
        b = Browser("edge", "sw", page.as_uri(), 9671)
        c = b.c

        def shot(name):
            (out / name).write_bytes(base64.b64decode(c.call("Page.captureScreenshot", format="png")["data"]))
            shots[name] = hashlib.sha256((out / name).read_bytes()).hexdigest()
        try:
            wait_ready(b)
            time.sleep(1.0)
            c.js("(() => { window.confirm = () => true; window.alert = () => {}; })()")
            if stage == "A":
                shot("01_stageA_open_empty_form.png")
                c.js("(() => { const v = window.__viewer; v.setSlab('native'); v.markSet('axial', 60, 100, 120, 8); })()")
                for k, val in (("emphysema_presence", "absent"), ("cle_grade", "mild"), ("pse_grade", "absent"), ("ple", "absent")):
                    c.js(f"window.__study.set({json.dumps(k)}, {json.dumps(val)})")
                c.js("document.querySelector('#formwarn').scrollIntoView()")
                time.sleep(0.4)
                shot("02_stageA_consistency_warning.png")
                c.js("window.__study.set('cle_grade', 'indeterminate')")
                for k, val in (("bullae", "absent"), ("reconstruction_limits", "no"), ("confidence", "medium")):
                    c.js(f"window.__study.set({json.dumps(k)}, {json.dumps(val)})")
                c.js("document.getElementById('readerrole').value = 'R1'; document.getElementById('readerrole').dispatchEvent(new Event('input'));")
                c.js("window.__study.save()")
                c.js("document.querySelector('#lockcard').scrollIntoView()")
                time.sleep(0.4)
                shot("03_stageA_saved_and_locked.png")
            else:
                shot("04_stageC_gate_before_confirmation.png")
                c.js("document.getElementById('gateok').click()")
                time.sleep(0.4)
                shot("05_stageC_after_confirmation.png")
            c.js("localStorage.clear()")
        finally:
            b.close()
        page.unlink()          # the html embeds only the phantom, but the screenshots are the deliverable
    (out / "run_manifest.json").write_text(json.dumps({
        "run_id": out.name, "created_utc": datetime.now(timezone.utc).isoformat(), "purpose": "external-review screenshots of the study page on a synthetic phantom; no patient image",
        "phantom_sha256": hashlib.sha256(ph.read_bytes()).hexdigest(), "form": "configs/emphysema_review_form_v1_1.json", "browser": "edge, software rendering",
        "screenshots_sha256": shots}, indent=1), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT)}  {len(shots)} screenshots")
    return 0


if __name__ == "__main__":
    sys.exit(main())
