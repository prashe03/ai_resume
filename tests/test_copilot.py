"""Tests for the AI Career Copilot (Job Strategy, Interview Q&A, Tailored Resume Builder)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app
from tests.conftest import (
    TEST_JD_TEXT,
    TEST_RESUME_FILENAME,
    TEST_RESUME_TEXT,
    create_test_auth_headers,
)


@pytest.fixture(autouse=True)
def _ensure_db() -> None:
    init_db()


def test_copilot_generate_and_cache_flow() -> None:
    with TestClient(app) as client:
        headers = create_test_auth_headers(client)
        res_resp = client.post(
            "/api/resumes/parse-text",
            headers=headers,
            json={
                "raw_text": TEST_RESUME_TEXT,
                "filename": TEST_RESUME_FILENAME,
                "engine_mode": "local_nlp",
            },
        )
        assert res_resp.status_code == 200
        resume_id = res_resp.json()["id"]

        match_resp = client.post(
            "/api/match/analyze",
            headers=headers,
            json={
                "resume_id": resume_id,
                "job_description": TEST_JD_TEXT,
                "engine_mode": "local_nlp",
            },
        )
        assert match_resp.status_code == 200
        match_data = match_resp.json()
        match_id = match_data["id"]

        gen_resp = client.post(
            "/api/copilot/generate",
            headers=headers,
            json={"match_id": match_id, "engine_mode": "local_nlp"},
        )
        assert gen_resp.status_code == 200
        copilot = gen_resp.json()

        # Verify job-landing strategy
        strategy = copilot["job_landing_strategy"]
        assert len(strategy["execution_pillars"]) == 4
        assert len(strategy["weekly_action_plan"]) == 4
        assert len(strategy["outreach_templates"]) >= 2
        assert "Alex Rivera" in strategy["outreach_templates"][0]["message"]

        # Verify interview Q&As across multiple categories
        questions = copilot["interview_questions"]
        assert len(questions) >= 6
        categories = {q["category"] for q in questions}
        assert "Technical" in categories
        assert "Behavioral (STAR)" in categories
        assert "Gap & Deep-Dive" in categories
        assert all(q["model_answer"] and q["why_asked"] for q in questions)

        # Verify tailored resume preserves real candidate data & avoids inventing missing skills
        tailored = copilot["tailored_resume"]
        assert tailored["full_name"] == "Alex Rivera"
        assert len(tailored["tailored_experience"]) >= 2
        assert "Alex Rivera" in tailored["markdown_text"]
        assert tailored["estimated_new_score"] >= match_data["scores"]["overall_score"]
        for missing_skill in match_data["skill_gap"]["missing_required"]:
            assert missing_skill in tailored["unclaimed_missing_skills"]

        # Verify cached GET endpoint
        get_resp = client.get(f"/api/copilot/{match_id}", headers=headers)
        assert get_resp.status_code == 200
        assert get_resp.json()["match_id"] == match_id

        # Clean up test match
        client.delete(f"/api/match/history/{match_id}", headers=headers)
