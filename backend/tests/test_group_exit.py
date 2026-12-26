"""Tests d'intégration du départ et de la suppression (S2-2, UC-10, UC-11, §7, P-08)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from argon2 import PasswordHasher
from sqlalchemy import func, select

from app.core import security
from app.models import Expense, ExpenseShare, Group, Membership, Settlement

PASSWORD = "motdepasse123"
YESTERDAY = (datetime.now(UTC).date() - timedelta(days=1)).isoformat()


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """Argon2 au coût minimal : le hachage est testé dans test_auth.py."""
    monkeypatch.setattr(
        security, "_hasher", PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    )


@pytest.fixture
def team(client):
    """Groupe de 3 membres (admin, bob, carla) et un étranger (eve)."""
    headers, ids = {}, {}
    for name in ("admin", "bob", "carla", "eve"):
        user = client.post(
            "/auth/register", json={"username": name, "password": PASSWORD}
        ).json()
        ids[name] = user["id"]
        token = security.create_access_token(user["id"])
        headers[name] = {"Authorization": f"Bearer {token}"}
    group = client.post("/groups", json={"name": "Coloc"}, headers=headers["admin"])
    team = {"group": group.json()["id"], "headers": headers, "ids": ids}
    for name in ("bob", "carla"):
        assert add(client, team, name).status_code == 201
    return team


def add(client, team, name):
    return client.post(
        f"/groups/{team['group']}/members",
        json={"username": name},
        headers=team["headers"]["admin"],
    )


def spend(client, team, payer, amount, participants):
    """Dépense en DZD à parts égales."""
    response = client.post(
        f"/groups/{team['group']}/expenses",
        json={
            "description": "Courses",
            "amount": amount,
            "currency": "DZD",
            "expense_date": YESTERDAY,
            "payer_id": team["ids"][payer],
            "split_type": "equal",
            "participants": [team["ids"][name] for name in participants],
        },
        headers=team["headers"]["admin"],
    )
    assert response.status_code == 201, response.text


def settle(db, team, debtor, creditor, amount, status):
    db.add(
        Settlement(
            group_id=team["group"],
            debtor_id=team["ids"][debtor],
            creditor_id=team["ids"][creditor],
            amount_dzd=Decimal(amount),
            status=status,
        )
    )
    db.commit()


def leave(client, team, name):
    return client.delete(
        f"/groups/{team['group']}/members/me", headers=team["headers"][name]
    )


def delete(client, team, name="admin"):
    return client.delete(f"/groups/{team['group']}", headers=team["headers"][name])


def view(client, team, name="admin", route=""):
    return client.get(f"/groups/{team['group']}{route}", headers=team["headers"][name])


# --- Accès -------------------------------------------------------------------------


@pytest.mark.parametrize("suffix", ["", "/members/me"])
def test_access_control(client, team, suffix):
    path = f"/groups/{team['group']}{suffix}"
    assert client.delete(path).status_code == 401
    assert client.delete(path, headers=team["headers"]["eve"]).status_code == 403
    unknown = client.delete(f"/groups/9999{suffix}", headers=team["headers"]["admin"])
    assert unknown.status_code == 404


# --- Quitter un groupe (UC-10) -----------------------------------------------------


def test_member_leaves_and_loses_access(client, db, team):
    response = leave(client, team, "bob")
    assert response.status_code == 204
    assert response.content == b""

    assert view(client, team, "bob").status_code == 403
    assert client.get("/groups", headers=team["headers"]["bob"]).json() == []
    members = [m["username"] for m in view(client, team).json()["members"]]
    assert members == ["admin", "carla"]
    # P-08 : l'appartenance est conservée, avec la date de départ.
    membership = db.get(Membership, (team["group"], team["ids"]["bob"]))
    assert membership.left_at is not None
    assert leave(client, team, "bob").status_code == 403  # déjà parti


def test_admin_cannot_leave(client, team):
    response = leave(client, team, "admin")
    assert response.status_code == 403
    assert "administrateur" in response.json()["detail"]
    assert view(client, team).status_code == 200


@pytest.mark.parametrize("name", ["bob", "carla"])
def test_leave_refused_when_balance_is_not_zero(client, team, name):
    """Refus pour un débiteur (carla) comme pour un créancier (bob)."""
    spend(client, team, "bob", "100.00", ["carla"])
    response = leave(client, team, name)
    assert response.status_code == 409
    assert "solde" in response.json()["detail"]
    assert view(client, team, name).status_code == 200


def test_settled_member_can_leave_despite_debts_of_others(client, team):
    spend(client, team, "admin", "100.00", ["carla"])
    assert leave(client, team, "bob").status_code == 204


@pytest.mark.parametrize("name", ["bob", "carla"])
def test_leave_refused_with_own_pending_settlement(client, db, team, name):
    # Soldes nuls : seul le règlement en attente explique le refus.
    settle(db, team, "bob", "carla", "10.00", "PENDING")
    response = leave(client, team, name)
    assert response.status_code == 409
    assert "règlement" in response.json()["detail"]


def test_pending_settlement_of_others_does_not_block_leaving(client, db, team):
    settle(db, team, "carla", "admin", "10.00", "PENDING")
    assert leave(client, team, "bob").status_code == 204


def test_leave_after_confirmed_settlement_keeps_history(client, db, team):
    spend(client, team, "admin", "100.00", ["admin", "bob"])
    settle(db, team, "bob", "admin", "50.00", "CONFIRMED")
    assert leave(client, team, "bob").status_code == 204

    (expense,) = view(client, team, route="/expenses").json()
    assert [s["username"] for s in expense["shares"]] == ["admin", "bob"]
    balances = view(client, team, route="/balances").json()
    assert {b["username"]: b["balance_dzd"] for b in balances} == {
        "admin": "0.00",
        "carla": "0.00",
    }


def test_former_member_can_be_added_back(client, team):
    assert leave(client, team, "bob").status_code == 204
    assert add(client, team, "bob").status_code == 201
    assert view(client, team, "bob").status_code == 200


# --- Supprimer un groupe (UC-11) ---------------------------------------------------


def test_admin_deletes_group_and_all_its_data(client, db, team):
    spend(client, team, "admin", "100.00", ["admin", "bob"])
    settle(db, team, "bob", "admin", "50.00", "CONFIRMED")
    other = client.post(
        "/groups", json={"name": "Voyage"}, headers=team["headers"]["admin"]
    ).json()

    response = delete(client, team)
    assert response.status_code == 204
    assert response.content == b""
    assert view(client, team).status_code == 404
    for model in (Expense, ExpenseShare, Settlement):
        assert db.scalar(select(func.count()).select_from(model)) == 0
    # Les autres groupes et les comptes ne sont pas touchés.
    assert db.scalars(select(Group.id)).all() == [other["id"]]
    assert db.scalars(select(Membership.group_id)).all() == [other["id"]]
    assert client.get("/auth/me", headers=team["headers"]["bob"]).status_code == 200


def test_ordinary_member_cannot_delete_group(client, team):
    response = delete(client, team, "bob")
    assert response.status_code == 403
    assert "administrateur" in response.json()["detail"]
    assert view(client, team).status_code == 200


def test_delete_refused_when_a_balance_is_not_zero(client, team):
    # L'administrateur est à jour, mais pas les deux autres membres.
    spend(client, team, "bob", "100.00", ["carla"])
    response = delete(client, team)
    assert response.status_code == 409
    assert "soldes" in response.json()["detail"]
    assert len(view(client, team, route="/expenses").json()) == 1


def test_delete_refused_with_pending_settlement(client, db, team):
    # Soldes nuls : seul le règlement en attente explique le refus.
    settle(db, team, "bob", "carla", "10.00", "PENDING")
    response = delete(client, team)
    assert response.status_code == 409
    assert "règlement" in response.json()["detail"]
    assert view(client, team).status_code == 200


@pytest.mark.parametrize("status", ["REJECTED", "CANCELLED"])
def test_closed_settlement_does_not_block_deletion(client, db, team, status):
    settle(db, team, "bob", "carla", "10.00", status)
    assert delete(client, team).status_code == 204
