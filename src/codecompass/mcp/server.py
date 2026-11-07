"""MCP (Model Context Protocol) server exposing codecompass to AI assistants.

Provides three tools:
  - code_search(query)      -> natural-language code search (QueryEngine.ask)
  - code_impact(file_path)  -> impact analysis (ImpactAnalyzer.impact_of_change)
  - code_docs()             -> living docs: onboarding guide + call graph

If the official ``mcp`` package is installed, :func:`main` runs a stdio MCP
server and :func:`build_mcp_server` wraps it. Otherwise a lightweight,
dependency-free in-process server is returned so the interface stays
importable, testable, and usable without the MCP SDK.
"""

from __future__ import annotations

import json
from typing import Any

try:  # real MCP SDK (optional)
    from mcp.server import Server  # type: ignore
    from mcp.server.stdio import stdio_server  # type: ignore
    from mcp.types import Tool as McpTool  # type: ignore

    _HAS_MCP = True
except Exception:  # pragma: no cover - mcp SDK not installed
    _HAS_MCP = False
    Server = None  # type: ignore
    stdio_server = None  # type: ignore
    McpTool = None  # type: ignore

from codecompass.docsgen.diagrams import generate_call_graph
from codecompass.docsgen.guide import generate_onboarding
from codecompass.config import Settings


class _Tool:
    """Lightweight tool descriptor used in the fallback (no-mcp) path."""

    def __init__(self, name: str, description: str, input_schema: dict | None = None):
        self.name = name
        self.description = description
        self.input_schema = input_schema or {}


class _SimpleMCPServer:
    """Fallback in-process MCP-like server (used when the mcp SDK is absent)."""

    def __init__(self, indexer, engine, analyzer) -> None:
        self.indexer = indexer
        self.engine = engine
        self.analyzer = analyzer
        self._tools = [
            _Tool(
                "code_search",
                "Search the indexed codebase in natural language.",
                {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
            ),
            _Tool(
                "code_impact",
                "Show the impact of changing a file (callers + entry points affected).",
                {"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]},
            ),
            _Tool(
                "code_docs",
                "Generate living docs: onboarding guide + Mermaid call graph.",
                {"type": "object", "properties": {}, "required": []},
            ),
        ]

    def list_tools(self):
        return list(self._tools)

    def call_tool(self, name: str, arguments: dict | None = None):
        arguments = arguments or {}
        if name == "code_search":
            if self.engine is None:
                return "code_search requires a QueryEngine (engine not provided)."
            return self.engine.ask(arguments.get("query", ""))
        if name == "code_impact":
            if self.analyzer is None:
                return "code_impact requires an ImpactAnalyzer (analyzer not provided)."
            return json.dumps(
                self.analyzer.impact_of_change(arguments.get("file_path", "")),
                default=str,
                indent=2,
            )
        if name == "code_docs":
            return self._gen_docs()
        raise ValueError(f"unknown tool: {name}")

    def _gen_docs(self) -> str:
        repo_path = getattr(self.indexer, "settings", None)
        repo_path = getattr(repo_path, "repo_path", ".") if repo_path is not None else "."
        parts = []
        try:
            from pathlib import Path

            guide = generate_onboarding(repo_path, Path(repo_path) / "ONBOARDING.md")
            parts.append("onboarding: ONBOARDING.md")
        except Exception as exc:  # pragma: no cover
            parts.append(f"onboarding failed: {exc}")
        try:
            graph = generate_call_graph(repo_path, Path(repo_path) / "architecture.mmd")
            parts.append("call graph: architecture.mmd")
        except Exception as exc:  # pragma: no cover
            parts.append(f"call graph failed: {exc}")
        return "Docs generated.\n" + "\n".join(parts)


def build_mcp_server(indexer, engine, analyzer):
    """Build an MCP server exposing codecompass tools.

    Uses the real ``mcp`` SDK when installed; otherwise returns
    :class:`_SimpleMCPServer` (same ``list_tools`` / ``call_tool`` interface).
    """
    if _HAS_MCP:
        server = Server("codecompass")

        @server.list_tools()
        async def list_tools():
            return [
                McpTool(
                    name="code_search",
                    description="Search the indexed codebase in natural language.",
                    inputSchema={
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                ),
                McpTool(
                    name="code_impact",
                    description="Show the impact of changing a file.",
                    inputSchema={
                        "type": "object",
                        "properties": {"file_path": {"type": "string"}},
                        "required": ["file_path"],
                    },
                ),
                McpTool(
                    name="code_docs",
                    description="Generate living docs: onboarding guide + call graph.",
                    inputSchema={"type": "object", "properties": {}, "required": []},
                ),
            ]

        @server.call_tool()
        async def call_tool(name: str, arguments: dict[str, Any]):
            if name == "code_search":
                return [{"type": "text", "text": engine.ask(arguments.get("query", ""))}]
            if name == "code_impact":
                return [
                    {
                        "type": "text",
                        "text": json.dumps(
                            analyzer.impact_of_change(arguments.get("file_path", "")),
                            default=str,
                            indent=2,
                        ),
                    }
                ]
            if name == "code_docs":
                repo_path = getattr(getattr(indexer, "settings", None), "repo_path", ".")
                from pathlib import Path

                generate_onboarding(repo_path, Path(repo_path) / "ONBOARDING.md")
                generate_call_graph(repo_path, Path(repo_path) / "architecture.mmd")
                return [{"type": "text", "text": "Docs generated: ONBOARDING.md, architecture.mmd"}]
            raise ValueError(f"unknown tool: {name}")

        return server
    return _SimpleMCPServer(indexer, engine, analyzer)


def main() -> None:
    """Entrypoint for the ``codecompass-mcp`` console script.

    Runs a stdio MCP server when the SDK is installed; otherwise prints a
    short guidance message and exits 0.
    """
    if _HAS_MCP:
        import asyncio

        server = build_mcp_server(None, None, None)
        asyncio.run(stdio_server(server))  # type: ignore[misc]
        return
    print(
        "codecompass-mcp: the `mcp` package is not installed. "
        "Install it with `pip install mcp` to run the stdio MCP server. "
        "The Python API (build_mcp_server / call_tool) works without it."
    )

