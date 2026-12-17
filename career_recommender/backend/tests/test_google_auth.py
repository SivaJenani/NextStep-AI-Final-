"""Sign in with Google: endpoint tests with light dependencies only.

They build a tiny FastAPI app around the real google_auth router, the real auth
helpers, the real models and a throwaway SQLite database, so they run without
the ML stack that main.py imports at module load.

Run from career_recommender/backend:
    python -m pytest tests/test_google_auth.py -q
"""
import os
import sys
import time
import uuid
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = Path(__file__).resolve().parent / "test_google_auth.sqlite3"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ.pop("GOOGLE_CLIENT_ID", None)

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from jose import jwk, jwt
from sqlalchemy.orm import Session

import google_auth
import models
from auth import authenticate_user, create_access_token, get_current_user, get_password_hash, verify_password
from database import Base, SessionLocal, engine

CLIENT_ID = "test-client-id.apps.googleusercontent.com"
OTHER_CLIENT_ID = "someone-elses-app.apps.googleusercontent.com"


def _keypair():
    """A private key for signing test tokens and its public half for the JWKS."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_pem = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return private_pem, public_pem


SIGNING_KEY, SIGNING_PUBLIC = _keypair()
OTHER_KEY, _OTHER_PUBLIC = _keypair()
# Shaped like Google's /oauth2/v3/certs response: public keys only.
PUBLIC_JWKS = {
    "keys": [
        dict(jwk.construct(SIGNING_PUBLIC, "RS256").to_dict(), kid="test-kid", alg="RS256", use="sig"),
    ]
}


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", CLIENT_ID)
    monkeypatch.setattr(google_auth, "fetch_google_jwks", lambda force=False: PUBLIC_JWKS)

    app = FastAPI()
    app.include_router(google_auth.router)

    @app.get("/me")
    def me(user: models.User = Depends(get_current_user)):
        return {"email": user.email, "id": user.id}

    with TestClient(app) as test_client:
        yield test_client


def google_token(**overrides):
    now = int(time.time())
    claims = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": uuid.uuid4().hex,
        "email": f"user{uuid.uuid4().hex[:10]}@gmail.com",
        "email_verified": True,
        "name": "Test Gmail User",
        "iat": now,
        "exp": now + 600,
    }
    claims.update(overrides)
    key = overrides.pop("_key", None) or SIGNING_KEY
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-kid"})


def _session() -> Session:
    return SessionLocal()


# ---------------------------------------------------------------- happy paths
def test_new_gmail_user_is_created_and_token_works(client):
    email = f"new{uuid.uuid4().hex[:8]}@gmail.com"
    response = client.post("/auth/google", json={"credential": google_token(email=email)})
    assert response.status_code == 200, response.text

    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["is_new_user"] is True
    assert body["user"]["email"] == email
    assert body["user"]["full_name"] == "Test Gmail User"

    # The app's own JWT is accepted by the existing auth dependency.
    me = client.get("/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == email

    # The stored password hash is real bcrypt but nobody knows the password.
    session = _session()
    try:
        user = session.query(models.User).filter(models.User.email == email).first()
        assert user is not None
        assert verify_password("", user.hashed_password) is False
        assert authenticate_user(session, email, "anything") is None
    finally:
        session.close()


def test_existing_password_account_is_linked_not_duplicated(client):
    email = f"existing{uuid.uuid4().hex[:8]}@gmail.com"
    session = _session()
    try:
        user = models.User(full_name="Existing User", email=email, hashed_password=get_password_hash("Secret@123"))
        session.add(user)
        session.commit()
        session.refresh(user)
        user_id = user.id
    finally:
        session.close()

    response = client.post("/auth/google", json={"credential": google_token(email=email, name="Google Name")})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["is_new_user"] is False
    assert body["user"]["id"] == user_id
    # Password login is untouched by the Google link.
    assert body["user"]["full_name"] == "Existing User"

    session = _session()
    try:
        assert authenticate_user(session, email, "Secret@123") is not None
        assert session.query(models.User).filter(models.User.email == email).count() == 1
    finally:
        session.close()


def test_googlemail_alias_is_accepted(client):
    email = f"alias{uuid.uuid4().hex[:8]}@googlemail.com"
    response = client.post("/auth/google", json={"credential": google_token(email=email)})
    assert response.status_code == 200, response.text
    assert response.json()["user"]["email"] == email


# ------------------------------------------------------------------- refusals
def test_non_gmail_account_is_refused(client):
    response = client.post("/auth/google", json={"credential": google_token(email="student@annauniv.edu")})
    assert response.status_code == 403, response.text
    assert "@gmail.com" in response.json()["detail"]
    assert "password" in response.json()["detail"].lower()


def test_wrong_audience_is_refused(client):
    response = client.post("/auth/google", json={"credential": google_token(aud=OTHER_CLIENT_ID)})
    assert response.status_code == 401


def test_expired_token_is_refused(client):
    now = int(time.time())
    response = client.post("/auth/google", json={"credential": google_token(iat=now - 7200, exp=now - 3600)})
    assert response.status_code == 401


def test_unverified_email_is_refused(client):
    response = client.post("/auth/google", json={"credential": google_token(email_verified=False)})
    assert response.status_code == 401
    assert "verified" in response.json()["detail"].lower()


def test_token_signed_by_another_key_is_refused(client):
    forged = jwt.encode(
        {
            "iss": "https://accounts.google.com",
            "aud": CLIENT_ID,
            "sub": uuid.uuid4().hex,
            "email": f"forged{uuid.uuid4().hex[:8]}@gmail.com",
            "email_verified": True,
            "exp": int(time.time()) + 600,
        },
        OTHER_KEY,
        algorithm="RS256",
        headers={"kid": "test-kid"},
    )
    response = client.post("/auth/google", json={"credential": forged})
    assert response.status_code == 401


def test_wrong_issuer_is_refused(client):
    response = client.post("/auth/google", json={"credential": google_token(iss="https://evil.example.com")})
    assert response.status_code == 401


def test_unset_client_id_disables_the_endpoint(client, monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    response = client.post("/auth/google", json={"credential": google_token()})
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()


# ---------------------------------------------------- existing auth untouched
def test_password_login_path_still_works():
    email = f"password{uuid.uuid4().hex[:8]}@gmail.com"
    session = _session()
    try:
        user = models.User(full_name="Password User", email=email, hashed_password=get_password_hash("Secret@123"))
        session.add(user)
        session.commit()
        session.refresh(user)

        assert authenticate_user(session, email, "Secret@123") is not None
        assert authenticate_user(session, email, "wrong") is None

        token = create_access_token({"sub": user.email})
        assert isinstance(token, str) and token.count(".") == 2
    finally:
        session.close()
