"""Living architecture diagrams: emit Mermaid `graph TD` call graphs."""

from __future__ import annotations

from pathlib import Path

from codecompass.config import Settings
from codecompass.indexer.indexer import Indexer


def _mermaid_id(chunk_id: str) -> str:
    """Sanitize a chunk id into a Mermaid-safe node id."""
    safe = "".join(ch if ch.isalnum() else "_" for ch in chunk_id)
    if not safe or safe[0].isdigit():
        safe = "n_" + safe
    return safe


def generate_call_graph(repo_path, output_path: Path) -> str:
    """Write a Mermaid `graph TD` call graph for `repo_path` to `output_path`.

    Returns the Mermaid source string. Never crashes on an empty/unindexed
    repo — emits a bare `graph TD` in that case.
    """
    repo_path = str(repo_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    settings = Settings(repo_path=repo_path)
    indexer = Indexer(settings)
    indexer.index_repo()
    chunks = indexer.chunks

    lines = ["graph TD"]
    if not chunks:
        lines.append("    %% no code indexed")
    else:
        # nodes
        for c in chunks:
            nid = _mermaid_id(c.id)
            label = f"{c.name} ({c.chunk_type})"
            lines.append(f'    {nid}["{label}"]')
        # edges: caller -> callee (called_by means caller calls callee)
        for c in chunks:
            caller_nid = _mermaid_id(c.id)
            for callee_id in c.called_by:
                # callee_id is the chunk that calls c? No.
                # c.called_by = list of chunk ids that call c.
                # edge: caller -> c
                pass
        # Build edges from calls: c.calls are callee names; find matching chunks by name.
        name_to_ids: dict[str, list[str]] = {}
        for c in chunks:
            name_to_ids.setdefault(c.name, []).append(c.id)
        for c in chunks:
            caller_nid = _mermaid_id(c.id)
            for callee_name in c.calls:
                for tid in name_to_ids.get(callee_name, []):
                    if tid == c.id:
                        continue
                    lines.append(f"    {caller_nid} --> {_mermaid_id(tid)}")

    source = "\n".join(lines) + "\n"
    output_path.write_text(source, encoding="utf-8")
    return source
