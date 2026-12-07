"""SQLite persistence layer for parsed resumes and match analyses."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Iterator, Optional

from app.config import DB_PATH
from app.models.schemas import (
    CareerCopilotBundle,
    MatchAnalysisResult,
    MatchHistorySummary,
    ParsedResume,
    ResumeSuggestionReport,
    UserProfile,
)


def init_db() -> None:
    """Create database tables if they do not yet exist."""
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resumes (
                id TEXT PRIMARY KEY,
                candidate_name TEXT NOT NULL,
                filename TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS match_analyses (
                id TEXT PRIMARY KEY,
                resume_id TEXT NOT NULL,
                candidate_name TEXT NOT NULL,
                job_title TEXT NOT NULL,
                company TEXT NOT NULL,
                overall_score REAL NOT NULL,
                fit_tier TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS career_copilots (
                match_id TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (match_id) REFERENCES match_analyses(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resume_suggestions (
                resume_id TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                role_title TEXT,
                password_hash TEXT NOT NULL,
                auth_provider TEXT NOT NULL DEFAULT 'local',
                avatar_url TEXT,
                google_email TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        existing_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        if "auth_provider" not in existing_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN auth_provider TEXT NOT NULL DEFAULT 'local'"
            )
        if "avatar_url" not in existing_cols:
            conn.execute("ALTER TABLE users ADD COLUMN avatar_url TEXT")
        if "google_email" not in existing_cols:
            conn.execute("ALTER TABLE users ADD COLUMN google_email TEXT")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()


@contextmanager
def _get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def save_resume(resume: ParsedResume) -> None:
    """Insert or replace a parsed resume record."""
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO resumes (id, candidate_name, filename, payload_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                resume.id,
                resume.contact.name,
                resume.filename,
                resume.model_dump_json(),
                resume.created_at,
            ),
        )
        conn.commit()


def get_resume(resume_id: str) -> Optional[ParsedResume]:
    """Fetch a parsed resume by ID."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT payload_json FROM resumes WHERE id = ?", (resume_id,)
        ).fetchone()
    if not row:
        return None
    return ParsedResume.model_validate_json(row["payload_json"])


def list_resumes(limit: int = 20) -> list[ParsedResume]:
    """List recently parsed resumes, newest first."""
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT payload_json FROM resumes ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [ParsedResume.model_validate_json(r["payload_json"]) for r in rows]


def save_match_analysis(result: MatchAnalysisResult) -> None:
    """Persist a completed match analysis."""
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO match_analyses
            (id, resume_id, candidate_name, job_title, company, overall_score, fit_tier, payload_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.id,
                result.resume_id,
                result.candidate_name,
                result.job_title,
                result.company,
                result.scores.overall_score,
                result.scores.fit_tier,
                result.model_dump_json(),
                result.created_at,
            ),
        )
        conn.commit()


def get_match_analysis(match_id: str) -> Optional[MatchAnalysisResult]:
    """Fetch a stored match analysis by ID."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT payload_json FROM match_analyses WHERE id = ?", (match_id,)
        ).fetchone()
    if not row:
        return None
    return MatchAnalysisResult.model_validate_json(row["payload_json"])


def list_match_history(limit: int = 30) -> list[MatchHistorySummary]:
    """Return lightweight summary rows for all match analyses."""
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, resume_id, candidate_name, job_title, company,
                   overall_score, fit_tier, payload_json, created_at
            FROM match_analyses
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    summaries: list[MatchHistorySummary] = []
    for row in rows:
        payload = json.loads(row["payload_json"])
        gap = payload.get("skill_gap", {})
        matched_count = len(gap.get("matched_required", [])) + len(
            gap.get("matched_preferred", [])
        )
        missing_count = len(gap.get("missing_required", [])) + len(
            gap.get("missing_preferred", [])
        )
        summaries.append(
            MatchHistorySummary(
                id=row["id"],
                resume_id=row["resume_id"],
                candidate_name=row["candidate_name"],
                job_title=row["job_title"],
                company=row["company"],
                overall_score=row["overall_score"],
                fit_tier=row["fit_tier"],
                matched_count=matched_count,
                missing_count=missing_count,
                engine_mode=payload.get("engine_mode", "local_nlp"),
                created_at=row["created_at"],
            )
        )
    return summaries


def delete_match_analysis(match_id: str) -> bool:
    """Delete a match analysis by ID. Returns True if a row was removed."""
    with _get_conn() as conn:
        conn.execute("DELETE FROM career_copilots WHERE match_id = ?", (match_id,))
        cursor = conn.execute("DELETE FROM match_analyses WHERE id = ?", (match_id,))
        conn.commit()
        return cursor.rowcount > 0


def save_career_copilot(bundle: CareerCopilotBundle) -> None:
    """Persist or replace a generated Career Copilot bundle for a match analysis."""
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO career_copilots (match_id, payload_json, created_at)
            VALUES (?, ?, ?)
            """,
            (bundle.match_id, bundle.model_dump_json(), bundle.created_at),
        )
        conn.commit()


def get_career_copilot(match_id: str) -> Optional[CareerCopilotBundle]:
    """Retrieve a cached Career Copilot bundle by match_id."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT payload_json FROM career_copilots WHERE match_id = ?",
            (match_id,),
        ).fetchone()
    if not row:
        return None
    return CareerCopilotBundle.model_validate_json(row["payload_json"])


def save_resume_suggestions(report: ResumeSuggestionReport) -> None:
    """Persist or replace standalone resume review & rewrite suggestions."""
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO resume_suggestions (resume_id, payload_json, created_at)
            VALUES (?, ?, ?)
            """,
            (report.resume_id, report.model_dump_json(), report.created_at),
        )
        conn.commit()


def get_resume_suggestions(resume_id: str) -> Optional[ResumeSuggestionReport]:
    """Retrieve cached standalone resume suggestions by resume_id."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT payload_json FROM resume_suggestions WHERE resume_id = ?",
            (resume_id,),
        ).fetchone()
    if not row:
        return None
    return ResumeSuggestionReport.model_validate_json(row["payload_json"])


def _row_to_user_profile(row: sqlite3.Row) -> UserProfile:
    keys = row.keys()
    return UserProfile(
        id=row["id"],
        name=row["name"],
        email=row["email"],
        role_title=row["role_title"],
        avatar_url=row["avatar_url"] if "avatar_url" in keys else None,
        google_email=row["google_email"] if "google_email" in keys else None,
        auth_provider=row["auth_provider"] if "auth_provider" in keys else "local",
        created_at=row["created_at"],
    )


def create_user(
    user_id: str,
    name: str,
    email: str,
    role_title: Optional[str],
    password_hash: str,
    created_at: str,
    auth_provider: str = "local",
    avatar_url: Optional[str] = None,
    google_email: Optional[str] = None,
) -> UserProfile:
    """Persist a new user account in SQLite."""
    normalized_email = email.strip().lower()
    normalized_google = google_email.strip().lower() if google_email else None
    clean_role = role_title.strip() if role_title and role_title.strip() else None
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO users (id, name, email, role_title, password_hash, auth_provider, avatar_url, google_email, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                name.strip(),
                normalized_email,
                clean_role,
                password_hash,
                auth_provider,
                avatar_url,
                normalized_google,
                created_at,
            ),
        )
        conn.commit()
    return UserProfile(
        id=user_id,
        name=name.strip(),
        email=normalized_email,
        role_title=clean_role,
        avatar_url=avatar_url,
        google_email=normalized_google,
        auth_provider=auth_provider,
        created_at=created_at,
    )


def get_user_record_by_google_email(google_email: str) -> Optional[dict]:
    """Fetch user row matching a primary email or linked Google email."""
    normalized = google_email.strip().lower()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, role_title, password_hash, auth_provider, avatar_url, google_email, created_at FROM users WHERE email = ? OR LOWER(google_email) = ?",
            (normalized, normalized),
        ).fetchone()
    if not row:
        return None
    return dict(row)


def upsert_google_user(
    user_id: str,
    name: str,
    email: str,
    avatar_url: Optional[str],
    created_at: str,
) -> UserProfile:
    """Create or link a Google-authenticated user in SQLite."""
    normalized_email = email.strip().lower()
    existing = get_user_record_by_google_email(normalized_email)
    if existing:
        next_name = existing["name"] or name.strip()
        next_avatar = avatar_url or existing.get("avatar_url")
        next_google = existing.get("google_email") or normalized_email
        with _get_conn() as conn:
            conn.execute(
                "UPDATE users SET name = ?, avatar_url = ?, google_email = ? WHERE id = ?",
                (next_name, next_avatar, next_google, existing["id"]),
            )
            conn.commit()
        return get_user_by_id(existing["id"])  # type: ignore[return-value]

    return create_user(
        user_id=user_id,
        name=name.strip() or normalized_email.split("@")[0],
        email=normalized_email,
        role_title=None,
        password_hash="",
        created_at=created_at,
        auth_provider="google",
        avatar_url=avatar_url,
        google_email=normalized_email,
    )


def link_google_to_user(
    user_id: str,
    google_email: str,
    avatar_url: Optional[str],
) -> Optional[UserProfile]:
    """Link a verified Google email onto an existing user account."""
    normalized = google_email.strip().lower()
    with _get_conn() as conn:
        conflict = conn.execute(
            "SELECT id FROM users WHERE id != ? AND (email = ? OR LOWER(google_email) = ?)",
            (user_id, normalized, normalized),
        ).fetchone()
        if conflict:
            raise ValueError("This Google account is already connected to another account.")
        row = conn.execute(
            "SELECT avatar_url FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return None
        next_avatar = avatar_url or row["avatar_url"]
        conn.execute(
            "UPDATE users SET google_email = ?, avatar_url = ? WHERE id = ?",
            (normalized, next_avatar, user_id),
        )
        conn.commit()
    return get_user_by_id(user_id)


def get_user_record_by_email(email: str) -> Optional[dict]:
    """Fetch user row including password_hash for login verification."""
    normalized_email = email.strip().lower()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, role_title, password_hash, auth_provider, avatar_url, google_email, created_at FROM users WHERE email = ?",
            (normalized_email,),
        ).fetchone()
    if not row:
        return None
    return dict(row)


def get_user_by_id(user_id: str) -> Optional[UserProfile]:
    """Fetch public user profile by user ID."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, role_title, auth_provider, avatar_url, google_email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return _row_to_user_profile(row) if row else None


def update_user_profile(
    user_id: str, name: Optional[str], role_title: Optional[str]
) -> Optional[UserProfile]:
    """Update saved name and/or role_title for a user."""
    existing = get_user_by_id(user_id)
    if not existing:
        return None
    next_name = name.strip() if name and name.strip() else existing.name
    next_role = (
        role_title.strip()
        if role_title is not None and role_title.strip()
        else (None if role_title == "" else existing.role_title)
    )
    with _get_conn() as conn:
        conn.execute(
            "UPDATE users SET name = ?, role_title = ? WHERE id = ?",
            (next_name, next_role, user_id),
        )
        conn.commit()
    return get_user_by_id(user_id)


def create_session(
    token: str, user_id: str, created_at: str, expires_at: str
) -> None:
    """Persist a login session token."""
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sessions (token, user_id, created_at, expires_at)
            VALUES (?, ?, ?, ?)
            """,
            (token, user_id, created_at, expires_at),
        )
        conn.commit()


def get_user_by_session_token(token: str, now_iso: str) -> Optional[UserProfile]:
    """Return the user associated with an active, non-expired session token."""
    with _get_conn() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.name, u.email, u.role_title, u.auth_provider, u.avatar_url, u.google_email, u.created_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND s.expires_at > ?
            """,
            (token, now_iso),
        ).fetchone()
    return _row_to_user_profile(row) if row else None


def delete_session(token: str) -> None:
    """Revoke a session token on logout."""
    with _get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()

