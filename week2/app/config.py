"""Application configuration for the Week 2 Action Item Extractor.

Added as part of Exercise 3 (backend refactor for configuration and lifecycle clarity).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = BASE_DIR / "data"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "app.db"


@dataclass(frozen=True)
class Settings:
    """Centralized runtime settings loaded from environment variables."""

    app_title: str = "Action Item Extractor"
    db_path: Path = DEFAULT_DB_PATH
    llm_provider: str = "gemini"
    gemini_model: str = "gemini-3.5-flash-lite"
    ollama_model: str = "llama3.1:8b"

    @classmethod
    def from_env(cls) -> Settings:
        db_override = os.getenv("WEEK2_DB_PATH")
        return cls(
            db_path=Path(db_override) if db_override else DEFAULT_DB_PATH,
            llm_provider=os.getenv("LLM_PROVIDER", "gemini").strip().lower(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
            ollama_model=os.getenv("OLLAMA_MODEL", "llama3.1:8b").strip(),
        )
