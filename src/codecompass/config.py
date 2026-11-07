"""Application configuration."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    repo_path: Path
    index_dir: Path = Path("~/.codecompass/index")
    embedding_model: str = "all-MiniLM-L6-v2"
    chunk_size: int = 512
    chunk_overlap: int = 64
    top_k: int = 10
    supported_languages: list[str] = [
        "python",
        "javascript",
        "typescript",
        "go",
    ]
