"""FastAPI application entrypoint for AI Resume Parser & Intelligent Job Matcher."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import PROVIDER_MODEL_CATALOG, settings
from app.database import init_db
from app.dependencies import AIRequestOverrides, get_ai_overrides, get_current_user
from app.routers import auth, copilot, match, resume
from app.services.ai_client import is_ai_available


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI Resume Parser & Intelligent Job Matcher API",
    version="1.1.0",
    description="Parse resumes, analyze job descriptions, calculate similarity scores, and generate AI suggestions.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(resume.router, dependencies=[Depends(get_current_user)])
app.include_router(match.router, dependencies=[Depends(get_current_user)])
app.include_router(copilot.router, dependencies=[Depends(get_current_user)])


@app.get("/api/health")
def health_check(
    ai_overrides: AIRequestOverrides = Depends(get_ai_overrides),
) -> dict:
    """Return service status, configured AI providers, and active model catalog."""
    active_cfg = ai_overrides.to_config("auto")
    active_available = is_ai_available(active_cfg)

    env_keys = {
        "gemini": bool(settings.gemini_api_key),
        "openai": bool(settings.openai_api_key),
        "anthropic": bool(settings.anthropic_api_key),
        "ollama": bool(settings.ollama_base_url),
        "custom": bool(settings.custom_base_url and settings.custom_api_key),
    }
    default_models = {
        "gemini": settings.gemini_model,
        "openai": settings.openai_model,
        "anthropic": settings.anthropic_model,
        "ollama": settings.ollama_model,
        "custom": settings.custom_model,
    }

    providers_status = {
        pid: {
            "label": info["label"],
            "configured": env_keys.get(pid, False)
            or (pid == active_cfg.provider and bool(active_cfg.api_key)),
            "requires_api_key": info["requires_api_key"],
            "supports_base_url": info["supports_base_url"],
            "default_base_url": info.get("default_base_url", ""),
            "default_model": default_models.get(pid, ""),
            "models": info["models"],
        }
        for pid, info in PROVIDER_MODEL_CATALOG.items()
    }

    gemini_cfg = ai_overrides.to_config("gemini")
    return {
        "status": "ok",
        "gemini_configured": bool(settings.gemini_api_key)
        or (active_cfg.provider == "gemini" and bool(gemini_cfg.api_key)),
        "gemini_model": settings.gemini_model,
        "ai_configured": active_available,
        "active_provider": active_cfg.provider,
        "active_model": active_cfg.model,
        "default_engine": active_cfg.provider if active_available else "local_nlp",
        "providers": providers_status,
    }
