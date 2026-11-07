"""Tests for codecompass.docsgen."""

import tempfile
from pathlib import Path

from codecompass.docsgen.diagrams import generate_call_graph
from codecompass.docsgen.guide import generate_onboarding


def test_generate_call_graph_empty():
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "graph.mmd"
        src = generate_call_graph(d, out)
        assert out.exists()
        assert "graph TD" in src


def test_generate_onboarding_empty():
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "guide.md"
        src = generate_onboarding(d, out)
        assert out.exists()
        assert "Onboarding Guide" in src
