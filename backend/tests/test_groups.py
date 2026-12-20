"""Tests d'intégration des groupes et des membres (S1-5, UC-02, UC-03, §7, P-08)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.models import Membership

PASSWORD = "motdepasse123"


def auth_header(client, username):
    """Inscrit `username` puis renvoie son en-tête `Authorization`."""
    client.post("/auth/register", json={"username": username, "password": PASSWORD})
    token = client.post(
        "/auth/login", data={"username": username, "password": PASSWORD}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin(client):
    return auth_header(client, "admin")


@pytest.fixture
def bob(client):
    return auth_header(client, "bob")


@pytest.fixture
def eve(client):
    return auth_header(client, "eve")


def create_group(client, headers, name="Coloc Hydra"):
    return client.post("/groups", json={"name": name}, headers=headers)


def add_member(client, headers, group_id, username):
    return client.post(
        f"/groups/{group_id}/members", json={"username": username}, headers=headers
    )


@pytest.fixture
def group_id(client, admin, bob):
    """Groupe créé par `admin`, `bob` membre ordinaire ; `eve` n'y est pas."""
    gid = create_group(client, admin).json()["id"]
    assert add_member(client, admin, gid, "bob").status_code == 201
    return gid


# --- Authentification exigée -------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/groups"),
        ("get", "/groups"),
        ("get", "/groups/1"),
        ("post", "/groups/1/members"),
    ],
)
def test_group_routes_require_authentication(client, method, path):
    response = getattr(client, method)(path)
    assert response.status_code == 401


# --- Création (UC-02) --------------------------------------------------------------


def test_create_group_returns_201_and_creator_is_admin_member(client, admin):
    response = create_group(client, admin, name="  Coloc Hydra  ")
    assert response.status_code == 201
    body = response.json()
    me = client.get("/auth/me", headers=admin).json()
    assert body["name"] == "Coloc Hydra"  # espaces de bord retirés
    assert body["admin_id"] == me["id"]
    assert body["is_admin"] is True
    assert body["member_count"] == 1
    assert [(m["username"], m["is_admin"]) for m in body["members"]] == [
        ("admin", True)
    ]


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
def test_create_group_invalid_name_returns_422(client, admin, name):
    assert create_group(client, admin, name=name).status_code == 422


def test_create_group_accepts_100_characters(client, admin):
    assert create_group(client, admin, name="x" * 100).status_code == 201


# --- Liste « Mes groupes » ---------------------------------------------------------


def test_list_groups_returns_only_my_active_groups(client, admin, bob, eve, group_id):
    create_group(client, eve, name="Groupe d'Eve")

    mine = client.get("/groups", headers=bob).json()
    assert [g["id"] for g in mine] == [group_id]
    assert mine[0]["member_count"] == 2
    assert mine[0]["is_admin"] is False

    eves = client.get("/groups", headers=eve).json()
    assert [g["name"] for g in eves] == ["Groupe d'Eve"]


def test_list_groups_newest_first(client, admin):
    first = create_group(client, admin, name="Premier").json()["id"]
    second = create_group(client, admin, name="Second").json()["id"]
    ids = [g["id"] for g in client.get("/groups", headers=admin).json()]
    assert ids == [second, first]


def test_list_groups_empty(client, eve):
    response = client.get("/groups", headers=eve)
    assert response.status_code == 200
    assert response.json() == []


# --- Consultation d'un groupe ------------------------------------------------------


def test_member_can_view_group_with_members(client, bob, group_id):
    response = client.get(f"/groups/{group_id}", headers=bob)
    assert response.status_code == 200
    body = response.json()
    assert body["is_admin"] is False
    assert [(m["username"], m["is_admin"]) for m in body["members"]] == [
        ("admin", True),
        ("bob", False),
    ]


def test_non_member_cannot_view_group_returns_403(client, eve, group_id):
    # Critère de fin de S1-5.
    response = client.get(f"/groups/{group_id}", headers=eve)
    assert response.status_code == 403
    assert "members" not in response.json()


def test_unknown_group_returns_404(client, admin):
    assert client.get("/groups/999999", headers=admin).status_code == 404


# --- Ajout d'un membre (UC-03) ----------------------------------------------------


def test_admin_adds_member_returns_201(client, admin, eve, group_id):
    response = add_member(client, admin, group_id, "eve")
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "eve"
    assert body["is_admin"] is False
    # L'utilisateur ajouté devient immédiatement membre (§7).
    assert client.get(f"/groups/{group_id}", headers=eve).status_code == 200


def test_ordinary_member_cannot_add_member_returns_403(client, bob, eve, group_id):
    response = add_member(client, bob, group_id, "eve")
    assert response.status_code == 403
    assert "administrateur" in response.json()["detail"]


def test_non_member_cannot_add_member_returns_403(client, eve, group_id):
    # Le non-membre ne peut pas s'ajouter lui-même.
    assert add_member(client, eve, group_id, "eve").status_code == 403


def test_add_unknown_username_returns_404(client, admin, group_id):
    response = add_member(client, admin, group_id, "fantome")
    assert response.status_code == 404
    assert "utilisateur" in response.json()["detail"]


def test_add_member_to_unknown_group_returns_404(client, admin, eve):
    assert add_member(client, admin, 999999, "eve").status_code == 404


def test_add_existing_member_returns_409(client, admin, group_id):
    assert add_member(client, admin, group_id, "bob").status_code == 409
    assert add_member(client, admin, group_id, "admin").status_code == 409


@pytest.mark.parametrize("username", ["Bob", "b", "bob!"])
def test_add_member_invalid_username_returns_422(client, admin, group_id, username):
    # Recherche par username exact : pas de normalisation côté serveur (P-01).
    assert add_member(client, admin, group_id, username).status_code == 422


# --- Membre parti (P-08) -----------------------------------------------------------


def _mark_left(db, group_id, username):
    from app.models import User

    user = db.scalar(select(User).where(User.username == username))
    membership = db.get(Membership, (group_id, user.id))
    membership.left_at = datetime.now(UTC)
    db.commit()
    return membership


def test_former_member_loses_access(client, db, bob, group_id):
    _mark_left(db, group_id, "bob")
    assert client.get(f"/groups/{group_id}", headers=bob).status_code == 403
    assert client.get("/groups", headers=bob).json() == []
    members = client.get(f"/groups/{group_id}", headers=auth_header(client, "admin"))
    assert [m["username"] for m in members.json()["members"]] == ["admin"]


def test_readding_former_member_clears_left_at(client, db, admin, bob, group_id):
    membership = _mark_left(db, group_id, "bob")
    response = add_member(client, admin, group_id, "bob")
    assert response.status_code == 201
    db.refresh(membership)
    assert membership.left_at is None
    assert client.get(f"/groups/{group_id}", headers=bob).status_code == 200
