"""Isolation of thoraxcheck-emphysema from the original lung_ct source tree.

Passing all tests means: project modules load from this repository; no install record or path entry points to the
original repository; viewer and QCT code import from here; and no third-party packages are borrowed from another
environment. While THORAXCHECK_INTERIM_SITE_PACKAGES is set (third-party packages not yet installed in this repository's
own .venv), test_no_borrowed_third_party_packages FAILS on purpose, so independence is never claimed early.
"""
from __future__ import annotations

import importlib
import pkgutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "migration"))
import isolation as I  # noqa: E402


def test_no_original_source_on_any_path():
    assert I.path_problems() == []


def test_all_project_modules_load_from_this_repository():
    import lung_ct
    assert I.classify(lung_ct.__file__) == "project", lung_ct.__file__
    failed = []
    for m in pkgutil.walk_packages(lung_ct.__path__, "lung_ct."):
        try:
            mod = importlib.import_module(m.name)
        except ImportError as e:  # a missing third-party package is reported, never hidden
            failed.append(f"{m.name}: {e}")
            continue
        assert I.classify(mod.__file__) == "project", (m.name, mod.__file__)
    assert not failed, failed
    assert not I.loaded_modules().get("VIOLATION")


def test_viewer_and_qct_code_import_from_this_repository():
    sys.path.insert(0, str(REPO / "scripts"))
    for name in ("build_parenchyma_viewer", "parenchyma_viewer_assets_v1_15", "qct_engine_regression"):
        mod = importlib.import_module(name)
        assert I.classify(mod.__file__) == "project", (name, mod.__file__)
    from lung_ct.qct import engine
    assert I.classify(engine.__file__) == "project"
    assert not I.loaded_modules().get("VIOLATION"), I.loaded_modules().get("VIOLATION")


def test_blinded_viewer_imports_from_this_repository():
    sys.path.insert(0, str(REPO / "scripts"))
    mod = importlib.import_module("build_blinded_viewer_v2s1")
    assert I.classify(mod.__file__) == "project"
    assert not I.loaded_modules().get("VIOLATION")


def test_no_borrowed_third_party_packages():
    if I.INTERIM is not None:
        pytest.fail(f"third-party packages are borrowed from {I.INTERIM} (interim; install them in this repository's .venv)")
    assert not I.loaded_modules().get("borrowed")
