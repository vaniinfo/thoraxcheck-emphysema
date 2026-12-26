"""The committed blinded viewer builder (v2s1) must stay code-identical to the frozen original (docs/BLINDED_VIEWER_VERSIONS.md)."""
import ast
import hashlib
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
SUCCESSOR, ORIGINAL = SCRIPTS / "build_blinded_viewer_v2s1.py", SCRIPTS / "build_blinded_viewer.py"
ORIGINAL_SHA256 = "aef0b0c5cb7ddf753287ad50757c1b3390f28bf2111117f06acc9582709421c0"
CODE_SHA256 = "f9c7bfd9b6d26c3e5a67754e06fcb215c2207d8976a36e946638eb70582d702f"      # of the original: everything after the module docstring, LF line ends


def code_text(p: Path) -> str:
    return p.read_text(encoding="utf-8").split('"""', 2)[2]


def test_code_after_the_docstring_is_the_frozen_code():
    assert hashlib.sha256(code_text(SUCCESSOR).encode("utf-8")).hexdigest() == CODE_SHA256


def test_usage_example_is_synthetic():
    doc = ast.get_docstring(ast.parse(SUCCESSOR.read_text(encoding="utf-8")))
    assert "valid_90001_a_1" in doc and ORIGINAL_SHA256[:16] in doc


@pytest.mark.skipif(not ORIGINAL.exists(), reason="the frozen original is kept in the restricted local archive only")
def test_against_the_frozen_original():
    assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == ORIGINAL_SHA256
    assert code_text(ORIGINAL) == code_text(SUCCESSOR)
