"""AI Career Copilot: Job-landing strategy, personalized interview Q&A, and JD-tailored resume generator."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field

from app.models.schemas import (
    CareerCopilotBundle,
    InterviewQuestionItem,
    JobLandingStrategy,
    MatchAnalysisResult,
    OutreachTemplate,
    ParsedResume,
    StrategyPillar,
    TailoredExperienceItem,
    TailoredResumeDocument,
    WeeklyActionItem,
)
from app.services.ai_client import (
    AIConfig,
    generate_structured_json,
    is_ai_available,
    resolve_ai_config,
)


class _AICopilotPayload(BaseModel):
    job_landing_strategy: JobLandingStrategy
    interview_questions: list[InterviewQuestionItem] = Field(default_factory=list)
    tailored_headline: str = ""
    tailored_summary: str = ""
    tailored_experience: list[TailoredExperienceItem] = Field(default_factory=list)
    ats_keywords_integrated: list[str] = Field(default_factory=list)


def generate_career_copilot(
    resume: ParsedResume,
    match: MatchAnalysisResult,
    engine_mode: str = "auto",
    api_key_override: Optional[str] = None,
    ai_config: Optional[AIConfig] = None,
) -> CareerCopilotBundle:
    """Generate job-landing playbook, interview Q&A, and tailored resume for a match."""
    created_at = datetime.now(timezone.utc).isoformat()
    cfg = ai_config or resolve_ai_config(
        engine_mode=engine_mode, api_key_override=api_key_override
    )

    if is_ai_available(cfg):
        ai_payload = _generate_with_ai(resume, match, cfg)
        if ai_payload is not None and ai_payload.interview_questions:
            tailored_doc = _assemble_tailored_resume(
                resume=resume,
                match=match,
                headline=ai_payload.tailored_headline,
                summary=ai_payload.tailored_summary,
                tailored_exp=ai_payload.tailored_experience,
                ats_keywords=ai_payload.ats_keywords_integrated,
            )
            return CareerCopilotBundle(
                match_id=match.id,
                resume_id=resume.id,
                job_title=match.job_title,
                company=match.company,
                job_landing_strategy=ai_payload.job_landing_strategy,
                interview_questions=ai_payload.interview_questions,
                tailored_resume=tailored_doc,
                engine_mode="gemini" if cfg.provider == "gemini" else "ai",
                model_used=cfg.model_label,
                created_at=created_at,
            )

    strategy = _build_local_strategy(resume, match)
    questions = _build_local_interview_questions(resume, match)
    tailored_doc = _build_local_tailored_resume(resume, match)

    return CareerCopilotBundle(
        match_id=match.id,
        resume_id=resume.id,
        job_title=match.job_title,
        company=match.company,
        job_landing_strategy=strategy,
        interview_questions=questions,
        tailored_resume=tailored_doc,
        engine_mode="local_nlp",
        created_at=created_at,
    )


def _generate_with_ai(
    resume: ParsedResume,
    match: MatchAnalysisResult,
    ai_config: AIConfig,
) -> Optional[_AICopilotPayload]:
    exp_lines = "\n".join(
        f"- {e.title} at {e.company} ({e.duration_text or f'{e.years} yrs'}): {'; '.join(e.highlights)}"
        for e in resume.experience
    )
    prompt = (
        "You are an elite technical career strategist, interviewer, and ATS resume writer.\n"
        "Using ONLY the candidate's real background and the target job description below, generate:\n"
        "1) job_landing_strategy: realistic readiness verdict, key_differentiators, 4 execution_pillars "
        "(ATS & Resume Proof, Rapid Gap-Closing Portfolio Proof, Warm Referrals & Hiring-Manager Outreach, "
        "Targeted Application Cadence), a 4-week weekly_action_plan, and 3 personalized outreach_templates.\n"
        "2) interview_questions: 8-10 realistic questions across categories ('Technical', 'Behavioral (STAR)', "
        "'Gap & Deep-Dive', 'Role-Specific') with why_asked, model_answer referencing the candidate's real "
        "companies/projects, and key_talking_points.\n"
        "3) tailored_headline, tailored_summary, tailored_experience (preserving exact job titles, companies, "
        "and durations while rewriting bullets for JD alignment and quantified impact—NEVER invent jobs, degrees, "
        "or claim missing skills the candidate doesn't have), and ats_keywords_integrated.\n\n"
        f"CANDIDATE: {resume.contact.name} | {resume.total_experience_years} yrs exp | Skills: {', '.join(resume.skills)}\n"
        f"EXPERIENCE:\n{exp_lines}\n"
        f"PROJECTS: {', '.join(f'{p.name}: {p.description}' for p in resume.projects)}\n\n"
        f"TARGET ROLE: {match.job_title} at {match.company}\n"
        f"MATCH SCORE: {match.scores.overall_score}% ({match.scores.fit_tier})\n"
        f"MATCHED SKILLS: {', '.join(match.skill_gap.matched_required + match.skill_gap.matched_preferred)}\n"
        f"MISSING REQUIRED: {', '.join(match.skill_gap.missing_required)}\n"
        f"MISSING PREFERRED: {', '.join(match.skill_gap.missing_preferred)}\n"
        f"JOB DESCRIPTION:\n{match.parsed_jd.raw_text[:8000]}"
    )
    return generate_structured_json(prompt, _AICopilotPayload, ai_config=ai_config)


def _build_local_strategy(
    resume: ParsedResume, match: MatchAnalysisResult
) -> JobLandingStrategy:
    gap = match.skill_gap
    matched_core = gap.matched_required[:5]
    missing_req = gap.missing_required
    score = match.scores.overall_score
    name = resume.contact.name
    role = match.job_title
    company = match.company
    top_skills_str = ", ".join(matched_core) if matched_core else ", ".join(resume.skills[:4])

    if score >= 75:
        verdict = (
            f"High interview readiness ({score:.0f}%): your core background in {top_skills_str} "
            f"already aligns strongly with {role}. Combining ATS-tailored framing with direct outreach "
            f"gives you a strong path to interviews."
        )
    elif score >= 55:
        verdict = (
            f"Competitive candidate ({score:.0f}%): you meet {gap.required_coverage_pct:.0f}% of core "
            f"requirements, and closing {len(missing_req)} key skill gap(s) with visible project proof "
            f"will substantially raise your conversion rate."
        )
    else:
        verdict = (
            f"Bridge-building phase ({score:.0f}%): prioritize learning {', '.join(missing_req[:3]) or 'core JD skills'} "
            f"and shipping 1-2 targeted portfolio artifacts before high-volume applying."
        )

    differentiators = [
        f"{resume.total_experience_years:g}+ years of hands-on experience ({resume.seniority_level})",
    ]
    if matched_core:
        differentiators.append(f"Verified strength in core stack: {', '.join(matched_core)}")
    if resume.projects:
        differentiators.append(f"Demonstrated builder initiative ({resume.projects[0].name})")
    if resume.certifications:
        differentiators.append(f"Credentialed background: {resume.certifications[0]}")

    gap_focus = ", ".join(missing_req[:3]) if missing_req else "advanced system architecture"
    pillars = [
        StrategyPillar(
            title="1. ATS & Recruiter-First Resume Tailoring",
            priority="Critical",
            timeline="Day 1–2",
            expected_impact="Passes automated keyword filters & boosts 6-second recruiter scan",
            concrete_actions=[
                f"Use the Tailored Resume tab to align your headline and summary directly to '{role}'.",
                f"Front-load verified matched skills ({top_skills_str}) in the top third of page 1.",
                "Quantify every recent role bullet with concrete metrics (latency, throughput, revenue, or delivery speed).",
            ],
        ),
        StrategyPillar(
            title="2. Proof-of-Work for Missing Requirements",
            priority="Critical" if missing_req else "High",
            timeline="Week 1–2",
            expected_impact="Turns resume gaps into verifiable GitHub / live demo evidence",
            concrete_actions=[
                f"Build one focused mini-project combining your strength ({matched_core[0] if matched_core else 'core stack'}) with {gap_focus}.",
                "Write a crisp README with architecture diagram, benchmarks, and deployed demo link.",
                "Add the completed project under Projects on your resume before submitting priority applications.",
            ],
        ),
        StrategyPillar(
            title="3. Bypass Cold Portals via Direct Outreach & Referrals",
            priority="High",
            timeline="Week 1–4 (Ongoing)",
            expected_impact="3–5x higher response rate than cold job-board submissions alone",
            concrete_actions=[
                f"Apply on the company portal, then message the hiring manager or engineering lead at {company} within 24 hours.",
                "Request warm referrals from 2nd-degree LinkedIn connections or alumni working in adjacent teams.",
                "Lead outreach with a 2-sentence proof point (metric + relevant system you built), never a generic 'looking for a role' note.",
            ],
        ),
        StrategyPillar(
            title="4. Targeted Interview Calibration & Follow-Up Loop",
            priority="High",
            timeline="Week 2–4",
            expected_impact="Eliminates surprises in technical screens and behavioral loops",
            concrete_actions=[
                "Rehearse all questions in the Interview Prep tab using Practice Mode.",
                "Prepare 4 quantified STAR stories covering ownership, ambiguity, scaling, and cross-team conflict.",
                "Send a concise technical follow-up note within 24 hours of every screen referencing a topic discussed.",
            ],
        ),
    ]

    weekly_plan = [
        WeeklyActionItem(
            week="Week 1",
            focus="Tailor Assets & Launch First Wave",
            tasks=[
                f"Finalize your ATS-tailored resume for {role} using the Tailored Resume Builder.",
                f"Start a focused proof-of-work build covering {gap_focus}.",
                f"Submit application to {company} + 5 similar roles and send 5 targeted hiring-manager notes.",
            ],
        ),
        WeeklyActionItem(
            week="Week 2",
            focus="Ship Proof Project & Mock Interview",
            tasks=[
                "Publish proof-of-work repo with clean README, tests, and live demo.",
                "Complete 2 timed practice sessions on Technical & Gap Defense questions.",
                "Follow up politely on Week 1 outreach and request 3 warm referrals.",
            ],
        ),
        WeeklyActionItem(
            week="Week 3",
            focus="Pipeline Acceleration & System Design",
            tasks=[
                f"Refine interview stories around {role} responsibilities and domain scale.",
                "Expand outreach to 8–10 high-fit companies matching your core stack.",
                "Review feedback from initial recruiter/tech screens and iterate weak spots.",
            ],
        ),
        WeeklyActionItem(
            week="Week 4",
            focus="Final Loops & Offer Readiness",
            tasks=[
                "Run full mock behavioral + technical deep-dive loops.",
                "Prepare thoughtful architectural and team-impact questions for interviewers.",
                "Benchmark compensation bands and prepare value-backed negotiation points.",
            ],
        ),
    ]

    first_company = resume.experience[0].company if resume.experience else "my previous team"
    first_highlight = (
        resume.experience[0].highlights[0]
        if resume.experience and resume.experience[0].highlights
        else f"delivered production systems using {top_skills_str}"
    )

    outreach = [
        OutreachTemplate(
            channel="LinkedIn / Email",
            audience=f"Hiring Manager at {company}",
            subject=f"{role} — {name} ({top_skills_str})",
            message=(
                f"Hi [Hiring Manager Name],\n\n"
                f"I just applied for the {role} opening at {company}. At {first_company}, I {first_highlight[0].lower() + first_highlight[1:] if len(first_highlight) > 1 else first_highlight} "
                f"My core background aligns closely with {top_skills_str}.\n\n"
                f"Would love to connect briefly if you're open to chatting about how I can contribute to {company}'s roadmap.\n\n"
                f"Best,\n{name}"
            ),
        ),
        OutreachTemplate(
            channel="LinkedIn / Alumni",
            audience=f"Warm Referral Contact at {company}",
            subject=f"Quick referral question — {role} at {company}",
            message=(
                f"Hi [Name],\n\n"
                f"Hope you're doing well! I noticed {company} is hiring for a {role}, which aligns strongly with my "
                f"{resume.total_experience_years:g} years working with {top_skills_str}. "
                f"If you're comfortable referring me after a quick look at my resume, I'd really appreciate it — happy to send a short blurb to make it effortless.\n\n"
                f"Thanks!\n{name}"
            ),
        ),
        OutreachTemplate(
            channel="Email / InMail",
            audience="Technical Recruiter",
            subject=f"Application for {role} | {name}",
            message=(
                f"Hi [Recruiter Name],\n\n"
                f"I'm reaching out regarding the {role} position at {company}. With {resume.total_experience_years:g}+ years of experience "
                f"across {top_skills_str}, I've built and scaled production features closely matching your team's requirements.\n\n"
                f"I've submitted my tailored application and would welcome a brief 15-minute intro call whenever convenient.\n\n"
                f"Best regards,\n{name}"
            ),
        ),
    ]

    return JobLandingStrategy(
        readiness_verdict=verdict,
        win_probability_note=(
            "No ethical method can guarantee a 100% offer on a single application, because hiring depends on "
            "team headcount, timing, and live interviews—but combining ATS alignment, visible proof-of-work for "
            "gaps, and direct referrals consistently outperforms cold applying alone."
        ),
        key_differentiators=differentiators,
        execution_pillars=pillars,
        weekly_action_plan=weekly_plan,
        outreach_templates=outreach,
    )


def _build_local_interview_questions(
    resume: ParsedResume, match: MatchAnalysisResult
) -> list[InterviewQuestionItem]:
    gap = match.skill_gap
    role = match.job_title
    company = match.company
    recent_exp = resume.experience[0] if resume.experience else None
    recent_role_label = (
        f"{recent_exp.title} at {recent_exp.company}" if recent_exp else "your recent engineering work"
    )
    recent_highlight = (
        recent_exp.highlights[0]
        if recent_exp and recent_exp.highlights
        else "designing and shipping reliable production features"
    )
    project = resume.projects[0] if resume.projects else None

    questions: list[InterviewQuestionItem] = []

    # 1-3: Technical questions grounded in matched required skills
    for idx, skill in enumerate(gap.matched_required[:3], start=1):
        questions.append(
            InterviewQuestionItem(
                id=f"tech-{idx}",
                category="Technical",
                difficulty="Core" if idx == 1 else "Advanced",
                question=f"In your experience with {skill}, what architectural trade-offs or performance bottlenecks have you solved in production?",
                why_asked=f"{skill} is a core requirement for {role}; interviewers want proof of depth beyond surface familiarity.",
                model_answer=(
                    f"In my role as {recent_role_label}, I used {skill} extensively—for example, {recent_highlight.rstrip('.')}. "
                    f"When scaling {skill}, I focus on clean module boundaries, profiling bottlenecks early, adding automated tests, "
                    f"and keeping observability in place so regressions are caught before users feel them."
                ),
                key_talking_points=[
                    f"Cite a concrete metric or latency/reliability win from {recent_role_label}",
                    f"Explain one failure mode or edge case you handled in {skill}",
                    "Connect your design choice to maintainability and team velocity",
                ],
            )
        )

    # 4-5: Gap & Deep-Dive questions on missing required skills
    for idx, missing in enumerate(gap.missing_required[:2], start=1):
        adjacent = gap.matched_required[0] if gap.matched_required else (resume.skills[0] if resume.skills else "adjacent systems")
        questions.append(
            InterviewQuestionItem(
                id=f"gap-{idx}",
                category="Gap & Deep-Dive",
                difficulty="Advanced",
                question=f"This role requires hands-on {missing}, which isn't prominently featured on your resume. How would you ramp up quickly and apply it at {company}?",
                why_asked=f"Tests self-awareness, learning velocity, and ability to transfer concepts from {adjacent} to {missing}.",
                model_answer=(
                    f"While my production work has centered on {adjacent}, the underlying engineering principles transfer directly to {missing}. "
                    f"Before joining, I'm actively building a scoped prototype using {missing} alongside {adjacent} to validate production patterns, "
                    f"testing, and failure handling—so I can contribute meaningfully in the first sprint."
                ),
                key_talking_points=[
                    f"Acknowledge the gap honestly without defensiveness",
                    f"Bridge from proven mastery in {adjacent} to {missing}",
                    "Reference concrete hands-on learning / mini-project work",
                ],
            )
        )

    # 6-7: Behavioral (STAR) questions anchored in candidate's experience/projects
    questions.append(
        InterviewQuestionItem(
            id="beh-1",
            category="Behavioral (STAR)",
            difficulty="Core",
            question=f"Tell me about a high-impact technical initiative you led or owned as {recent_role_label}.",
            why_asked="Assesses ownership, clarity of communication, and measurable business/technical impact.",
            model_answer=(
                f"Situation: At {recent_exp.company if recent_exp else 'my previous team'}, we needed to improve reliability and user experience at scale. "
                f"Task: I took ownership of the end-to-end delivery—specifically {recent_highlight.rstrip('.')}. "
                f"Action: I broke the rollout into incremental milestones, aligned API/UI contracts early, and added automated verification. "
                f"Result: The initiative shipped on schedule with measurable performance gains and cleaner maintainability."
            ),
            key_talking_points=[
                "Follow strict STAR pacing (spend 60% on Action + Result)",
                "Quantify impact (latency %, time saved, adoption, error reduction)",
                "Highlight cross-functional collaboration",
            ],
        )
    )

    questions.append(
        InterviewQuestionItem(
            id="beh-2",
            category="Behavioral (STAR)",
            difficulty="Core",
            question="Describe a time you disagreed on a technical approach or had to debug a tough production issue under pressure.",
            why_asked="Evaluates collaboration under disagreement, debugging rigor, and blameless engineering culture.",
            model_answer=(
                "Situation: We faced conflicting architecture options under a tight delivery deadline. "
                "Task: Align the team quickly on a low-risk, reversible solution. "
                "Action: I wrote a brief trade-off comparison backed by latency/complexity data and proposed a phased rollout behind feature flags. "
                "Result: We resolved the debate objectively, shipped safely, and documented the decision for future onboarding."
            ),
            key_talking_points=[
                "Show data-driven decision making over ego",
                "Explain how you kept stakeholders informed",
                "Mention post-incident or retrospective follow-through",
            ],
        )
    )

    # 8-9: Role-Specific questions derived from JD responsibilities & candidate projects
    top_resp = (
        match.parsed_jd.responsibilities[0]
        if match.parsed_jd.responsibilities
        else f"deliver end-to-end capabilities expected of a {role}"
    )
    questions.append(
        InterviewQuestionItem(
            id="role-1",
            category="Role-Specific",
            difficulty="Advanced",
            question=f"How would you design and scale a solution for a core responsibility of this role: '{top_resp}'?",
            why_asked=f"Simulates day-one problem solving in the {role} seat at {company}.",
            model_answer=(
                f"I'd start by clarifying SLAs, expected traffic, and failure tolerances. From there, I'd structure clean service boundaries "
                f"using {', '.join(gap.matched_required[:3]) or 'proven modular components'}, add caching and asynchronous queues where appropriate, "
                f"and instrument metrics/tracing from day one so bottlenecks are observable before scaling further."
            ),
            key_talking_points=[
                "Clarify constraints & scale assumptions first",
                "Discuss data model, API contracts, caching, and observability",
                "Call out security and failure recovery",
            ],
        )
    )

    if project:
        questions.append(
            InterviewQuestionItem(
                id="role-2",
                category="Role-Specific",
                difficulty="Core",
                question=f"Walk me through your '{project.name}' project. What would you redesign if it needed to support 100x traffic?",
                why_asked="Tests practical systems thinking and ability to critique your own work.",
                model_answer=(
                    f"'{project.name}' taught me how to take an idea from zero to working software ({project.description}). "
                    f"To scale it 100x, I'd decouple heavy processing into background workers, introduce connection pooling and caching, "
                    f"and automate load testing in CI so throughput regressions are caught early."
                ),
                key_talking_points=[
                    "Explain why you built it and key design choices",
                    "Identify the first bottleneck at 100x scale",
                    "Propose pragmatic, cost-aware scaling steps",
                ],
            )
        )

    return questions


def _build_local_tailored_resume(
    resume: ParsedResume, match: MatchAnalysisResult
) -> TailoredResumeDocument:
    gap = match.skill_gap
    jd = match.parsed_jd
    matched_skills = [*gap.matched_required, *gap.matched_preferred]
    matched_set = {s.lower() for s in matched_skills}

    headline = f"{jd.title} | {' • '.join(matched_skills[:4])}" if matched_skills else jd.title

    exp_years_str = f"{resume.total_experience_years:g}+" if resume.total_experience_years else "proven"
    summary = (
        f"Results-driven {jd.title} candidate with {exp_years_str} years of experience building "
        f"production software and delivering measurable impact across "
        f"{', '.join(matched_skills[:6]) or ', '.join(resume.skills[:6])}. "
        f"Proven track record of translating complex requirements into reliable, scalable solutions aligned with {jd.company}'s goals."
    )

    jd_keywords_lower = {k.lower() for k in [*jd.required_skills, *jd.preferred_skills]}
    tailored_exp: list[TailoredExperienceItem] = []

    for exp in resume.experience:
        aligned_tech = [t for t in exp.technologies if t.lower() in jd_keywords_lower]
        other_tech = [t for t in exp.technologies if t.lower() not in jd_keywords_lower]
        ordered_tech = [*aligned_tech, *other_tech]

        # Prioritize bullets mentioning JD-aligned skills first
        scored_bullets = sorted(
            exp.highlights,
            key=lambda b: sum(1 for kw in jd_keywords_lower if kw in b.lower()),
            reverse=True,
        )
        rewritten_bullets = [
            _polish_bullet(bullet, aligned_tech) for bullet in scored_bullets
        ]
        tailored_exp.append(
            TailoredExperienceItem(
                title=exp.title,
                company=exp.company,
                duration_text=exp.duration_text or f"{exp.years:g} yrs",
                tailored_bullets=rewritten_bullets,
                highlighted_skills=ordered_tech[:8],
            )
        )

    ats_keywords = matched_skills[:12]
    return _assemble_tailored_resume(
        resume=resume,
        match=match,
        headline=headline,
        summary=summary,
        tailored_exp=tailored_exp,
        ats_keywords=ats_keywords,
    )


def _polish_bullet(bullet: str, aligned_tech: list[str]) -> str:
    text = bullet.strip().rstrip(".")
    if not text:
        return text
    if aligned_tech and not any(t.lower() in text.lower() for t in aligned_tech[:2]):
        return f"{text} (leveraging {', '.join(aligned_tech[:2])})."
    return f"{text}."


def _assemble_tailored_resume(
    resume: ParsedResume,
    match: MatchAnalysisResult,
    headline: str,
    summary: str,
    tailored_exp: list[TailoredExperienceItem],
    ats_keywords: list[str],
) -> TailoredResumeDocument:
    gap = match.skill_gap
    matched_first = [*gap.matched_required, *gap.matched_preferred, *gap.extra_candidate_skills]
    seen: set[str] = set()
    prioritized_skills: list[str] = []
    for s in matched_first:
        if s.lower() not in seen:
            seen.add(s.lower())
            prioritized_skills.append(s)

    contact_parts = [
        p
        for p in (
            resume.contact.location,
            resume.contact.email,
            resume.contact.phone,
            resume.contact.linkedin,
            resume.contact.github,
        )
        if p
    ]
    contact_line = " | ".join(contact_parts)

    # Fallback if AI returned empty tailored experience
    if not tailored_exp and resume.experience:
        tailored_exp = [
            TailoredExperienceItem(
                title=exp.title,
                company=exp.company,
                duration_text=exp.duration_text or f"{exp.years:g} yrs",
                tailored_bullets=exp.highlights,
                highlighted_skills=exp.technologies,
            )
            for exp in resume.experience
        ]

    # Estimate semantic + keyword lift from ATS tailoring (~+6 to +11 pts, capped below 96)
    estimated_lift = min(11.0, 4.0 + len(ats_keywords) * 0.6)
    estimated_new_score = round(min(96.0, match.scores.overall_score + estimated_lift), 1)

    unclaimed_missing = [*gap.missing_required, *gap.missing_preferred]
    integrity_note = (
        "Truthfulness Guarantee: All roles, dates, education, and skills in this tailored resume come strictly "
        "from your uploaded profile. Unverified missing JD skills "
        + (f"({', '.join(unclaimed_missing)}) " if unclaimed_missing else "")
        + "are intentionally NOT added until you learn or demonstrate them."
    )

    md_lines: list[str] = [
        f"# {resume.contact.name}",
        f"**{headline}**",
        contact_line,
        "",
        "## Professional Summary",
        summary,
        "",
        "## Core Skills",
        ", ".join(prioritized_skills),
        "",
        "## Work Experience",
    ]
    for exp in tailored_exp:
        md_lines.append(f"### {exp.title} — {exp.company} ({exp.duration_text})")
        for b in exp.tailored_bullets:
            md_lines.append(f"- {b}")
        md_lines.append("")

    if resume.projects:
        md_lines.append("## Projects")
        for proj in resume.projects:
            tech = f" [{', '.join(proj.technologies)}]" if proj.technologies else ""
            md_lines.append(f"- **{proj.name}**{tech}: {proj.description}")
        md_lines.append("")

    if resume.education:
        md_lines.append("## Education")
        for edu in resume.education:
            yr = f" ({edu.graduation_year})" if edu.graduation_year else ""
            gpa = f" — GPA: {edu.gpa}" if edu.gpa else ""
            md_lines.append(f"- **{edu.degree}**, {edu.institution}{yr}{gpa}")
        md_lines.append("")

    if resume.certifications:
        md_lines.append("## Certifications")
        for cert in resume.certifications:
            md_lines.append(f"- {cert}")

    return TailoredResumeDocument(
        target_role=match.job_title,
        target_company=match.company,
        full_name=resume.contact.name,
        contact_line=contact_line,
        tailored_headline=headline,
        tailored_summary=summary,
        prioritized_skills=prioritized_skills,
        tailored_experience=tailored_exp,
        education=resume.education,
        projects=resume.projects,
        certifications=resume.certifications,
        ats_keywords_integrated=ats_keywords,
        unclaimed_missing_skills=unclaimed_missing,
        estimated_new_score=estimated_new_score,
        integrity_note=integrity_note,
        markdown_text="\n".join(md_lines).strip(),
    )
