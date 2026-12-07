"""Career Copilot API routes: job-landing strategy, interview Q&A, and tailored resume builder."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.database import (
    get_career_copilot,
    get_match_analysis,
    get_resume,
    save_career_copilot,
)
from app.dependencies import AIRequestOverrides, get_ai_overrides
from app.models.schemas import CareerCopilotBundle, CopilotGenerateRequest
from app.services.career_copilot import generate_career_copilot

router = APIRouter(prefix="/api/copilot", tags=["copilot"])


@router.post("/generate", response_model=CareerCopilotBundle)
def create_or_get_copilot(
    payload: CopilotGenerateRequest,
    ai_overrides: AIRequestOverrides = Depends(get_ai_overrides),
) -> CareerCopilotBundle:
    """Generate (or return cached) Career Copilot bundle for a match analysis."""
    if not payload.regenerate:
        cached = get_career_copilot(payload.match_id)
        if cached is not None:
            return cached

    match = get_match_analysis(payload.match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match analysis not found.")

    resume = get_resume(match.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Source resume not found.")

    ai_cfg = ai_overrides.to_config(payload.engine_mode or "auto")
    bundle = generate_career_copilot(
        resume=resume,
        match=match,
        ai_config=ai_cfg,
    )
    save_career_copilot(bundle)
    return bundle


@router.get("/{match_id}", response_model=CareerCopilotBundle)
def fetch_copilot(match_id: str) -> CareerCopilotBundle:
    """Fetch a previously generated Career Copilot bundle for a match analysis."""
    cached = get_career_copilot(match_id)
    if not cached:
        raise HTTPException(status_code=404, detail="Career Copilot bundle not generated yet.")
    return cached
