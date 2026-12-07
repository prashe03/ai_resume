"""Resume upload, parsing, retrieval, and standalone AI suggestion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.database import (
    get_resume,
    get_resume_suggestions,
    list_resumes,
    save_resume,
    save_resume_suggestions,
)
from app.dependencies import AIRequestOverrides, get_ai_overrides
from app.models.schemas import (
    ParsedResume,
    ResumeSuggestionReport,
    ResumeSuggestionsRequest,
    ResumeTextRequest,
)
from app.services.document_loader import DocumentExtractionError, extract_text_from_bytes
from app.services.resume_advisor import generate_resume_suggestions
from app.services.resume_parser import parse_resume

router = APIRouter(prefix="/api", tags=["resumes"])


@router.post("/resumes/parse", response_model=ParsedResume)
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    engine_mode: str = Form("auto"),
    ai_overrides: AIRequestOverrides = Depends(get_ai_overrides),
) -> ParsedResume:
    """Upload a PDF, DOCX, or TXT resume and extract structured candidate data."""
    content = await file.read()
    try:
        raw_text = extract_text_from_bytes(file.filename or "resume.txt", content)
    except DocumentExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    parsed = parse_resume(
        raw_text=raw_text,
        filename=file.filename or "resume.txt",
        ai_config=ai_overrides.to_config(engine_mode),
    )
    save_resume(parsed)
    return parsed


@router.post("/resumes/parse-text", response_model=ParsedResume)
def parse_resume_text(
    payload: ResumeTextRequest,
    ai_overrides: AIRequestOverrides = Depends(get_ai_overrides),
) -> ParsedResume:
    """Parse pasted resume text into structured candidate data."""
    parsed = parse_resume(
        raw_text=payload.raw_text,
        filename=payload.filename,
        ai_config=ai_overrides.to_config(payload.engine_mode or "auto"),
    )
    save_resume(parsed)
    return parsed


@router.get("/resumes", response_model=list[ParsedResume])
def get_recent_resumes() -> list[ParsedResume]:
    """List recently parsed resumes."""
    return list_resumes()


@router.get("/resumes/{resume_id}", response_model=ParsedResume)
def fetch_resume(resume_id: str) -> ParsedResume:
    """Fetch a parsed resume by ID."""
    resume = get_resume(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


@router.post("/resumes/{resume_id}/suggestions", response_model=ResumeSuggestionReport)
def create_or_get_resume_suggestions(
    resume_id: str,
    payload: ResumeSuggestionsRequest = ResumeSuggestionsRequest(),
    ai_overrides: AIRequestOverrides = Depends(get_ai_overrides),
) -> ResumeSuggestionReport:
    """Generate (or return cached) standalone AI resume critique and rewrite suggestions."""
    resume = get_resume(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    if not payload.regenerate and not (payload.target_role_hint and payload.target_role_hint.strip()):
        cached = get_resume_suggestions(resume_id)
        if cached is not None:
            return cached

    ai_cfg = ai_overrides.to_config(payload.engine_mode or "auto")
    report = generate_resume_suggestions(
        resume=resume,
        target_role_hint=payload.target_role_hint,
        ai_config=ai_cfg,
    )
    save_resume_suggestions(report)
    return report


@router.get("/resumes/{resume_id}/suggestions", response_model=ResumeSuggestionReport)
def fetch_resume_suggestions(resume_id: str) -> ResumeSuggestionReport:
    """Fetch previously generated resume suggestions for a parsed resume."""
    cached = get_resume_suggestions(resume_id)
    if not cached:
        raise HTTPException(status_code=404, detail="Resume suggestions not generated yet.")
    return cached
