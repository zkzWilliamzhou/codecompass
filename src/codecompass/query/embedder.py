"""Embedding layer for code chunks.

Tries ``sentence-transformers`` for real semantic embeddings; falls back to a
deterministic, dependency-free hash-based embedding when it is unavailable.
The model is loaded lazily on first :meth:`Embedder.embed` call (never at
import time) so importing this module never pulls heavy ML deps.
"""

from __future__ import annotations

import hashlib
from typing import Optional

_DIM = 64
_model: Optional[object] = None


def _fallback_embed(text: str) -> list[float]:
    """Deterministic 64-d embedding from character n-gram hashes."""
    vec = [0.0] * _DIM
    text = text or ""
    # use overlapping 3-grams
    grams = [text[i : i + 3] for i in range(max(0, len(text) - 2))] or [text]
    for g in grams:
        h = int(hashlib.sha256(g.encode("utf-8")).hexdigest(), 16)
        vec[h % _DIM] += 1.0
    # L2 normalize
    norm = sum(v * v for v in vec) ** 0.5
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


class Embedder:
    """Embed a list of texts into vectors.

    Uses ``sentence-transformers`` when installed; otherwise falls back to
    :func:`_fallback_embed`. Either way, :meth:`embed` always returns
    ``list[list[float]]``.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name

    def _load(self):
        global _model
        if _model is not None:
            return _model
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            _model = SentenceTransformer(self.model_name)
            return _model
        except Exception:
            _model = None  # sentinel: fallback mode
            return None

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per input text."""
        if not texts:
            return []
        model = self._load()
        if model is not None:
            vecs = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
            return [v.tolist() for v in vecs]
        return [_fallback_embed(t) for t in texts]
