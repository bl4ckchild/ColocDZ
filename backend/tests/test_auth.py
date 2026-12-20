"""Tests d'intégration de l'authentification (S1-4) : inscription, connexion, /me."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import get_settings

PASSWORD = "motdepasse123"


def register(client, username="ali", password=PASSWORD):
    return client.post(
        "/auth/register", json={"username": username, "password": password}
    )


def login(client, username="ali", password=PASSWORD):
    # Formulaire OAuth2 (application/x-www-form-urlencoded), pas du JSON.
    return client.post("/auth/login", data={"username": username, "password": password})


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


# --- Inscription ---------------------------------------------------------------


def test_register_returns_201_without_password(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "ali"
    assert set(body) == {"id", "username", "created_at"}


def test_register_duplicate_username_returns_409(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409


@pytest.mark.parametrize(
    "username", ["ab", "Ali", "ali-23", "a" * 31, "ali 23", "élise"]
)
def test_register_invalid_username_returns_422(client, username):
    assert register(client, username=username).status_code == 422


def test_register_short_password_returns_422(client):
    assert register(client, password="1234567").status_code == 422


# --- Connexion -----------------------------------------------------------------


def test_login_returns_bearer_token(client):
    register(client)
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_wrong_password_returns_401(client):
    register(client)
    response = login(client, password="mauvais-mdp")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_unknown_user_returns_same_401(client):
    register(client)
    wrong_password = login(client, password="mauvais-mdp")
    unknown_user = login(client, username="inconnu")
    assert unknown_user.status_code == 401
    assert unknown_user.json() == wrong_password.json()


# --- Route protégée /auth/me -----------------------------------------------------


def test_me_with_valid_token_returns_current_user(client):
    register(client)
    token = login(client).json()["access_token"]
    response = client.get("/auth/me", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["username"] == "ali"


def test_me_without_token_returns_401(client):
    response = client.get("/auth/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_with_invalid_token_returns_401(client):
    assert client.get("/auth/me", headers=auth_header("pas.un.jwt")).status_code == 401


def test_me_with_expired_token_returns_401(client):
    user_id = register(client).json()["id"]
    settings = get_settings()
    past = datetime.now(UTC) - timedelta(minutes=31)
    expired = jwt.encode(
        {"sub": str(user_id), "iat": past, "exp": past + timedelta(minutes=30)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    assert client.get("/auth/me", headers=auth_header(expired)).status_code == 401


def test_me_for_deleted_user_returns_401(client):
    # Token bien signé mais pointant vers un identifiant qui n'existe pas.
    from app.core.security import create_access_token

    token = create_access_token(999_999)
    assert client.get("/auth/me", headers=auth_header(token)).status_code == 401
