"""Unified multi-provider AI client supporting Gemini, OpenAI, Anthropic, and Ollama/Custom."""

from __future__ import annotations

import json
import logging
import math
import re
from dataclasses import dataclass
from typing import Optional, Type, TypeVar

import httpx
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

SUPPORTED_PROVIDERS = ("gemini", "openai", "anthropic", "ollama", "custom")


@dataclass(frozen=True)
class AIConfig:
    """Resolved provider, model, credentials, and mode for a single request."""

    provider: str = "gemini"
    model: str = "gemini-2.5-flash"
    api_key: str = ""
    base_url: str = ""
    engine_mode: str = "auto"
    explicit_provider: bool = False

    @property
    def model_label(self) -> str:
        return f"{self.provider}:{self.model}" if self.model else self.provider


def resolve_ai_config(
    engine_mode: str = "auto",
    provider_override: Optional[str] = None,
    model_override: Optional[str] = None,
    api_key_override: Optional[str] = None,
    base_url_override: Optional[str] = None,
) -> AIConfig:
    """Resolve active AI provider, model, key, and base URL from request + env settings."""
    normalized_mode = (engine_mode or "auto").strip().lower()
    raw_provider = (provider_override or "").strip().lower()
    explicit_provider = raw_provider in SUPPORTED_PROVIDERS

    if explicit_provider:
        provider = raw_provider
    elif normalized_mode == "gemini":
        provider = "gemini"
    else:
        provider = (
            settings.default_ai_provider
            if settings.default_ai_provider in SUPPORTED_PROVIDERS
            else "gemini"
        )

    env_defaults = {
        "gemini": (settings.gemini_model, settings.gemini_api_key, ""),
        "openai": (settings.openai_model, settings.openai_api_key, settings.openai_base_url),
        "anthropic": (settings.anthropic_model, settings.anthropic_api_key, "https://api.anthropic.com/v1"),
        "ollama": (settings.ollama_model, "", settings.ollama_base_url),
        "custom": (settings.custom_model, settings.custom_api_key, settings.custom_base_url),
    }
    default_model, env_key, default_base_url = env_defaults[provider]

    model = (model_override or "").strip() or default_model
    api_key = (api_key_override or "").strip() or env_key
    base_url = (base_url_override or "").strip() or default_base_url

    return AIConfig(
        provider=provider,
        model=model,
        api_key=api_key,
        base_url=base_url,
        engine_mode=normalized_mode,
        explicit_provider=explicit_provider,
    )


def resolve_api_key(override_key: Optional[str] = None, provider: str = "gemini") -> str:
    """Return explicit request key if provided, otherwise fall back to configured env key."""
    if override_key and override_key.strip():
        return override_key.strip()
    env_keys = {
        "gemini": settings.gemini_api_key,
        "openai": settings.openai_api_key,
        "anthropic": settings.anthropic_api_key,
        "custom": settings.custom_api_key,
        "ollama": "",
    }
    return env_keys.get(provider, "")


def is_ai_available(
    ai_config: Optional[AIConfig] = None,
    override_key: Optional[str] = None,
    engine_mode: str = "auto",
) -> bool:
    """Determine whether an external AI provider should be invoked for the current request."""
    cfg = ai_config or resolve_ai_config(
        engine_mode=engine_mode,
        api_key_override=override_key,
    )
    if cfg.engine_mode == "local_nlp":
        return False
    if not cfg.model:
        return False
    if cfg.provider == "ollama":
        return bool(cfg.base_url) and (
            cfg.explicit_provider
            or settings.default_ai_provider == "ollama"
            or cfg.engine_mode in ("ai", "gemini")
        )
    if cfg.provider == "custom":
        return bool(cfg.base_url and (cfg.api_key or cfg.explicit_provider))
    return bool(cfg.api_key)


def is_gemini_available(override_key: Optional[str] = None, engine_mode: str = "auto") -> bool:
    """Backward-compatible helper checking whether Gemini AI is available."""
    cfg = resolve_ai_config(
        engine_mode=engine_mode,
        provider_override="gemini",
        api_key_override=override_key,
    )
    return is_ai_available(cfg)


def _strip_json_fences(raw_text: str) -> str:
    """Extract clean JSON content if an LLM wraps output in markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", cleaned, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    first_brace = cleaned.find("{")
    last_brace = cleaned.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        return cleaned[first_brace : last_brace + 1]
    return cleaned


def _build_json_system_instruction(response_schema: Type[BaseModel]) -> str:
    schema_json = json.dumps(response_schema.model_json_schema(), ensure_ascii=False)
    return (
        "You must respond with ONLY a valid JSON object matching the exact JSON Schema below. "
        "Do not include markdown code fences, commentary, or extra keys outside the schema.\n"
        f"JSON_SCHEMA:\n{schema_json}"
    )


def generate_structured_json(
    prompt: str,
    response_schema: Type[T],
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> Optional[T]:
    """Call the selected AI provider with structured JSON output and validate against Pydantic."""
    cfg = ai_config or resolve_ai_config(api_key_override=api_key_override)
    if not is_ai_available(cfg):
        return None

    try:
        if cfg.provider == "gemini":
            return _call_gemini_structured(prompt, response_schema, cfg)
        if cfg.provider in ("openai", "ollama", "custom"):
            return _call_openai_compatible_structured(prompt, response_schema, cfg)
        if cfg.provider == "anthropic":
            return _call_anthropic_structured(prompt, response_schema, cfg)
    except Exception as exc:
        logger.warning(
            "AI structured generation failed (%s), falling back to local NLP: %s",
            cfg.model_label,
            exc,
        )
        return None
    return None


def _call_gemini_structured(
    prompt: str, response_schema: Type[T], cfg: AIConfig
) -> Optional[T]:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=cfg.api_key)
    response = client.models.generate_content(
        model=cfg.model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=0.1,
        ),
    )
    raw_json = _strip_json_fences(response.text or "")
    if not raw_json:
        return None
    return response_schema.model_validate_json(raw_json)


def _call_openai_compatible_structured(
    prompt: str, response_schema: Type[T], cfg: AIConfig
) -> Optional[T]:
    base_url = (cfg.base_url or "https://api.openai.com/v1").rstrip("/")
    url = f"{base_url}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if cfg.api_key:
        headers["Authorization"] = f"Bearer {cfg.api_key}"

    system_msg = _build_json_system_instruction(response_schema)
    payload: dict = {
        "model": cfg.model,
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": prompt},
        ],
    }
    if not cfg.model.startswith(("o1", "o3")):
        payload["temperature"] = 0.1
    if cfg.provider in ("openai", "ollama"):
        payload["response_format"] = {"type": "json_object"}

    with httpx.Client(timeout=60.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        if resp.status_code == 400 and "response_format" in payload:
            payload.pop("response_format", None)
            resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    content = (
        data.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
    )
    raw_json = _strip_json_fences(content or "")
    if not raw_json:
        return None
    return response_schema.model_validate_json(raw_json)


def _call_anthropic_structured(
    prompt: str, response_schema: Type[T], cfg: AIConfig
) -> Optional[T]:
    url = f"{(cfg.base_url or 'https://api.anthropic.com/v1').rstrip('/')}/messages"
    headers = {
        "x-api-key": cfg.api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": cfg.model,
        "max_tokens": 4096,
        "temperature": 0.1,
        "system": _build_json_system_instruction(response_schema),
        "messages": [{"role": "user", "content": prompt}],
    }
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    blocks = data.get("content", [])
    text_parts = [
        block.get("text", "")
        for block in blocks
        if isinstance(block, dict) and block.get("type") == "text"
    ]
    raw_json = _strip_json_fences("\n".join(text_parts))
    if not raw_json:
        return None
    return response_schema.model_validate_json(raw_json)


def _cosine_similarity(v1: list[float], v2: list[float]) -> Optional[float]:
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0.0 or norm2 == 0.0:
        return None
    return max(0.0, min(1.0, dot / (norm1 * norm2)))


def compute_embedding_similarity(
    text_a: str,
    text_b: str,
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> Optional[float]:
    """Compute cosine similarity between two texts via Gemini or OpenAI embeddings (0..1)."""
    cfg = ai_config or resolve_ai_config(api_key_override=api_key_override)
    if not text_a.strip() or not text_b.strip() or cfg.engine_mode == "local_nlp":
        return None

    try:
        if cfg.provider == "gemini" and cfg.api_key:
            from google import genai

            client = genai.Client(api_key=cfg.api_key)
            result = client.models.embed_content(
                model=settings.gemini_embedding_model,
                contents=[text_a[:8000], text_b[:8000]],
            )
            embeddings = getattr(result, "embeddings", None) or []
            if len(embeddings) < 2:
                return None
            return _cosine_similarity(embeddings[0].values, embeddings[1].values)

        if cfg.provider == "openai" and cfg.api_key:
            base_url = (cfg.base_url or "https://api.openai.com/v1").rstrip("/")
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(
                    f"{base_url}/embeddings",
                    headers={
                        "Authorization": f"Bearer {cfg.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.openai_embedding_model,
                        "input": [text_a[:8000], text_b[:8000]],
                    },
                )
                resp.raise_for_status()
                data = resp.json().get("data", [])
            if len(data) < 2:
                return None
            return _cosine_similarity(data[0]["embedding"], data[1]["embedding"])
    except Exception as exc:
        logger.warning("Embedding call failed (%s), falling back to TF-IDF: %s", cfg.provider, exc)
        return None

    return None
