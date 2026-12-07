"""Job description parser supporting Gemini structured output and deterministic local NLP fallback."""

from __future__ import annotations

import re
from typing import Optional

from pydantic import BaseModel, Field

from app.models.schemas import ParsedJobDescription
from app.services.ai_client import (
    AIConfig,
    generate_structured_json,
    is_ai_available,
    resolve_ai_config,
)
from app.services.skill_taxonomy import deduplicate_skills, extract_skills_from_text


class _AIJobPayload(BaseModel):
    title: str = "Target Role"
    company: str = "Target Company"
    seniority_level: str = "Mid-Level"
    min_experience_years: Optional[float] = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    domain_keywords: list[str] = Field(default_factory=list)
    summary: str = ""


def parse_job_description(
    raw_text: str,
    title_override: Optional[str] = None,
    company_override: Optional[str] = None,
    engine_mode: str = "auto",
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> ParsedJobDescription:
    """Parse a raw job description into structured requirements and skill lists."""
    cfg = ai_config or resolve_ai_config(
        engine_mode=engine_mode, api_key_override=api_key_override
    )
    if is_ai_available(cfg):
        ai_payload = _parse_with_ai(raw_text, cfg)
        if ai_payload is not None:
            req = deduplicate_skills(ai_payload.required_skills)
            pref = [s for s in deduplicate_skills(ai_payload.preferred_skills) if s not in req]
            # Ensure taxonomy skills mentioned in JD text are not missed
            all_found = extract_skills_from_text(raw_text)
            for skill in all_found:
                if skill not in req and skill not in pref:
                    req.append(skill)

            return ParsedJobDescription(
                title=title_override or ai_payload.title or "Target Role",
                company=company_override or ai_payload.company or "Target Company",
                seniority_level=ai_payload.seniority_level,
                min_experience_years=ai_payload.min_experience_years,
                required_skills=req,
                preferred_skills=pref,
                responsibilities=ai_payload.responsibilities[:8],
                education_requirements=ai_payload.education_requirements,
                domain_keywords=ai_payload.domain_keywords[:10],
                summary=ai_payload.summary,
                raw_text=raw_text,
                parser_mode="gemini" if cfg.provider == "gemini" else "ai",
                model_used=cfg.model_label,
            )

    return _parse_locally(raw_text, title_override, company_override)


def _parse_with_ai(
    raw_text: str, ai_config: AIConfig
) -> Optional[_AIJobPayload]:
    prompt = (
        "You are an expert technical recruiter. Extract structured requirements from the job "
        "description below. Separate must-have/required skills from nice-to-have/preferred skills, "
        "identify minimum years of experience if stated, and summarize core responsibilities.\n\n"
        f"JOB DESCRIPTION:\n{raw_text[:15000]}"
    )
    return generate_structured_json(prompt, _AIJobPayload, ai_config=ai_config)


def _parse_locally(
    raw_text: str,
    title_override: Optional[str],
    company_override: Optional[str],
) -> ParsedJobDescription:
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    title = title_override or _infer_title(lines)
    company = company_override or _infer_company(raw_text)
    min_years = _extract_min_years(raw_text)
    seniority = _infer_jd_seniority(raw_text, min_years)

    req_section, pref_section, resp_section = _segment_jd_sections(lines)
    pref_skills = deduplicate_skills(extract_skills_from_text("\n".join(pref_section)))

    req_source = "\n".join(req_section) if req_section else raw_text
    all_skills = extract_skills_from_text(raw_text)
    req_skills = deduplicate_skills(extract_skills_from_text(req_source))
    for skill in all_skills:
        if skill not in req_skills and skill not in pref_skills:
            req_skills.append(skill)
    pref_skills = [s for s in pref_skills if s not in req_skills]

    responsibilities = [
        l.lstrip("-•* ").strip()
        for l in resp_section
        if len(l.lstrip("-•* ").strip()) > 15
    ][:8]

    edu_reqs = _extract_education_requirements(raw_text)
    summary = " ".join(lines[:3])[:280]

    return ParsedJobDescription(
        title=title,
        company=company,
        seniority_level=seniority,
        min_experience_years=min_years,
        required_skills=req_skills,
        preferred_skills=pref_skills,
        responsibilities=responsibilities,
        education_requirements=edu_reqs,
        domain_keywords=all_skills[:8],
        summary=summary,
        raw_text=raw_text,
        parser_mode="local_nlp",
    )


def _infer_title(lines: list[str]) -> str:
    for line in lines[:5]:
        cleaned = re.sub(r"^(job\s*title|role|position)\s*:\s*", "", line, flags=re.I).strip()
        if 3 <= len(cleaned) <= 75 and not cleaned.lower().startswith(("about", "we are", "overview")):
            return cleaned
    return "Target Role"


def _infer_company(raw_text: str) -> str:
    match = re.search(r"(?:company|organization|employer)\s*:\s*([^\n,|]+)", raw_text, re.I)
    if match:
        return match.group(1).strip()
    at_match = re.search(r"\b(?:join|at)\s+([A-Z][A-Za-z0-9&.\- ]{2,30})(?:\s+as\b|,|\.)", raw_text)
    if at_match:
        return at_match.group(1).strip()
    return "Target Company"


def _extract_min_years(raw_text: str) -> Optional[float]:
    matches = re.findall(r"(\d+)\+?\s*(?:-\s*\d+\s*)?years?\s+(?:of\s+)?(?:experience|exp)?", raw_text, re.I)
    if matches:
        return float(min(int(m) for m in matches))
    return None


def _infer_jd_seniority(raw_text: str, min_years: Optional[float]) -> str:
    lowered = raw_text.lower()
    if "staff" in lowered or "principal" in lowered or (min_years is not None and min_years >= 8):
        return "Staff / Principal"
    if "senior" in lowered or "lead" in lowered or (min_years is not None and min_years >= 5):
        return "Senior"
    if "junior" in lowered or "entry" in lowered or "intern" in lowered:
        return "Entry / Junior"
    return "Mid-Level"


def _segment_jd_sections(lines: list[str]) -> tuple[list[str], list[str], list[str]]:
    req: list[str] = []
    pref: list[str] = []
    resp: list[str] = []
    bucket = "general"

    for line in lines:
        low = line.lower().rstrip(":")
        if any(k in low for k in ("preferred", "nice to have", "nice-to-have", "bonus", "plus")) and len(low) < 55:
            bucket = "pref"
            continue
        if any(k in low for k in ("requirement", "qualification", "must have", "what you bring", "skills")) and len(low) < 55:
            bucket = "req"
            continue
        if any(k in low for k in ("responsibilit", "what you'll do", "what you will do", "role overview")) and len(low) < 55:
            bucket = "resp"
            continue

        if bucket == "pref":
            pref.append(line)
        elif bucket == "req":
            req.append(line)
        elif bucket == "resp":
            resp.append(line)
    return req, pref, resp


def _extract_education_requirements(raw_text: str) -> list[str]:
    found: list[str] = []
    for label, pattern in (
        ("Bachelor's degree", r"\b(?:bachelor|b\.?s\.?|b\.?tech|undergraduate)\b"),
        ("Master's degree", r"\b(?:master|m\.?s\.?|m\.?tech|mba)\b"),
        ("PhD", r"\b(?:ph\.?d|doctorate)\b"),
    ):
        if re.search(pattern, raw_text, re.I):
            found.append(label)
    return found
