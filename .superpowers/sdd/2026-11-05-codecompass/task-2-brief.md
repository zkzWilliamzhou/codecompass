# Task 2 Brief — AST indexer core: parse one file into chunks (indexer)

**Where this task fits:** Second task. Builds the `codecompass.indexer` package with `parse_file` that turns a source file into a list of `CodeChunk` objects using tree-sitter. Feeds Task 3 (graph builder).

**Read this first — it is your requirements. Use exact values verbatim.**

## Deliverables (create these files)

- `src/codecompass/indexer/__init__.py`
- `src/codecompass/indexer/parser.py`
- `tests/test_parser.py`

## Exact values to use (verbatim)

- `CodeChunk` dataclass fields (in this order): `id: str`, `file_path: str`, `language: str`, `chunk_type: str`, `name: str`, `start_line: int`, `end_line: int`, `code: str`, `calls: list[str]`, `called_by: list[str]`
- `chunk_type` values: `"function"`, `"class"`, `"module"`, `"import"`
- Function signature: `parse_file(path: Path, language: str | None) -> list[CodeChunk]`
- Unsupported language or unparseable file: return `[]`, do NOT raise.
- `id` must be unique per chunk (recommend `f"{file_path}:{start_line}:{end_line}"`).

## Interfaces this task produces (later tasks rely on these)

- `codecompass.indexer.parser.parse_file(path, language) -> list[CodeChunk]`
- `codecompass.indexer.parser.CodeChunk` dataclass

## Global constraints (binding)

- Python 3.10+; use tree-sitter via `tree-sitter-languages`.
- Nothing uploaded to third party.
- Unsupported languages skipped gracefully (no crash).

## Test contract

Implement `parse_file` and `CodeChunk` in `src/codecompass/indexer/parser.py`, then make `tests/test_parser.py::test_parse_python_function` pass:
```python
def test_parse_python_function():
    from codecompass.indexer.parser import parse_file
    import tempfile, pathlib
    code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "mod.py"
        p.write_text(code)
        chunks = parse_file(p, "python")
    assert len(chunks) >= 1
    func = [c for c in chunks if c.chunk_type == "function" and c.name == "add"][0]
    assert func.calls == []
```
Write failing test first, run (expect FAIL), implement, run (expect PASS), commit.

## Report contract

Write your full report to `task-2-report.md` in the SDD workspace. Return only: status, commits, one-line test summary, concerns. Do not implement other tasks. Use python3.10 for test runs.
