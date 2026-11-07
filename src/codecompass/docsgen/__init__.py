"""codecompass.docsgen — living architecture docs (Mermaid + onboarding)."""

from .diagrams import generate_call_graph
from .guide import generate_onboarding

__all__ = ["generate_call_graph", "generate_onboarding"]
