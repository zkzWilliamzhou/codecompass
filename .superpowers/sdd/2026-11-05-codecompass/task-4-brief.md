# Task 4 Brief — Query engine: RAG over code chunks (query-engine)

**Where this task fits:** Fourth task. Builds `codecompass.query.embedder.Embedder` and `codecompass.query.engine.QueryEngine` — natural-language QA over the indexed code, citing file:line.

**Read this first — it is your requirements. Use exact values verbatim.**

## Deliverables (create these files)

- `src/codecompass/query/__init__.py`
- `src/codecompass/query/embedder.py`
- `src/codecompass/query/engine.py`
- Create: `tests/test_query.py`

## Exact values to use (verbatim)

- `codecompass.query.embedder.Embedder` class:
  - `Embedder()` constructor — lazy-loads the embedding model on first `embed()` call (does not load at import time).
  - `embed(texts: list[str]) -> list[list[float]]` — returns one embedding vector per input text. If `sentence-transformers` is unavailable, uses a deterministic fallback embedding (fixed dimension) so the module always works.
- `codecompass.query.engine.QueryEngine` class:
  - `QueryEngine(indexer: Indexer, embedder: Embedder, settings: Settings)` constructor.
  - `engine.ask(question: str) -> str` — embeds the question, retrieves top chunks via `indexer.search`, returns a natural-language answer citing `file_path:start_line-end_line`. On an unindexed repo (no chunks), returns exactly `"No index found. Run \`codecompass index\` first."`.
  - Query on unindexed repo returns "No index found. Run `codecompass index` first."

## Interfaces this task produces (later tasks rely on these)

- `codecompass.query.embedder.Embedder.embed(texts) -> list[list[float]]`
- `codecompass.query.engine.QueryEngine(indexer, embedder, settings)`
- `QueryEngine.ask(question) -> str`
- Consumes: `Indexer.search` (Task 3), `Settings` (Task 1)

## Global constraints (binding)

- Python 3.10+; nothing uploaded to third party.
- No hard dependency on sentence-transformers at import time (graceful fallback).
- Query latency target < 3s (kept trivially by keyword fallback in v1).

## Test contract

Implement `Embedder` and `QueryEngine`, then make `tests/test_query.py::test_ask_unindexed_repo_message` pass:
```python
def test_ask_unindexed_repo_message():
    from codecompass.query.engine import QueryEngine
    from codecompass.indexer.indexer import Indexer
    from codecompass.query.embedder import Embedder
    from codecompass.config import Settings
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        settings = Settings(repo_path=d)
        q = QueryEngine(Indexer(settings), Embedder(), settings)
        ans = q.ask("where is add defined?")
    assert "No index found" in ans
```
Also add a test that `ask` on an indexed repo returns file:line citations. Write failing test first, run (expect FAIL), implement, run (expect PASS), commit.

## Report contract

Write your full report to `task-4-report.md` in the SDD workspace. Return only: status, commits, one-line test summary, concerns. Use python3.10.
