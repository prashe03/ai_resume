"""Job matching, skill gap analysis, learning roadmap, and history endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.database import (
    delete_match_analysis,
    get_match_analysis,
    get_resume,
    list_match_history,
    save_match_analysis,
)
from app.dependencies import AIRequestOverrides, get_ai_overrides
from app.models.schemas import (
    MatchAnalysisResult,
    MatchAnalyzeRequest,
    MatchHistorySummary,
)
from app.services.advisor import generate_learning_and_resume_advice
from app.services.ai_client import is_ai_available
from app.services.document_loader import DocumentExtractionError, extract_text_from_bytes
from app.services.jd_parser import parse_job_description
from app.services.matcher import analyze_skill_gap, compute_match_scores

router = APIRouter(prefix="/api/match", tags=["matching"])


@router.post("/extract-jd-file")
async def extract_jd_from_file(file: UploadFile = File(...)) -> dict[str, str]:
    """Extract plain text from an uploaded job description PDF, DOCX, or TXT file."""
    content = await file.read()
    try:
        text = extract_text_from_bytes(file.filename or "job_description.txt", content)
    except DocumentExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"filename": file.filename or "job_description.txt", "text": text}


@router.post("/analyze", response_model=MatchAnalysisResult)
def analyze_resume_vs_job(
    payload: MatchAnalyzeRequest,
    ai_overrides: AIRequestOverrides = Depends(get_ai_overrides),
) -> MatchAnalysisResult:
    """Match a parsed resume against a job description and generate full analytics."""
    resume = get_resume(payload.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Parsed resume not found. Please upload or parse a resume first.")

    engine_mode = payload.engine_mode or "auto"
    ai_cfg = ai_overrides.to_config(engine_mode)
    parsed_jd = parse_job_description(
        raw_text=payload.job_description,
        title_override=payload.job_title_override,
        company_override=payload.company_override,
        ai_config=ai_cfg,
    )

    skill_gap = analyze_skill_gap(resume, parsed_jd)
    scores, used_mode = compute_match_scores(
        resume=resume,
        jd=parsed_jd,
        skill_gap=skill_gap,
        ai_config=ai_cfg,
    )
    roadmap, tips = generate_learning_and_resume_advice(
        resume=resume,
        jd=parsed_jd,
        skill_gap=skill_gap,
        ai_config=ai_cfg,
    )

    ai_used = used_mode != "local_nlp" or parsed_jd.parser_mode != "local_nlp"
    if ai_used:
        effective_mode = "gemini" if ai_cfg.provider == "gemini" else "ai"
        model_used = ai_cfg.model_label if is_ai_available(ai_cfg) else None
    else:
        effective_mode = "local_nlp"
        model_used = None

    result = MatchAnalysisResult(
        id=str(uuid.uuid4()),
        resume_id=resume.id,
        candidate_name=resume.contact.name,
        job_title=parsed_jd.title,
        company=parsed_jd.company,
        parsed_jd=parsed_jd,
        scores=scores,
        skill_gap=skill_gap,
        learning_roadmap=roadmap,
        resume_tips=tips,
        engine_mode=effective_mode,
        model_used=model_used,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    save_match_analysis(result)
    return result


@router.get("/history", response_model=list[MatchHistorySummary])
def get_match_history() -> list[MatchHistorySummary]:
    """Retrieve stored match analysis summaries sorted newest first."""
    return list_match_history()


@router.get("/history/{match_id}", response_model=MatchAnalysisResult)
def get_match_detail(match_id: str) -> MatchAnalysisResult:
    """Retrieve full details for a previous match analysis."""
    result = get_match_analysis(match_id)
    if not result:
        raise HTTPException(status_code=404, detail="Match analysis not found.")
    return result


@router.delete("/history/{match_id}")
def remove_match_analysis(match_id: str) -> dict[str, bool]:
    """Delete a saved match analysis."""
    deleted = delete_match_analysis(match_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Match analysis not found.")
    return {"deleted": True}
