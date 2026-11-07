"""Query engine: natural-language QA over the indexed codebase.

Retrieves the top-k chunks via :meth:`Indexer.search` and formats them into a
human-readable answer with ``file_path:start_line-end_line`` citations. Works
with or without a real embedding model (Task 3's Indexer.search falls back to
keyword matching).
"""

from __future__ import annotations

from .embedder import Embedder


class QueryEngine:
    def __init__(self, indexer, embedder: Embedder, settings) -> None:
        self.indexer = indexer
        self.embedder = embedder
        self.settings = settings

    def ask(self, question: str) -> str:
        if not getattr(self.indexer, "chunks", None):
            return "No index found. Run `codecompass index` first."

        # Embed the question (honors the interface; result used if/when the
        # indexer supports semantic search. Retrieval itself is via Indexer.search
        # which works with the keyword fallback.)
        try:
            self.embedder.embed([question])
        except Exception:
            pass

        results = self.indexer.search(question, top_k=getattr(self.settings, "top_k", 10))
        if not results:
            return "No matching code found."

        lines = [f"Top matches for '{question}':"]
        for c in results:
            snippet = c.code.strip().splitlines()[0] if c.code.strip() else ""
            lines.append(
                f"- {c.file_path}:{c.start_line}-{c.end_line} "
                f"({c.chunk_type} {c.name})"
            )
            if snippet:
                lines.append(f"    {snippet[:140]}")
        return "\n".join(lines)
