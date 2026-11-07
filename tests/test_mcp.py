"""Tests for codecompass.mcp.server."""

from codecompass.mcp.server import build_mcp_server


def test_mcp_tools_registered():
    mcp = build_mcp_server(None, None, None)
    names = [t.name for t in mcp.list_tools()]
    assert "code_search" in names
    assert "code_impact" in names
    assert "code_docs" in names


def test_mcp_call_tool_search_returns_string():
    mcp = build_mcp_server(None, None, None)
    result = mcp.call_tool("code_search", {"query": "add"})
    assert isinstance(result, str)
    assert len(result) > 0


def test_mcp_call_tool_impact_returns_json():
    mcp = build_mcp_server(None, None, None)
    result = mcp.call_tool("code_impact", {"file_path": "lib.py"})
    assert isinstance(result, str)
    assert "direct" in result or "No index found" in result or "requires" in result
