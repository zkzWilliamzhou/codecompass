"""Onboarding guide generator: Markdown summary of the indexed codebase."""

from __future__ import annotations

from pathlib import Path

from codecompass.config import Settings
from codecompass.indexer.indexer import Indexer


def generate_onboarding(repo_path, output_path: Path) -> str:
    """Write a Markdown onboarding guide for `repo_path` to `output_path`.

    Returns the Markdown string. Never crashes on an empty repo.
    """
    repo_path = str(repo_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    settings = Settings(repo_path=repo_path)
    indexer = Indexer(settings)
    result = indexer.index_repo()
    chunks = indexer.chunks

    lines = [
        f"# Onboarding Guide: {Path(repo_path).name}",
        "",
        "## Index summary",
        f"- Files indexed: {result['files']}",
        f"- Code chunks: {result['chunks']}",
        "",
    ]
    if not chunks:
        lines.append("No code was indexed. Add supported source files (`.py`, `.js`, `.ts`, `.go`) and run `codecompass index`.")
    else:
        lines.append("## Key symbols")
        lines.append("")
        for c in chunks:
            if c.chunk_type in ("function", "class"):
                lines.append(
                    f"- `{c.name}` ({c.chunk_type}) — {c.file_path}:{c.start_line}"
                )
        lines.append("")
        lines.append("## Call graph")
        lines.append("")
        lines.append("See `architecture.mmd` for the Mermaid call graph (generate with `codecompass docs`).")

    source = "\n".join(lines) + "\n"
    output_path.write_text(source, encoding="utf-8")
    return source
