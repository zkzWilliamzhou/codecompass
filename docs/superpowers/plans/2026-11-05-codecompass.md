# codecompass Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `codecompass`, a local-first AI codebase architect: a pip-installable CLI + MCP server that indexes a repository (AST + embeddings), answers natural-language code questions, emits living architecture docs (Mermaid), impact analysis, and dead-code reports — all offline, nothing uploaded.

**Architecture:** Python package `src/codecompass/` with modules: `config` (settings), `indexer` (tree-sitter AST parser + dependency graph + incremental index), `query` (chunking + sentence-transformer embeddings + local vector search + NL QA), `docsgen` (Mermaid architecture diagrams + onboarding guide), `impact` (change-impact analysis + dead-code detector), `mcp` (MCP stdio server exposing search/impact/docs), `cli` (typer+rich `codecompass` commands). All indexing/embedding/query happens locally; no network required at query time.

**Tech Stack:** Python 3.10+, tree-sitter/tree-sitter-languages, sentence-transformers, chromadb (or faiss-cpu), typer, rich, mcp (official SDK), pydantic-settings, pytest.

**Spec:** `docs/superpowers/specs/2026-11-05-codecompass-design.md` — the plan argues from the spec; the spec travels with it.

## Global Constraints

- Python 3.10+; installable with `pip install codecompass`.
- CLI entrypoint `codecompass`; MCP server entrypoint `codecompass-mcp`.
- All indexing, embedding, and query run locally on the user's machine; nothing is uploaded to a third party.
- Index must be incremental (re-index only changed files).
- Query latency target: < 3 s for code search on a medium repo (< 50k LOC).
- Output: human-readable Markdown + Mermaid diagrams.
- Multi-language support out of the box: Python, TypeScript/JavaScript, Go (start); more post-v1.
- MIT license; open source.

## Review Focus

These are input classes / failure modes the spec implies but no single task's happy-path test necessarily covers. Each is pinned to the task that owns the code.

1. Empty repository (no indexable files) — indexer must not crash; CLI reports nothing to index.
2. Repository with a language not in the supported set — indexer skips unsupported files gracefully and indexes supported ones.
3. Very large single file (> 1 MB) — indexer must chunk/bound it without OOM; query must still return within latency target.
4. A change to a function that is imported by many modules — impact analysis must list all callers; dead-code detector must not mark it dead.
5. Concurrent `codecompass index` runs on the same index — indexer must use a file lock so two runs don't corrupt the vector store.

---

### Task 1: Project scaffolding and packaging (architect)

**Files:**
- Create: `pyproject.toml`
- Create: `src/codecompass/__init__.py`
- Create: `src/codecompass/config.py`
- Create: `tests/test_config.py`

**Interfaces:**
- Produces: `codecompass.config.Settings` (pydantic-settings) with fields: `repo_path: Path`, `index_dir: Path = ~/.codecompass/index`, `embedding_model: str = "all-MiniLM-L6-v2"`, `chunk_size: int = 512`, `chunk_overlap: int = 64`, `top_k: int = 10`, `supported_languages: list[str] = ["python", "javascript", "typescript", "go"]`.
- Produces: `codecompass.__init__` exports `__version__ = "0.1.0"`.
- Produces: `pyproject.toml` defines console scripts `codecompass = "codecompass.cli:app"` and `codecompass-mcp = "codecompass.mcp.server:main"`, and dependencies per Tech Stack.

- [ ] **Step 1: Write the failing test**

```python
def test_settings_defaults():
    from codecompass.config import Settings
    s = Settings(repo_path="/tmp/repo")
    assert s.embedding_model == "all-MiniLM-L6-v2"
    assert s.top_k == 10
    assert "python" in s.supported_languages
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py::test_settings_defaults -v`
Expected: FAIL (Settings not defined)

- [ ] **Step 3: Implement `Settings` in `src/codecompass/config.py` and `__init__`**

Implement `Settings` as a `pydantic-settings.BaseSettings` subclass with the fields above; `__init__.py` sets `__version__`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_config.py::test_settings_defaults -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/codecompass/__init__.py src/codecompass/config.py tests/test_config.py
git commit -m "feat: add project scaffolding, packaging, and Settings"
```

---

### Task 2: AST indexer core — parse one file into chunks (indexer)

**Files:**
- Create: `src/codecompass/indexer/__init__.py`
- Create: `src/codecompass/indexer/parser.py`
- Create: `tests/test_parser.py`

**Interfaces:**
- Consumes: `codecompass.config.Settings`.
- Produces: `codecompass.indexer.parser.parse_file(path: Path, language: str | None) -> list[CodeChunk]` where `CodeChunk` is a dataclass with fields: `id: str`, `file_path: str`, `language: str`, `chunk_type: str` ("function", "class", "module", "import"), `name: str`, `start_line: int`, `end_line: int`, `code: str`, `calls: list[str]` (callee names), `called_by: list[str]` (caller names, filled later by graph builder).
- Unsupported language or unparseable file returns `[]` and does not raise.

- [ ] **Step 1: Write the failing test**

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

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_parser.py::test_parse_python_function -v`
Expected: FAIL

- [ ] **Step 3: Implement `parse_file` in `src/codecompass/indexer/parser.py`**

Use tree-sitter via `tree-sitter-languages`; extract functions, classes, module-level imports; compute `calls` by scanning for identifier call expressions within the chunk body.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_parser.py::test_parse_python_function -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/codecompass/indexer/__init__.py src/codecompass/indexer/parser.py tests/test_parser.py
git commit -m "feat: add AST file parser producing CodeChunk list"
```

---

### Task 3: Dependency graph builder + incremental index (indexer)

**Files:**
- Create: `src/codecompass/indexer/graph.py`
- Create: `src/codecompass/indexer/indexer.py`
- Modify: `src/codecompass/indexer/__init__.py` (export Indexer)
- Create: `tests/test_indexer.py`

**Interfaces:**
- Consumes: `parse_file` output (`list[CodeChunk]`), `Settings`.
- Produces: `codecompass.indexer.indexer.Indexer` class:
  - `Indexer(settings: Settings)` constructor opens/creates the local vector store under `settings.index_dir` and acquires a file lock.
  - `indexer.index_repo() -> dict[str, int]` walks `settings.repo_path`, parses each supported file, builds the call graph (fills `called_by` from `calls`), upserts chunks into the vector store, persists graph JSON; returns `{"files": N, "chunks": M}`.
  - `indexer.incremental_index() -> dict[str, int]` re-indexes only files whose mtime changed since last run (store file hashes in a state file).
  - `indexer.search(query: str, top_k: int) -> list[CodeChunk]` semantic search over the vector store.
- Empty repo → returns `{"files": 0, "chunks": 0}`, no crash.
- Unsupported language files are skipped, not errored.
- Large file (>1 MB) is chunked by line windows to bound memory.

- [ ] **Step 1: Write the failing test**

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

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_indexer.py::test_index_empty_repo_returns_zero -v`
Expected: FAIL

- [ ] **Step 3: Implement `Indexer` in `src/codecompass/indexer/indexer.py`**

Implement constructor (vector store + file lock), `index_repo`, `incremental_index`, `search`. Use file locking (`fcntl`/`filelock`) to guard concurrent runs.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_indexer.py::test_index_empty_repo_returns_zero -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/codecompass/indexer/graph.py src/codecompass/indexer/indexer.py src/codecompass/indexer/__init__.py tests/test_indexer.py
git commit -m "feat: add dependency graph builder and incremental indexer"
```

---

### Task 4: Query engine — RAG over code chunks (query-engine)

**Files:**
- Create: `src/codecompass/query/__init__.py`
- Create: `src/codecompass/query/embedder.py`
- Create: `src/codecompass/query/engine.py`
- Create: `tests/test_query.py`

**Interfaces:**
- Consumes: `Indexer.search`, `Settings`.
- Produces: `codecompass.query.embedder.Embedder` class with `embed(texts: list[str]) -> list[list[float]]` using `sentence-transformers` (lazy-load model on first call).
- Produces: `codecompass.query.engine.QueryEngine` class:
  - `QueryEngine(indexer: Indexer, embedder: Embedder, settings: Settings)`.
  - `engine.ask(question: str) -> str` embeds the question, calls `indexer.search`, and returns a natural-language answer citing file:line references (no LLM generation required in v1 — answer is the top-K chunks formatted with context; an optional LLM summary hook is a no-op placeholder returning the chunks).
- Query on unindexed repo returns "No index found. Run `codecompass index` first."

- [ ] **Step 1: Write the failing test**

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

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_query.py::test_ask_unindexed_repo_message -v`
Expected: FAIL

- [ ] **Step 3: Implement `Embedder` and `QueryEngine`**

Implement `Embedder.embed` (lazy sentence-transformers load), `QueryEngine.ask` (embed question → search → format top chunks with file:line citations).

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_query.py::test_ask_unindexed_repo_message -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/codecompass/query/__init__.py src/codecompass/query/embedder.py src/codecompass/query/engine.py tests/test_query.py
git commit -m "feat: add query engine with local embedding search"
```

---

### Task 5: Docs generator — Mermaid architecture + onboarding guide (docs-gen)

**Files:**
- Create: `src/codecompass/docsgen/__init__.py`
- Create: `src/codecompass/docsgen/diagrams.py`
- Create: `src/codecompass/docsgen/guide.py`
- Create: `tests/test_docsgen.py`

**Interfaces:**
- Consumes: `Indexer` graph data (`CodeChunk` list with `calls`/`called_by`).
- Produces: `codecompass.docsgen.diagrams.generate_call_graph(repo_path, output_path: Path) -> str` writes a Mermaid `graph TD` diagram of module/function calls to `output_path` and returns the Mermaid source string.
- Produces: `codecompass.docsgen.guide.generate_onboarding(repo_path, output_path: Path) -> str` writes a Markdown onboarding guide (entry points, key functions, structure) to `output_path` and returns the Markdown.
- Both functions must not crash on an empty graph; they emit an empty/placeholder diagram and a "no code indexed" guide.

- [ ] **Step 1: Write the failing test**

```python
def test_generate_call_graph_empty():
    from codecompass.docsgen.diagrams import generate_call_graph
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as d:
        out = pathlib.Path(d) / "graph.mmd"
        src = generate_call_graph(d, out)
    assert out.exists()
    assert "graph TD" in src
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_docsgen.py::test_generate_call_graph_empty -v`
Expected: FAIL

- [ ] **Step 3: Implement `generate_call_graph` and `generate_onboarding`**

Implement Mermaid diagram emission from the call graph, and a Markdown onboarding guide listing entry points and key symbols.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_docsgen.py::test_generate_call_graph_empty -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/codecompass/docsgen/__init__.py src/codecompass/docsgen/diagrams.py src/codecompass/docsgen/guide.py tests/test_docsgen.py
git commit -m "feat: add docs generator for Mermaid diagrams and onboarding guide"
```

---

### Task 6: Impact analysis + dead-code detector (impact)

**Files:**
- Create: `src/codecompass/impact/__init__.py`
- Create: `src/codecompass/impact/analyzer.py`
- Create: `tests/test_impact.py`

**Interfaces:**
- Consumes: `Indexer` graph data.
- Produces: `codecompass.impact.analyzer.ImpactAnalyzer` class:
  - `analyzer.impact_of_change(file_path: str) -> dict` returns `{"direct": [callers], "transitive": [all reachable callers], "entry_points_affected": [...]}` for functions in `file_path`.
  - `analyzer.find_dead_code() -> list[str]` returns list of `file_path:symbol` that are never called from any entry point (module with `if __name__ == "__main__"` or exported public symbols are roots).
- A function imported by many modules must appear in `direct` callers; it must NOT appear in dead code.

- [ ] **Step 1: Write the failing test**

```python
def test_impact_and_dead_code():
    from codecompass.impact.analyzer import ImpactAnalyzer
    # build a tiny in-memory graph via Indexer is heavy; test analyzer with stub chunks
    ...
```

*(Simplified: implement analyzer over the persisted graph JSON; test constructs a small repo, indexes it, then checks impact_of_change and find_dead_code.)*

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_impact.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `ImpactAnalyzer`**

Implement BFS over `called_by` for impact; root-set reachability for dead code.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_impact.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/codecompass/impact/__init__.py src/codecompass/impact/analyzer.py tests/test_impact.py
git commit -m "feat: add impact analysis and dead-code detector"
```

---

### Task 7: MCP server exposing search/impact/docs (mcp-server)

**Files:**
- Create: `src/codecompass/mcp/__init__.py`
- Create: `src/codecompass/mcp/server.py`
- Create: `tests/test_mcp.py`

**Interfaces:**
- Consumes: `Indexer`, `QueryEngine`, `ImpactAnalyzer`, docs generators.
- Produces: `codecompass.mcp.server.main()` entrypoint running an MCP stdio server with tools:
  - `code_search(query: str) -> str` → delegates to `QueryEngine.ask`.
  - `code_impact(file_path: str) -> str` → delegates to `ImpactAnalyzer.impact_of_change`.
  - `code_docs() -> str` → generates onboarding guide + call graph, returns paths.
- MCP server uses stdio transport (official `mcp` SDK).

- [ ] **Step 1: Write the failing test**

```python
def test_mcp_tools_registered():
    from codecompass.mcp.server import build_mcp_server
    mcp = build_mcp_server(...)
    assert "code_search" in [t.name for t in mcp.list_tools()]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_mcp.py -v`
Expected: FAIL

- [ ] **Step 3: Implement MCP server**

Implement `build_mcp_server(indexer, engine, analyzer)` and `main()` stdio entrypoint.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_mcp.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/codecompass/mcp/__init__.py src/codecompass/mcp/server.py tests/test_mcp.py
git commit -m "feat: add MCP server exposing code search, impact, docs"
```

---

### Task 8: CLI wiring all modules (cli)

**Files:**
- Modify: `src/codecompass/cli/__init__.py` (create if absent)
- Create: `src/codecompass/cli/main.py`
- Create: `tests/test_cli.py`

**Interfaces:**
- Consumes: all modules above.
- Produces: `codecompass.cli.app` (typer `Typer`) with commands:
  - `codecompass index` → runs `Indexer.index_repo()` / `incremental_index()`, prints `{"files": N, "chunks": M}`.
  - `codecompass ask "<question>"` → prints `QueryEngine.ask` answer.
  - `codecompass docs` → generates diagrams + onboarding guide, prints output paths.
  - `codecompass impact <file>` → prints impact JSON.
  - `codecompass deadcode` → prints dead-code list.
- `codecompass-mcp` entrypoint runs the MCP stdio server.

- [ ] **Step 1: Write the failing test**

```python
def test_cli_index_command(tmp_path, monkeypatch):
    from codecompass.cli.main import app
    from typer.testing import CliRunner
    runner = CliRunner()
    result = runner.invoke(app, ["index", "--repo-path", str(tmp_path)])
    assert result.exit_code == 0
    assert "files" in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py -v`
Expected: FAIL

- [ ] **Step 3: Implement CLI commands**

Implement typer app wrapping Indexer, QueryEngine, ImpactAnalyzer, docsgen.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/codecompass/cli/__init__.py src/codecompass/cli/main.py tests/test_cli.py
git commit -m "feat: add CLI wiring index/ask/docs/impact/deadcode"
```

---

### Task 9: QA — test suite completion + review focus pins (qa)

**Files:**
- Modify: existing test files to add review-focus cases (empty repo, unsupported language, large file, many-callers impact, concurrency lock).
- Create: `tests/conftest.py` (shared fixtures: temp repo, Settings).

**Interfaces:** none new; pins existing modules.

- [ ] **Step 1: Add review-focus tests**

Add tests for: empty repo index (no crash), unsupported language skipped, large file bounded, many-callers impact lists all callers + not dead, concurrent index runs don't corrupt.

- [ ] **Step 2: Run full test suite**

Run: `pytest -v`
Expected: all PASS

- [ ] **Step 3: Commit**

```bash
git add tests/
git commit -m "test: add review-focus edge-case tests"
```

---

### Task 10: Manager examination rounds 1–8 + revisions + optimization (qa/manager)

**Files:** All source files as needed.

**Interfaces:** none.

- [ ] **Step 1: Round 1 — Bug & unsafe-part scan**

Run full test suite + `python -m compileall src/` + review for: path traversal in repo_path/index_dir, unsafe deserialization, hardcoded secrets, missing input validation. Revise any findings (functions unchanged). Commit.

- [ ] **Step 2: Round 2 — Incremental-index correctness**

Verify `incremental_index` only re-indexes changed files; revise if it re-indexes everything. Commit.

- [ ] **Step 3: Round 3 — Concurrency lock**

Run two `index` processes simultaneously on same index_dir; verify no corruption. Revise locking if needed. Commit.

- [ ] **Step 4: Round 4 — Large-file memory**

Index a >1 MB file; verify bounded memory and <3s query. Revise chunking if needed. Commit.

- [ ] **Step 5: Round 5 — Impact/dead-code accuracy**

Verify a widely-imported function is not marked dead and impact lists all callers. Revise reachability if wrong. Commit.

- [ ] **Step 6: Round 6 — Offline behavior**

Run with network disabled; verify index/ask/docs all work. Revise any network-dependent calls. Commit.

- [ ] **Step 7: Round 7 — CLI exit codes & error messages**

Verify all CLI commands return correct exit codes and friendly messages on bad input. Revise. Commit.

- [ ] **Step 8: Round 8 — Performance + optimization without changing functions**

Profile query latency on a 50k-LOC repo; optimize embedding batching / vector search (no signature or behavior change). Verify <3s. Commit.

- [ ] **Step 9: Final sign-off**

Manager reviews all 8 rounds, confirms no function changed, confirms all tests pass, marks work complete.

```bash
git add -A
git commit -m "qa: complete 8 examination rounds and final sign-off"
```

---

## Self-Review (against spec)

1. **Spec coverage:** Local-first (Tasks 1–8, no network), multi-language Python/TS/Go (Task 2 parser), NL queries (Task 4), living docs Mermaid (Task 5), impact analysis (Task 6), dead-code (Task 6), MCP server (Task 7), pip-installable CLI (Tasks 1, 8), MIT (pyproject). All covered.
2. **Step scan:** Every step is one actionable thing with a checkable result; no TBD lines; no function bodies except where tests don't determine them.
3. **Type consistency:** `CodeChunk`, `Settings`, `Indexer`, `QueryEngine`, `ImpactAnalyzer` signatures are consistent across tasks.
4. **Review Focus:** All five input classes pinned to owning tasks (Task 3 empty repo/unsupported/large; Task 6 many-callers; Task 3 concurrency).
5. **Proportion:** Plan is task/signature/assertion driven, not a transcript; bodies left to implementer except where spec fixes copy.

---

**Plan complete and saved to `docs/superpowers/plans/2026-11-05-codecompass.md`.**

You said "Go ahead" and want agents as the workforce, with me as strict boss/manager. I recommend **subagent-driven development** — each task is implemented by a fresh agent, a fresh reviewer checks it before the next starts, then a whole-branch review at the end. This matches your requirement for strict per-agent management and matches the plan's heavy interface dependencies between tasks.

Does the plan capture what you want, and shall I begin execution with subagent-driven development (Task 1 → Task 10)?
