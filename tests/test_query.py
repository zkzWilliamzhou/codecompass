"""Tests for codecompass.query.engine.QueryEngine."""

import tempfile

from codecompass.config import Settings
from codecompass.indexer.indexer import Indexer
from codecompass.query.embedder import Embedder
from codecompass.query.engine import QueryEngine


def test_ask_unindexed_repo_message():
    with tempfile.TemporaryDirectory() as d:
        settings = Settings(repo_path=d)
        q = QueryEngine(Indexer(settings), Embedder(), settings)
        ans = q.ask("where is add defined?")
    assert "No index found" in ans


def test_ask_indexed_returns_citations():
    with tempfile.TemporaryDirectory() as d:
        repo = __import__("pathlib").Path(d)
        (repo / "mod.py").write_text("def add(a, b):\n    return a + b\n")
        settings = Settings(repo_path=d)
        idx = Indexer(settings)
        idx.index_repo()
        q = QueryEngine(idx, Embedder(), settings)
        ans = q.ask("where is add defined?")
    assert "mod.py" in ans
    assert "add" in ans
