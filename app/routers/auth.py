"""Authentication and user profile endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.database import update_user_profile
from app.dependencies import get_current_user
from app.models.schemas import (
    AuthConfigResponse,
    AuthResponse,
    GoogleAuthRequest,
    GoogleClientConfigRequest,
    GoogleLocalConnectRequest,
    UserLoginRequest,
    UserProfile,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)
from app.services.auth import (
    AuthError,
    authenticate_token,
    link_google_account,
    link_local_google_account,
    login_user,
    login_with_google,
    login_with_local_google,
    logout_token,
    register_user,
    save_google_client_id,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
_bearer_scheme = HTTPBearer(auto_error=False)


@router.get("/config", response_model=AuthConfigResponse)
def auth_config() -> AuthConfigResponse:
    """Return authentication provider configuration for the login screen."""
    return AuthConfigResponse(
        google_enabled=bool(settings.google_client_id),
        google_client_id=settings.google_client_id,
    )


@router.post("/register", response_model=AuthResponse)
def register(payload: UserRegisterRequest) -> AuthResponse:
    """Create a new user account, save credentials in SQLite, and issue a session token."""
    try:
        return register_user(
            name=payload.name,
            email=payload.email,
            password=payload.password,
            role_title=payload.role_title,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/login", response_model=AuthResponse)
def login(payload: UserLoginRequest) -> AuthResponse:
    """Verify user credentials and return a session token + user profile."""
    try:
        return login_user(email=payload.email, password=payload.password)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/google", response_model=AuthResponse)
def google_login(payload: GoogleAuthRequest) -> AuthResponse:
    """Verify a Google ID token and issue an app session token."""
    try:
        return login_with_google(payload.credential)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/google/config", response_model=AuthConfigResponse)
def configure_google_oauth(
    payload: GoogleClientConfigRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> AuthConfigResponse:
    """Configure GOOGLE_CLIENT_ID on initial setup or by an authenticated user."""
    if settings.google_client_id:
        user = (
            authenticate_token(credentials.credentials)
            if credentials and credentials.credentials
            else None
        )
        if not user:
            raise HTTPException(
                status_code=403,
                detail="Sign in before updating an existing Google Client ID.",
            )
    try:
        saved_id = save_google_client_id(payload.client_id)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return AuthConfigResponse(google_enabled=True, google_client_id=saved_id)


@router.post("/google/link", response_model=UserProfile)
def link_google(
    payload: GoogleAuthRequest,
    current_user: UserProfile = Depends(get_current_user),
) -> UserProfile:
    """Verify a Google ID token and connect that Google account to the active user."""
    try:
        return link_google_account(current_user.id, payload.credential)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/google/local", response_model=AuthResponse)
def google_local_login(payload: GoogleLocalConnectRequest) -> AuthResponse:
    """Connect a Google email locally when GOOGLE_CLIENT_ID is not yet configured."""
    try:
        return login_with_local_google(email=payload.email, name=payload.name)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/google/local/link", response_model=UserProfile)
def link_google_local(
    payload: GoogleLocalConnectRequest,
    current_user: UserProfile = Depends(get_current_user),
) -> UserProfile:
    """Link a Google email locally to the signed-in user when GOOGLE_CLIENT_ID is unset."""
    try:
        return link_local_google_account(current_user.id, email=payload.email)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/me", response_model=UserProfile)
def fetch_current_user(current_user: UserProfile = Depends(get_current_user)) -> UserProfile:
    """Return the currently authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserProfile)
def edit_current_user(
    payload: UserProfileUpdateRequest,
    current_user: UserProfile = Depends(get_current_user),
) -> UserProfile:
    """Update the authenticated user's saved name or role title."""
    updated = update_user_profile(
        user_id=current_user.id,
        name=payload.name,
        role_title=payload.role_title,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    return updated


@router.post("/logout")
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> dict[str, bool]:
    """Revoke the active session token."""
    if credentials and credentials.credentials:
        logout_token(credentials.credentials)
    return {"logged_out": True}
