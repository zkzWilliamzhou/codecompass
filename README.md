# codecompass

> **Install note (2026-12-03):** this project is not yet published to npm/PyPI. Install directly from GitHub until the first registry release.

**Local-first AI codebase architect.** Index your repository once, then ask natural-language questions about it, generate living architecture docs, run impact analysis, and detect dead code — all offline, nothing uploaded. Exposes an MCP server so your other AI assistants can query your own code privately.

[![PyPI](https://img.shields.io/pypi/v/codecompass.svg)](https://pypi.org/project/codecompass/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-26%20passing-brightgreen)](tests/)

---

## The problem

Developers spend hours answering questions about their own code:

- "Where is `X` handled?"
- "What calls this function?"
- "Is this dead code?"
- "What breaks if I change this file?"

Existing options force a bad trade-off:

1. **Cloud code-search SaaS** — upload your code to a third party (privacy risk, no self-host).
2. **Dumb grep / ctags** — no semantic understanding, no call graphs, no dead-code detection.
3. **Another LLM chat wrapper** — crowded, requires network, doesn't integrate with your dev tools.

There was no **local-first, self-hosted, AI-powered codebase architect** — until now.

## What codecompass does

| Feature | What it gives you |
|---------|-------------------|
| 🔍 **Natural-language code search** | Ask "where is authentication handled?" and get file:line citations from your own code. |
| 📖 **Living architecture docs** | Generate Mermaid call graphs + onboarding guides that stay in sync with `codecompass docs`. |
| ⚡ **Impact analysis** | `codecompass impact --file src/api.py` lists every direct and transitive caller that could break. |
| 💀 **Dead-code detection** | `codecompass deadcode` lists functions/classes never reached from an entry point. |
| 🔌 **MCP server** | `codecompass-mcp` exposes `code_search`, `code_impact`, `code_docs` to any MCP-compatible AI assistant. |
| 🔒 **Local-first** | All indexing, embedding, and search run on your machine. Nothing is uploaded. |

## Install

```bash
pip install "git+https://github.com/zkzWilliamzhou/codecompass.git"
```

Requires Python 3.10+. Optional heavy ML deps (`sentence-transformers`, `chromadb`) are used when available; codecompass falls back to dependency-free keyword search and works offline either way.

## Quick start

```bash
# 1. Index your repository
cd /path/to/your/repo
codecompass index --repo-path .

# 2. Ask questions about your code
codecompass ask "where is authentication handled?"
codecompass ask "what calls process_payment?"

# 3. Generate living docs
codecompass docs --repo-path .
# writes ONBOARDING.md + architecture.mmd

# 4. Impact analysis
codecompass impact --file src/auth.py --repo-path .

# 5. Dead-code detection
codecompass deadcode --repo-path .

# 6. Run the MCP server (for AI assistants)
codecompass-mcp
```

## Example output

```
$ codecompass ask "where is add defined?"
Top matches for 'where is add defined?':
- src/math.py:1-3 (function add)
    def add(a: int, b: int) -> int:
```

```
$ codecompass impact --file src/auth.py --repo-path .
{
  "direct": [{"file": "src/app.py", "name": "main", ...}],
  "transitive": [...],
  "entry_points_affected": [...]
}
```

## Architecture

```
codecompass
├── config.py          # Settings (pydantic-settings)
├── indexer/           # tree-sitter AST parser + dependency graph + incremental index
├── query/             # embeddings + natural-language QA over code
├── docsgen/           # Mermaid call graphs + onboarding guide generator
├── impact/            # impact analysis + dead-code detector
├── mcp/               # MCP stdio server (code_search / code_impact / code_docs)
└── cli/               # codecompass CLI (index / ask / docs / impact / deadcode)
```

All indexing and search happen locally. The vector store lives under `~/.codecompass/index` (configurable).

## Why this matters

Most code-intelligence tools either ship your code to a third party or understand it only as text. `codecompass` gives you semantic, graph-aware code intelligence that stays on your machine, integrates with your existing AI assistants via MCP, and requires no API key to answer a question.

## Contributing

Contributions welcome! See the issue tracker for good first issues. The project is organized into focused modules (indexer, query, docsgen, impact, mcp, cli) so each area can be improved independently.

## License

MIT. See [LICENSE](LICENSE).

---

Built to make every codebase self-documenting, self-hosted, and AI-ready.
