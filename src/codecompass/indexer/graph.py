"""Dependency graph builder over CodeChunk objects.

Given a list of chunks (each with ``calls`` populated by the parser), compute
the reverse ``called_by`` edges so impact analysis (Task 6) can answer "who
calls this?" and dead-code detection can find symbols never reached from an
entry point.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from .parser import CodeChunk


def build_graph(chunks: Iterable[CodeChunk]) -> dict[str, CodeChunk]:
    """Return a dict keyed by chunk id, with ``called_by`` filled in.

    A chunk B is added to chunk A's ``called_by`` when B's name appears in A's
    ``calls``. Matching is by symbol name across the whole chunk set (best
    effort, language-agnostic).
    """
    by_id: dict[str, CodeChunk] = {}
    # name -> list of chunk ids that define that name
    definers: dict[str, list[str]] = defaultdict(list)

    for c in chunks:
        by_id[c.id] = c
        definers[c.name].append(c.id)

    # Reset called_by then populate from calls.
    for c in by_id.values():
        c.called_by = []

    for c in by_id.values():
        for callee_name in c.calls:
            for target_id in definers.get(callee_name, []):
                if target_id == c.id:
                    continue  # avoid self-loop
                target = by_id[target_id]
                if c.id not in target.called_by:
                    target.called_by.append(c.id)

    return by_id


def entry_points(chunks: Iterable[CodeChunk]) -> list[str]:
    """Return chunk ids that look like entry points.

    Heuristic: functions/classes named ``main``, or modules, or chunks whose
    code contains ``if __name__ == "__main__"``. Used as roots for dead-code
    reachability.
    """
    roots: list[str] = []
    for c in chunks:
        if c.name == "main":
            roots.append(c.id)
        if c.chunk_type == "module":
            roots.append(c.id)
        if "__name__" in c.code and "__main__" in c.code:
            roots.append(c.id)
    # de-duplicate preserving order
    seen: set[str] = set()
    out: list[str] = []
    for rid in roots:
        if rid not in seen:
            seen.add(rid)
            out.append(rid)
    return out
