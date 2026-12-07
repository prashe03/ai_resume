"""Standalone AI & Local NLP Resume Review, Rewrite Suggestions, and Role Recommender."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.models.schemas import (
    BulletRewriteSuggestion,
    ParsedResume,
    ResumeSectionFeedback,
    ResumeSuggestionReport,
    SuggestedTargetRole,
)
from app.services.ai_client import (
    AIConfig,
    generate_structured_json,
    is_ai_available,
    resolve_ai_config,
)

_STRONG_ACTION_VERBS = (
    "architected",
    "accelerated",
    "automated",
    "built",
    "created",
    "cut",
    "delivered",
    "designed",
    "developed",
    "drove",
    "engineered",
    "established",
    "improved",
    "increased",
    "launched",
    "led",
    "migrated",
    "optimized",
    "orchestrated",
    "reduced",
    "scaled",
    "shipped",
    "spearheaded",
    "streamlined",
)

_METRIC_RE = re.compile(r"(\d+%|\$\d+|\d+\+|\b\d+(?:\.\d+)?x\b|\b\d{2,}\b)", re.IGNORECASE)


class _AIResumeSuggestionPayload(BaseModel):
    overall_ats_score: float = Field(default=76.0, ge=0, le=100)
    overall_grade: Literal["Excellent", "Strong", "Good", "Needs Work"] = "Good"
    executive_summary: str = ""
    top_strengths: list[str] = Field(default_factory=list)
    critical_improvements: list[str] = Field(default_factory=list)
    suggested_headline: str = ""
    suggested_summary: str = ""
    section_feedback: list[ResumeSectionFeedback] = Field(default_factory=list)
    bullet_rewrites: list[BulletRewriteSuggestion] = Field(default_factory=list)
    missing_resume_sections: list[str] = Field(default_factory=list)
    skills_to_highlight_or_add: list[str] = Field(default_factory=list)
    suggested_target_roles: list[SuggestedTargetRole] = Field(default_factory=list)


def generate_resume_suggestions(
    resume: ParsedResume,
    target_role_hint: Optional[str] = None,
    engine_mode: str = "auto",
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> ResumeSuggestionReport:
    """Generate standalone ATS review, rewrite suggestions, and role ideas for a resume."""
    created_at = datetime.now(timezone.utc).isoformat()
    cfg = ai_config or resolve_ai_config(
        engine_mode=engine_mode, api_key_override=api_key_override
    )

    if is_ai_available(cfg):
        ai_payload = _generate_with_ai(resume, target_role_hint, cfg)
        if ai_payload is not None and ai_payload.executive_summary:
            return ResumeSuggestionReport(
                resume_id=resume.id,
                candidate_name=resume.contact.name,
                overall_ats_score=round(max(0.0, min(100.0, ai_payload.overall_ats_score)), 1),
                overall_grade=ai_payload.overall_grade,
                executive_summary=ai_payload.executive_summary,
                top_strengths=ai_payload.top_strengths[:6],
                critical_improvements=ai_payload.critical_improvements[:6],
                suggested_headline=ai_payload.suggested_headline or resume.headline,
                suggested_summary=ai_payload.suggested_summary or resume.summary,
                section_feedback=ai_payload.section_feedback,
                bullet_rewrites=ai_payload.bullet_rewrites,
                missing_resume_sections=ai_payload.missing_resume_sections,
                skills_to_highlight_or_add=ai_payload.skills_to_highlight_or_add,
                suggested_target_roles=ai_payload.suggested_target_roles[:4],
                engine_mode="gemini" if cfg.provider == "gemini" else "ai",
                model_used=cfg.model_label,
                created_at=created_at,
            )

    return _build_local_suggestions(resume, target_role_hint, created_at)


def _generate_with_ai(
    resume: ParsedResume,
    target_role_hint: Optional[str],
    ai_config: AIConfig,
) -> Optional[_AIResumeSuggestionPayload]:
    exp_lines = "\n".join(
        f"- {e.title} at {e.company} ({e.duration_text or f'{e.years} yrs'}): "
        f"{' | '.join(e.highlights)}"
        for e in resume.experience
    )
    role_focus = (
        f"TARGET ROLE FOCUS: {target_role_hint.strip()}\n"
        if target_role_hint and target_role_hint.strip()
        else "TARGET ROLE FOCUS: General software/technical market fit based on resume.\n"
    )
    prompt = (
        "You are an elite technical recruiter, ATS optimization specialist, and executive resume coach.\n"
        "Audit the candidate's resume below and return concrete, honest, actionable suggestions.\n"
        "Rules:\n"
        "- NEVER invent jobs, companies, degrees, metrics, or skills the candidate did not demonstrate.\n"
        "- If a bullet lacks numbers, suggest a sharper rewrite using realistic phrasing or clear [X%] placeholders.\n"
        "- Give `overall_ats_score` (0-100) and `overall_grade` ('Excellent', 'Strong', 'Good', or 'Needs Work').\n"
        "- Provide `section_feedback` for Summary, Experience, Skills, Projects, Education, and Contact & ATS.\n"
        "- Provide 3-6 concrete `bullet_rewrites` with `original_bullet`, `suggested_bullet`, `reason`, and `impact_tag`.\n"
        "- Recommend 3-4 `suggested_target_roles` that fit the candidate's actual background.\n\n"
        f"{role_focus}"
        f"CANDIDATE: {resume.contact.name} | {resume.seniority_level} | {resume.total_experience_years} yrs exp\n"
        f"CONTACT: email={resume.contact.email}, phone={resume.contact.phone}, "
        f"linkedin={resume.contact.linkedin}, github={resume.contact.github}\n"
        f"HEADLINE: {resume.headline}\n"
        f"SUMMARY: {resume.summary}\n"
        f"SKILLS: {', '.join(resume.skills)}\n"
        f"EXPERIENCE:\n{exp_lines or 'None extracted'}\n"
        f"PROJECTS: {', '.join(f'{p.name}: {p.description}' for p in resume.projects) or 'None'}\n"
        f"EDUCATION: {', '.join(f'{ed.degree} @ {ed.institution}' for ed in resume.education) or 'None'}\n"
        f"CERTIFICATIONS: {', '.join(resume.certifications) or 'None'}\n"
        f"RAW RESUME EXCERPT:\n{resume.raw_text[:8000]}"
    )
    return generate_structured_json(prompt, _AIResumeSuggestionPayload, ai_config=ai_config)


def _build_local_suggestions(
    resume: ParsedResume,
    target_role_hint: Optional[str],
    created_at: str,
) -> ResumeSuggestionReport:
    """Deterministic ATS & quality audit when no external AI key/model is configured."""
    score = 45.0
    strengths: list[str] = []
    improvements: list[str] = []
    missing_sections: list[str] = []
    section_feedback: list[ResumeSectionFeedback] = []

    # 1. Contact & Links check
    has_email = bool(resume.contact.email)
    has_links = bool(resume.contact.linkedin or resume.contact.github or resume.contact.portfolio)
    if has_email:
        score += 8.0
    else:
        missing_sections.append("Professional Email Address")
        improvements.append("Add a clickable professional email address in the header.")
    if has_links:
        score += 7.0
        strengths.append("Includes external profile links (LinkedIn / GitHub) for recruiter verification.")
    else:
        improvements.append("Add LinkedIn and GitHub/Portfolio links to strengthen technical credibility.")

    section_feedback.append(
        ResumeSectionFeedback(
            section="Contact & ATS Header",
            status="Strong" if (has_email and has_links) else "Needs Polish",
            feedback=(
                "Header includes essential contact details and external links."
                if (has_email and has_links)
                else "Header is missing key recruiter touchpoints."
            ),
            action_items=[
                *([] if has_email else ["Include a clean, professional email address."]),
                *([] if has_links else ["Add clickable LinkedIn and GitHub/Portfolio URLs."]),
            ],
        )
    )

    # 2. Summary check
    summary_words = len((resume.summary or "").split())
    if summary_words >= 20:
        score += 10.0
        strengths.append("Clear professional summary establishes role positioning right at the top.")
        summary_status: Literal["Strong", "Needs Polish", "Missing"] = "Strong"
        summary_fb = "Summary provides solid context; tailor keywords to your primary target role."
    elif summary_words > 0:
        score += 5.0
        improvements.append("Expand your professional summary to 2-3 crisp lines with years of experience and top stack.")
        summary_status = "Needs Polish"
        summary_fb = "Summary is brief and could highlight measurable scope and core domain strengths."
    else:
        missing_sections.append("Professional Summary")
        improvements.append("Add a 2-3 sentence Professional Summary highlighting seniority, core stack, and impact.")
        summary_status = "Missing"
        summary_fb = "No summary detected; recruiters spend ~7 seconds scanning the top third of a resume."

    section_feedback.append(
        ResumeSectionFeedback(
            section="Professional Summary",
            status=summary_status,
            feedback=summary_fb,
            action_items=[
                "Lead with role title + years of experience + 3-4 flagship technologies.",
                "Include one standout outcome (scale, latency, revenue, or user reach).",
            ],
        )
    )

    # 3. Experience & Bullets audit
    all_bullets = [
        (exp.title, exp.company, b)
        for exp in resume.experience
        for b in exp.highlights
        if b.strip()
    ]
    quantified_count = sum(1 for _, _, b in all_bullets if _METRIC_RE.search(b))
    action_count = sum(
        1 for _, _, b in all_bullets if b.strip().lower().startswith(_STRONG_ACTION_VERBS)
    )

    if resume.experience:
        score += 12.0
        if quantified_count >= max(2, len(all_bullets) // 2):
            score += 8.0
            strengths.append(f"{quantified_count} experience bullet(s) include concrete numbers or metrics.")
        else:
            improvements.append(
                "Quantify more experience bullets with metrics (%, latency reduction, user scale, or time saved)."
            )
        exp_status: Literal["Strong", "Needs Polish", "Missing"] = (
            "Strong" if quantified_count >= 2 and action_count >= 2 else "Needs Polish"
        )
        exp_fb = (
            f"Found {len(resume.experience)} role(s) and {len(all_bullets)} bullet(s); "
            f"{quantified_count} include quantified metrics and {action_count} open with strong action verbs."
        )
    else:
        missing_sections.append("Work Experience")
        improvements.append("Add structured Work Experience entries with action-oriented impact bullets.")
        exp_status = "Missing"
        exp_fb = "No structured work experience roles were detected."

    section_feedback.append(
        ResumeSectionFeedback(
            section="Work Experience & Impact",
            status=exp_status,
            feedback=exp_fb,
            action_items=[
                "Open every bullet with a strong past-tense verb (Architected, Reduced, Shipped).",
                "Follow the XYZ formula: Accomplished [X] as measured by [Y], by doing [Z].",
            ],
        )
    )

    # 4. Skills & Projects & Education
    if len(resume.skills) >= 8:
        score += 6.0
        strengths.append(f"Strong technical keyword breadth ({len(resume.skills)} skills indexed for ATS).")
        skills_status: Literal["Strong", "Needs Polish", "Missing"] = "Strong"
        skills_fb = "Skills section covers multiple technical categories well."
    else:
        improvements.append("Expand and group technical skills into Languages, Frameworks, Cloud, and Databases.")
        skills_status = "Needs Polish" if resume.skills else "Missing"
        skills_fb = "Limited skill keywords detected; group tools clearly so ATS parsers catch every match."

    section_feedback.append(
        ResumeSectionFeedback(
            section="Skills & Taxonomy",
            status=skills_status,
            feedback=skills_fb,
            action_items=[
                "Group skills by category (Languages, Frameworks, Cloud/DevOps, Databases).",
                "Ensure every skill listed in your header also appears in a work/project bullet.",
            ],
        )
    )

    if resume.projects:
        score += 2.0
    else:
        missing_sections.append("Key Projects")
        improvements.append("Add 1-2 technical projects with live links and measurable outcomes.")

    if resume.education:
        score += 2.0
    else:
        missing_sections.append("Education")

    section_feedback.append(
        ResumeSectionFeedback(
            section="Projects & Education",
            status="Strong" if (resume.projects and resume.education) else "Needs Polish",
            feedback=(
                "Both Projects and Education sections are present."
                if (resume.projects and resume.education)
                else "Consider adding dedicated Projects or Education details for completeness."
            ),
            action_items=[
                "For each project, highlight the architecture, stack, and problem solved.",
            ],
        )
    )

    final_score = round(min(96.0, max(35.0, score)), 1)
    if final_score >= 85:
        grade: Literal["Excellent", "Strong", "Good", "Needs Work"] = "Excellent"
    elif final_score >= 72:
        grade = "Strong"
    elif final_score >= 58:
        grade = "Good"
    else:
        grade = "Needs Work"

    bullet_rewrites = _build_local_bullet_rewrites(all_bullets, resume.skills)
    suggested_headline = _build_suggested_headline(resume, target_role_hint)
    suggested_summary = _build_suggested_summary(resume, target_role_hint)
    target_roles = _infer_target_roles(resume, target_role_hint)
    skills_to_highlight = _suggest_complementary_skills(resume)

    exec_summary = (
        f"Your resume scores {final_score:.0f}/100 ({grade}) on ATS structure and impact clarity. "
        f"You showcase {len(resume.skills)} recognizable skills across {resume.total_experience_years:g} years "
        f"of experience. Focusing on quantified outcomes and concise role framing will maximize recruiter callbacks."
    )

    return ResumeSuggestionReport(
        resume_id=resume.id,
        candidate_name=resume.contact.name,
        overall_ats_score=final_score,
        overall_grade=grade,
        executive_summary=exec_summary,
        top_strengths=strengths or ["Clean readable structure compatible with standard ATS parsers."],
        critical_improvements=improvements or ["Tailor your top 3 bullets to each specific job description."],
        suggested_headline=suggested_headline,
        suggested_summary=suggested_summary,
        section_feedback=section_feedback,
        bullet_rewrites=bullet_rewrites,
        missing_resume_sections=missing_sections,
        skills_to_highlight_or_add=skills_to_highlight,
        suggested_target_roles=target_roles,
        engine_mode="local_nlp",
        model_used=None,
        created_at=created_at,
    )


def _build_local_bullet_rewrites(
    all_bullets: list[tuple[str, str, str]], skills: list[str]
) -> list[BulletRewriteSuggestion]:
    rewrites: list[BulletRewriteSuggestion] = []
    for title, company, bullet in all_bullets:
        if len(rewrites) >= 4:
            break
        clean = bullet.strip().rstrip(".")
        has_metric = bool(_METRIC_RE.search(clean))
        has_verb = clean.lower().startswith(_STRONG_ACTION_VERBS)
        if has_metric and has_verb:
            continue

        if not has_verb:
            improved = f"Engineered and delivered {clean[0].lower() + clean[1:] if len(clean) > 1 else clean}"
            tag: Literal["Quantify Impact", "Action Verb", "Clarity", "ATS Keywords"] = "Action Verb"
            reason = "Opens with a strong engineering action verb instead of passive phrasing."
        else:
            improved = clean
            tag = "Quantify Impact"
            reason = "Adds measurable outcome framing so recruiters see business and scale impact."

        if not has_metric:
            improved = f"{improved}, improving reliability/throughput by [X%] across [N] users"

        rewrites.append(
            BulletRewriteSuggestion(
                experience_title=title,
                company=company,
                original_bullet=bullet,
                suggested_bullet=f"{improved}.",
                reason=reason,
                impact_tag=tag,
            )
        )

    if not rewrites and all_bullets:
        title, company, bullet = all_bullets[0]
        top_skill = skills[0] if skills else "core stack"
        rewrites.append(
            BulletRewriteSuggestion(
                experience_title=title,
                company=company,
                original_bullet=bullet,
                suggested_bullet=f"{bullet.rstrip('.')} — directly driving measurable system reliability using {top_skill}.",
                reason="Already strong; adding explicit business outcome ties technical work to team KPIs.",
                impact_tag="Clarity",
            )
        )
    return rewrites


def _build_suggested_headline(resume: ParsedResume, target_role_hint: Optional[str]) -> str:
    base_role = (
        target_role_hint.strip()
        if target_role_hint and target_role_hint.strip()
        else (resume.headline or (resume.experience[0].title if resume.experience else "Software Engineer"))
    )
    top_stack = " • ".join(resume.skills[:4])
    return f"{base_role} | {top_stack}" if top_stack else base_role


def _build_suggested_summary(resume: ParsedResume, target_role_hint: Optional[str]) -> str:
    role = (
        target_role_hint.strip()
        if target_role_hint and target_role_hint.strip()
        else (resume.headline or f"{resume.seniority_level} Software Engineer")
    )
    yrs = f"{resume.total_experience_years:g}+ years" if resume.total_experience_years > 0 else "hands-on"
    top_skills = ", ".join(resume.skills[:6]) or "modern software engineering"
    return (
        f"{role} with {yrs} of experience designing and shipping production systems using {top_skills}. "
        "Proven track record of improving performance, automating delivery pipelines, and partnering across "
        "product and engineering teams to deliver measurable user impact."
    )


def _infer_target_roles(
    resume: ParsedResume, target_role_hint: Optional[str]
) -> list[SuggestedTargetRole]:
    cats = resume.categorized_skills
    roles: list[SuggestedTargetRole] = []

    if target_role_hint and target_role_hint.strip():
        roles.append(
            SuggestedTargetRole(
                role_title=target_role_hint.strip(),
                fit_reason="Aligned with your explicit target role focus and transferable core skills.",
                matching_strengths=resume.skills[:5],
            )
        )

    if cats.frameworks and (cats.languages or cats.databases):
        roles.append(
            SuggestedTargetRole(
                role_title=f"{resume.seniority_level} Full-Stack Engineer",
                fit_reason="Combines frontend/backend frameworks with database and language depth.",
                matching_strengths=[*cats.languages[:2], *cats.frameworks[:3]],
            )
        )
    if cats.ai_data:
        roles.append(
            SuggestedTargetRole(
                role_title=f"{resume.seniority_level} AI / ML Engineer",
                fit_reason="Demonstrated AI/Data tooling alongside software engineering fundamentals.",
                matching_strengths=[*cats.ai_data[:3], *cats.languages[:2]],
            )
        )
    if cats.cloud_devops:
        roles.append(
            SuggestedTargetRole(
                role_title=f"{resume.seniority_level} Backend / Platform Engineer",
                fit_reason="Strong infrastructure, containerization, and API delivery experience.",
                matching_strengths=[*cats.cloud_devops[:3], *cats.databases[:2]],
            )
        )

    if not roles:
        roles.append(
            SuggestedTargetRole(
                role_title=resume.headline or f"{resume.seniority_level} Software Engineer",
                fit_reason="Matches your core experience timeline and extracted skill profile.",
                matching_strengths=resume.skills[:4],
            )
        )
    return roles[:4]


def _suggest_complementary_skills(resume: ParsedResume) -> list[str]:
    existing = {s.lower() for s in resume.skills}
    cats = resume.categorized_skills
    candidates: list[str] = []
    if cats.frameworks and "system design" not in existing:
        candidates.append("System Design")
    if cats.cloud_devops and "kubernetes" not in existing:
        candidates.append("Kubernetes")
    if cats.cloud_devops and "terraform" not in existing:
        candidates.append("Terraform")
    if "ci/cd" not in existing:
        candidates.append("CI/CD")
    if "automated testing" not in existing and "pytest" not in existing and "jest" not in existing:
        candidates.append("Automated Testing (Pytest / Jest)")
    return candidates[:5]
