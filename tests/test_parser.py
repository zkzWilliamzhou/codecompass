"""Tests for codecompass.indexer.parser."""

import tempfile
from pathlib import Path

from codecompass.indexer.parser import CodeChunk, parse_file


def test_parse_python_function():
    code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "mod.py"
        p.write_text(code)
        chunks = parse_file(p, "python")
    assert len(chunks) >= 1
    func = [c for c in chunks if c.chunk_type == "function" and c.name == "add"][0]
    assert func.calls == []


def test_parse_unsupported_language_returns_empty():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "mod.xyz"
        p.write_text("def foo():\n    pass\n")
        chunks = parse_file(p, "not-a-language")
    assert chunks == []


def test_code_chunk_fields():
    c = CodeChunk(
        id="f.py:1:2",
        file_path="f.py",
        language="python",
        chunk_type="function",
        name="foo",
        start_line=1,
        end_line=2,
        code="def foo():\n    pass\n",
    )
    assert c.calls == []
    assert c.called_by == []
