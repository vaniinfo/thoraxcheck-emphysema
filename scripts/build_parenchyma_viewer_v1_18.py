"""Build viewer page type v1.18 (docs/parenchyma/88) from finished v1.17 pages. Display only: the CT and mask blocks of the v1.17 page are
copied character for character, and every stored value stays. No CT or mask file is opened, nothing is measured, nothing is sent.

Usage: .venv/Scripts/python.exe scripts/build_parenchyma_viewer_v1_18.py --pages runs/PV17_.../PQ-05_clinical.html --out runs/PV18_..."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import parenchyma_viewer_assets_v1_17 as A17  # noqa: E402
import parenchyma_viewer_assets_v1_18 as A18  # noqa: E402
from lung_ct.qct import criterion_v2 as K  # noqa: E402
from lung_ct.qct import reference_display as RD  # noqa: E402

CRITERION = ROOT / "configs/research_criterion_v2.json"
DISPLAY = ROOT / "configs/viewer_reference_display_v1.json"
DATA = re.compile(r'(<script type="application/json" id="pvdata">)(.*?)(</script>)', re.S)
CODE = ("scripts/parenchyma_viewer_assets_v1_18.py", "scripts/build_parenchyma_viewer_v1_18.py", "src/lung_ct/qct/reference_display.py", "configs/viewer_reference_display_v1.json",
        "scripts/parenchyma_viewer_assets_v1_17.py", "scripts/build_parenchyma_viewer_v1_17.py", "src/lung_ct/qct/criterion_v2.py", "configs/research_criterion_v2.json")


def dump(o) -> str:
    return json.dumps(o, separators=(",", ":"))


def convert(page: str) -> tuple[str, dict]:
    """v1.17 page text -> v1.18 page text and its reference block."""
    crit = K.load_criterion(CRITERION)
    cfg = RD.load(DISPLAY, crit)
    m = DATA.search(page)
    data = json.loads(m.group(2))
    if dump(data) != m.group(2):
        raise RuntimeError("page data do not survive reading and writing unchanged")
    if data["criterion_sha256"] != K.criterion_sha256(crit) or "reference" in data:
        raise RuntimeError("the page was not built as v1.17 with the current criterion")
    ref = RD.describe(data["measurements"], data["suitability"], cfg)
    # everything of v1.17 stays in front, the new block is appended
    return A18.apply(page[:m.start(2)] + m.group(2)[:-1] + ',"reference":' + dump(ref) + "}" + page[m.end(2):], [(A17.JS, A18.JS), (A17.CSS, A18.CSS), *A18.PAGE_CHANGES]), ref


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pages", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    out = a.out if a.out.is_absolute() else ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
    pages = []
    for p in a.pages:
        raw = p.read_bytes()
        prev = json.loads(p.with_name(p.stem + ".build.json").read_text(encoding="utf-8"))
        page = raw.decode("utf-8")
        nl = "\r\n" if "\r\n" in page else "\n"          # v1.17 pages are written with Windows line ends
        plain = page.replace("\r\n", "\n")
        if plain.replace("\n", nl) != page:
            raise RuntimeError(f"{p.name}: mixed line ends")
        text, ref = convert(plain)
        text = text.replace("\n", nl)
        (out / p.name).write_bytes(text.encode("utf-8"))
        info = {**{k: v for k, v in prev.items() if k not in ("code_sha256", "built_utc", "bytes", "sha256")}, "page_version": A18.VERSION, "bytes": len(text.encode("utf-8")), "sha256": sha(text.encode("utf-8")),
                "built_from_v117_page_sha256": sha(raw), "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "reference_display_id": ref["id"],
                "status": "proposed candidate; human review pending; not accepted, not frozen, not sent", "code_sha256": {q: sha((ROOT / q).read_bytes()) for q in CODE}}
        (out / f"{p.stem}.build.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        pages.append(info)
        print(f"{p.name}: {len(raw) / 1e6:.1f} MB converted", flush=True)
    man = json.loads((a.pages[0].parent / "build_manifest.json").read_text(encoding="utf-8"))
    man.update(format_version=A18.VERSION, note="local candidate pages; not sent; no scan id in any page", pages=pages)
    (out / "build_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
