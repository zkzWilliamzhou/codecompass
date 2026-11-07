"""Tests for codecompass.impact.analyzer.ImpactAnalyzer."""

import tempfile
from pathlib import Path

from codecompass.config import Settings
from codecompass.indexer.indexer import Indexer
from codecompass.impact.analyzer import ImpactAnalyzer


def _build_repo(files: dict[str, str]):
    tmp = tempfile.mkdtemp()
    repo = Path(tmp)
    for name, content in files.items():
        (repo / name).write_text(content)
    return str(repo)


def test_impact_widely_imported_not_dead():
    repo = _build_repo(
        {
            "lib.py": "def add(a, b):\n    return a + b\n",
            "app.py": "from lib import add\n\ndef main():\n    print(add(1, 2))\n",
        }
    )
    settings = Settings(repo_path=repo)
    idx = Indexer(settings)
    idx.index_repo()
    ana = ImpactAnalyzer(idx)
    impact = ana.impact_of_change("lib.py")
    direct_names = {d["name"] for d in impact["direct"]}
    assert "main" in direct_names or any("app" in d["file"] for d in impact["direct"])
    dead = ana.find_dead_code()
    assert "lib.py:add" not in dead


def test_orphan_is_dead():
    repo = _build_repo(
        {
            "lib.py": "def add(a, b):\n    return a + b\n\ndef orphan():\n    return 42\n",
            "app.py": "from lib import add\n\ndef main():\n    print(add(1, 2))\n",
        }
    )
    settings = Settings(repo_path=repo)
    idx = Indexer(settings)
    idx.index_repo()
    ana = ImpactAnalyzer(idx)
    dead = ana.find_dead_code()
    assert "lib.py:orphan" in dead
    assert "lib.py:add" not in dead
