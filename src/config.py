"""Central configuration loaded from environment variables (.env supported).

On Streamlit Community Cloud, values typed into the app's Secrets box (GEMINI_API_KEY,
FETCH_PUBLIC_DEMO, ...) are read too, so the same names work everywhere.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _load_streamlit_secrets() -> None:
    """Copy top-level Streamlit secrets into the environment (never overriding real env vars)."""
    try:
        import streamlit as st
        for key, value in st.secrets.items():
            if isinstance(value, (str, int, float, bool)) and key not in os.environ:
                os.environ[key] = str(value)
    except Exception:  # no secrets file, or not running under Streamlit
        pass


_load_streamlit_secrets()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _chroma_dir() -> str:
    """Where the vector index lives.

    OneDrive (and similar sync tools) can lock or roll back the index's SQLite file while the app
    is writing to it, which silently empties the index. So on Windows, an index folder that sits
    inside OneDrive is kept in %LOCALAPPDATA%/Fetch instead. Set FETCH_INDEX_IN_ONEDRIVE=1 to opt out.
    """
    path = Path(os.getenv("CHROMA_DIR") or PROJECT_ROOT / "chroma_db")
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    local = os.getenv("LOCALAPPDATA")
    if (os.name == "nt" and local and "onedrive" in str(path.resolve()).lower()
            and os.getenv("FETCH_INDEX_IN_ONEDRIVE") != "1"):
        path = Path(local) / "Fetch" / path.name
    return str(path)


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "gemini"))
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-3.5-flash"))
    gemini_thinking: str = field(default_factory=lambda: os.getenv("GEMINI_THINKING", "low"))  # low/medium/high, "" = model default
    claude_model: str = field(default_factory=lambda: os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"))
    max_output_tokens: int = field(default_factory=lambda: _int("MAX_OUTPUT_TOKENS", 8192))
    effort: str = field(default_factory=lambda: os.getenv("CLAUDE_EFFORT", "medium"))

    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"))
    chroma_dir: str = field(default_factory=_chroma_dir)
    collection_name: str = field(default_factory=lambda: os.getenv("COLLECTION_NAME", "docuquery"))

    chunk_size: int = field(default_factory=lambda: _int("CHUNK_SIZE", 800))
    chunk_overlap: int = field(default_factory=lambda: _int("CHUNK_OVERLAP", 150))

    top_k: int = field(default_factory=lambda: _int("TOP_K", 5))
    candidate_k: int = field(default_factory=lambda: _int("CANDIDATE_K", 20))
    rrf_k: int = field(default_factory=lambda: _int("RRF_K", 60))

    data_dir: Path = PROJECT_ROOT / "data"

    # Public demo (e.g. a Hugging Face Space): sample documents only, no uploads or reset,
    # and a daily cap on LLM answers so visitors can't use up the owner's free Gemini quota.
    public_demo: bool = field(default_factory=lambda: os.getenv("FETCH_PUBLIC_DEMO", "0") == "1")
    daily_question_limit: int = field(default_factory=lambda: _int("FETCH_DAILY_QUESTION_LIMIT", 0))  # 0 = no cap


settings = Settings()


def active_model() -> str:
    return settings.gemini_model if settings.llm_provider.lower() == "gemini" else settings.claude_model


def has_llm_credentials() -> bool:
    if settings.llm_provider.lower() == "gemini":
        return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))
