"""Repository privacy audit: what WOULD be committed, checked for restricted content. Run before every commit.

Candidate files = everything in the working tree that .gitignore does not exclude (listed with a throw-away git index in
the system temp folder; this repository itself is not initialised or staged by the audit). --root audits another folder.

Dataset identifiers are searched in file contents and in every file and folder name, by independent methods:
  pattern   the CT-RATE prefix + number in any spelling (separators _ - . %5F, upper case, inside longer names, after an
            escape such as backslash-n), with or without the scan suffix
  suffix    a number with only the scan suffix (<n>_a_<k>), the prefix dropped
  squashed  the text with every separator removed, so unusual separators do not hide an identifier
  known     (local only) numbers of the scans in config/case_ids.local.json after a word such as case / scan / patient / pair,
            in a comma list of such numbers, or in a run name. Bare numbers cannot be found without that map.
  encoded   base64 and hexadecimal runs are decoded and searched too
Numbers from 90000 up are synthetic by convention (CT-RATE has no such patient) and are the only ones allowed in tests.

Other ERRORs: imaging data (extensions, signatures, data URIs, encoded payloads), credentials, e-mail addresses, reader names
(SHA-256 of lower-case words, config/reader_name_hashes.local.txt), study-team paths, files over 2 MB, unscannable types.
WARN (review): absolute local paths; case names of other public datasets.
Findings are redacted: file, line and method, never the identifier.

Usage:
  python scripts/privacy_audit.py [--root DIR] [--list FILE]   report; exit 1 if any ERROR (--list writes the candidate list)
  python scripts/privacy_audit.py --write-d4-block             add files with ids or reader names to the D4 block of .gitignore
Report: local/privacy_audit/report.json (git-ignored).
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SYNTHETIC_FROM = 90000
NOT_IDS = ("valid1_laa950",)            # overlay file name part written by scripts/emphysema_quant.py (region name, not a scan)
SEP = r"(?:[_\-.]|%5[Ff]|\\_)?"
ID_PATH = re.compile(r"(?<![A-Za-z])(?:valid|train)/(\d{1,6})/[a-e]/\d{1,2}(?!\d)", re.I)
SUFFIX = rf"(?:{SEP}[a-z]{SEP}\d{{1,2}}(?!\d))"
ID_PATTERN = re.compile(rf"(?:(?<![A-Za-z])|(?<=\\[nrt]))(?:valid|train){SEP}(\d{{1,6}})(?![\d,]\d)", re.I)
ID_SPACED = re.compile(rf"\b(?:valid|train) (\d{{1,6}}){SUFFIX}", re.I)
ID_SUFFIX_ONLY = re.compile(r"(?<![A-Za-z0-9.])(\d{1,5})_[a-e](?:_\d{1,2})?(?![A-Za-z0-9])")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[a-z]{2,}\b")
HF = re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")
KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
DATA_URI = re.compile(r"data:(?:image|application)/[a-z0-9.+-]+;base64,[A-Za-z0-9+/=]{200,}")
B64RUN = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")
HEXRUN = re.compile(r"\b(?:[0-9a-fA-F]{2}){16,}\b")
ABS = re.compile(r"(?:\b[A-Za-z]:[\\/]{1,2}|(?<![\w.])/[a-z]/)(?:Users|hari|datasets|tools)[\\/]|_workarea_", re.I)
PUBLIC_CASE = re.compile(r"\b(?:coronacases|radiopaedia)_\d+|\bLIDC-IDRI-\d+", re.I)
SIGNATURES = ((b"\x1f\x8b", 0), (b"\x89PNG", 0), (b"\xff\xd8\xff", 0), (b"DICM", 128), (b"n+1\0", 344), (b"ni1\0", 344), (b"PK\x03\x04", 0), (b"%PDF", 0))
BAD_EXT = {".nii", ".gz", ".dcm", ".npy", ".npz", ".png", ".jpg", ".jpeg", ".gif", ".zip", ".pdf", ".html", ".htm", ".pt", ".pth",
           ".safetensors", ".bin", ".h5", ".mha", ".nrrd", ".tif", ".tiff", ".docx", ".xlsx", ".mp4", ".7z", ".tar"}
TEXT_EXT = {".py", ".md", ".txt", ".json", ".csv", ".toml", ".cfg", ".ini", ".yml", ".yaml", ".js", ".css", ".jsonl", ".tsv", ".bat", ".sh", ""}


def is_real(num: str) -> bool:
    return int(num) < SYNTHETIC_FROM


def known_numbers() -> set[str]:
    f = REPO / "config" / "case_ids.local.json"
    if not f.exists():
        return set()
    return {v.split("_")[1] for v in json.loads(f.read_text(encoding="utf-8"))["cases"].values() if len(v.split("_")[1]) >= 3}


def known_regex(known: set[str]) -> re.Pattern | None:
    if not known:
        return None
    alt = "|".join(sorted(known, key=len, reverse=True))
    unit = r"(?!\d|[.,]\d|\s*(?:%|HU|mL|mm|ms|MB|GB|KB|px|scans|patients|pairs|cases|files|slices|voxels|images|answers|development|\())"
    return re.compile(rf"(?:\b(?:case|scan|patient|pair|subject)s?\s+(?:{alt}){unit}|(?<![A-Za-z])em(?:{alt})(?!\d)|(?<![\d.,])(?:{alt}),\s(?:{alt})(?:,|\s(?:and|or)|\)))", re.I)


def squashed_ids(text: str) -> int:
    """Remove every separator and look for prefix + number + scan suffix; written without the patterns above on purpose."""
    n = 0
    for line in text.lower().splitlines():
        s = "".join(ch for ch in line if ch.isalnum())
        for pre in ("valid", "train"):
            i = s.find(pre)
            while i >= 0:
                j = i + len(pre)
                k = j
                while k < len(s) and s[k].isdigit():
                    k += 1
                if 1 <= k - j <= 5 and k + 1 < len(s) and s[k] in "abcde" and s[k + 1].isdigit() and (k + 2 == len(s) or not s[k + 2].isdigit()) \
                        and int(s[j:k]) < SYNTHETIC_FROM and pre + s[j:k] + s[k:k + 2] not in "".join(c for c in line if c.isalnum() or c == " ").split(" "):
                    n += line.count(s[j:k] + "_" + s[k]) or line.count(s[j:k] + "-" + s[k]) or line.count(s[j:k] + s[k:k + 2]) or line.count(s[j:k] + " " + s[k])
                i = s.find(pre, i + 1)
    return n


def find_ids(text: str, known: re.Pattern | None = None) -> list[tuple[int, str]]:
    """(line number, method) for every identifier-like occurrence. Never returns the identifier."""
    out = []
    for i, line in enumerate(text.splitlines() or [text], 1):
        l = line
        for a in NOT_IDS:
            l = l.replace(a, "")
        for rx, how in ((ID_PATTERN, "pattern"), (ID_SPACED, "pattern"), (ID_PATH, "pattern"), (ID_SUFFIX_ONLY, "suffix")):
            out += [(i, how)] * sum(is_real(m[1]) for m in rx.finditer(l))
        if known:
            out += [(i, "known")] * len(known.findall(l))
        if not any(x[0] == i for x in out) and squashed_ids(l):
            out.append((i, "squashed"))
    return out


def decoded_blobs(text: str):
    for rx, dec in ((HEXRUN, binascii.unhexlify), (B64RUN, lambda s: base64.b64decode(s + "=" * (-len(s) % 4)))):
        for m in rx.finditer(text):
            try:
                yield text.count("\n", 0, m.start()) + 1, dec(m[0]), len(m[0])
            except (binascii.Error, ValueError):
                continue


def signature(b: bytes) -> bool:
    return any(b[o:o + len(s)] == s for s, o in SIGNATURES)


def reader_hashes() -> set[str]:
    f = REPO / "config" / "reader_name_hashes.local.txt"  # git-ignored: short-name hashes can be guessed
    return {l.strip() for l in f.read_text(encoding="utf-8").splitlines() if re.fullmatch(r"[0-9a-f]{64}", l.strip())} if f.exists() else set()


def candidates(root: Path = REPO) -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        g = ["git", f"--git-dir={td}/g", f"--work-tree={root}"]
        subprocess.run(["git", "init", "-q", "--bare", f"{td}/g"], check=True)
        r = subprocess.run(g + ["ls-files", "--others", "--exclude-standard", "-z"], capture_output=True, text=True, encoding="utf-8", check=True, cwd=root)
    return sorted(x for x in r.stdout.split("\0") if x)


def decode(b: bytes) -> str:
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", errors="ignore")
    return b.decode("utf-8-sig", errors="ignore")


def audit(files: list[str], root: Path = REPO) -> list[dict]:
    hashes, known = reader_hashes(), known_regex(known_numbers())
    out = []

    def add(f, level, what, n=1, lines=()):
        out.append({"file": f, "level": level, "check": what, "count": n, "lines": sorted(set(lines))[:20]})

    for no, f in enumerate(files, 1):
        p = root / f
        shown = f
        if any(find_ids(part) for part in Path(f).parts):
            shown = f"<name withheld: candidate {no}, sha256 {hashlib.sha256(f.encode()).hexdigest()[:12]}>"
            add(shown, "ERROR", "scan identifier in file or folder name")
        if "_study_team_only" in f or "local_only" in f:
            add(shown, "ERROR", "study-team-only path")
        ext = "".join(p.suffixes[-1:]).lower()
        if ext in BAD_EXT:
            add(shown, "ERROR", f"image / volume / archive / page extension {ext}")
        raw = p.read_bytes()
        if len(raw) > 2_000_000:
            add(shown, "ERROR", f"file larger than 2 MB ({len(raw)} bytes)")
        if signature(raw):
            add(shown, "ERROR", "binary image / archive signature")
        if ext not in TEXT_EXT and ext not in (".html", ".htm"):
            if ext not in BAD_EXT:
                add(shown, "ERROR", f"file type not scanned by the audit ({ext})")
            continue
        t = decode(raw)
        ids = find_ids(t, known)
        for how in sorted({h for _, h in ids}):
            hit = [i for i, h in ids if h == how]
            add(shown, "ERROR", f"scan identifiers in content ({how})", len(hit), hit)
        for line, blob, n in decoded_blobs(t):
            if signature(blob):
                add(shown, "ERROR", "encoded image / archive payload", 1, [line])
            elif n >= 4000:
                add(shown, "ERROR", "long encoded run (possible embedded data)", 1, [line])
            elif find_ids(blob.decode("latin-1")) and sum(32 <= c < 127 or c in (9, 10, 13) for c in blob) > 0.95 * len(blob):
                add(shown, "ERROR", "scan identifiers in encoded text", 1, [line])
        for rx, what in ((EMAIL, "e-mail address"), (HF, "Hugging Face token"), (KEY, "private key"), (DATA_URI, "embedded data URI")):
            hit = [t.count("\n", 0, m.start()) + 1 for m in rx.finditer(t)]
            if hit:
                add(shown, "ERROR", what, len(hit), hit)
        if hashes:
            words = {w.lower() for w in re.findall(r"[A-Za-z]{3,}", t + " " + f)}
            if any(hashlib.sha256(w.encode()).hexdigest() in hashes for w in words):
                add(shown, "ERROR", "reader name")
        for rx, what in ((ABS, "absolute local path"), (PUBLIC_CASE, "case name of another public dataset")):
            hit = [t.count("\n", 0, m.start()) + 1 for m in rx.finditer(t)] if f != "scripts/privacy_audit.py" else []
            if hit:
                add(shown, "WARN", what, len(hit), hit)
    return out


def write_d4_block(findings: list[dict]) -> int:
    files = {x["file"] for x in findings if x["check"].startswith(("scan identifiers", "reader name"))}
    withheld = [f for f in files if f.startswith("<")]
    if withheld:
        raise SystemExit(f"{len(withheld)} file(s) have an identifier in their name: rename them or add a pattern to the D4 block by hand")
    gi = REPO / ".gitignore"
    t = gi.read_text(encoding="utf-8")
    a, b = t.index("# BEGIN D4\n") + len("# BEGIN D4\n"), t.index("# END D4")
    # keep every path already listed: taking a file out of the D4 block is a review decision, never automatic
    kept = {ln[1:] for ln in t[a:b].splitlines() if ln.startswith("/")}
    pats = sorted(files | kept)
    gi.write_text(t[:a] + "".join(f"/{x}\n" for x in pats) + t[b:], encoding="utf-8", newline="\n")
    return len(pats)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=REPO)
    ap.add_argument("--list", type=Path)
    ap.add_argument("--write-d4-block", action="store_true")
    a = ap.parse_args()
    root = a.root.resolve()
    files = candidates(root)
    fnd = audit(files, root)
    if a.write_d4_block:
        print(f"D4 block: {write_d4_block(fnd)} paths excluded pending review")
        files = candidates(root)
        fnd = audit(files, root)
    if a.list:
        a.list.write_text("\n".join(files) + "\n", encoding="utf-8")
    rep = {"root": "repository" if root == REPO else "other", "candidate_files": len(files), "errors": sum(x["level"] == "ERROR" for x in fnd),
           "warnings": sum(x["level"] == "WARN" for x in fnd),
           "reader_name_check": "active" if reader_hashes() else "INACTIVE (config/reader_name_hashes.local.txt missing)",
           "known_number_check": "active" if known_numbers() else "INACTIVE (config/case_ids.local.json missing)", "findings": fnd}
    d = REPO / "local" / "privacy_audit"
    d.mkdir(parents=True, exist_ok=True)
    (d / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "findings"}))
    for (lv, ck), n in sorted(Counter((x["level"], x["check"]) for x in fnd).items()):
        print(f"{lv}: {ck}: {n} file(s)")
    for x in fnd:
        if x["level"] == "ERROR":
            print(f"  {x['file']}: {x['check']} x{x['count']} lines {x['lines']}")
    return 1 if rep["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
