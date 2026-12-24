"""Tests d'intégration des soldes et du plan (S2-1, UC-07, RM-01, RM-04)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from argon2 import PasswordHasher

from app.core import security
from app.models import Membership, Settlement

PASSWORD = "motdepasse123"
YESTERDAY = (datetime.now(UTC).date() - timedelta(days=1)).isoformat()
ROUTES = ["balances", "settlement-plan"]


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """Argon2 au coût minimal : le hachage est testé dans test_auth.py."""
    monkeypatch.setattr(
        security, "_hasher", PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    )


def register(client, username):
    """Inscrit `username` ; renvoie (en-tête Authorization, identifiant)."""
    user = client.post(
        "/auth/register", json={"username": username, "password": PASSWORD}
    ).json()
    token = security.create_access_token(user["id"])
    return {"Authorization": f"Bearer {token}"}, user["id"]


@pytest.fixture
def team(client):
    """Groupe de 3 membres (admin, bob, carla) et un étranger (eve)."""
    headers, ids = {}, {}
    for name in ("admin", "bob", "carla", "eve"):
        headers[name], ids[name] = register(client, name)
    group = client.post("/groups", json={"name": "Coloc"}, headers=headers["admin"])
    group_id = group.json()["id"]
    for name in ("bob", "carla"):
        client.post(
            f"/groups/{group_id}/members",
            json={"username": name},
            headers=headers["admin"],
        )
    return {"group": group_id, "headers": headers, "ids": ids}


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


def get(client, team, route, name="admin"):
    return client.get(f"/groups/{team['group']}/{route}", headers=team["headers"][name])


def balances(client, team):
    """Soldes par `username` ; vérifie à chaque appel que leur somme est nulle."""
    response = get(client, team, "balances")
    assert response.status_code == 200, response.text
    result = {row["username"]: row["balance_dzd"] for row in response.json()}
    assert sum(Decimal(value) for value in result.values()) == 0
    return result


def plan(client, team):
    response = get(client, team, "settlement-plan")
    assert response.status_code == 200, response.text
    return [
        (t["debtor_username"], t["creditor_username"], t["amount_dzd"])
        for t in response.json()
    ]


# --- Accès -------------------------------------------------------------------------


@pytest.mark.parametrize("route", ROUTES)
def test_access_control(client, team, route):
    assert client.get(f"/groups/{team['group']}/{route}").status_code == 401
    assert get(client, team, route, "eve").status_code == 403
    unknown = client.get(f"/groups/9999/{route}", headers=team["headers"]["admin"])
    assert unknown.status_code == 404
    assert get(client, team, route, "carla").status_code == 200


# --- Soldes et plan ----------------------------------------------------------------


def test_group_without_expense(client, team):
    assert balances(client, team) == {"admin": "0.00", "bob": "0.00", "carla": "0.00"}
    assert plan(client, team) == []


def test_response_format(client, team):
    spend(client, team, "admin", "100.00", ["admin", "bob"])
    ids = team["ids"]
    assert get(client, team, "balances").json() == [
        {"user_id": ids["admin"], "username": "admin", "balance_dzd": "50.00"},
        {"user_id": ids["bob"], "username": "bob", "balance_dzd": "-50.00"},
        {"user_id": ids["carla"], "username": "carla", "balance_dzd": "0.00"},
    ]
    assert get(client, team, "settlement-plan").json() == [
        {
            "debtor_id": ids["bob"],
            "debtor_username": "bob",
            "creditor_id": ids["admin"],
            "creditor_username": "admin",
            "amount_dzd": "50.00",
        }
    ]


def test_sum_is_zero_with_leftover_cents(client, team):
    everyone = ["admin", "bob", "carla"]
    spend(client, team, "admin", "100.00", everyone)  # 33.34, 33.33, 33.33
    assert balances(client, team) == {
        "admin": "66.66",
        "bob": "-33.33",
        "carla": "-33.33",
    }
    spend(client, team, "bob", "0.05", everyone)
    balances(client, team)


def test_chain_of_debts_is_simplified(client, team):
    """Exemple de RM-01 : A doit 500 à B, B doit 500 à C, donc A paie C."""
    spend(client, team, "bob", "500.00", ["admin"])
    spend(client, team, "carla", "500.00", ["bob"])
    assert plan(client, team) == [("admin", "carla", "500.00")]


def test_groups_are_independent(client, team):
    spend(client, team, "admin", "90.00", ["bob"])
    headers = team["headers"]["admin"]
    other = client.post("/groups", json={"name": "Voyage"}, headers=headers).json()
    response = client.get(f"/groups/{other['id']}/balances", headers=headers)
    assert [row["balance_dzd"] for row in response.json()] == ["0.00"]


# --- Règlements --------------------------------------------------------------------


@pytest.mark.parametrize("status", ["PENDING", "REJECTED", "CANCELLED"])
def test_unconfirmed_settlement_changes_nothing(client, db, team, status):
    spend(client, team, "admin", "100.00", ["bob"])
    settle(db, team, "bob", "admin", "100.00", status)
    assert balances(client, team)["bob"] == "-100.00"
    assert plan(client, team) == [("bob", "admin", "100.00")]


def test_confirmed_settlement_updates_balances_and_plan(client, db, team):
    spend(client, team, "admin", "300.00", ["bob", "carla"])
    settle(db, team, "bob", "admin", "150.00", "CONFIRMED")
    assert balances(client, team) == {
        "admin": "150.00",
        "bob": "0.00",
        "carla": "-150.00",
    }
    assert plan(client, team) == [("carla", "admin", "150.00")]


# --- Membre parti (P-08) -----------------------------------------------------------


def test_former_member_history_still_counts(client, db, team):
    spend(client, team, "admin", "100.00", ["admin", "bob"])
    settle(db, team, "bob", "admin", "50.00", "CONFIRMED")
    membership = db.get(Membership, (team["group"], team["ids"]["bob"]))
    membership.left_at = datetime.now(UTC)
    db.commit()

    assert balances(client, team) == {"admin": "0.00", "carla": "0.00"}
    assert plan(client, team) == []
    assert get(client, team, "balances", "bob").status_code == 403
