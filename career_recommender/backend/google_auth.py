"""Sign in with Google.

The frontend uses Google Identity Services to get an ID token (a signed JWT) in
the browser and posts it here. We verify that token server-side against Google's
public keys, then issue the same application JWT that /auth/login issues, so
every existing route keeps working untouched.

Product decision (2026-12-17): only Gmail addresses may use this path. Google is
authoritative for @gmail.com, but for a college or company domain the address can
outlive the person, so those accounts keep email + password sign-in.

Configuration: GOOGLE_CLIENT_ID (the public OAuth web client ID). With it unset
the endpoint refuses every request, so a deployment without the env var behaves
exactly as before.
"""
import logging
import os
import secrets
import time
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from jose import jwt
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import schemas
from auth import create_access_token, get_password_hash
from database import get_db
from models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}
ALLOWED_EMAIL_DOMAINS = {"gmail.com", "googlemail.com"}
DEFAULT_CACHE_SECONDS = 3600
GOOGLE_DOMAIN_MESSAGE = (
    "Google sign-in works only for @gmail.com accounts. "
    "Please sign in with your email and password instead."
)

_jwks_cache: dict[str, Any] = {"keys": None, "expires_at": 0.0}


def google_client_id() -> str | None:
    """The configured OAuth client ID, or None when Google sign-in is off."""
    value = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    return value or None


def _cache_seconds(response: httpx.Response) -> int:
    """How long Google says the signing keys can be cached."""
    header = response.headers.get("cache-control", "")
    for part in header.split(","):
        part = part.strip()
        if part.startswith("max-age="):
            try:
                return max(300, min(int(part.split("=", 1)[1]), 86400))
            except ValueError:
                break
    return DEFAULT_CACHE_SECONDS


def fetch_google_jwks(force: bool = False) -> dict[str, Any]:
    """Google's current signing keys, cached for as long as Google allows."""
    now = time.time()
    if not force and _jwks_cache["keys"] and _jwks_cache["expires_at"] > now:
        return _jwks_cache["keys"]

    response = httpx.get(GOOGLE_CERTS_URL, timeout=10.0)
    response.raise_for_status()
    keys = response.json()
    if not isinstance(keys, dict) or not keys.get("keys"):
        raise ValueError("Google returned no signing keys.")

    _jwks_cache["keys"] = keys
    _jwks_cache["expires_at"] = now + _cache_seconds(response)
    return keys


def verify_google_id_token(credential: str, client_id: str) -> dict[str, Any]:
    """Verify a Google ID token and return its claims, or raise 401."""
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Google sign-in could not be verified. Please try again.",
    )

    try:
        header = jwt.get_unverified_header(credential)
    except Exception as exc:  # malformed token
        raise invalid from exc

    kid = header.get("kid")
    try:
        jwks = fetch_google_jwks()
        if kid and not any(key.get("kid") == kid for key in jwks.get("keys", [])):
            # Google rotated its keys; refresh once before giving up.
            jwks = fetch_google_jwks(force=True)
        claims = jwt.decode(
            credential,
            jwks,
            algorithms=["RS256"],
            audience=client_id,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("Google ID token rejected: %s", exc)
        raise invalid from exc

    if claims.get("iss") not in GOOGLE_ISSUERS:
        logger.warning("Google ID token had an unexpected issuer: %s", claims.get("iss"))
        raise invalid

    email_verified = claims.get("email_verified")
    if email_verified is not True and str(email_verified).lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google has not verified this email address, so sign-in was refused.",
        )

    return claims


def _display_name(claims: dict[str, Any], email: str) -> str:
    name = str(claims.get("name") or "").strip()
    if 2 <= len(name) <= 120:
        return name
    local_part = email.split("@", 1)[0].replace(".", " ").strip()
    return (local_part or "NextStep user")[:120]


@router.post("/google", response_model=schemas.GoogleAuthResponse)
def google_signin(payload: schemas.GoogleAuthRequest, db: Session = Depends(get_db)):
    """Exchange a verified Google ID token for the app's own JWT."""
    client_id = google_client_id()
    if not client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on this server.",
        )

    claims = verify_google_id_token(payload.credential, client_id)

    email = str(claims.get("email") or "").strip().lower()
    if "@" not in email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google did not share an email address for this account.",
        )

    domain = email.rsplit("@", 1)[1]
    if domain not in ALLOWED_EMAIL_DOMAINS:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=GOOGLE_DOMAIN_MESSAGE)

    user = db.query(User).filter(func.lower(User.email) == email).first()
    is_new_user = False

    if user is None:
        user = User(
            full_name=_display_name(claims, email),
            email=email,
            # No password is known to anyone: a Google user signs in with Google
            # and can set a password later through Forgot password.
            hashed_password=get_password_hash(secrets.token_urlsafe(32)),
        )
        db.add(user)
        try:
            db.commit()
            is_new_user = True
        except IntegrityError:
            # Two sign-ins raced; the other one created the row.
            db.rollback()
            user = db.query(User).filter(func.lower(User.email) == email).first()
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Could not create your account. Please try again.",
                )
        else:
            db.refresh(user)

    token = create_access_token({"sub": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user,
        "is_new_user": is_new_user,
    }
