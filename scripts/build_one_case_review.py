"""Local START_HERE page for the one-case review (docs/parenchyma/74): links to the two existing pages, the checklists of document 74 and a
local "save answers" button. No CT, no network, nothing sent. Output: local/human_review/START_HERE_side_by_side.html (never in Git).

Usage: .venv/Scripts/python.exe scripts/build_one_case_review.py --page1 runs/PD4_.../pages/PQ-05_clinical.html --page2 runs/PV17_.../PQ-05_clinical.html"""
from __future__ import annotations

import argparse
import html
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs/parenchyma/74_one_case_review.md"
OUT = ROOT / "local/human_review/START_HERE_side_by_side.html"
CODES = ["", "Pass", "Concern", "Fail", "Cannot assess"]


def rows(text: str, prefix: str) -> list:
    return [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in text.splitlines() if re.match(rf"\| {prefix}\d+ \|", ln)]


def table(rs: list) -> str:
    sel = "<select>" + "".join(f"<option>{c}</option>" for c in CODES) + "</select>"
    return "<table>" + "".join(f'<tr data-id="{r[0]}"><td>{r[0]}</td><td>{html.escape(r[1])}' + (f"<br><small>Fail if: {html.escape(r[2])}</small>" if len(r) > 2 else "")
                               + f'</td><td>{sel}</td><td><input class="note" placeholder="What did you see? Image number?"></td></tr>' for r in rs) + "</table>"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page1", type=Path, required=True)
    ap.add_argument("--page2", type=Path, required=True)
    a = ap.parse_args()
    t = DOC.read_text(encoding="utf-8")
    T, A = rows(t, "T"), rows(t, "A")
    if (len(T), len(A)) != (11, 7):
        raise SystemExit("checklist of document 74 not read completely")
    link = []
    for p, ver in ((a.page1, "v1.15"), (a.page2, "v1.17")):
        p = p if p.is_absolute() else ROOT / p
        with open(p, encoding="utf-8") as f:
            if f'content="{ver}"' not in f.read(4000):
                raise SystemExit(f"{p.name}: not a {ver} page")
        link.append(Path(os.path.relpath(p, OUT.parent)).as_posix())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>One-case review</title>
<style>body{{font:16px/1.5 system-ui;max-width:1000px;margin:2em auto;padding:0 1em;color:#222}}table{{border-collapse:collapse;width:100%}}td{{border:1px solid #ccc;padding:6px;vertical-align:top}}
.b{{display:inline-block;padding:.7em 1.1em;margin:.3em .6em .3em 0;background:#1d4f7c;color:#fff;border:0;border-radius:6px;text-decoration:none;font-size:1em;cursor:pointer}}.note{{width:16em}}.w{{background:#fff4d6;padding:.8em;border-left:4px solid #c90}}</style>
<h1>Start here: one scan, two versions</h1>
<p class="w">Research software. Not a diagnosis, not validated. No person has checked the masks. Look only on this workstation, with the study lead's permission. Never send, screenshot or upload a page, or paste it into an AI tool.</p>
<p><a class="b" target="_blank" href="{html.escape(link[0])}">1. Open the first demonstration (v1.15)</a><a class="b" target="_blank" href="{html.escape(link[1])}">2. Open the candidate (v1.17, not accepted)</a></p>
<p>Put the two windows side by side: Windows key + left arrow, then right arrow. On page 2, set <b>Voxels counted</b> to <b>below −950 HU</b> before you compare numbers.</p>
<p><b>Pass</b> = looked at, no problem. <b>Concern</b> = usable, but doubtful. <b>Fail</b> = wrong or not usable. <b>Cannot assess</b> = not visible or outside your training; this is a proper answer.</p>
<p>Role: <select id="role"><option></option><option>Student</option><option>Study lead</option><option>Radiologist</option><option>Chest physician</option></select> Initials: <input id="ini" size="5"> Date: <input id="dat" type="date"></p>
<h2>Technical checks: student or study lead</h2>{table(T)}
<h2>Anatomy: radiologist or chest physician only</h2><p>Write the answer in the note. Use Pass, Concern, Fail or Cannot assess for your overall view of each question.</p>{table(A)}
<p><button class="b" id="save">Save answers</button> <span id="msg"></span></p>
<p>The browser saves a CSV file. Move it to <code>local\\human_review\\</code>. Unanswered lines are saved as NOT ANSWERED. Nothing leaves this computer. Close the page only after saving.</p>
<script>
document.getElementById('save').onclick = () => {{
  const v = i => document.getElementById(i).value, m = document.getElementById('msg');
  if (!v('role') || !v('ini') || !v('dat')) {{ m.textContent = 'Please fill in role, initials and date first.'; return; }}
  const clinical = ['Radiologist','Chest physician'].includes(v('role')), trs = [...document.querySelectorAll('tr[data-id]')];
  if (!clinical && trs.some(t => t.dataset.id[0] === 'A' && t.querySelector('select').value)) {{ m.textContent = 'The anatomy part is for a radiologist or chest physician. Please clear it.'; return; }}
  const q = s => '"' + String(s).replace(/^([=+@-])/, "'$1").replace(/"/g, '""') + '"';
  const out = [['case','pages','role','initials','date','item','answer','note']].concat(trs.map(t => ['PQ-05','v1.15 and v1.17',v('role'),v('ini'),v('dat'),t.dataset.id,t.querySelector('select').value || 'NOT ANSWERED',t.querySelector('.note').value]));
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\\ufeff' + out.map(r => r.map(q).join(',')).join('\\r\\n')], {{type:'text/csv'}}));
  a.download = 'one_case_review_' + v('ini').replace(/\\W/g,'') + '_' + v('dat') + '.csv'; a.click(); m.textContent = 'Saved to the download folder.';
}};
</script></html>""", encoding="utf-8")
    print(OUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
