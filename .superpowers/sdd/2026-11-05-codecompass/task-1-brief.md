# Task 1 Brief — Project scaffolding and packaging (architect)

**Where this task fits:** First task. Creates the installable Python package skeleton, `Settings` config, version, and pip console-script entrypoints that every later task builds on.

**Read this first — it is your requirements. Use exact values verbatim.**

## Deliverables (create these files)

- `pyproject.toml`
- `src/codecompass/__init__.py`
- `src/codecompass/config.py`
- `tests/test_config.py`

## Exact values to use (verbatim)

- Package name: `codecompass`
- Version: `__version__ = "0.1.0"` exported from `codecompass.__init__`
- Console scripts in `pyproject.toml`:
  - `codecompass = "codecompass.cli:app"`
  - `codecompass-mcp = "codecompass.mcp.server:main"`
- Dependencies in `pyproject.toml`: Python >=3.10; tree-sitter, tree-sitter-languages, sentence-transformers, chromadb, typer, rich, mcp, pydantic-settings, pytest
- `codecompass.config.Settings` — a `pydantic-settings.BaseSettings` subclass with these fields and defaults:
  - `repo_path: Path` (required, no default)
  - `index_dir: Path = Path("~/.codecompass/index")`
  - `embedding_model: str = "all-MiniLM-L6-v2"`
  - `chunk_size: int = 512`
  - `chunk_overlap: int = 64`
  - `top_k: int = 10`
  - `supported_languages: list[str] = ["python", "javascript", "typescript", "go"]`
- `tests/test_config.py::test_settings_defaults` must assert:
  - `s.embedding_model == "all-MiniLM-L6-v2"`
  - `s.top_k == 10`
  - `"python" in s.supported_languages`

## Interfaces this task produces (later tasks rely on these)

- `codecompass.config.Settings(repo_path=...)` constructable with keyword `repo_path`
- `codecompass.__version__` = `"0.1.0"`
- Console scripts `codecompass` and `codecompass-mcp` registered (cli/mcp modules are stubs for now — Task 7/8 fill them in)

## Global constraints (binding)

- Python 3.10+; installable with `pip install codecompass`.
- Nothing is uploaded to a third party (no network code in this task).
- MIT license; open source.

## Test contract

Implement `Settings` in `src/codecompass/config.py` and `__version__` in `src/codecompass/__init__.py`, then make `tests/test_config.py::test_settings_defaults` pass. Write the failing test first, run it (expect FAIL), implement, run again (expect PASS), commit.

## Report contract

Write your full report to `task-1-report.md` in the SDD workspace. Return only: status (DONE/DONE_WITH_CONCERNS/BLOCKED), the commits made, a one-line test summary, and concerns. Do not implement other tasks.
