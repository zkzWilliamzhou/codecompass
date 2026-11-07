# Task 6 Brief — Impact analysis + dead-code detector (impact)

**Where this task fits:** Sixth task. Builds `codecompass.impact.analyzer.ImpactAnalyzer` — answers "if I change file X, what breaks?" and "which symbols are dead?".

**Read this first — it is your requirements. Use exact values verbatim.**

## Deliverables (create these files)

- `src/codecompass/impact/__init__.py`
- `src/codecompass/impact/analyzer.py`
- Create: `tests/test_impact.py`

## Exact values to use (verbatim)

- `codecompass.impact.analyzer.ImpactAnalyzer` class:
  - `ImpactAnalyzer(indexer: Indexer)` constructor — reads chunks + graph from the indexer.
  - `analyzer.impact_of_change(file_path: str) -> dict` returns:
    `{"direct": [...], "transitive": [...], "entry_points_affected": [...]}` where each entry is `{"file": str, "name": str, "id": str}`. "direct" = chunks (outside file_path) that call a symbol in file_path. "transitive" = all callers reachable by walking `called_by` upward. "entry_points_affected" = direct ∪ transitive that are entry points.
  - `analyzer.find_dead_code() -> list[str]` returns list of `"file_path:symbol"` for function/class chunks never reached from any entry point (roots = main functions + module chunks; reachability walks `calls` edges).
- A function imported by many modules must appear in `direct` callers and must NOT appear in dead code.

## Interfaces this task produces (later tasks rely on these)

- `codecompass.impact.analyzer.ImpactAnalyzer(indexer)`
- `ImpactAnalyzer.impact_of_change(file_path) -> dict`
- `ImpactAnalyzer.find_dead_code() -> list[str]`
- Consumes: `Indexer` chunks/graph (Task 3), `graph.entry_points` (Task 3)

## Global constraints (binding)

- Python 3.10+; nothing uploaded to third party.
- Dead-code detector must not flag widely-imported functions as dead.

## Test contract

Implement `ImpactAnalyzer`, then make these pass:
1. Build a small repo: `lib.py` with `def add(a,b): return a+b`, `app.py` with `from lib import add\ndef main():\n    print(add(1,2))\n`. Index it.
2. `impact_of_change("lib.py")` → "direct" includes app's caller of `add`; "entry_points_affected" non-empty.
3. `find_dead_code()` → does NOT include "lib.py:add" (it's called by app/main).
4. Add an unused `def orphan():\n    pass` in lib.py → `find_dead_code()` includes "lib.py:orphan".
Write failing test first, run (expect FAIL), implement, run (expect PASS), commit.

## Report contract

Write your full report to `task-6-report.md` in the SDD workspace. Return only: status, commits, one-line test summary, concerns. Use python3.10.
