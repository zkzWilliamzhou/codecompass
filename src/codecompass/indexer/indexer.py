"""Incremental indexer: walks a repo, parses files, builds the call graph,
and persists chunks + graph + state to a local directory.

The store is dependency-light (stdlib only): chunks go to ``chunks.jsonl``,
the call graph to ``graph.json``, and per-file hashes to ``state.json``. A
file lock (fcntl) guards concurrent runs. Search falls back to deterministic
keyword matching when no embedding model is available.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

from .graph import build_graph, entry_points
from .parser import CodeChunk, parse_file

LARGE_FILE_BYTES = 1_000_000
WINDOW_LINES = 200


def _file_hash(path: Path) -> str:
    h = hashlib.sha256()
    try:
        with path.open("rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                h.update(block)
    except OSError:
        return ""
    return h.hexdigest()


def _supported(path: Path, languages: list[str]) -> bool:
    suffix = path.suffix.lower()
    mapping = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".go": "go",
    }
    lang = mapping.get(suffix)
    return lang is not None and lang in languages


def _lang_for(path: Path) -> Optional[str]:
    mapping = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".jsx": "javascript",
        ".go": "go",
    }
    return mapping.get(path.suffix.lower())


def _chunk_large_file(source: str, file_path: str, language: str) -> list[CodeChunk]:
    """Split a large file into line windows to bound memory."""
    lines = source.splitlines(keepends=True)
    chunks: list[CodeChunk] = []
    total = len(lines) or 1
    start = 1
    while start <= total:
        end = min(start + WINDOW_LINES - 1, total)
        code = "".join(lines[start - 1 : end])
        chunks.append(
            CodeChunk(
                id=f"{file_path}:{start}:{end}",
                file_path=file_path,
                language=language,
                chunk_type="module",
                name=f"{Path(file_path).name}:{start}-{end}",
                start_line=start,
                end_line=end,
                code=code,
                calls=[],
            )
        )
        start = end + 1
    return chunks


class Indexer:
    """Local, incremental codebase index."""

    def __init__(self, settings) -> None:
        self.settings = settings
        self.index_dir = Path(settings.index_dir).expanduser()
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.chunks_path = self.index_dir / "chunks.jsonl"
        self.graph_path = self.index_dir / "graph.json"
        self.state_path = self.index_dir / "state.json"
        self.lock_path = self.index_dir / "index.lock"
        self.state: dict[str, str] = self._load_json(self.state_path, {})
        self.chunks: list[CodeChunk] = self._load_chunks()

    @contextmanager
    def _lock(self):
        """Acquire the exclusive index lock for the duration of one operation."""
        with self.lock_path.open("a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    # ---------------- persistence ----------------

    def _load_json(self, path: Path, default):
        try:
            with path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return default

    def _save_json(self, path: Path, data) -> None:
        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, path)

    def _load_chunks(self) -> list[CodeChunk]:
        chunks: list[CodeChunk] = []
        if not self.chunks_path.exists():
            return chunks
        with self.chunks_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    chunks.append(CodeChunk(**obj))
                except (json.JSONDecodeError, TypeError):
                    continue
        return chunks

    def _persist(self, chunks: list[CodeChunk], graph: dict) -> None:
        with self.chunks_path.open("w", encoding="utf-8") as f:
            for c in chunks:
                f.write(
                    json.dumps(
                        {
                            "id": c.id,
                            "file_path": c.file_path,
                            "language": c.language,
                            "chunk_type": c.chunk_type,
                            "name": c.name,
                            "start_line": c.start_line,
                            "end_line": c.end_line,
                            "code": c.code,
                            "calls": c.calls,
                            "called_by": c.called_by,
                        }
                    )
                    + "\n"
                )
        # persist graph as id -> {calls, called_by}
        g = {
            cid: {"calls": c.calls, "called_by": c.called_by}
            for cid, c in graph.items()
        }
        self._save_json(self.graph_path, g)
        self._save_json(self.state_path, self.state)

    # ---------------- public API ----------------

    def index_repo(self) -> dict[str, int]:
        """Full (re)index of the whole repo."""
        with self._lock():
            return self._index_repo_unlocked()

    def _index_repo_unlocked(self) -> dict[str, int]:
        repo = Path(self.settings.repo_path)
        files = 0
        chunks = 0
        new_state: dict[str, str] = {}
        all_chunks: list[CodeChunk] = []

        if repo.is_dir():
            for path in sorted(repo.rglob("*")):
                if not path.is_file():
                    continue
                if not _supported(path, self.settings.supported_languages):
                    continue
                try:
                    size = path.stat().st_size
                except OSError:
                    continue
                new_state[str(path)] = _file_hash(path)
                language = _lang_for(path)
                try:
                    source = path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                if size > LARGE_FILE_BYTES:
                    file_chunks = _chunk_large_file(source, str(path), language or "python")
                else:
                    file_chunks = parse_file(path, language)
                all_chunks.extend(file_chunks)
                files += 1
                chunks += len(file_chunks)

        graph = build_graph(all_chunks)
        self.chunks = list(graph.values())
        self.state = new_state
        self._persist(self.chunks, graph)
        return {"files": files, "chunks": chunks}

    def incremental_index(self) -> dict[str, int]:
        """Re-index only files whose hash changed since last run."""
        with self._lock():
            return self._incremental_index_unlocked()

    def _incremental_index_unlocked(self) -> dict[str, int]:
        repo = Path(self.settings.repo_path)
        changed: list[Path] = []
        current: dict[str, str] = {}

        if repo.is_dir():
            for path in sorted(repo.rglob("*")):
                if not path.is_file():
                    continue
                if not _supported(path, self.settings.supported_languages):
                    continue
                try:
                    size = path.stat().st_size
                except OSError:
                    continue
                h = _file_hash(path)
                current[str(path)] = h
                if self.state.get(str(path)) != h:
                    changed.append(path)

        files = 0
        chunks = 0
        for path in changed:
            language = _lang_for(path)
            try:
                source = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            size = path.stat().st_size
            if size > LARGE_FILE_BYTES:
                file_chunks = _chunk_large_file(source, str(path), language or "python")
            else:
                file_chunks = parse_file(path, language)
            # remove old chunks for this file then add new
            self.chunks = [c for c in self.chunks if c.file_path != str(path)]
            self.chunks.extend(file_chunks)
            files += 1
            chunks += len(file_chunks)

        # drop chunks for files that existed before but are now gone
        removed = set(self.state) - set(current)
        if removed:
            self.chunks = [c for c in self.chunks if c.file_path not in removed]

        graph = build_graph(self.chunks)
        self.state = current
        self._persist(self.chunks, graph)
        return {"files": files, "chunks": chunks}

    def search(self, query: str, top_k: int = 10) -> list[CodeChunk]:
        """Deterministic keyword search over stored chunks (fallback).

        Scores each chunk by how many distinct query words appear (case
        insensitive) in its code, then returns the top_k.
        """
        with self._lock():
            return self._search_unlocked(query, top_k)

    def _search_unlocked(self, query: str, top_k: int = 10) -> list[CodeChunk]:
        words = [w for w in query.lower().split() if w]
        if not words or not self.chunks:
            return []

        scored = []
        for c in self.chunks:
            code_lower = c.code.lower()
            score = sum(1 for w in words if w in code_lower)
            if score > 0:
                scored.append((score, c))
        scored.sort(key=lambda t: t[0], reverse=True)
        return [c for _, c in scored[:top_k]]
