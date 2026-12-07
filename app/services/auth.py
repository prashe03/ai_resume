"""Authentication service using PBKDF2-HMAC-SHA256 password hashing, Google OAuth, and SQLite sessions."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx

from app.config import ROOT_DIR, settings
from app.database import (
    create_session,
    create_user,
    delete_session,
    get_user_by_session_token,
    get_user_record_by_email,
    link_google_to_user,
    upsert_google_user,
)
from app.models.schemas import AuthResponse, UserProfile

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_SESSION_TTL_DAYS = 7
_PBKDF2_ITERATIONS = 100_000


class AuthError(Exception):
    """Domain error raised for invalid credentials or registration conflicts."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def hash_password(password: str) -> str:
    """Hash a plaintext password using a random 16-byte salt and PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify plaintext password against stored PBKDF2 hash in constant time."""
    try:
        scheme, iter_str, salt, expected_digest = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
    except ValueError:
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(actual_digest, expected_digest)


def _issue_session(user: UserProfile) -> AuthResponse:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=_SESSION_TTL_DAYS)
    token = secrets.token_urlsafe(32)
    create_session(
        token=token,
        user_id=user.id,
        created_at=now.isoformat(),
        expires_at=expires.isoformat(),
    )
    return AuthResponse(token=token, user=user)


def register_user(
    name: str,
    email: str,
    password: str,
    role_title: Optional[str] = None,
) -> AuthResponse:
    """Register a new user account and immediately return an active session."""
    clean_email = email.strip().lower()
    if not _EMAIL_RE.match(clean_email):
        raise AuthError("Please enter a valid email address.", status_code=400)
    if len(name.strip()) < 2:
        raise AuthError("Please enter your full name (at least 2 characters).", status_code=400)
    if len(password) < 6:
        raise AuthError("Password must be at least 6 characters.", status_code=400)

    if get_user_record_by_email(clean_email) is not None:
        raise AuthError("An account with this email already exists. Please sign in.", status_code=409)

    user = create_user(
        user_id=str(uuid.uuid4()),
        name=name.strip(),
        email=clean_email,
        role_title=role_title,
        password_hash=hash_password(password),
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return _issue_session(user)


def login_user(email: str, password: str) -> AuthResponse:
    """Verify email and password and issue a new session token."""
    record = get_user_record_by_email(email)
    if not record:
        raise AuthError("Invalid email or password.", status_code=401)
    if record.get("auth_provider") == "google" and not record.get("password_hash"):
        raise AuthError(
            "This account uses Google Sign-In. Please click Continue with Google.",
            status_code=401,
        )
    if not verify_password(password, record["password_hash"]):
        raise AuthError("Invalid email or password.", status_code=401)

    user = UserProfile(
        id=record["id"],
        name=record["name"],
        email=record["email"],
        role_title=record["role_title"],
        avatar_url=record.get("avatar_url"),
        auth_provider=record.get("auth_provider", "local"),
        created_at=record["created_at"],
    )
    return _issue_session(user)


def _verify_google_id_token(credential: str) -> dict[str, Optional[str]]:
    """Validate a Google Identity Services ID token against Google's tokeninfo endpoint."""
    client_id = settings.google_client_id
    if not client_id:
        raise AuthError(
            "Google Sign-In is not configured on the server yet.",
            status_code=503,
        )

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": credential},
            )
    except Exception as exc:
        raise AuthError("Unable to verify Google token at this time.", status_code=502) from exc

    if resp.status_code != 200:
        raise AuthError("Invalid or expired Google credential.", status_code=401)

    info = resp.json()
    if info.get("aud") != client_id:
        raise AuthError("Google token audience mismatch.", status_code=401)
    if str(info.get("email_verified", "")).lower() != "true" or not info.get("email"):
        raise AuthError("Google account email is not verified.", status_code=401)

    return {
        "email": str(info["email"]).strip().lower(),
        "name": info.get("name") or str(info["email"]).split("@")[0],
        "avatar_url": info.get("picture"),
    }


def login_with_google(credential: str) -> AuthResponse:
    """Verify a Google Identity Services ID token and sign in or create the user."""
    verified = _verify_google_id_token(credential)
    user = upsert_google_user(
        user_id=str(uuid.uuid4()),
        name=verified["name"] or "User",
        email=verified["email"] or "",
        avatar_url=verified["avatar_url"],
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return _issue_session(user)


def link_google_account(user_id: str, credential: str) -> UserProfile:
    """Connect a verified Google account to an already authenticated user."""
    verified = _verify_google_id_token(credential)
    try:
        updated = link_google_to_user(
            user_id=user_id,
            google_email=verified["email"] or "",
            avatar_url=verified["avatar_url"],
        )
    except ValueError as exc:
        raise AuthError(str(exc), status_code=409) from exc

    if not updated:
        raise AuthError("User account not found.", status_code=404)
    return updated


def _validate_local_google_email(email: str) -> str:
    clean_email = email.strip().lower()
    if not _EMAIL_RE.match(clean_email):
        raise AuthError("Please enter a valid Google email address.", status_code=400)
    return clean_email


def login_with_local_google(email: str, name: Optional[str] = None) -> AuthResponse:
    """Connect a Google email locally when GOOGLE_CLIENT_ID is not yet configured."""
    if settings.google_client_id:
        raise AuthError(
            "Google OAuth is enabled; please sign in with the Google button.",
            status_code=403,
        )
    clean_email = _validate_local_google_email(email)
    clean_name = (name or "").strip() or clean_email.split("@")[0].replace(".", " ").title()
    user = upsert_google_user(
        user_id=str(uuid.uuid4()),
        name=clean_name,
        email=clean_email,
        avatar_url=None,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return _issue_session(user)


def link_local_google_account(user_id: str, email: str) -> UserProfile:
    """Link a Google email locally to an existing user when GOOGLE_CLIENT_ID is unset."""
    if settings.google_client_id:
        raise AuthError(
            "Google OAuth is enabled; connect via the Google sign-in button.",
            status_code=403,
        )
    clean_email = _validate_local_google_email(email)
    try:
        updated = link_google_to_user(
            user_id=user_id,
            google_email=clean_email,
            avatar_url=None,
        )
    except ValueError as exc:
        raise AuthError(str(exc), status_code=409) from exc

    if not updated:
        raise AuthError("User account not found.", status_code=404)
    return updated


def save_google_client_id(raw_client_id: str) -> str:
    """Persist GOOGLE_CLIENT_ID to .env and apply it immediately in runtime settings."""
    client_id = raw_client_id.strip()
    if not client_id or any(ch.isspace() for ch in client_id) or not client_id.endswith(".apps.googleusercontent.com"):
        raise AuthError(
            "Enter a valid Google OAuth Web Client ID ending in .apps.googleusercontent.com.",
            status_code=400,
        )

    env_path = ROOT_DIR / ".env"
    existing_lines = (
        env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    )
    updated_lines: list[str] = []
    replaced = False
    for line in existing_lines:
        if line.strip().startswith("GOOGLE_CLIENT_ID="):
            updated_lines.append(f"GOOGLE_CLIENT_ID={client_id}")
            replaced = True
        else:
            updated_lines.append(line)
    if not replaced:
        updated_lines.append(f"GOOGLE_CLIENT_ID={client_id}")

    env_path.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
    os.environ["GOOGLE_CLIENT_ID"] = client_id
    settings.google_client_id = client_id
    return client_id


def authenticate_token(token: str) -> Optional[UserProfile]:
    """Validate a Bearer token against SQLite sessions."""
    if not token or not token.strip():
        return None
    now_iso = datetime.now(timezone.utc).isoformat()
    return get_user_by_session_token(token.strip(), now_iso)


def logout_token(token: str) -> None:
    """Revoke an active session token."""
    if token and token.strip():
        delete_session(token.strip())
