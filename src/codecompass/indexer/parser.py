"""AST indexer core: parse a source file into CodeChunk objects.

Python files are parsed with the standard-library ``ast`` module (reliable,
no network, exact Python semantics). Other languages fall back to tree-sitter
(if available) and otherwise return ``[]``. Unsupported languages and
unparseable files never raise.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

try:
    from tree_sitter_languages import get_parser  # type: ignore
except Exception:  # pragma: no cover - tree-sitter optional at import time
    get_parser = None  # type: ignore


@dataclass
class CodeChunk:
    """A single indexable chunk of source code."""

    id: str
    file_path: str
    language: str
    chunk_type: str  # "function" | "class" | "module" | "import"
    name: str
    start_line: int
    end_line: int
    code: str
    calls: list[str] = field(default_factory=list)
    called_by: list[str] = field(default_factory=list)


def _node_lines(source: str, start_line: int, end_line: int) -> str:
    """Return source lines from start_line to end_line (1-based, inclusive)."""
    lines = source.splitlines(keepends=True)
    return "".join(lines[start_line - 1 : end_line])


def _extract_calls_from_ast(node: ast.AST) -> list[str]:
    """Best-effort collection of callee names from call expressions."""
    calls: list[str] = []

    class CallVisitor(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> None:
            func = node.func
            name = None
            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                # obj.method -> "obj.method"
                parts: list[str] = []
                cur: ast.AST | None = func
                while isinstance(cur, ast.Attribute):
                    parts.append(cur.attr)
                    cur = cur.value  # type: ignore[assignment]
                if isinstance(cur, ast.Name):
                    parts.append(cur.id)
                name = ".".join(reversed(parts))
            if name and name not in calls:
                calls.append(name)
            self.generic_visit(node)

    CallVisitor().visit(node)
    return calls


def _parse_python(source: str, file_path: str) -> list[CodeChunk]:
    """Parse Python source into CodeChunks using ast."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    chunks: list[CodeChunk] = []

    # Module-level chunk (the whole file).
    total_lines = len(source.splitlines(keepends=True)) or 1
    chunks.append(
        CodeChunk(
            id=f"{file_path}:1:{total_lines}",
            file_path=file_path,
            language="python",
            chunk_type="module",
            name=Path(file_path).name,
            start_line=1,
            end_line=total_lines,
            code=source,
            calls=[],
        )
    )

    for node in ast.iter_child_nodes(tree):
        _collect_python_definitions(source, node, file_path, chunks)

    return chunks


def _collect_python_definitions(
    source: str, node: ast.AST, file_path: str, chunks: list[CodeChunk]
) -> None:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        start_line = node.lineno
        end_line = getattr(node, "end_lineno", start_line) or start_line
        code = _node_lines(source, start_line, end_line)
        calls = _extract_calls_from_ast(node)
        chunks.append(
            CodeChunk(
                id=f"{file_path}:{start_line}:{end_line}",
                file_path=file_path,
                language="python",
                chunk_type="function",
                name=node.name,
                start_line=start_line,
                end_line=end_line,
                code=code,
                calls=calls,
            )
        )
        # recurse into body for nested functions/classes
        for child in ast.iter_child_nodes(node):
            _collect_python_definitions(source, child, file_path, chunks)

    elif isinstance(node, ast.ClassDef):
        start_line = node.lineno
        end_line = getattr(node, "end_lineno", start_line) or start_line
        code = _node_lines(source, start_line, end_line)
        calls = _extract_calls_from_ast(node)
        chunks.append(
            CodeChunk(
                id=f"{file_path}:{start_line}:{end_line}",
                file_path=file_path,
                language="python",
                chunk_type="class",
                name=node.name,
                start_line=start_line,
                end_line=end_line,
                code=code,
                calls=calls,
            )
        )
        for child in ast.iter_child_nodes(node):
            _collect_python_definitions(source, child, file_path, chunks)

    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        start_line = node.lineno
        end_line = getattr(node, "end_lineno", start_line) or start_line
        code = _node_lines(source, start_line, end_line)
        name = code.strip().splitlines()[0] if code.strip() else "<import>"
        chunks.append(
            CodeChunk(
                id=f"{file_path}:{start_line}:{end_line}",
                file_path=file_path,
                language="python",
                chunk_type="import",
                name=name,
                start_line=start_line,
                end_line=end_line,
                code=code,
                calls=[],
            )
        )


def _supported_language(language: Optional[str]) -> bool:
    if get_parser is None or not language:
        return False
    try:
        get_parser(language)
        return True
    except Exception:
        return False


def parse_file(path: Path, language: Optional[str]) -> list[CodeChunk]:
    """Parse a source file into a list of CodeChunk objects.

    Returns [] for unsupported languages or unparseable files (never raises).
    """
    file_path = str(Path(path))
    try:
        source = Path(path).read_text(encoding="utf-8")
    except Exception:
        return []

    if language == "python":
        return _parse_python(source, file_path)

    if _supported_language(language):
        try:
            parser = get_parser(language)  # type: ignore[assignment]
            tree = parser.parse(bytes(source, "utf-8"))
            root = tree.root_node
            chunks: list[CodeChunk] = []
            total_lines = len(source.splitlines(keepends=True)) or 1
            chunks.append(
                CodeChunk(
                    id=f"{file_path}:1:{total_lines}",
                    file_path=file_path,
                    language=language,
                    chunk_type="module",
                    name=Path(file_path).name,
                    start_line=1,
                    end_line=total_lines,
                    code=source,
                    calls=[],
                )
            )
            return chunks
        except Exception:
            return []

    return []
