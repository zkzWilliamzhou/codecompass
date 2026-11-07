"""Impact analysis and dead-code detection over the indexed call graph.

Answers "if I change file X, what breaks?" (impact_of_change) and "which
symbols are dead?" (find_dead_code). Works on the in-memory chunk graph
produced by the indexer (Task 3).
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Iterable

from codecompass.indexer.graph import entry_points
from codecompass.indexer.parser import CodeChunk


def _same_file(chunk_file: str, target: str) -> bool:
    """True if chunk_file refers to target (exact, basename, or pathlib equal)."""
    if not chunk_file or not target:
        return False
    if chunk_file == target:
        return True
    try:
        if Path(chunk_file) == Path(target):
            return True
    except ValueError:
        pass
    return Path(chunk_file).name == Path(target).name


class ImpactAnalyzer:
    def __init__(self, indexer) -> None:
        self.indexer = indexer
        self.chunks: list[CodeChunk] = list(getattr(indexer, "chunks", []) or [])
        self._id_to_chunk: dict[str, CodeChunk] = {c.id: c for c in self.chunks}
        self._name_to_ids: dict[str, list[str]] = {}
        for c in self.chunks:
            self._name_to_ids.setdefault(c.name, []).append(c.id)
        self._root_ids: set[str] = set(entry_points(self.chunks))

    # ---------------- helpers ----------------

    def _chunk_ref(self, c: CodeChunk) -> dict:
        return {"file": c.file_path, "name": c.name, "id": c.id}

    # ---------------- public API ----------------

    def impact_of_change(self, file_path: str) -> dict:
        """Who is affected if `file_path` changes.

        direct: chunks outside (and inside) file_path that call a symbol in it.
        transitive: all callers reachable by walking called_by upward.
        entry_points_affected: direct ∪ transitive that are entry points.
        """
        targets = [c for c in self.chunks if _same_file(c.file_path, file_path)]
        if not targets:
            return {"direct": [], "transitive": [], "entry_points_affected": []}

        # direct callers = union of called_by over target chunks
        direct_ids: set[str] = set()
        for t in targets:
            direct_ids.update(t.called_by)

        direct = [self._chunk_ref(self._id_to_chunk[i]) for i in direct_ids if i in self._id_to_chunk]

        # transitive: walk called_by upward from direct callers
        transitive_ids: set[str] = set(direct_ids)
        queue = deque(direct_ids)
        while queue:
            cur = queue.popleft()
            cur_chunk = self._id_to_chunk.get(cur)
            if cur_chunk is None:
                continue
            for caller_id in cur_chunk.called_by:
                if caller_id not in transitive_ids:
                    transitive_ids.add(caller_id)
                    queue.append(caller_id)
        transitive = [
            self._chunk_ref(self._id_to_chunk[i]) for i in transitive_ids if i in self._id_to_chunk
        ]

        entry_points_affected = [
            ref for ref in (direct + transitive) if ref["id"] in self._root_ids
        ]
        # de-duplicate entry_points_affected by id
        seen: set[str] = set()
        uniq_epa: list[dict] = []
        for ref in entry_points_affected:
            if ref["id"] not in seen:
                seen.add(ref["id"])
                uniq_epa.append(ref)

        return {
            "direct": direct,
            "transitive": transitive,
            "entry_points_affected": uniq_epa,
        }

    def find_dead_code(self) -> list[str]:
        """Symbols (functions/classes) never reached from any entry point.

        Reachability walks `calls` edges forward from entry points (main
        functions + modules).
        """
        reachable: set[str] = set(self._root_ids)
        queue = deque(self._root_ids)
        while queue:
            cur = queue.popleft()
            cur_chunk = self._id_to_chunk.get(cur)
            if cur_chunk is None:
                continue
            for callee_name in cur_chunk.calls:
                for tid in self._name_to_ids.get(callee_name, []):
                    if tid not in reachable:
                        reachable.add(tid)
                        queue.append(tid)

        dead: list[str] = []
        for c in self.chunks:
            if c.chunk_type not in ("function", "class"):
                continue
            if c.id in reachable:
                continue
            dead.append(f"{Path(c.file_path).name}:{c.name}")
        return dead
