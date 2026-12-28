"""Tests d'intégration des dépenses (S1-8, UC-04, UC-05, RM-02, RM-03, P-02..P-07)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from argon2 import PasswordHasher
from sqlalchemy import func, select

from app.api.routes.exchange_rates import get_exchange_rate_service
from app.core import security
from app.main import app
from app.models import Expense, ExpenseShare, Membership, Settlement
from app.services.exchange_rate_service import RateResult, RateUnavailable

PASSWORD = "motdepasse123"
TODAY = datetime.now(UTC).date()
YESTERDAY = (TODAY - timedelta(days=1)).isoformat()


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


class FakeRates:
    """Remplace ExchangeRateService : aucun appel réseau."""

    def __init__(self):
        self.calls = []
        self.fail = False

    def get_rate(self, currency, requested_date):
        self.calls.append((currency, requested_date))
        if self.fail:
            raise RateUnavailable("panne")
        return RateResult(
            Decimal("150.12340000"), requested_date - timedelta(days=1), "api"
        )


@pytest.fixture
def rates():
    fake = FakeRates()
    app.dependency_overrides[get_exchange_rate_service] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_exchange_rate_service, None)


@pytest.fixture
def team(client, rates):
    """Groupe de 3 membres (admin, bob, carla) et un étranger (eve)."""
    admin, admin_id = register(client, "admin")
    bob, bob_id = register(client, "bob")
    carla, carla_id = register(client, "carla")
    eve, eve_id = register(client, "eve")
    group_id = client.post("/groups", json={"name": "Coloc"}, headers=admin).json()[
        "id"
    ]
    for name in ("bob", "carla"):
        client.post(
            f"/groups/{group_id}/members", json={"username": name}, headers=admin
        )
    return {
        "group": group_id,
        "admin": admin,
        "bob": bob,
        "eve": eve,
        "ids": {"admin": admin_id, "bob": bob_id, "carla": carla_id, "eve": eve_id},
    }


def payload(team, **overrides):
    ids = team["ids"]
    body = {
        "description": "Courses",
        "amount": "100.00",
        "currency": "DZD",
        "expense_date": YESTERDAY,
        "payer_id": ids["admin"],
        "split_type": "equal",
        "participants": [ids["admin"], ids["bob"], ids["carla"]],
    }
    body.update(overrides)
    return body


def post(client, team, headers=None, **overrides):
    return client.post(
        f"/groups/{team['group']}/expenses",
        json=payload(team, **overrides),
        headers=headers or team["admin"],
    )


def count_expenses(db):
    return db.scalar(select(func.count()).select_from(Expense))


# --- Accès -------------------------------------------------------------------------


@pytest.mark.parametrize("method", ["get", "post"])
def test_authentication_required(client, team, method):
    response = getattr(client, method)(f"/groups/{team['group']}/expenses")
    assert response.status_code == 401


def test_non_member_gets_403_and_unknown_group_404(client, team):
    assert post(client, team, headers=team["eve"]).status_code == 403
    listing = client.get(f"/groups/{team['group']}/expenses", headers=team["eve"])
    assert listing.status_code == 403
    assert client.get("/groups/9999/expenses", headers=team["admin"]).status_code == 404


def test_non_member_does_not_trigger_rate_lookup(client, team, rates):
    post(client, team, headers=team["eve"], currency="EUR")
    assert rates.calls == []


# --- Création en DZD ---------------------------------------------------------------


def test_equal_split_in_dzd_gives_leftover_to_lowest_id(client, team, db):
    response = post(client, team)
    assert response.status_code == 201
    body = response.json()
    ids = team["ids"]
    assert body["amount_original"] == "100.00"
    assert body["amount_dzd"] == "100.00"
    assert body["currency"] == "DZD"
    assert body["exchange_rate"] is None and body["rate_date"] is None
    assert body["payer_username"] == "admin"
    assert body["created_by_id"] == ids["admin"]
    assert body["shares"] == [
        {"user_id": ids["admin"], "username": "admin", "amount_dzd": "33.34"},
        {"user_id": ids["bob"], "username": "bob", "amount_dzd": "33.33"},
        {"user_id": ids["carla"], "username": "carla", "amount_dzd": "33.33"},
    ]
    assert sum(Decimal(s["amount_dzd"]) for s in body["shares"]) == Decimal("100.00")


def test_creator_can_record_an_expense_paid_by_someone_else(client, team):
    response = post(client, team, headers=team["bob"], payer_id=team["ids"]["carla"])
    assert response.status_code == 201
    assert response.json()["payer_username"] == "carla"
    assert response.json()["created_by_id"] == team["ids"]["bob"]


def test_custom_shares(client, team):
    ids = team["ids"]
    response = post(
        client,
        team,
        split_type="custom",
        participants=None,
        shares=[
            {"user_id": ids["bob"], "amount_dzd": "70.00"},
            {"user_id": ids["admin"], "amount_dzd": "30.00"},
        ],
    )
    assert response.status_code == 201
    assert [s["amount_dzd"] for s in response.json()["shares"]] == ["30.00", "70.00"]


@pytest.mark.parametrize(
    "amounts",
    [
        ("70.00", "29.99"),  # somme trop petite
        ("70.00", "30.01"),  # somme trop grande
        ("100.00", "0.00"),  # part nulle (RM-02)
    ],
)
def test_custom_shares_must_be_positive_and_sum_exactly(client, team, db, amounts):
    ids = team["ids"]
    response = post(
        client,
        team,
        split_type="custom",
        participants=None,
        shares=[
            {"user_id": ids["admin"], "amount_dzd": amounts[0]},
            {"user_id": ids["bob"], "amount_dzd": amounts[1]},
        ],
    )
    assert response.status_code == 422
    assert count_expenses(db) == 0


def test_equal_split_below_one_cent_each_is_refused(client, team, db):
    response = post(client, team, amount="0.02")
    assert response.status_code == 422  # P-05
    assert count_expenses(db) == 0


def test_three_cents_among_three_is_accepted(client, team):
    response = post(client, team, amount="0.03")
    assert [s["amount_dzd"] for s in response.json()["shares"]] == ["0.01"] * 3


# --- Devises étrangères ------------------------------------------------------------


def test_foreign_currency_is_converted_and_rate_is_stored(client, team, rates):
    response = post(
        client,
        team,
        currency="EUR",
        amount="10.00",
        participants=[team["ids"]["admin"], team["ids"]["bob"]],
    )
    assert response.status_code == 201
    body = response.json()
    assert body["amount_original"] == "10.00"
    assert body["currency"] == "EUR"
    assert body["exchange_rate"] == "150.12340000"
    assert (
        body["rate_date"]
        == (date.fromisoformat(YESTERDAY) - timedelta(days=1)).isoformat()
    )
    assert body["amount_dzd"] == "1501.23"  # 10.00 x 150.1234 = 1501.234 -> P-03
    assert sum(Decimal(s["amount_dzd"]) for s in body["shares"]) == Decimal("1501.23")
    assert rates.calls == [("EUR", date.fromisoformat(YESTERDAY))]


def test_rate_unavailable_returns_503_and_stores_nothing(client, team, rates, db):
    rates.fail = True
    response = post(client, team, currency="USD")
    assert response.status_code == 503
    assert count_expenses(db) == 0


def test_converted_amount_above_column_limit_is_refused(client, team, db):
    response = post(client, team, currency="EUR", amount="9999999999.99")
    assert response.status_code == 422
    assert count_expenses(db) == 0


# --- Validation de la requête ------------------------------------------------------


def test_future_date_is_refused(client, team):
    tomorrow = (TODAY + timedelta(days=2)).isoformat()
    assert post(client, team, expense_date=tomorrow).status_code == 422  # P-02


@pytest.mark.parametrize("amount", [100.0, 100, True, "0.00", "-5.00", "10.005", "abc"])
def test_amount_must_be_a_positive_string_with_two_decimals(client, team, amount):
    assert post(client, team, amount=amount).status_code == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"description": "   "},
        {"currency": "GBP"},
        {"split_type": "weighted"},
        {"participants": None},  # equal sans participants
        {"participants": []},
        {"shares": [{"user_id": 1, "amount_dzd": "100.00"}]},  # shares avec equal
    ],
)
def test_invalid_payload_shapes(client, team, overrides):
    assert post(client, team, **overrides).status_code == 422


def test_duplicate_participants_are_refused(client, team):
    ids = team["ids"]
    response = post(client, team, participants=[ids["admin"], ids["admin"]])
    assert response.status_code == 422


# --- Membres (P-07) ----------------------------------------------------------------


def test_payer_or_participant_who_never_joined_is_refused(client, team, db):
    ids = team["ids"]
    assert post(client, team, payer_id=ids["eve"]).status_code == 422
    response = post(client, team, participants=[ids["admin"], ids["eve"]])
    assert response.status_code == 422
    assert count_expenses(db) == 0


def test_unknown_user_id_is_refused(client, team):
    assert post(client, team, payer_id=999999).status_code == 422


def test_member_who_left_gives_409(client, team, db):
    ids = team["ids"]
    membership = db.get(Membership, (team["group"], ids["carla"]))
    membership.left_at = datetime.now(UTC)
    db.flush()
    assert post(client, team).status_code == 409
    assert count_expenses(db) == 0


# --- Verrou des règlements ---------------------------------------------------------


def add_settlement(db, team, status):
    ids = team["ids"]
    db.add(
        Settlement(
            group_id=team["group"],
            debtor_id=ids["bob"],
            creditor_id=ids["admin"],
            amount_dzd=Decimal("10.00"),
            status=status,
        )
    )
    db.flush()


def test_pending_settlement_locks_expense_creation(client, team, db):
    add_settlement(db, team, "PENDING")
    response = post(client, team)
    assert response.status_code == 409
    assert "règlement" in response.json()["detail"]
    assert count_expenses(db) == 0


@pytest.mark.parametrize("status", ["CONFIRMED", "REJECTED", "CANCELLED"])
def test_resolved_settlement_does_not_block_new_expenses(client, team, db, status):
    add_settlement(db, team, status)  # le gel ne concerne que modification/suppression
    assert post(client, team).status_code == 201


# --- Consultation ------------------------------------------------------------------


def test_list_is_sorted_newest_first_and_scoped_to_the_group(client, team, db):
    older = (TODAY - timedelta(days=5)).isoformat()
    post(client, team, description="Ancienne", expense_date=older)
    post(client, team, description="Récente")
    post(client, team, description="Même jour, créée après")

    other = client.post("/groups", json={"name": "Autre"}, headers=team["admin"]).json()
    client.post(
        f"/groups/{other['id']}/expenses",
        json=payload(team, participants=[team["ids"]["admin"]]),
        headers=team["admin"],
    )

    response = client.get(f"/groups/{team['group']}/expenses", headers=team["bob"])
    assert response.status_code == 200
    assert [e["description"] for e in response.json()] == [
        "Même jour, créée après",
        "Récente",
        "Ancienne",
    ]
    assert all(e["group_id"] == team["group"] for e in response.json())
    assert all(len(e["shares"]) == 3 for e in response.json())


def test_empty_group_lists_nothing(client, team):
    response = client.get(f"/groups/{team['group']}/expenses", headers=team["admin"])
    assert response.status_code == 200 and response.json() == []


# --- Atomicité ---------------------------------------------------------------------


def test_expense_and_shares_are_saved_together(client, team, db):
    post(client, team)
    assert count_expenses(db) == 1
    assert db.scalar(select(func.count()).select_from(ExpenseShare)) == 3


# --- Modification, suppression et gel (S2-3) ---------------------------------------


def test_update_and_delete(client, team, db):
    expense_id = post(client, team).json()["id"]
    url = f"/groups/{team['group']}/expenses/{expense_id}"
    body = payload(team, amount="90.00")
    assert client.put(url, json=body, headers=team["bob"]).status_code == 403
    response = client.put(url, json=body, headers=team["admin"])
    assert response.status_code == 200
    assert [s["amount_dzd"] for s in response.json()["shares"]] == ["30.00"] * 3
    assert client.delete(url, headers=team["admin"]).status_code == 204
    assert count_expenses(db) == 0


def test_member_who_left_freezes_expense(client, team, db):
    expense_id = post(client, team).json()["id"]
    url = f"/groups/{team['group']}/expenses/{expense_id}"
    membership = db.get(Membership, (team["group"], team["ids"]["carla"]))
    membership.left_at = datetime.now(UTC)
    db.commit()
    assert client.delete(url, headers=team["admin"]).status_code == 409


@pytest.mark.parametrize("state", ["PENDING", "CONFIRMED"])
def test_settlement_blocks_changes(client, team, db, state):
    expense_id = post(client, team).json()["id"]
    url = f"/groups/{team['group']}/expenses/{expense_id}"
    db.add(
        Settlement(
            group_id=team["group"],
            debtor_id=team["ids"]["bob"],
            creditor_id=team["ids"]["admin"],
            amount_dzd=Decimal("33.33"),
            status=state,
        ),
    )
    db.commit()
    body = payload(team)
    assert client.put(url, json=body, headers=team["admin"]).status_code == 409
    assert client.delete(url, headers=team["admin"]).status_code == 409
