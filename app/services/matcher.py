"""Multi-factor resume-to-job matching and skill gap analysis engine."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Optional

from app.models.schemas import (
    ParsedJobDescription,
    ParsedResume,
    ScoreBreakdown,
    SkillGapAnalysis,
)
from app.services.ai_client import (
    AIConfig,
    compute_embedding_similarity,
    is_ai_available,
    resolve_ai_config,
)
from app.services.skill_taxonomy import normalize_skill


def analyze_skill_gap(
    resume: ParsedResume, jd: ParsedJobDescription
) -> SkillGapAnalysis:
    """Compare candidate skills against required and preferred JD skills."""
    candidate_map = {normalize_skill(s).lower(): normalize_skill(s) for s in resume.skills}

    matched_req: list[str] = []
    missing_req: list[str] = []
    for skill in jd.required_skills:
        norm = normalize_skill(skill)
        if norm.lower() in candidate_map:
            matched_req.append(norm)
        else:
            missing_req.append(norm)

    matched_pref: list[str] = []
    missing_pref: list[str] = []
    for skill in jd.preferred_skills:
        norm = normalize_skill(skill)
        if norm.lower() in candidate_map:
            matched_pref.append(norm)
        else:
            missing_pref.append(norm)

    jd_keys = {normalize_skill(s).lower() for s in [*jd.required_skills, *jd.preferred_skills]}
    extra_skills = [
        canon for key, canon in candidate_map.items() if key not in jd_keys
    ]

    req_cov = (
        round((len(matched_req) / len(jd.required_skills)) * 100.0, 1)
        if jd.required_skills
        else 100.0
    )
    pref_cov = (
        round((len(matched_pref) / len(jd.preferred_skills)) * 100.0, 1)
        if jd.preferred_skills
        else 100.0
    )

    return SkillGapAnalysis(
        matched_required=matched_req,
        matched_preferred=matched_pref,
        missing_required=missing_req,
        missing_preferred=missing_pref,
        extra_candidate_skills=extra_skills,
        required_coverage_pct=req_cov,
        preferred_coverage_pct=pref_cov,
    )


def compute_match_scores(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    skill_gap: SkillGapAnalysis,
    engine_mode: str = "auto",
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> tuple[ScoreBreakdown, str]:
    """Compute weighted overall match score and transparent factor breakdown."""
    # 1. Skills score (required weighted 2x over preferred)
    req_total = len(jd.required_skills)
    pref_total = len(jd.preferred_skills)
    if req_total == 0 and pref_total == 0:
        skills_score = 75.0
    else:
        weighted_matched = len(skill_gap.matched_required) * 2.0 + len(skill_gap.matched_preferred) * 1.0
        weighted_total = req_total * 2.0 + pref_total * 1.0
        skills_score = round((weighted_matched / weighted_total) * 100.0, 1)

    # 2. Semantic similarity (Provider embedding if available, else TF-IDF cosine)
    cfg = ai_config or resolve_ai_config(
        engine_mode=engine_mode, api_key_override=api_key_override
    )
    used_mode = "local_nlp"
    semantic_raw: Optional[float] = None
    if is_ai_available(cfg):
        semantic_raw = compute_embedding_similarity(
            resume.raw_text, jd.raw_text, ai_config=cfg
        )
        if semantic_raw is not None:
            used_mode = "gemini" if cfg.provider == "gemini" else "ai"

    if semantic_raw is None:
        semantic_raw = _tfidf_similarity(resume.raw_text, jd.raw_text)
        # Concave calibration maps typical 2-document TF-IDF cosines (0.10-0.55) to 0-100
        semantic_score = round(min(100.0, max(0.0, (semantic_raw ** 0.55) * 115.0)), 1)
    else:
        semantic_score = round(min(100.0, max(0.0, semantic_raw * 118.0)), 1)

    # 3. Experience alignment
    experience_score = _score_experience(
        resume.total_experience_years, jd.min_experience_years
    )

    # 4. Qualification & domain alignment
    qualification_score = _score_qualifications(resume, jd)

    overall = round(
        0.45 * skills_score
        + 0.30 * semantic_score
        + 0.15 * experience_score
        + 0.10 * qualification_score,
        1,
    )

    fit_tier = _classify_fit_tier(overall)
    verdict = _build_summary_verdict(
        overall, fit_tier, jd.title, skill_gap, resume.total_experience_years, jd.min_experience_years
    )

    return (
        ScoreBreakdown(
            overall_score=overall,
            skills_score=skills_score,
            semantic_score=semantic_score,
            experience_score=experience_score,
            qualification_score=qualification_score,
            fit_tier=fit_tier,
            summary_verdict=verdict,
        ),
        used_mode,
    )


_ENGLISH_STOP_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was", "were",
    "will", "with", "you", "your", "our", "we", "they", "their", "this", "these",
    "those", "have", "had", "not", "but", "all", "any", "can", "more", "most",
    "other", "some", "such", "than", "too", "very", "also", "into", "over", "under",
    "using", "used", "use", "work", "working", "experience", "role", "team",
})


def _tokenize_for_tfidf(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9][a-z0-9+#.-]*", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in _ENGLISH_STOP_WORDS]


def _tfidf_similarity(text_a: str, text_b: str) -> float:
    """Pure-Python sublinear TF-IDF cosine similarity (smooth IDF) with zero native DLL dependencies."""
    tokens_a = _tokenize_for_tfidf(text_a)
    tokens_b = _tokenize_for_tfidf(text_b)
    if not tokens_a or not tokens_b:
        return 0.0

    counts_a = Counter(tokens_a)
    counts_b = Counter(tokens_b)
    vocab = set(counts_a) | set(counts_b)

    vec_a: dict[str, float] = {}
    vec_b: dict[str, float] = {}
    for term in vocab:
        df = (1 if term in counts_a else 0) + (1 if term in counts_b else 0)
        idf = math.log(3.0 / (1.0 + df)) + 1.0
        if term in counts_a:
            vec_a[term] = (1.0 + math.log(counts_a[term])) * idf
        if term in counts_b:
            vec_b[term] = (1.0 + math.log(counts_b[term])) * idf

    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    dot = sum(vec_a[t] * vec_b[t] for t in vec_a if t in vec_b)
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def _score_experience(candidate_years: float, required_years: Optional[float]) -> float:
    if required_years is None or required_years <= 0:
        return 85.0 if candidate_years >= 1.0 else 70.0
    ratio = candidate_years / required_years
    if ratio >= 1.0:
        return 100.0
    if ratio >= 0.75:
        return round(75.0 + (ratio - 0.75) * 100.0, 1)
    return round(max(25.0, ratio * 95.0), 1)


def _score_qualifications(resume: ParsedResume, jd: ParsedJobDescription) -> float:
    score = 70.0
    if resume.education:
        score += 15.0
    if resume.projects or resume.certifications:
        score += 10.0
    if jd.education_requirements and resume.education:
        edu_text = " ".join(e.degree.lower() for e in resume.education)
        if any(req.lower().split("'")[0] in edu_text for req in jd.education_requirements):
            score += 5.0
    return min(100.0, score)


def _classify_fit_tier(overall: float) -> str:
    if overall >= 78.0:
        return "Strong Match"
    if overall >= 60.0:
        return "Good Fit"
    if overall >= 42.0:
        return "Partial Fit"
    return "Needs Upskilling"


def _build_summary_verdict(
    overall: float,
    fit_tier: str,
    job_title: str,
    gap: SkillGapAnalysis,
    cand_years: float,
    req_years: Optional[float],
) -> str:
    req_matched = len(gap.matched_required)
    req_total = req_matched + len(gap.missing_required)
    exp_note = (
        f"Experience ({cand_years:g} yrs vs. {req_years:g}+ yrs expected)"
        if req_years
        else f"Experience ({cand_years:g} yrs)"
    )
    if req_total > 0:
        return (
            f"{fit_tier} ({overall:.0f}%) for {job_title}: covers {req_matched}/{req_total} "
            f"required skills ({gap.required_coverage_pct:.0f}%). {exp_note}."
        )
    return f"{fit_tier} ({overall:.0f}%) for {job_title}. {exp_note}."
