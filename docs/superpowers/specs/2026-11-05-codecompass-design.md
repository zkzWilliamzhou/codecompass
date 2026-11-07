# Design Doc: codecompass — Local-First AI Codebase Architect

**Date:** 2026-11-05
**Topic:** codecompass
**Status:** Approved by human partner (2026-11-05)
**Author:** Boss/Manager (OpenCode agent)

---

## Intent and the Why

Developers spend a large fraction of their time answering questions about their own code: "where is X handled?", "what calls this function?", "is this dead code?", "what breaks if I change this file?", and onboarding new engineers takes weeks. Existing options force you to either (a) upload your code to a third-party AI (privacy risk, no self-host), or (b) use dumb grep/ctags (no understanding of semantics, call graphs, or dead code). There is no **local-first, self-hosted, AI-powered codebase architect** that continuously maps your repository, answers natural-language questions about it, generates living architecture diagrams + onboarding guides + impact analysis + dead-code detection, and exposes an **MCP server** so your other AI assistants can query your own code privately.

**codecompass** fills that gap: an open-source CLI + MCP server that indexes a codebase locally (AST + embeddings), lets you query it in natural language, and emits living documentation, impact analysis, and dead-code reports — all without sending code off-machine. Target: 400k+ GitHub stars via genuine utility, privacy-by-design, and MCP integratability.

---

## Goals

1. Local-first: all indexing, embedding, and query happen on the user's machine; nothing is uploaded.
2. Multi-language support out of the box (Python, TypeScript/JavaScript, Go, Rust, Java, C/C++).
3. Natural-language queries over code (RAG over AST chunks + embeddings).
4. Living architecture documentation (Mermaid diagrams + onboarding guide) regenerated on demand.
5. Impact analysis: "if I change file X, what could break?"
6. Dead-code detection: functions/modules never called from entry points.
7. MCP server exposing codebase search, impact, and docs to AI assistants.
8. Installable via pip; zero-config for common repo layouts.
9. MIT license, open source, built for viral GitHub adoption.

## Non-Goals

- Cloud-hosted SaaS or proprietary backend.
- Writing code for the user (code generation/refactoring is out of scope; codecompass reads and explains only).
- Replacing a full IDE; codecompass is a complementary architect tool.
- Real-time file watching in v1 (re-index on command instead).

## Anti-Goals (failure even if it technically works)

- Requiring an API key or network call to answer a query.
- Shipping user code to a third party.
- Being just another grep wrapper with an LLM chat UI.
- Needing manual configuration per repository to get basic results.

## Constraints

- Must run entirely offline after model weights are present (embeddings model bundled/downloadable once).
- Python 3.10+; installable with `pip install codecompass`.
- CLI entrypoint `codecompass` plus `codecompass-mcp` MCP server.
- Index must be incremental (re-index only changed files).
- Query latency target: < 3 s for code search on a medium repo (< 50k LOC).
- All output (diagrams, reports) must be human-readable Markdown/Mermaid.

## Approaches Considered

| Approach | Trade-off | Verdict |
|----------|-----------|---------|
| Pure grep/ctags indexer + LLM chat | Fast but no semantic understanding; already exists | Rejected |
| Cloud SaaS code-search API | Privacy friction; not self-hostable/open-source friendly | Rejected |
| Another LLM chat wrapper over GitHub API | Crowded; no moat; requires network | Rejected |
| **Local AST + embedding RAG + MCP server** (chosen) | Solves privacy, self-hostable, integrates with AI tools developers already use, real viral potential | **Selected** |

## How It Gets Built (Decisions)

- Language: Python 3.10+ (rich ecosystem for AST, embeddings, MCP, CLI).
- AST parsing: tree-sitter via `tree-sitter-languages` bindings (multi-language, fast, no heavy compiler toolchains).
- Embeddings: `sentence-transformers` with a small local model (e.g., `all-MiniLM-L6-v2`) for code chunks.
- Vector store: `chromadb` or `faiss-cpu` (pure Python, local, no server required).
- CLI: `typer` + `rich`.
- MCP server: official `mcp` Python SDK, stdio transport.
- Diagrams: Mermaid (`.mmd`) emitted to Markdown docs.
- Packaging: `pyproject.toml`, `pip`-installable, console scripts `codecompass` and `codecompass-mcp`.
- Agents/workforce: architect, indexer, query-engine, docs-gen, impact, mcp-server, qa (each implemented as a module/package under `src/codecompass/`).

## Parts Left to the Builder

- Exact tree-sitter language grammar set (start with Python + TS/JS + Go; add more post-v1).
- Embedding model selection and quantization.
- Chroma vs FAISS final choice (prototype with Chroma).
- Test coverage threshold and CI config.
- README examples and demo repo for GitHub launch.

---

## Agent Workforce (Manager Assignments)

| Agent | Module | Responsibility |
|-------|--------|----------------|
| architect | `src/codecompass/__init__.py`, config, packaging | Project scaffolding, pyproject.toml, settings, CLI registration, overall integration |
| indexer | `src/codecompass/indexer/` | Multi-language AST parser (tree-sitter), dependency graph builder, incremental re-index |
| query-engine | `src/codecompass/query/` | RAG pipeline: chunking, embedding, vector search, natural-language QA over code |
| docs-gen | `src/codecompass/docsgen/` | Living architecture diagrams (Mermaid), onboarding guide generator |
| impact | `src/codecompass/impact/` | Impact analysis ("change X → what breaks?"), dead-code detector |
| mcp-server | `src/codecompass/mcp/` | MCP server exposing search/impact/docs to AI assistants (stdio) |
| cli | `src/codecompass/cli/` | `codecompass` CLI commands (index, query, docs, impact, deadcode) |
| qa | `tests/` + review rounds | Test suite, 8+ examination rounds, bug/unsafe-part hunting, optimization without changing functions |

## Manager Rules

- I am the boss/manager. Every agent's output is reviewed by me.
- Low-quality, incomplete, faked, or off-spec work is rejected and sent back for revision until it fulfills requirements.
- Agents work strictly on their assigned module and the plan; no scope creep.
- After implementation, I run 8+ examination rounds for bugs and unsafe parts; revisions must not change any program function.
- Nothing is considered done until I sign off.
