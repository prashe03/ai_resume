"""Tests for local NLP resume parser, JD parser, and skill taxonomy."""

from __future__ import annotations

from app.services.jd_parser import parse_job_description
from app.services.resume_parser import parse_resume
from app.services.skill_taxonomy import normalize_skill
from tests.conftest import TEST_JD_TEXT, TEST_RESUME_FILENAME, TEST_RESUME_TEXT


def test_skill_alias_normalization() -> None:
    assert normalize_skill("react.js") == "React"
    assert normalize_skill("postgres") == "PostgreSQL"
    assert normalize_skill("ts") == "TypeScript"
    assert normalize_skill("aws lambda") == "AWS"


def test_parse_resume_locally() -> None:
    parsed = parse_resume(TEST_RESUME_TEXT, filename=TEST_RESUME_FILENAME, engine_mode="local_nlp")

    assert parsed.contact.name == "Alex Rivera"
    assert parsed.contact.email == "alex.rivera@example.com"
    assert parsed.contact.location == "San Francisco, CA"
    assert "Python" in parsed.skills
    assert "React" in parsed.skills
    assert "PostgreSQL" in parsed.skills
    assert "CI/CD" in parsed.skills
    assert "CI" not in parsed.skills
    assert parsed.total_experience_years >= 4.0
    assert len(parsed.experience) >= 2
    assert len(parsed.education) >= 1
    assert parsed.parser_mode == "local_nlp"


def test_parse_jd_locally() -> None:
    parsed = parse_job_description(TEST_JD_TEXT, engine_mode="local_nlp")

    assert "Senior AI Full-Stack Engineer" in parsed.title
    assert parsed.company == "AetherWorks AI"
    assert parsed.min_experience_years == 4.0
    assert "Python" in parsed.required_skills
    assert "React" in parsed.required_skills
    assert "Kubernetes" in parsed.preferred_skills or "Kubernetes" in parsed.required_skills
