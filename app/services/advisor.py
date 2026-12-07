"""Career advisor generating prioritized skill learning roadmaps and resume optimization tips."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from app.models.schemas import (
    ParsedJobDescription,
    ParsedResume,
    ResumeOptimizationTip,
    SkillGapAnalysis,
    SkillLearningSuggestion,
)
from app.services.ai_client import (
    AIConfig,
    generate_structured_json,
    is_ai_available,
    resolve_ai_config,
)
from app.services.skill_taxonomy import get_skill_definition


class _AIAdvicePayload(BaseModel):
    learning_roadmap: list[SkillLearningSuggestion] = Field(default_factory=list)
    resume_tips: list[ResumeOptimizationTip] = Field(default_factory=list)


def generate_learning_and_resume_advice(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    skill_gap: SkillGapAnalysis,
    engine_mode: str = "auto",
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> tuple[list[SkillLearningSuggestion], list[ResumeOptimizationTip]]:
    """Build prioritized skills-to-learn roadmap and actionable resume tips."""
    cfg = ai_config or resolve_ai_config(
        engine_mode=engine_mode, api_key_override=api_key_override
    )
    if is_ai_available(cfg) and (
        skill_gap.missing_required or skill_gap.missing_preferred
    ):
        ai_advice = _generate_with_ai(resume, jd, skill_gap, cfg)
        if ai_advice is not None and ai_advice.learning_roadmap:
            tips = ai_advice.resume_tips or _build_local_resume_tips(resume, jd, skill_gap)
            return ai_advice.learning_roadmap, tips

    roadmap = _build_local_roadmap(jd, skill_gap)
    tips = _build_local_resume_tips(resume, jd, skill_gap)
    return roadmap, tips


def _generate_with_ai(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    skill_gap: SkillGapAnalysis,
    ai_config: AIConfig,
) -> Optional[_AIAdvicePayload]:
    prompt = (
        "You are an expert technical career coach. Based on the candidate's parsed resume, "
        "target job description, and skill gaps, generate:\n"
        "1) learning_roadmap: prioritized suggestions for missing required and preferred skills, "
        "including realistic estimated_score_boost (between 2 and 12), estimated_weeks (1-6), "
        "concrete learning_topics (3 items), and a practical portfolio project_idea.\n"
        "2) resume_tips: 3-5 specific, actionable resume tailoring tips.\n\n"
        f"TARGET ROLE: {jd.title} at {jd.company}\n"
        f"CANDIDATE SKILLS: {', '.join(resume.skills[:25])}\n"
        f"MISSING REQUIRED SKILLS: {', '.join(skill_gap.missing_required)}\n"
        f"MISSING PREFERRED SKILLS: {', '.join(skill_gap.missing_preferred)}\n"
        f"CANDIDATE SUMMARY: {resume.summary}\n"
    )
    return generate_structured_json(prompt, _AIAdvicePayload, ai_config=ai_config)


def _build_local_roadmap(
    jd: ParsedJobDescription, skill_gap: SkillGapAnalysis
) -> list[SkillLearningSuggestion]:
    req_total = len(jd.required_skills)
    pref_total = len(jd.preferred_skills)
    weighted_total = max(1.0, req_total * 2.0 + pref_total * 1.0)

    roadmap: list[SkillLearningSuggestion] = []

    for skill in skill_gap.missing_required:
        boost = round(min(15.0, (2.0 / weighted_total) * 45.0), 1)
        roadmap.append(_make_suggestion(skill, is_required=True, boost=boost, role=jd.title))

    for skill in skill_gap.missing_preferred:
        boost = round(min(10.0, (1.0 / weighted_total) * 45.0), 1)
        roadmap.append(_make_suggestion(skill, is_required=False, boost=boost, role=jd.title))

    return roadmap


def _make_suggestion(
    skill: str, is_required: bool, boost: float, role: str
) -> SkillLearningSuggestion:
    defn = get_skill_definition(skill)
    category = defn.category.replace("_", " ").title() if defn else "Technical"
    weeks = defn.weeks if defn else (3 if is_required else 2)
    topics = (
        list(defn.topics)
        if defn and defn.topics
        else [
            f"Core fundamentals and mental models of {skill}",
            f"Production patterns and best practices in {skill}",
            f"Testing, debugging, and integrating {skill} in real apps",
        ]
    )
    project_idea = (
        defn.project_idea
        if defn and defn.project_idea
        else f"Build and document a portfolio mini-project using {skill} aligned with {role}."
    )
    priority = "Critical" if is_required and boost >= 5.0 else ("High" if is_required else "Medium")
    why = (
        f"Listed as a core requirement for {role}; closing this gap improves match score by ~+{boost:.1f}%."
        if is_required
        else f"Listed as a preferred differentiator for {role}; strengthens competitiveness by ~+{boost:.1f}%."
    )
    return SkillLearningSuggestion(
        skill=skill,
        category=category,
        priority=priority,
        is_required_by_jd=is_required,
        estimated_score_boost=boost,
        estimated_weeks=weeks,
        why_it_matters=why,
        learning_topics=topics,
        project_idea=project_idea,
    )


def _build_local_resume_tips(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    skill_gap: SkillGapAnalysis,
) -> list[ResumeOptimizationTip]:
    tips: list[ResumeOptimizationTip] = []

    if skill_gap.matched_required:
        top_matched = ", ".join(skill_gap.matched_required[:5])
        tips.append(
            ResumeOptimizationTip(
                area="Skills & Summary Alignment",
                impact="High",
                suggestion=(
                    f"Feature your matched core skills ({top_matched}) prominently in your headline "
                    f"and top summary so ATS filters and recruiters spot role fit immediately."
                ),
            )
        )

    if skill_gap.missing_required:
        tips.append(
            ResumeOptimizationTip(
                area="Close Critical Skill Gaps",
                impact="High",
                suggestion=(
                    f"Add verified project work or coursework demonstrating "
                    f"{', '.join(skill_gap.missing_required[:3])} before applying, or surface any "
                    f"adjacent experience you already have."
                ),
            )
        )

    bullet_count = sum(len(exp.highlights) for exp in resume.experience)
    has_metrics = any(any(char.isdigit() for char in h) for exp in resume.experience for h in exp.highlights)
    if bullet_count == 0 or not has_metrics:
        tips.append(
            ResumeOptimizationTip(
                area="Quantify Experience Impact",
                impact="High",
                suggestion=(
                    "Rewrite experience bullets using measurable outcomes (e.g., latency reduced by 35%, "
                    "served 50k+ daily requests, saved 10 hrs/week) tailored to the target responsibilities."
                ),
            )
        )

    if jd.min_experience_years and resume.total_experience_years < jd.min_experience_years:
        tips.append(
            ResumeOptimizationTip(
                area="Highlight Depth via Projects",
                impact="Medium",
                suggestion=(
                    f"This role targets {jd.min_experience_years:g}+ years of experience. Emphasize "
                    f"end-to-end ownership, architecture decisions, and production projects to bridge seniority."
                ),
            )
        )

    if not tips:
        tips.append(
            ResumeOptimizationTip(
                area="Tailor Keywords to Role",
                impact="Medium",
                suggestion=(
                    f"Mirror exact terminology from the {jd.title} description across your recent "
                    f"experience bullets for maximum ATS clarity."
                ),
            )
        )

    return tips
