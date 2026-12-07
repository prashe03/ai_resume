"""Tests for user registration, login, session persistence, profile updates, and route protection."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app


@pytest.fixture(autouse=True)
def _ensure_db() -> None:
    init_db()


def test_protected_routes_require_auth() -> None:
    with TestClient(app) as client:
        assert client.get("/api/auth/me").status_code == 401
        assert (
            client.post(
                "/api/resumes/parse-text",
                json={"raw_text": "x" * 60, "filename": "r.txt"},
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/api/match/analyze",
                json={"resume_id": "123", "job_description": "y" * 60},
            ).status_code
            == 401
        )


def test_register_login_profile_and_logout_flow() -> None:
    email = f"alex-{uuid.uuid4().hex[:8]}@example.com"
    with TestClient(app) as client:
        # 1. Register user
        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Alex Rivera",
                "email": email,
                "password": "secret123",
                "role_title": "Full-Stack Engineer",
            },
        )
        assert reg.status_code == 200
        reg_data = reg.json()
        assert reg_data["user"]["name"] == "Alex Rivera"
        assert reg_data["user"]["email"] == email
        assert reg_data["user"]["role_title"] == "Full-Stack Engineer"
        assert reg_data["token"]

        # 2. Duplicate registration returns 409
        dup = client.post(
            "/api/auth/register",
            json={"name": "Alex", "email": email, "password": "secret123"},
        )
        assert dup.status_code == 409

        # 3. Invalid password returns 401
        bad_login = client.post(
            "/api/auth/login",
            json={"email": email, "password": "wrong-password"},
        )
        assert bad_login.status_code == 401

        # 4. Valid login returns new session token & saved profile
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": "secret123"},
        )
        assert login.status_code == 200
        token = login.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 5. Fetch & update saved profile
        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == email

        updated = client.patch(
            "/api/auth/me",
            headers=headers,
            json={"name": "Alex M. Rivera", "role_title": "Staff Engineer"},
        )
        assert updated.status_code == 200
        assert updated.json()["name"] == "Alex M. Rivera"
        assert updated.json()["role_title"] == "Staff Engineer"

        # 6. Logout revokes token
        out = client.post("/api/auth/logout", headers=headers)
        assert out.status_code == 200
        assert out.json()["logged_out"] is True
        assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_google_auth_config_and_login_flow(monkeypatch) -> None:
    google_email = f"google-{uuid.uuid4().hex[:8]}@gmail.com"
    client_id = "test-google-client-id.apps.googleusercontent.com"

    class _FakeTokenInfoResp:
        def __init__(self, status_code: int, payload: dict) -> None:
            self.status_code = status_code
            self._payload = payload

        def json(self) -> dict:
            return self._payload

    class _FakeHttpxClient:
        def __init__(self, timeout: float = 10.0) -> None:
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def get(self, url: str, params: dict) -> _FakeTokenInfoResp:
            if params.get("id_token") == "wrong-aud-token":
                return _FakeTokenInfoResp(
                    200,
                    {
                        "aud": "other-client",
                        "email": google_email,
                        "email_verified": "true",
                    },
                )
            return _FakeTokenInfoResp(
                200,
                {
                    "aud": client_id,
                    "email": google_email,
                    "email_verified": "true",
                    "name": "Maya Google",
                    "picture": "https://lh3.googleusercontent.com/a/test-avatar",
                },
            )

    monkeypatch.setattr("app.services.auth.settings.google_client_id", client_id)
    monkeypatch.setattr("app.services.auth.httpx.Client", _FakeHttpxClient)

    with TestClient(app) as client:
        cfg = client.get("/api/auth/config")
        assert cfg.status_code == 200
        assert cfg.json()["google_enabled"] is True
        assert cfg.json()["google_client_id"] == client_id

        bad_aud = client.post(
            "/api/auth/google", json={"credential": "wrong-aud-token"}
        )
        assert bad_aud.status_code == 401

        ok = client.post(
            "/api/auth/google", json={"credential": "valid-google-id-token"}
        )
        assert ok.status_code == 200
        data = ok.json()
        assert data["user"]["email"] == google_email
        assert data["user"]["name"] == "Maya Google"
        assert data["user"]["auth_provider"] == "google"
        assert data["user"]["avatar_url"] == "https://lh3.googleusercontent.com/a/test-avatar"

        # Verify issued token grants access to /api/auth/me
        me = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {data['token']}"}
        )
        assert me.status_code == 200
        assert me.json()["email"] == google_email

        # Password login for Google-only account returns helpful 401
        pw_attempt = client.post(
            "/api/auth/login",
            json={"email": google_email, "password": "any-password"},
        )
        assert pw_attempt.status_code == 401
        assert "Google Sign-In" in pw_attempt.json()["detail"]


def test_google_client_config_and_account_linking(monkeypatch, tmp_path) -> None:
    local_email = f"local-{uuid.uuid4().hex[:8]}@example.com"
    second_email = f"other-{uuid.uuid4().hex[:8]}@example.com"
    linked_gmail = f"linked-{uuid.uuid4().hex[:8]}@gmail.com"
    new_client_id = "1234567890-testclient.apps.googleusercontent.com"

    class _FakeTokenInfoResp:
        def __init__(self, status_code: int, payload: dict) -> None:
            self.status_code = status_code
            self._payload = payload

        def json(self) -> dict:
            return self._payload

    class _FakeHttpxClient:
        def __init__(self, timeout: float = 10.0) -> None:
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def get(self, url: str, params: dict) -> _FakeTokenInfoResp:
            return _FakeTokenInfoResp(
                200,
                {
                    "aud": new_client_id,
                    "email": linked_gmail,
                    "email_verified": "true",
                    "name": "Local Linked User",
                    "picture": "https://lh3.googleusercontent.com/a/linked-avatar",
                },
            )

    monkeypatch.setattr("app.services.auth.ROOT_DIR", tmp_path)
    monkeypatch.setattr("app.services.auth.settings.google_client_id", "")
    monkeypatch.setattr("app.routers.auth.settings.google_client_id", "")
    monkeypatch.setattr("app.services.auth.httpx.Client", _FakeHttpxClient)

    with TestClient(app) as client:
        # Invalid client ID rejected
        bad_cfg = client.post(
            "/api/auth/google/config", json={"client_id": "invalid-client-id"}
        )
        assert bad_cfg.status_code == 400

        # First-time setup succeeds and writes to .env immediately
        ok_cfg = client.post(
            "/api/auth/google/config", json={"client_id": new_client_id}
        )
        assert ok_cfg.status_code == 200
        assert ok_cfg.json()["google_enabled"] is True
        assert ok_cfg.json()["google_client_id"] == new_client_id
        assert f"GOOGLE_CLIENT_ID={new_client_id}" in (tmp_path / ".env").read_text(encoding="utf-8")

        # Anonymous overwrite blocked once configured
        anon_overwrite = client.post(
            "/api/auth/google/config",
            json={"client_id": "9999999999-other.apps.googleusercontent.com"},
        )
        assert anon_overwrite.status_code == 403

        # Register local user and link Google account from Profile
        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Local Owner",
                "email": local_email,
                "password": "Password123!",
            },
        )
        assert reg.status_code == 200
        owner_data = reg.json()
        owner_headers = {"Authorization": f"Bearer {owner_data['token']}"}

        link_res = client.post(
            "/api/auth/google/link",
            headers=owner_headers,
            json={"credential": "valid-google-id-token"},
        )
        assert link_res.status_code == 200
        linked_user = link_res.json()
        assert linked_user["id"] == owner_data["user"]["id"]
        assert linked_user["google_email"] == linked_gmail
        assert linked_user["avatar_url"] == "https://lh3.googleusercontent.com/a/linked-avatar"

        # Another user cannot link the same Google email (409 Conflict)
        reg2 = client.post(
            "/api/auth/register",
            json={
                "name": "Other User",
                "email": second_email,
                "password": "Password123!",
            },
        )
        other_headers = {"Authorization": f"Bearer {reg2.json()['token']}"}
        dup_link = client.post(
            "/api/auth/google/link",
            headers=other_headers,
            json={"credential": "valid-google-id-token"},
        )
        assert dup_link.status_code == 409

        # Future Google Sign-In logs directly into the linked owner account
        google_signin = client.post(
            "/api/auth/google",
            json={"credential": "valid-google-id-token"},
        )
        assert google_signin.status_code == 200
        assert google_signin.json()["user"]["id"] == owner_data["user"]["id"]
        assert google_signin.json()["user"]["email"] == local_email
        assert google_signin.json()["user"]["google_email"] == linked_gmail

        # Local Google connect endpoints are disabled once real GOOGLE_CLIENT_ID is set
        local_blocked = client.post(
            "/api/auth/google/local",
            json={"email": "blocked@gmail.com", "name": "Blocked"},
        )
        assert local_blocked.status_code == 403


def test_local_google_connect_and_profile_link(monkeypatch) -> None:
    quick_gmail = f"quick-{uuid.uuid4().hex[:8]}@gmail.com"
    local_email = f"member-{uuid.uuid4().hex[:8]}@example.com"
    linked_gmail = f"member-gmail-{uuid.uuid4().hex[:8]}@gmail.com"

    monkeypatch.setattr("app.services.auth.settings.google_client_id", "")

    with TestClient(app) as client:
        res = client.post(
            "/api/auth/google/local",
            json={"email": quick_gmail, "name": "Quick Tester"},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["user"]["email"] == quick_gmail
        assert data["user"]["google_email"] == quick_gmail
        assert data["user"]["auth_provider"] == "google"

        # Register a standard account and link another gmail locally from profile
        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Standard Member",
                "email": local_email,
                "password": "Password123!",
            },
        )
        assert reg.status_code == 200
        token = reg.json()["token"]
        user_id = reg.json()["user"]["id"]

        linked = client.post(
            "/api/auth/google/local/link",
            headers={"Authorization": f"Bearer {token}"},
            json={"email": linked_gmail},
        )
        assert linked.status_code == 200
        assert linked.json()["google_email"] == linked_gmail

        # Signing in again via local Google with linked_gmail restores the same user
        relogin = client.post(
            "/api/auth/google/local",
            json={"email": linked_gmail},
        )
        assert relogin.status_code == 200
        assert relogin.json()["user"]["id"] == user_id
