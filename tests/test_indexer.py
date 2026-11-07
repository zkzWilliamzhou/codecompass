"""Tests for codecompass.indexer.indexer.Indexer."""

import tempfile
from pathlib import Path

from codecompass.config import Settings
from codecompass.indexer.indexer import Indexer


def test_index_empty_repo_returns_zero():
    with tempfile.TemporaryDirectory() as d:
        settings = Settings(repo_path=d)
        idx = Indexer(settings)
        result = idx.index_repo()
    assert result == {"files": 0, "chunks": 0}


def test_index_python_file_counts():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / "mod.py").write_text("def add(a, b):\n    return a + b\n")
        settings = Settings(repo_path=repo)
        idx = Indexer(settings)
        result = idx.index_repo()
    assert result["files"] == 1
    assert result["chunks"] >= 1


def test_incremental_reindex_only_changed():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / "mod.py").write_text("def add(a, b):\n    return a + b\n")
        settings = Settings(repo_path=repo)
        idx = Indexer(settings)
        first = idx.index_repo()
        assert first["files"] == 1
        # no changes -> second run indexes nothing
        second = idx.incremental_index()
        assert second == {"files": 0, "chunks": 0}


def test_unsupported_language_skipped():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / "mod.xyz").write_text("def foo():\n    pass\n")
        settings = Settings(repo_path=d)
        idx = Indexer(settings)
        result = idx.index_repo()
    assert result == {"files": 0, "chunks": 0}
