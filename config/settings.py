"""Application settings loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    base_dir: Path = BASE_DIR
    data_dir: Path = BASE_DIR / "data"
    corpus_dir: Path = BASE_DIR / "data" / "corpus"
    uploads_dir: Path = BASE_DIR / "data" / "uploads"
    db_path: Path = BASE_DIR / os.getenv("LEXFORGE_DB_PATH", "data/lexforge.db")
    chroma_path: Path = BASE_DIR / os.getenv("LEXFORGE_CHROMA_PATH", "data/chroma")
    risk_rules_path: Path = BASE_DIR / "config" / "risk_rules.yaml"
    upload_max_mb: int = int(os.getenv("LEXFORGE_UPLOAD_MAX_MB", "10"))
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    demo_mode: bool = (
        os.getenv("LEXFORGE_DEMO_MODE", "true").lower() in {"1", "true", "yes"}
        or (not os.getenv("OPENAI_API_KEY") and not os.getenv("GEMINI_API_KEY"))
    )


def get_settings() -> Settings:
    return Settings()
