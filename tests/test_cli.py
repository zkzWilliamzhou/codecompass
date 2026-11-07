"""Tests for codecompass.cli."""

from codecompass.cli.main import app


def test_cli_index_command_returns_zero_and_files():
    import tempfile
    result = app(["index", "--repo-path", tempfile.mkdtemp()])
    assert result.exit_code == 0
    assert "files" in result.output


def test_cli_index_bad_repo_errors():
    result = app(["index", "--repo-path", "/nonexistent/path/xyz"])
    assert result.exit_code == 1
    assert "error" in result.output.lower()


def test_cli_ask_unindexed():
    import tempfile
    result = app(["ask", "--repo-path", tempfile.mkdtemp(), "where is add?"])
    assert result.exit_code == 0
    assert "No index found" in result.output


def test_cli_impact_and_deadcode():
    import tempfile
    from pathlib import Path
    repo = tempfile.mkdtemp()
    Path(repo, "lib.py").write_text("def add(a, b):\n    return a + b\n")
    result = app(["impact", "--file", f"{repo}/lib.py", "--repo-path", repo])
    assert result.exit_code == 0
    result = app(["deadcode", "--repo-path", repo])
    assert result.exit_code == 0
