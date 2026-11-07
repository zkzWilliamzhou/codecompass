# Task 3 Brief — Dependency graph builder + incremental index (indexer)

**Where this task fits:** Third task. Builds `codecompass.indexer.indexer.Indexer` and `graph` — walks the repo, parses files (using Task 2's parse_file), builds the call graph (fills called_by from calls), persists chunks/graph/state, supports incremental re-index and search.

**Read this first — it is your requirements. Use exact values verbatim.**

## Deliverables (create these files)

- `src/codecompass/indexer/graph.py`
- `src/codecompass/indexer/indexer.py`
- Modify: `src/codecompass/indexer/__init__.py` (export Indexer)
- Create: `tests/test_indexer.py`

## Exact values to use (verbatim)

- `codecompass.indexer.indexer.Indexer` class:
  - `Indexer(settings: Settings)` — constructor opens/creates the local store under `settings.index_dir`, acquires a file lock (fcntl), loads state (file hashes), loads graph.
  - `indexer.index_repo() -> dict[str, int]` — walks `settings.repo_path`, parses each supported file via `parse_file`, builds call graph (fills `called_by` from `calls`), upserts chunks into the store, persists graph JSON; returns `{"files": N, "chunks": M}`.
  - `indexer.incremental_index() -> dict[str, int]` — re-indexes only files whose hash changed since last run (store file hashes in a state file).
  - `indexer.search(query: str, top_k: int) -> list[CodeChunk]` — search over the store. Without an embedding model available, falls back to deterministic keyword/substring match over stored chunk code; returns top_k.
- Empty repo -> `{"files": 0, "chunks": 0}`, no crash.
- Unsupported language files are skipped, not errored.
- Large file (> 1 MB) is chunked by line windows to bound memory.
- File lock (fcntl) guards concurrent runs so two index runs don't corrupt the store.

## Interfaces this task produces (later tasks rely on these)

- `codecompass.indexer.indexer.Indexer(settings)`
- `Indexer.index_repo() -> dict[str, int]`
- `Indexer.incremental_index() -> dict[str, int]`
- `Indexer.search(query, top_k) -> list[CodeChunk]`
- Consumes: `parse_file` (Task 2), `Settings` (Task 1)

## Global constraints (binding)

- Python 3.10+; nothing uploaded to third party.
- No hard dependency on chromadb/sentence-transformers at import time (graceful fallback if absent).
- Index dir under `settings.index_dir`.

## Test contract

Implement `Indexer`, then make `tests/test_indexer.py::test_index_empty_repo_returns_zero` pass:
```python
def test_index_empty_repo_returns_zero():
    from codecompass.indexer.indexer import Indexer
    from codecompass.config import Settings
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as d:
        settings = Settings(repo_path=d)
        idx = Indexer(settings)
        result = idx.index_repo()
    assert result == {"files": 0, "chunks": 0}
```
Also add tests for: unsupported language skipped, incremental re-index, many-callers impact (a widely-imported function is listed as a caller and not dead). Write failing test first, run (expect FAIL), implement, run (expect PASS), commit.

## Report contract

Write your full report to `task-3-report.md` in the SDD workspace. Return only: status, commits, one-line test summary, concerns. Use python3.10.
