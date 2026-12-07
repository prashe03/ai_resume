"""Resume parser supporting Gemini structured extraction and deterministic local NLP fallback."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field

from app.models.schemas import (
    ContactInfo,
    EducationItem,
    ExperienceItem,
    ParsedResume,
    ProjectItem,
)
from app.services.ai_client import (
    AIConfig,
    generate_structured_json,
    is_ai_available,
    resolve_ai_config,
)
from app.services.skill_taxonomy import (
    categorize_skills,
    deduplicate_skills,
    extract_skills_from_text,
)


class _AIResumePayload(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    headline: str = ""
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    total_experience_years: float = 0.0
    seniority_level: str = "Mid-Level"


_SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "profile", "about", "about me", "objective"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack"),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "career history",
    ),
    "education": ("education", "academic background", "qualifications"),
    "projects": ("projects", "key projects", "selected projects", "personal projects"),
    "certifications": ("certifications", "certificates", "licenses & certifications"),
    "languages": ("languages", "spoken languages"),
}


def parse_resume(
    raw_text: str,
    filename: str = "resume.txt",
    engine_mode: str = "auto",
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> ParsedResume:
    """Parse raw resume text into a structured ParsedResume model."""
    resume_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    cfg = ai_config or resolve_ai_config(
        engine_mode=engine_mode, api_key_override=api_key_override
    )

    if is_ai_available(cfg):
        ai_payload = _parse_with_ai(raw_text, cfg)
        if ai_payload is not None:
            merged_skills = deduplicate_skills(
                [*ai_payload.skills, *extract_skills_from_text(raw_text)]
            )
            return ParsedResume(
                id=resume_id,
                filename=filename,
                raw_text=raw_text,
                contact=ai_payload.contact,
                headline=ai_payload.headline or _infer_headline(ai_payload.experience),
                summary=ai_payload.summary,
                skills=merged_skills,
                categorized_skills=categorize_skills(merged_skills),
                experience=ai_payload.experience,
                education=ai_payload.education,
                projects=ai_payload.projects,
                certifications=ai_payload.certifications,
                languages=ai_payload.languages,
                total_experience_years=round(ai_payload.total_experience_years, 1),
                seniority_level=ai_payload.seniority_level
                or _infer_seniority(ai_payload.total_experience_years, raw_text),
                parser_mode="gemini" if cfg.provider == "gemini" else "ai",
                model_used=cfg.model_label,
                created_at=created_at,
            )

    return _parse_locally(raw_text, filename, resume_id, created_at)


def _parse_with_ai(
    raw_text: str, ai_config: AIConfig
) -> Optional[_AIResumePayload]:
    prompt = (
        "You are an expert ATS resume parser. Extract all structured candidate information "
        "faithfully from the resume text below without inventing facts. Normalize dates, estimate "
        "experience years per role and total_experience_years accurately, and list all technical "
        "and soft skills.\n\n"
        f"RESUME TEXT:\n{raw_text[:18000]}"
    )
    return generate_structured_json(prompt, _AIResumePayload, ai_config=ai_config)


def _parse_locally(
    raw_text: str, filename: str, resume_id: str, created_at: str
) -> ParsedResume:
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    sections = _split_sections(lines)

    contact = _extract_contact(raw_text, lines)
    skills = _extract_skills(raw_text, sections.get("skills", []))
    experience = _extract_experience(sections.get("experience", []))
    education = _extract_education(sections.get("education", []))
    projects = _extract_projects(sections.get("projects", []))
    certifications = _clean_bullets(sections.get("certifications", []))
    languages = _extract_spoken_languages(sections.get("languages", []))

    summary_lines = sections.get("summary", [])
    summary = " ".join(summary_lines[:5]).strip()
    if not summary and experience:
        summary = f"{experience[0].title} with hands-on experience across {', '.join(skills[:5])}."

    total_years = _estimate_total_years(raw_text, experience)
    seniority = _infer_seniority(total_years, raw_text)
    headline = _infer_headline(experience) or f"{seniority} Specialist"

    return ParsedResume(
        id=resume_id,
        filename=filename,
        raw_text=raw_text,
        contact=contact,
        headline=headline,
        summary=summary,
        skills=skills,
        categorized_skills=categorize_skills(skills),
        experience=experience,
        education=education,
        projects=projects,
        certifications=certifications,
        languages=languages or ["English"],
        total_experience_years=total_years,
        seniority_level=seniority,
        parser_mode="local_nlp",
        created_at=created_at,
    )


def _split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"

    for line in lines:
        normalized_heading = re.sub(r"[:\-_•|]+$", "", line).strip().lower()
        matched_section = None
        if len(normalized_heading) <= 40:
            for key, aliases in _SECTION_ALIASES.items():
                if normalized_heading in aliases:
                    matched_section = key
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return sections


def _extract_contact(raw_text: str, lines: list[str]) -> ContactInfo:
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", raw_text)
    phone_match = re.search(r"(\+?\d[\d\s().-]{7,}\d)", raw_text)
    linkedin_match = re.search(r"(https?://)?(www\.)?linkedin\.com/in/[\w-]+", raw_text, re.I)
    github_match = re.search(r"(https?://)?(www\.)?github\.com/[\w-]+", raw_text, re.I)

    name = "Unknown Candidate"
    for line in lines[:5]:
        if "@" in line or "http" in line.lower() or re.search(r"\d{4,}", line):
            continue
        words = line.split()
        if 1 <= len(words) <= 5 and all(re.match(r"^[A-Za-z.'-]+$", w) for w in words):
            name = line
            break

    location = None
    for header_line in lines[:6]:
        loc_match = re.search(
            r"\b([A-Z][a-zA-Z ]{1,25},[ ]*(?:[A-Z]{2}|USA|US|UK|India|Canada|Germany|Remote))\b",
            header_line,
        )
        if loc_match:
            location = loc_match.group(1).strip()
            break

    return ContactInfo(
        name=name,
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(1).strip() if phone_match else None,
        location=location,
        linkedin=linkedin_match.group(0) if linkedin_match else None,
        github=github_match.group(0) if github_match else None,
    )


def _extract_skills(raw_text: str, skill_lines: list[str]) -> list[str]:
    extracted = extract_skills_from_text(raw_text)
    extra_tokens: list[str] = []
    for line in skill_lines:
        cleaned = re.sub(r"^[^:]+:\s*", "", line)
        for token in re.split(r"[,|•;]+", cleaned):
            token = token.strip(" .-*")
            if 2 <= len(token) <= 32 and not re.search(r"\d{4}", token):
                extra_tokens.append(token)
    return deduplicate_skills([*extracted, *extra_tokens])


def _extract_experience(lines: list[str]) -> list[ExperienceItem]:
    if not lines:
        return []

    date_pattern = re.compile(
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{4})\s*[-–—to]+\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{4}|Present|Current)",
        re.I,
    )
    items: list[ExperienceItem] = []
    current: ExperienceItem | None = None

    for line in lines:
        date_match = date_pattern.search(line)
        is_bullet = line.startswith(("-", "•", "*", "▪"))
        if date_match and not is_bullet:
            if current:
                items.append(current)
            header_part = date_pattern.sub("", line).strip(" |,-–—")
            title, company = _split_title_company(header_part)
            start_str, end_str = date_match.group(1), date_match.group(2)
            years = _compute_year_span(start_str, end_str)
            current = ExperienceItem(
                title=title or "Software Role",
                company=company or "Organization",
                start_date=start_str,
                end_date=end_str,
                duration_text=date_match.group(0),
                years=years,
            )
        elif not is_bullet and current is None and len(line) < 80:
            title, company = _split_title_company(line)
            current = ExperienceItem(title=title, company=company or "Organization")
        elif current is not None:
            bullet = line.lstrip("-•*▪ ").strip()
            if bullet:
                current.highlights.append(bullet)
                current.technologies = deduplicate_skills(
                    [*current.technologies, *extract_skills_from_text(bullet)]
                )

    if current:
        items.append(current)
    return items


def _split_title_company(header: str) -> tuple[str, str]:
    for sep in (" at ", " @ ", " | ", " — ", " - ", ", "):
        if sep in header:
            parts = [p.strip() for p in header.split(sep, 1)]
            return parts[0], parts[1]
    return header.strip(), ""


def _compute_year_span(start_str: str, end_str: str) -> float:
    start_year = _extract_year(start_str)
    end_year = datetime.now().year if re.search(r"present|current", end_str, re.I) else _extract_year(end_str)
    if start_year and end_year and end_year >= start_year:
        return round(max(0.5, float(end_year - start_year)), 1)
    return 1.0


def _extract_year(token: str) -> Optional[int]:
    m = re.search(r"(19|20)\d{2}", token)
    return int(m.group(0)) if m else None


def _extract_education(lines: list[str]) -> list[EducationItem]:
    items: list[EducationItem] = []
    degree_re = re.compile(
        r"\b(B\.?S\.?|B\.?Tech|B\.?E\.?|M\.?S\.?|M\.?Tech|M\.?B\.?A\.?|Ph\.?D\.?|Bachelor|Master|Associate)[^|\n]*",
        re.I,
    )
    for line in lines:
        year_match = re.search(r"(19|20)\d{2}", line)
        gpa_match = re.search(r"GPA[:\s]*(\d\.\d+(?:/\d\.\d+)?)", line, re.I)
        deg_match = degree_re.search(line)
        if deg_match or "university" in line.lower() or "college" in line.lower() or "institute" in line.lower():
            parts = [p.strip() for p in re.split(r"[|,-]", line) if p.strip()]
            degree = deg_match.group(0).strip() if deg_match else parts[0]
            institution = next(
                (p for p in parts if any(k in p.lower() for k in ("university", "college", "institute", "school"))),
                parts[1] if len(parts) > 1 else "University",
            )
            items.append(
                EducationItem(
                    degree=degree,
                    institution=institution,
                    graduation_year=year_match.group(0) if year_match else None,
                    gpa=gpa_match.group(1) if gpa_match else None,
                )
            )
    return items


def _extract_projects(lines: list[str]) -> list[ProjectItem]:
    projects: list[ProjectItem] = []
    current: ProjectItem | None = None
    for line in lines:
        is_bullet = line.startswith(("-", "•", "*"))
        if not is_bullet and len(line) <= 85:
            if current:
                projects.append(current)
            name = line.split(":", 1)[0].strip()
            desc = line.split(":", 1)[1].strip() if ":" in line else ""
            current = ProjectItem(
                name=name,
                description=desc,
                technologies=extract_skills_from_text(line),
            )
        elif current:
            clean = line.lstrip("-•* ").strip()
            current.description = f"{current.description} {clean}".strip()
            current.technologies = deduplicate_skills(
                [*current.technologies, *extract_skills_from_text(clean)]
            )
    if current:
        projects.append(current)
    return projects


def _clean_bullets(lines: list[str]) -> list[str]:
    return [line.lstrip("-•* ").strip() for line in lines if line.lstrip("-•* ").strip()]


def _extract_spoken_languages(lines: list[str]) -> list[str]:
    joined = ", ".join(lines)
    return [tok.strip() for tok in re.split(r"[,|•]+", joined) if tok.strip()][:6]


def _estimate_total_years(raw_text: str, experience: list[ExperienceItem]) -> float:
    explicit = re.search(r"(\d+(?:\.\d+)?)\+?\s+years?\s+(?:of\s+)?experience", raw_text, re.I)
    if explicit:
        return round(float(explicit.group(1)), 1)
    if experience:
        return round(sum(item.years for item in experience), 1)
    return 1.0


def _infer_seniority(years: float, raw_text: str) -> str:
    lowered = raw_text.lower()
    if years >= 8 or any(k in lowered for k in ("staff ", "principal ", "director", "vp of")):
        return "Staff / Principal"
    if years >= 5 or "senior " in lowered or "lead " in lowered:
        return "Senior"
    if years >= 2:
        return "Mid-Level"
    return "Entry / Junior"


def _infer_headline(experience: list[ExperienceItem]) -> str:
    if experience:
        return experience[0].title
    return ""
