"""
Authentication & session management for ISCD.
Cookie-based sessions using itsdangerous signed tokens.
"""

import time
from typing import Optional

import bcrypt
from fastapi import Request, HTTPException, status
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from app.config import get_config


# ---------------------------------------------------------------------------
# Password verification
# ---------------------------------------------------------------------------

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a plaintext password against a bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


# ---------------------------------------------------------------------------
# Session token helpers
# ---------------------------------------------------------------------------

SESSION_COOKIE_NAME = "iscd_session"


def _get_serializer() -> URLSafeTimedSerializer:
    cfg = get_config()
    return URLSafeTimedSerializer(cfg.app.secret_key)


def create_session_token(username: str) -> str:
    """Create a signed session token containing the username."""
    s = _get_serializer()
    return s.dumps({"user": username})


def validate_session_token(token: str) -> Optional[str]:
    """
    Validate a session token. Returns the username if valid, None otherwise.
    Respects the configured session timeout.
    """
    cfg = get_config()
    max_age = cfg.app.session_timeout_minutes * 60
    s = _get_serializer()
    try:
        data = s.loads(token, max_age=max_age)
        return data.get("user")
    except (BadSignature, SignatureExpired):
        return None


# ---------------------------------------------------------------------------
# Auth helpers for routes
# ---------------------------------------------------------------------------

def authenticate_user(username: str, password: str) -> bool:
    """Check credentials against the user config."""
    cfg = get_config()
    for user in cfg.users:
        if user.username == username:
            return verify_password(password, user.password_hash)
    return False


def get_current_user(request: Request) -> str:
    """
    Extract the current user from the session cookie.
    Raises HTTPException 401 if not authenticated.
    """
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    username = validate_session_token(token)
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid",
        )
    return username
