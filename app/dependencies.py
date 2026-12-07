"""Shared FastAPI dependencies for authentication and per-request AI model settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.models.schemas import UserProfile
from app.services.ai_client import AIConfig, resolve_ai_config
from app.services.auth import authenticate_token

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AIRequestOverrides:
    """Header-supplied AI provider/model overrides for a request."""

    provider: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None

    def to_config(self, engine_mode: str = "auto") -> AIConfig:
        return resolve_ai_config(
            engine_mode=engine_mode,
            provider_override=self.provider,
            model_override=self.model,
            api_key_override=self.api_key,
            base_url_override=self.base_url,
        )


def get_ai_overrides(
    x_ai_provider: Optional[str] = Header(default=None),
    x_ai_model: Optional[str] = Header(default=None),
    x_ai_api_key: Optional[str] = Header(default=None),
    x_ai_base_url: Optional[str] = Header(default=None),
    x_gemini_api_key: Optional[str] = Header(default=None),
) -> AIRequestOverrides:
    """Read optional multi-provider AI selection headers (with Gemini fallback)."""
    resolved_key = x_ai_api_key if (x_ai_api_key and x_ai_api_key.strip()) else x_gemini_api_key
    return AIRequestOverrides(
        provider=x_ai_provider,
        model=x_ai_model,
        api_key=resolved_key,
        base_url=x_ai_base_url,
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> UserProfile:
    """Require a valid Bearer session token for protected endpoints."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required. Please sign in.")
    user = authenticate_token(credentials.credentials)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid. Please sign in again.")
    return user
