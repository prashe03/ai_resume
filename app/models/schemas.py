"""Typed Pydantic models shared across backend services and API endpoints."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    name: str = "Unknown Candidate"
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None


class ExperienceItem(BaseModel):
    title: str
    company: str = "Unknown Company"
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    duration_text: Optional[str] = None
    years: float = 0.0
    highlights: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    degree: str
    field_of_study: Optional[str] = None
    institution: str = "Unknown Institution"
    graduation_year: Optional[str] = None
    gpa: Optional[str] = None


class ProjectItem(BaseModel):
    name: str
    description: str = ""
    technologies: list[str] = Field(default_factory=list)
    url: Optional[str] = None


class CategorizedSkills(BaseModel):
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    cloud_devops: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)
    ai_data: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)


class ParsedResume(BaseModel):
    id: str
    filename: str
    raw_text: str
    contact: ContactInfo = Field(default_factory=ContactInfo)
    headline: str = ""
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    categorized_skills: CategorizedSkills = Field(default_factory=CategorizedSkills)
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    total_experience_years: float = 0.0
    seniority_level: str = "Mid-Level"
    parser_mode: str = "local_nlp"
    model_used: Optional[str] = None
    created_at: str = ""


class ParsedJobDescription(BaseModel):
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
    raw_text: str = ""
    parser_mode: str = "local_nlp"
    model_used: Optional[str] = None


class ScoreBreakdown(BaseModel):
    overall_score: float
    skills_score: float
    semantic_score: float
    experience_score: float
    qualification_score: float
    fit_tier: Literal["Strong Match", "Good Fit", "Partial Fit", "Needs Upskilling"]
    summary_verdict: str


class SkillGapAnalysis(BaseModel):
    matched_required: list[str] = Field(default_factory=list)
    matched_preferred: list[str] = Field(default_factory=list)
    missing_required: list[str] = Field(default_factory=list)
    missing_preferred: list[str] = Field(default_factory=list)
    extra_candidate_skills: list[str] = Field(default_factory=list)
    required_coverage_pct: float = 0.0
    preferred_coverage_pct: float = 0.0


class SkillLearningSuggestion(BaseModel):
    skill: str
    category: str
    priority: Literal["Critical", "High", "Medium"]
    is_required_by_jd: bool
    estimated_score_boost: float
    estimated_weeks: int
    why_it_matters: str
    learning_topics: list[str] = Field(default_factory=list)
    project_idea: str


class ResumeOptimizationTip(BaseModel):
    area: str
    impact: Literal["High", "Medium"]
    suggestion: str


class MatchAnalysisResult(BaseModel):
    id: str
    resume_id: str
    candidate_name: str
    job_title: str
    company: str
    parsed_jd: ParsedJobDescription
    scores: ScoreBreakdown
    skill_gap: SkillGapAnalysis
    learning_roadmap: list[SkillLearningSuggestion] = Field(default_factory=list)
    resume_tips: list[ResumeOptimizationTip] = Field(default_factory=list)
    engine_mode: str = "local_nlp"
    model_used: Optional[str] = None
    created_at: str = ""


class ResumeTextRequest(BaseModel):
    raw_text: str = Field(..., min_length=30)
    filename: str = "pasted_resume.txt"
    engine_mode: Optional[Literal["auto", "ai", "gemini", "local_nlp"]] = "auto"


class MatchAnalyzeRequest(BaseModel):
    resume_id: str
    job_description: str = Field(..., min_length=30)
    job_title_override: Optional[str] = None
    company_override: Optional[str] = None
    engine_mode: Optional[Literal["auto", "ai", "gemini", "local_nlp"]] = "auto"


class MatchHistorySummary(BaseModel):
    id: str
    resume_id: str
    candidate_name: str
    job_title: str
    company: str
    overall_score: float
    fit_tier: str
    matched_count: int
    missing_count: int
    engine_mode: str
    created_at: str


class StrategyPillar(BaseModel):
    title: str
    priority: Literal["Critical", "High", "Medium"]
    timeline: str
    expected_impact: str
    concrete_actions: list[str] = Field(default_factory=list)


class OutreachTemplate(BaseModel):
    channel: str
    audience: str
    subject: str
    message: str


class WeeklyActionItem(BaseModel):
    week: str
    focus: str
    tasks: list[str] = Field(default_factory=list)


class JobLandingStrategy(BaseModel):
    readiness_verdict: str
    win_probability_note: str
    key_differentiators: list[str] = Field(default_factory=list)
    execution_pillars: list[StrategyPillar] = Field(default_factory=list)
    weekly_action_plan: list[WeeklyActionItem] = Field(default_factory=list)
    outreach_templates: list[OutreachTemplate] = Field(default_factory=list)


class InterviewQuestionItem(BaseModel):
    id: str
    category: Literal["Technical", "Behavioral (STAR)", "Gap & Deep-Dive", "Role-Specific"]
    difficulty: Literal["Core", "Advanced"]
    question: str
    why_asked: str
    model_answer: str
    key_talking_points: list[str] = Field(default_factory=list)


class TailoredExperienceItem(BaseModel):
    title: str
    company: str
    duration_text: str
    tailored_bullets: list[str] = Field(default_factory=list)
    highlighted_skills: list[str] = Field(default_factory=list)


class TailoredResumeDocument(BaseModel):
    target_role: str
    target_company: str
    full_name: str
    contact_line: str
    tailored_headline: str
    tailored_summary: str
    prioritized_skills: list[str] = Field(default_factory=list)
    tailored_experience: list[TailoredExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    ats_keywords_integrated: list[str] = Field(default_factory=list)
    unclaimed_missing_skills: list[str] = Field(default_factory=list)
    estimated_new_score: float
    integrity_note: str
    markdown_text: str


class CareerCopilotBundle(BaseModel):
    match_id: str
    resume_id: str
    job_title: str
    company: str
    job_landing_strategy: JobLandingStrategy
    interview_questions: list[InterviewQuestionItem] = Field(default_factory=list)
    tailored_resume: TailoredResumeDocument
    engine_mode: str = "local_nlp"
    model_used: Optional[str] = None
    created_at: str = ""


class CopilotGenerateRequest(BaseModel):
    match_id: str
    regenerate: bool = False
    engine_mode: Optional[Literal["auto", "ai", "gemini", "local_nlp"]] = "auto"


class ResumeSectionFeedback(BaseModel):
    section: str
    status: Literal["Strong", "Needs Polish", "Missing"]
    feedback: str
    action_items: list[str] = Field(default_factory=list)


class BulletRewriteSuggestion(BaseModel):
    experience_title: str
    company: str = ""
    original_bullet: str
    suggested_bullet: str
    reason: str
    impact_tag: Literal["Quantify Impact", "Action Verb", "Clarity", "ATS Keywords"] = "Clarity"


class SuggestedTargetRole(BaseModel):
    role_title: str
    fit_reason: str
    matching_strengths: list[str] = Field(default_factory=list)


class ResumeSuggestionReport(BaseModel):
    resume_id: str
    candidate_name: str
    overall_ats_score: float
    overall_grade: Literal["Excellent", "Strong", "Good", "Needs Work"]
    executive_summary: str
    top_strengths: list[str] = Field(default_factory=list)
    critical_improvements: list[str] = Field(default_factory=list)
    suggested_headline: str
    suggested_summary: str
    section_feedback: list[ResumeSectionFeedback] = Field(default_factory=list)
    bullet_rewrites: list[BulletRewriteSuggestion] = Field(default_factory=list)
    missing_resume_sections: list[str] = Field(default_factory=list)
    skills_to_highlight_or_add: list[str] = Field(default_factory=list)
    suggested_target_roles: list[SuggestedTargetRole] = Field(default_factory=list)
    engine_mode: str = "local_nlp"
    model_used: Optional[str] = None
    created_at: str = ""


class ResumeSuggestionsRequest(BaseModel):
    regenerate: bool = False
    target_role_hint: Optional[str] = None
    engine_mode: Optional[Literal["auto", "ai", "gemini", "local_nlp"]] = "auto"


class UserRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=6, max_length=200)
    role_title: Optional[str] = Field(default=None, max_length=120)


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=1, max_length=200)


class UserProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    role_title: Optional[str] = Field(default=None, max_length=120)


class UserProfile(BaseModel):
    id: str
    name: str
    email: str
    role_title: Optional[str] = None
    avatar_url: Optional[str] = None
    google_email: Optional[str] = None
    auth_provider: str = "local"
    created_at: str = ""


class AuthResponse(BaseModel):
    token: str
    user: UserProfile


class GoogleAuthRequest(BaseModel):
    credential: str = Field(..., min_length=10)


class GoogleLocalConnectRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    name: Optional[str] = Field(default=None, max_length=100)


class GoogleClientConfigRequest(BaseModel):
    client_id: str = Field(..., min_length=10, max_length=300)


class AuthConfigResponse(BaseModel):
    google_enabled: bool
    google_client_id: str = ""

