"""codecompass.query — natural-language QA over indexed code."""

from .embedder import Embedder
from .engine import QueryEngine

__all__ = ["Embedder", "QueryEngine"]
