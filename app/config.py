"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BACKEND_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "resume_matcher.db"


class Settings:
    """Runtime settings for AI providers, limits, and server config."""

    default_ai_provider: str = os.getenv("DEFAULT_AI_PROVIDER", "gemini").strip().lower() or "gemini"

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    gemini_embedding_model: str = os.getenv(
        "GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"
    ).strip()

    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
    openai_embedding_model: str = os.getenv(
        "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
    ).strip()

    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "").strip()
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514").strip()

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1").strip()
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2").strip()

    custom_api_key: str = os.getenv("CUSTOM_AI_API_KEY", "").strip()
    custom_base_url: str = os.getenv("CUSTOM_AI_BASE_URL", "").strip()
    custom_model: str = os.getenv("CUSTOM_AI_MODEL", "").strip()

    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "").strip()

    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
    allowed_extensions: tuple[str, ...] = (".pdf", ".docx", ".txt")


PROVIDER_MODEL_CATALOG: dict[str, dict] = {
    "gemini": {
        "label": "Google Gemini",
        "requires_api_key": True,
        "supports_base_url": False,
        "models": [
            {"id": "gemini-2.5-flash", "label": "Gemini 2.5 Flash"},
            {"id": "gemini-2.5-pro", "label": "Gemini 2.5 Pro"},
            {"id": "gemini-2.5-flash-lite", "label": "Gemini 2.5 Flash-Lite"},
            {"id": "gemini-2.0-flash", "label": "Gemini 2.0 Flash"},
        ],
    },
    "openai": {
        "label": "OpenAI",
        "requires_api_key": True,
        "supports_base_url": True,
        "default_base_url": "https://api.openai.com/v1",
        "models": [
            {"id": "gpt-4o-mini", "label": "GPT-4o mini"},
            {"id": "gpt-4o", "label": "GPT-4o"},
            {"id": "gpt-4.1-mini", "label": "GPT-4.1 mini"},
            {"id": "gpt-4.1", "label": "GPT-4.1"},
            {"id": "o3-mini", "label": "o3-mini"},
        ],
    },
    "anthropic": {
        "label": "Anthropic Claude",
        "requires_api_key": True,
        "supports_base_url": False,
        "models": [
            {"id": "claude-sonnet-4-20250514", "label": "Claude Sonnet 4"},
            {"id": "claude-3-7-sonnet-latest", "label": "Claude 3.7 Sonnet"},
            {"id": "claude-3-5-haiku-latest", "label": "Claude 3.5 Haiku"},
        ],
    },
    "ollama": {
        "label": "Ollama",
        "requires_api_key": False,
        "supports_base_url": True,
        "default_base_url": "http://localhost:11434/v1",
        "models": [
            {"id": "llama3.2", "label": "Llama 3.2"},
            {"id": "qwen2.5:14b", "label": "Qwen 2.5"},
            {"id": "mistral", "label": "Mistral"},
            {"id": "gemma3", "label": "Gemma 3"},
        ],
    },
    "custom": {
        "label": "Custom OpenAI-Compatible",
        "requires_api_key": True,
        "supports_base_url": True,
        "default_base_url": "",
        "models": [],
    },
}


settings = Settings()
