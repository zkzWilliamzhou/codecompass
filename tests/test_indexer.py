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


def test_large_file_bounded_memory():
    """A file > 1 MB is chunked into line windows and indexed without OOM."""
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        # build a > 1 MB python file
        lines = []
        i = 0
        size = 0
        while size < 1_200_000:
            line = f"def fn{i}(x):\n    return x + {i}\n"
            lines.append(line)
            size += len(line.encode("utf-8"))
            i += 1
        big = "".join(lines)
        assert len(big.encode("utf-8")) > 1_000_000
        (repo / "big.py").write_text(big)
        settings = Settings(repo_path=d)
        idx = Indexer(settings)
        result = idx.index_repo()
    assert result["files"] == 1
    assert result["chunks"] > 1  # chunked into windows


def test_concurrent_index_runs_do_not_hang_or_corrupt():
    """Two concurrent index_repo calls on the same repo serialize via the lock."""
    import threading

    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / "mod.py").write_text("def add(a, b):\n    return a + b\n")
        settings = Settings(repo_path=d)
        results = []
        errors = []

        def run():
            try:
                idx = Indexer(settings)
                results.append(idx.index_repo())
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        t1 = threading.Thread(target=run)
        t2 = threading.Thread(target=run)
        t1.start()
        t2.start()
        t1.join(timeout=30)
        t2.join(timeout=30)
    assert not t1.is_alive() and not t2.is_alive(), "concurrent index hung"
    assert not errors, f"concurrent index errored: {errors}"
    assert all(r == {"files": 1, "chunks": 2} for r in results)


def test_incremental_picks_up_new_file():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        settings = Settings(repo_path=repo, index_dir=str(Path(d) / ".index"))
        idx = Indexer(settings)
        first = idx.index_repo()
        assert first == {"files": 0, "chunks": 0}
        (repo / "new.py").write_text("def newfn():\n    return 1\n")
        second = idx.incremental_index()
        assert second == {"files": 1, "chunks": 2}


def test_incremental_removes_deleted_file_chunks():
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / "a.py").write_text("def a():\n    return 1\n")
        (repo / "b.py").write_text("def b():\n    return 2\n")
        settings = Settings(repo_path=d, index_dir=str(Path(d) / ".index"))
        idx = Indexer(settings)
        first = idx.index_repo()
        assert first == {"files": 2, "chunks": 4}
        (repo / "b.py").unlink()
        second = idx.incremental_index()
        assert second == {"files": 0, "chunks": 0}
        assert not any(c.file_path.endswith("b.py") for c in idx.chunks)
