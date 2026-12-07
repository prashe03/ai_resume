"""Integration tests for FastAPI endpoints, matching engine, and SQLite history."""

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


def test_full_parse_match_and_history_flow() -> None:
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        headers = create_test_auth_headers(client)

        # 1. Parse resume via text endpoint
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
        resume_data = res_resp.json()
        resume_id = resume_data["id"]
        assert resume_data["contact"]["name"] == "Alex Rivera"

        # 2. Match against JD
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
        assert 0.0 <= match_data["scores"]["overall_score"] <= 100.0
        assert "Python" in match_data["skill_gap"]["matched_required"]
        missing_all = (
            match_data["skill_gap"]["missing_required"]
            + match_data["skill_gap"]["missing_preferred"]
        )
        assert len(missing_all) > 0
        assert len(match_data["learning_roadmap"]) == len(missing_all)
        assert len(match_data["resume_tips"]) > 0

        # 3. Verify history retrieval and deletion
        history_resp = client.get("/api/match/history", headers=headers)
        assert history_resp.status_code == 200
        history_ids = [item["id"] for item in history_resp.json()]
        assert match_data["id"] in history_ids

        del_resp = client.delete(f"/api/match/history/{match_data['id']}", headers=headers)
        assert del_resp.status_code == 200
        assert del_resp.json()["deleted"] is True


def test_upload_txt_resume_multipart() -> None:
    with TestClient(app) as client:
        headers = create_test_auth_headers(client)
        resp = client.post(
            "/api/resumes/parse",
            headers=headers,
            files={
                "file": (
                    "candidate.txt",
                    b"Taylor Brooks\ntaylor@example.com\nSkills: Python, FastAPI, Docker, PostgreSQL, AWS\nExperience: 3 years Backend Engineer.",
                    "text/plain",
                )
            },
            data={"engine_mode": "local_nlp"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["contact"]["name"] == "Taylor Brooks"
        assert "FastAPI" in data["skills"]
