"""Tests for codecompass.query.engine.QueryEngine."""

import tempfile
from pathlib import Path

from codecompass.config import Settings
from codecompass.indexer.indexer import Indexer
from codecompass.query.embedder import Embedder
from codecompass.query.engine import QueryEngine


def _settings(repo_dir, index_dir):
    return Settings(repo_path=str(repo_dir), index_dir=str(index_dir))


def test_ask_unindexed_repo_message():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        index_dir = repo / ".index"
        settings = _settings(repo, index_dir)
        q = QueryEngine(Indexer(settings), Embedder(), settings)
        ans = q.ask("where is add defined?")
    assert "No index found" in ans


def test_ask_indexed_returns_citations():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / "mod.py").write_text("def add(a, b):\n    return a + b\n")
        index_dir = repo / ".index"
        settings = _settings(repo, index_dir)
        idx = Indexer(settings)
        idx.index_repo()
        q = QueryEngine(idx, Embedder(), settings)
        ans = q.ask("where is add defined?")
    assert "mod.py" in ans
    assert "add" in ans
