"""Tests for codecompass.config.Settings."""

from pathlib import Path

from codecompass.config import Settings


def test_settings_defaults():
    s = Settings(repo_path=Path("."))
    assert s.embedding_model == "all-MiniLM-L6-v2"
    assert s.top_k == 10
    assert "python" in s.supported_languages
