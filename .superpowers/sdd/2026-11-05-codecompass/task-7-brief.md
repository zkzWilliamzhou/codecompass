# Task 7 Brief — MCP server exposing search/impact/docs (mcp-server)

**Where this task fits:** Seventh task. Builds `codecompass.mcp.server` — an MCP stdio server exposing `code_search`, `code_impact`, `code_docs` tools to AI assistants.

**Read this first — it is your requirements. Use exact values verbatim.**

## Deliverables (create these files)

- `src/codecompass/mcp/__init__.py` (exists as stub — update)
- `src/codecompass/mcp/server.py`
- Create: `tests/test_mcp.py`

## Exact values to use (verbatim)

- `codecompass.mcp.server.build_mcp_server(indexer, engine, analyzer)` -> an MCP server object with:
  - `list_tools()` -> list of tool objects, each with a `.name` attribute. Tool names must include `"code_search"`, `"code_impact"`, `"code_docs"`.
  - `call_tool(name, arguments)` -> dispatch to the right backend (engine.ask, analyzer.impact_of_change, docsgen).
- `codecompass.mcp.server.main()` -> entrypoint. If the `mcp` package is installed, run a stdio MCP server. If not installed, print a short guidance message and exit 0 (graceful degradation — the MCP server is importable and testable regardless).
- Tools:
  - `code_search(query: str) -> str` → `QueryEngine.ask(query)`
  - `code_impact(file_path: str) -> str` → `ImpactAnalyzer.impact_of_change(file_path)` (JSON string)
  - `code_docs() -> str` → generate onboarding guide + call graph via docsgen, return paths

## Interfaces this task produces (later tasks rely on these)

- `codecompass.mcp.server.build_mcp_server(indexer, engine, analyzer)`
- `codecompass.mcp.server.main()`
- Consumes: `QueryEngine` (Task 4), `ImpactAnalyzer` (Task 6), docsgen (Task 5), `Indexer` (Task 3)

## Global constraints (binding)

- Python 3.10+; nothing uploaded to third party.
- No hard dependency on the `mcp` package at import time (graceful fallback).

## Test contract

Implement `build_mcp_server` and `main`, then make `tests/test_mcp.py::test_mcp_tools_registered` pass:
```python
def test_mcp_tools_registered():
    from codecompass.mcp.server import build_mcp_server
    mcp = build_mcp_server(None, None, None)
    names = [t.name for t in mcp.list_tools()]
    assert "code_search" in names
    assert "code_impact" in names
    assert "code_docs" in names
```
Also add a test that `call_tool("code_search", {...})` returns a string. Write failing test first, run (expect FAIL), implement, run (expect PASS), commit.

## Report contract

Write your full report to `task-7-report.md` in the SDD workspace. Return only: status, commits, one-line test summary, concerns. Use python3.10.
