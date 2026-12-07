"""Tests for standalone AI Resume Review & Rewrite Suggestions API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app
from app.models.schemas import (
    BulletRewriteSuggestion,
    ResumeSectionFeedback,
    SuggestedTargetRole,
)
from app.services.resume_advisor import _AIResumeSuggestionPayload
from tests.conftest import (
    TEST_RESUME_FILENAME,
    TEST_RESUME_TEXT,
    create_test_auth_headers,
)


@pytest.fixture(autouse=True)
def _ensure_db() -> None:
    init_db()


def test_standalone_resume_suggestions_local_nlp_and_cache() -> None:
    with TestClient(app) as client:
        headers = create_test_auth_headers(client)
        parse_resp = client.post(
            "/api/resumes/parse-text",
            headers=headers,
            json={
                "raw_text": TEST_RESUME_TEXT,
                "filename": TEST_RESUME_FILENAME,
                "engine_mode": "local_nlp",
            },
        )
        assert parse_resp.status_code == 200
        resume_id = parse_resp.json()["id"]

        # Generate standalone suggestions without any JD
        sugg_resp = client.post(
            f"/api/resumes/{resume_id}/suggestions",
            headers=headers,
            json={"regenerate": False, "engine_mode": "local_nlp"},
        )
        assert sugg_resp.status_code == 200
        report = sugg_resp.json()
        assert report["resume_id"] == resume_id
        assert 0.0 <= report["overall_ats_score"] <= 100.0
        assert report["suggested_headline"]
        assert report["suggested_summary"]
        assert len(report["section_feedback"]) >= 4
        assert len(report["bullet_rewrites"]) >= 1
        assert len(report["suggested_target_roles"]) >= 1
        assert report["engine_mode"] == "local_nlp"

        # Fetch cached suggestions
        get_resp = client.get(f"/api/resumes/{resume_id}/suggestions", headers=headers)
        assert get_resp.status_code == 200
        assert get_resp.json()["created_at"] == report["created_at"]


def test_resume_suggestions_uses_selected_ai_provider(monkeypatch) -> None:
    mock_payload = _AIResumeSuggestionPayload(
        overall_ats_score=89.5,
        overall_grade="Excellent",
        executive_summary="Strong full-stack engineering profile with measurable cloud impact.",
        top_strengths=["Quantified latency and release-time reductions."],
        critical_improvements=["Highlight architecture scale in projects."],
        suggested_headline="Senior Full-Stack Engineer | React • TypeScript • FastAPI • AWS",
        suggested_summary="Full-Stack Software Engineer with 4+ years building high-throughput React and FastAPI systems.",
        section_feedback=[
            ResumeSectionFeedback(
                section="Work Experience",
                status="Strong",
                feedback="Strong metrics across roles.",
                action_items=["Keep leading with impact metrics."],
            )
        ],
        bullet_rewrites=[
            BulletRewriteSuggestion(
                experience_title="Software Engineer",
                company="BrightCart Commerce",
                original_bullet="Developed checkout and inventory REST APIs in Node.js and Express.js.",
                suggested_bullet="Architected fault-tolerant checkout and inventory REST APIs in Node.js and Express.js, supporting peak order traffic.",
                reason="Adds architectural ownership and scale context.",
                impact_tag="Action Verb",
            )
        ],
        missing_resume_sections=[],
        skills_to_highlight_or_add=["System Design"],
        suggested_target_roles=[
            SuggestedTargetRole(
                role_title="Senior Full-Stack Engineer",
                fit_reason="Direct match across React, TypeScript, FastAPI, and AWS.",
                matching_strengths=["React", "TypeScript", "FastAPI", "AWS"],
            )
        ],
    )

    monkeypatch.setattr(
        "app.services.resume_advisor.generate_structured_json",
        lambda *args, **kwargs: mock_payload,
    )

    with TestClient(app) as client:
        headers = create_test_auth_headers(client)
        parse_resp = client.post(
            "/api/resumes/parse-text",
            headers=headers,
            json={
                "raw_text": TEST_RESUME_TEXT,
                "filename": TEST_RESUME_FILENAME,
                "engine_mode": "local_nlp",
            },
        )
        resume_id = parse_resp.json()["id"]

        resp = client.post(
            f"/api/resumes/{resume_id}/suggestions",
            json={"regenerate": True, "engine_mode": "ai"},
            headers={
                **headers,
                "X-AI-Provider": "openai",
                "X-AI-Model": "gpt-4o-mini",
                "X-AI-API-Key": "sk-test-key",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["overall_ats_score"] == 89.5
        assert data["engine_mode"] == "ai"
        assert data["model_used"] == "openai:gpt-4o-mini"
        assert data["suggested_target_roles"][0]["role_title"] == "Senior Full-Stack Engineer"


def test_resume_suggestions_404_for_missing_resume() -> None:
    with TestClient(app) as client:
        headers = create_test_auth_headers(client)
        resp = client.post(
            "/api/resumes/nonexistent-id/suggestions",
            headers=headers,
            json={"engine_mode": "local_nlp"},
        )
        assert resp.status_code == 404
