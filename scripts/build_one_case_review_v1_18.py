"""Local START_HERE page for v1.18 (docs/parenchyma/89): the same scan in v1.17 and v1.18, checklists of documents 74 and 89, local "save answers".
No CT, no network, nothing sent. Output: local/human_review/START_HERE_v1_18.html (never in Git). The entry page of v1.17 is not touched.

Usage: .venv/Scripts/python.exe scripts/build_one_case_review_v1_18.py --page1 runs/PV17_.../PQ-05_clinical.html --page2 runs/PV18_.../PQ-05_clinical.html [--history runs/PD4_.../PQ-05_clinical.html]"""
from __future__ import annotations

import argparse
import html
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_one_case_review as B  # noqa: E402

DOC = ROOT / "docs/parenchyma/89_v1_18_review_sheet.md"
OUT = ROOT / "local/human_review/START_HERE_v1_18.html"


def swap(text: str, changes) -> str:
    for old, new in changes:
        if text.count(old) != 1:
            raise RuntimeError(f"expected one match, found {text.count(old)}: {old[:80]}")
        text = text.replace(old, new)
    return text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for n in ("page1", "page2"):
        ap.add_argument("--" + n, type=Path, required=True)
    ap.add_argument("--history", type=Path)
    a = ap.parse_args()
    old, new = B.DOC.read_text(encoding="utf-8"), DOC.read_text(encoding="utf-8")
    T, A, V = B.rows(old, "T")[:10], B.rows(old, "A"), B.rows(new, "V")
    if (len(T), len(A), len(V)) != (10, 7, 7):
        raise SystemExit("checklists not read completely")
    link = {}
    for p, ver in ((a.page1, "v1.17"), (a.page2, "v1.18"), (a.history, "v1.15")):
        if p is None:
            continue
        p = p if p.is_absolute() else ROOT / p
        with open(p, encoding="utf-8") as f:
            if f'content="{ver}"' not in f.read(4000):
                raise SystemExit(f"{p.name}: not a {ver} page")
        link[ver] = html.escape(Path(os.path.relpath(p, OUT.parent)).as_posix())
    js = (ROOT / "scripts/build_one_case_review.py").read_text(encoding="utf-8")
    js = js[js.index("<script>"):js.index("</html>")].replace("{{", "{").replace("}}", "}").replace("\\\\", "\\")
    js = swap(js, [("'v1.15 and v1.17'", "'v1.17 and v1.18'"), ("'one_case_review_'", "'one_case_review_v1_18_'")])
    style = B.ROOT / "scripts/build_one_case_review.py"
    css = style.read_text(encoding="utf-8")
    css = css[css.index("<style>"):css.index("</style>") + 8].replace("{{", "{").replace("}}", "}")
    hist = f'<p>History only: <a target="_blank" href="{link["v1.15"]}">first demonstration, v1.15</a>. It still names the old 15 % proposal.</p>' if "v1.15" in link else ""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>One-case review, v1.18</title>
{css}
<h1>Start here: one scan, v1.17 and v1.18</h1>
<p class="w">Research software. Not a diagnosis, not validated. No person has checked the masks or tested these pages. The 5% line is for research discussion only. Look only on this workstation, with the study lead's permission. Never send, screenshot or upload a page, or paste it into an AI tool.</p>
<p><a class="b" target="_blank" href="{link['v1.17']}">1. Open v1.17 (comparison hidden)</a><a class="b" target="_blank" href="{link['v1.18']}">2. Open v1.18 (comparison shown; proposed, not accepted)</a></p>{hist}
<p>Put the two windows side by side: Windows key + left arrow, then right arrow. Both pages open with the same method and the same counting rule. All measured values must be equal. Only the box about the 5% line, the table "Compare the four measurements" and the CSV file differ.</p>
<p>"Below 5%" does not mean healthy. "At or above 5%" does not mean emphysema.</p>
<p><b>Pass</b> = looked at, no problem. <b>Concern</b> = usable, but doubtful. <b>Fail</b> = wrong or not usable. <b>Cannot assess</b> = not visible or outside your training; this is a proper answer.</p>
<p>Role: <select id="role"><option></option><option>Student</option><option>Study lead</option><option>Radiologist</option><option>Chest physician</option></select> Initials: <input id="ini" size="5"> Date: <input id="dat" type="date"></p>
<h2>New in v1.18: everyone</h2>{B.table(V)}
<h2>Technical checks: student or study lead</h2>{B.table(T)}
<h2>Anatomy: radiologist or chest physician only</h2><p>Write the answer in the note. Use Pass, Concern, Fail or Cannot assess for your overall view of each question.</p>{B.table(A)}
<p><button class="b" id="save">Save answers</button> <span id="msg"></span></p>
<p>The browser saves a CSV file. Move it to <code>local\\human_review\\</code>. Unanswered lines are saved as NOT ANSWERED. Nothing leaves this computer. Close the page only after saving.</p>
{js}</html>""", encoding="utf-8")
    print(OUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
