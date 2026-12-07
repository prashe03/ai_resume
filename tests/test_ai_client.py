"""Tests for multi-provider AI configuration, routing, and /api/health model catalog."""

from __future__ import annotations

import json
from typing import Any

from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.main import app
from app.services.ai_client import (
    AIConfig,
    generate_structured_json,
    is_ai_available,
    resolve_ai_config,
)


class _SampleSchema(BaseModel):
    greeting: str
    score: int


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self) -> dict[str, Any]:
        return self._payload


def test_resolve_ai_config_and_availability() -> None:
    cfg_openai = resolve_ai_config(
        engine_mode="auto",
        provider_override="openai",
        model_override="gpt-4o",
        api_key_override="sk-test-123",
    )
    assert cfg_openai.provider == "openai"
    assert cfg_openai.model == "gpt-4o"
    assert cfg_openai.model_label == "openai:gpt-4o"
    assert is_ai_available(cfg_openai) is True

    cfg_local = resolve_ai_config(
        engine_mode="local_nlp",
        provider_override="openai",
        model_override="gpt-4o",
        api_key_override="sk-test-123",
    )
    assert is_ai_available(cfg_local) is False

    cfg_ollama = resolve_ai_config(
        engine_mode="auto",
        provider_override="ollama",
        model_override="llama3.2",
        base_url_override="http://localhost:11434/v1",
    )
    assert is_ai_available(cfg_ollama) is True


def test_openai_and_ollama_structured_routing(monkeypatch) -> None:
    captured_calls: list[dict[str, Any]] = []

    class _MockHttpxClient:
        def __init__(self, timeout: float = 60.0) -> None:
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url: str, headers: dict, json: dict) -> _FakeResponse:
            captured_calls.append({"url": url, "headers": headers, "json": json})
            if "anthropic" in url:
                return _FakeResponse(
                    200,
                    {
                        "content": [
                            {
                                "type": "text",
                                "text": '```json\n{"greeting": "hi claude", "score": 92}\n```',
                            }
                        ]
                    },
                )
            return _FakeResponse(
                200,
                {
                    "choices": [
                        {
                            "message": {
                                "content": '```json\n{"greeting": "hi openai", "score": 88}\n```'
                            }
                        }
                    ]
                },
            )

    monkeypatch.setattr("app.services.ai_client.httpx.Client", _MockHttpxClient)

    openai_res = generate_structured_json(
        "Say hi",
        _SampleSchema,
        ai_config=AIConfig(
            provider="openai",
            model="gpt-4o-mini",
            api_key="sk-test",
            base_url="https://api.openai.com/v1",
            engine_mode="ai",
            explicit_provider=True,
        ),
    )
    assert openai_res == _SampleSchema(greeting="hi openai", score=88)
    assert captured_calls[0]["url"] == "https://api.openai.com/v1/chat/completions"
    assert captured_calls[0]["json"]["model"] == "gpt-4o-mini"

    anthropic_res = generate_structured_json(
        "Say hi",
        _SampleSchema,
        ai_config=AIConfig(
            provider="anthropic",
            model="claude-sonnet-4-20250514",
            api_key="sk-ant-test",
            base_url="https://api.anthropic.com/v1",
            engine_mode="ai",
            explicit_provider=True,
        ),
    )
    assert anthropic_res == _SampleSchema(greeting="hi claude", score=92)
    assert captured_calls[1]["url"] == "https://api.anthropic.com/v1/messages"
    assert captured_calls[1]["headers"]["x-api-key"] == "sk-ant-test"


def test_health_exposes_provider_catalog_and_overrides() -> None:
    with TestClient(app) as client:
        resp = client.get(
            "/api/health",
            headers={
                "X-AI-Provider": "openai",
                "X-AI-Model": "gpt-4o",
                "X-AI-API-Key": "sk-dummy",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["active_provider"] == "openai"
        assert data["active_model"] == "gpt-4o"
        assert data["ai_configured"] is True
        assert "gemini" in data["providers"]
        assert "openai" in data["providers"]
        assert "anthropic" in data["providers"]
        assert "ollama" in data["providers"]
