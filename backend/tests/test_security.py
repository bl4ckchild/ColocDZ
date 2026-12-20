"""Tests unitaires : hachage Argon2 et JWT, sans base de données."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_is_hashed_with_argon2_and_never_stored_in_clear():
    hashed = hash_password("motdepasse123")
    assert hashed.startswith("$argon2")
    assert "motdepasse123" not in hashed


def test_verify_password_accepts_right_and_rejects_wrong_password():
    hashed = hash_password("motdepasse123")
    assert verify_password("motdepasse123", hashed)
    assert not verify_password("mauvais-mdp", hashed)


def test_verify_password_without_account_is_always_false():
    assert not verify_password("colocdz-dummy-password", None)


def test_token_round_trip_and_30_minutes_expiry():
    token = create_access_token(42)
    assert decode_access_token(token) == 42
    payload = jwt.decode(token, options={"verify_signature": False})
    assert payload["exp"] - payload["iat"] == 30 * 60


def test_expired_token_is_rejected():
    settings = get_settings()
    past = datetime.now(UTC) - timedelta(minutes=31)
    token = jwt.encode(
        {"sub": "1", "iat": past, "exp": past + timedelta(minutes=30)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_token_signed_with_another_key_is_rejected():
    forged = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        "une-autre-cle-secrete-suffisamment-longue",
        algorithm="HS256",
    )
    with pytest.raises(InvalidTokenError):
        decode_access_token(forged)
