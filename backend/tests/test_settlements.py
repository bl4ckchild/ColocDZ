"""Tests d'intégration des règlements (S2-5, UC-08, UC-09, BUSINESS_RULES §6, P-10)."""

import threading
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from argon2 import PasswordHasher
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import security
from app.models import (
    Expense,
    ExpenseShare,
    Group,
    Membership,
    Settlement,
    User,
)
from app.services import settlement_service as ss

PASSWORD = "motdepasse123"
YESTERDAY = (datetime.now(UTC).date() - timedelta(days=1)).isoformat()
ACTIONS = ["confirm", "reject", "cancel"]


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
    """Groupe de 3 membres (admin, bob, carla) et un étranger (eve).

    `admin` paie 90.00 pour les trois : admin +60.00, bob -30.00, carla -30.00.
    Plan : bob -> admin 30.00, puis carla -> admin 30.00.
    """
    headers, ids = {}, {}
    for name in ("admin", "bob", "carla", "eve"):
        headers[name], ids[name] = register(client, name)
    group_id = client.post(
        "/groups", json={"name": "Coloc"}, headers=headers["admin"]
    ).json()["id"]
    for name in ("bob", "carla"):
        client.post(
            f"/groups/{group_id}/members",
            json={"username": name},
            headers=headers["admin"],
        )
    team = {"group": group_id, "headers": headers, "ids": ids}
    spend(client, team, "90.00")
    return team


def spend(client, team, amount, payer="admin", participants=("admin", "bob", "carla")):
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
    return response


def declare(client, team, debtor, creditor, amount):
    return client.post(
        f"/groups/{team['group']}/settlements",
        json={"creditor_id": team["ids"][creditor], "amount": amount},
        headers=team["headers"][debtor],
    )


def act(client, team, who, settlement_id, action):
    return client.post(
        f"/settlements/{settlement_id}/{action}", headers=team["headers"][who]
    )


def balances(client, team):
    response = client.get(
        f"/groups/{team['group']}/balances", headers=team["headers"]["admin"]
    )
    return {b["username"]: b["balance_dzd"] for b in response.json()}


def plan(client, team):
    response = client.get(
        f"/groups/{team['group']}/settlement-plan", headers=team["headers"]["admin"]
    )
    return [
        (t["debtor_username"], t["creditor_username"], t["amount_dzd"])
        for t in response.json()
    ]


def pending(client, team, debtor="bob", creditor="admin", amount="30.00"):
    response = declare(client, team, debtor, creditor, amount)
    assert response.status_code == 201, response.text
    return response.json()["id"]


# --- Accès -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/groups/1/settlements"),
        ("post", "/groups/1/settlements"),
        ("post", "/settlements/1/confirm"),
        ("post", "/settlements/1/reject"),
        ("post", "/settlements/1/cancel"),
    ],
)
def test_authentication_required(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_non_member_and_unknown_group(client, team):
    eve = team["headers"]["eve"]
    group = team["group"]
    assert client.get(f"/groups/{group}/settlements", headers=eve).status_code == 403
    body = {"creditor_id": team["ids"]["admin"], "amount": "30.00"}
    assert (
        client.post(f"/groups/{group}/settlements", json=body, headers=eve).status_code
        == 403
    )
    admin = team["headers"]["admin"]
    assert client.get("/groups/9999/settlements", headers=admin).status_code == 404


# --- Déclaration (UC-08) -----------------------------------------------------------


def test_debtor_declares_a_settlement(client, team):
    response = declare(client, team, "bob", "admin", "30.00")
    assert response.status_code == 201
    body = response.json()
    assert body["group_id"] == team["group"]
    assert body["debtor_id"] == team["ids"]["bob"]
    assert body["debtor_username"] == "bob"
    assert body["creditor_id"] == team["ids"]["admin"]
    assert body["creditor_username"] == "admin"
    assert body["amount_dzd"] == "30.00"
    assert body["status"] == "PENDING"
    assert body["resolved_at"] is None
    assert body["created_at"]


def test_declaration_does_not_change_balances(client, team):
    before = balances(client, team)
    pending(client, team)
    assert balances(client, team) == before
    assert plan(client, team) == [
        ("bob", "admin", "30.00"),
        ("carla", "admin", "30.00"),
    ]


@pytest.mark.parametrize("amount", ["29.99", "20.00", "30.01", "60.00", "0.01"])
def test_amount_must_equal_the_plan_exactly(client, team, amount):
    response = declare(client, team, "bob", "admin", amount)
    assert response.status_code == 422
    assert "30.00" in response.json()["detail"]
    listing = client.get(
        f"/groups/{team['group']}/settlements", headers=team["headers"]["admin"]
    )
    assert listing.json() == []


def test_amount_given_without_decimals_still_matches(client, team):
    assert declare(client, team, "bob", "admin", "30").status_code == 201


@pytest.mark.parametrize("amount", [30.0, 30, True, "0", "-30.00", "30.001", "abc"])
def test_amount_must_be_a_positive_string(client, team, amount):
    response = client.post(
        f"/groups/{team['group']}/settlements",
        json={"creditor_id": team["ids"]["admin"], "amount": amount},
        headers=team["headers"]["bob"],
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("debtor", "creditor"),
    [
        ("bob", "carla"),  # n'est pas un virement du plan
        ("admin", "bob"),  # le créancier ne peut pas se déclarer débiteur
        ("bob", "bob"),  # soi-même
    ],
)
def test_declaration_must_follow_a_plan_transfer(client, team, debtor, creditor):
    assert declare(client, team, debtor, creditor, "30.00").status_code == 422


def test_unknown_creditor_is_refused(client, team):
    response = client.post(
        f"/groups/{team['group']}/settlements",
        json={"creditor_id": 999999, "amount": "30.00"},
        headers=team["headers"]["bob"],
    )
    assert response.status_code == 422


def test_second_pending_settlement_is_refused(client, team):
    pending(client, team)
    response = declare(client, team, "carla", "admin", "30.00")
    assert response.status_code == 409
    listing = client.get(
        f"/groups/{team['group']}/settlements", headers=team["headers"]["admin"]
    )
    assert len(listing.json()) == 1


def test_nothing_to_settle_gives_422(client, team):
    # Tout le monde est à zéro : aucun virement n'existe dans le plan.
    for debtor in ("bob", "carla"):
        sid = pending(client, team, debtor=debtor)
        assert act(client, team, "admin", sid, "confirm").status_code == 200
    assert plan(client, team) == []
    assert declare(client, team, "bob", "admin", "30.00").status_code == 422


# --- Verrou des dépenses (BUSINESS_RULES §6) ---------------------------------------


def test_pending_locks_expense_creation_until_resolved(client, team):
    sid = pending(client, team)
    assert spend(client, team, "10.00").status_code == 409
    assert act(client, team, "bob", sid, "cancel").status_code == 200
    assert spend(client, team, "10.00").status_code == 201


def test_expenses_can_still_be_created_after_a_confirmation(client, team):
    sid = pending(client, team)
    assert act(client, team, "admin", sid, "confirm").status_code == 200
    assert spend(client, team, "10.00").status_code == 201


# --- Résolution (UC-09) ------------------------------------------------------------


def test_creditor_confirms_and_balances_move(client, team):
    sid = pending(client, team)
    response = act(client, team, "admin", sid, "confirm")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == sid
    assert body["status"] == "CONFIRMED"
    assert body["resolved_at"] is not None
    assert balances(client, team) == {
        "admin": "30.00",
        "bob": "0.00",
        "carla": "-30.00",
    }
    assert plan(client, team) == [("carla", "admin", "30.00")]


@pytest.mark.parametrize(
    ("action", "who", "status"),
    [("reject", "admin", "REJECTED"), ("cancel", "bob", "CANCELLED")],
)
def test_reject_and_cancel_leave_balances_unchanged(client, team, action, who, status):
    before = balances(client, team)
    sid = pending(client, team)
    response = act(client, team, who, sid, action)
    assert response.status_code == 200
    assert response.json()["status"] == status
    assert response.json()["resolved_at"] is not None
    assert balances(client, team) == before


def test_a_new_declaration_is_possible_after_each_resolution(client, team):
    for action, who in [("reject", "admin"), ("cancel", "bob"), ("confirm", "admin")]:
        sid = pending(client, team)
        assert act(client, team, who, sid, action).status_code == 200


# --- Transitions illégales ---------------------------------------------------------


@pytest.mark.parametrize(
    ("action", "forbidden"),
    [
        ("confirm", ["bob", "carla", "eve"]),  # débiteur, tiers, étranger
        ("reject", ["bob", "carla", "eve"]),
        ("cancel", ["admin", "carla", "eve"]),  # créancier, tiers, étranger
    ],
)
def test_only_the_right_party_may_act(client, team, action, forbidden):
    sid = pending(client, team)
    for who in forbidden:
        assert act(client, team, who, sid, action).status_code == 403, who
    listing = client.get(
        f"/groups/{team['group']}/settlements", headers=team["headers"]["admin"]
    )
    assert listing.json()[0]["status"] == "PENDING"


@pytest.mark.parametrize(
    "final", [("confirm", "admin"), ("reject", "admin"), ("cancel", "bob")]
)
@pytest.mark.parametrize("action", ACTIONS)
def test_a_final_status_never_changes(client, team, final, action):
    sid = pending(client, team)
    final_action, final_actor = final
    assert act(client, team, final_actor, sid, final_action).status_code == 200
    actor = "bob" if action == "cancel" else "admin"
    assert act(client, team, actor, sid, action).status_code == 409


def test_unknown_settlement_gives_404(client, team):
    for action in ACTIONS:
        assert act(client, team, "admin", 999999, action).status_code == 404


def test_member_who_left_cannot_act(client, team, db):
    sid = pending(client, team)
    membership = db.get(Membership, (team["group"], team["ids"]["bob"]))
    membership.left_at = datetime.now(UTC)
    db.flush()
    assert act(client, team, "bob", sid, "cancel").status_code == 403


# --- Consultation ------------------------------------------------------------------


def test_list_shows_every_status_newest_first(client, team):
    first = pending(client, team)
    act(client, team, "admin", first, "reject")
    second = pending(client, team)
    act(client, team, "bob", second, "cancel")
    third = pending(client, team)

    listing = client.get(
        f"/groups/{team['group']}/settlements", headers=team["headers"]["carla"]
    )
    assert listing.status_code == 200
    assert [(s["id"], s["status"]) for s in listing.json()] == [
        (third, "PENDING"),
        (second, "CANCELLED"),
        (first, "REJECTED"),
    ]


def test_list_is_scoped_to_the_group(client, team):
    pending(client, team)
    other = client.post(
        "/groups", json={"name": "Autre"}, headers=team["headers"]["admin"]
    ).json()["id"]
    listing = client.get(
        f"/groups/{other}/settlements", headers=team["headers"]["admin"]
    )
    assert listing.status_code == 200 and listing.json() == []


def test_full_cycle_ends_with_everyone_at_zero(client, team):
    for debtor in ("bob", "carla"):
        sid = pending(client, team, debtor=debtor)
        assert act(client, team, "admin", sid, "confirm").status_code == 200
    assert balances(client, team) == {
        "admin": "0.00",
        "bob": "0.00",
        "carla": "0.00",
    }
    assert plan(client, team) == []


# --- Gel des dépenses : requêtes réutilisées par S2-3 ------------------------------


def test_freeze_helpers_follow_the_settlement_status(client, team, db):
    group = team["group"]
    assert not ss.group_has_pending_settlement(db, group)
    assert not ss.group_has_confirmed_settlement(db, group)

    sid = pending(client, team)
    assert ss.group_has_pending_settlement(db, group)
    assert not ss.group_has_confirmed_settlement(db, group)

    act(client, team, "admin", sid, "confirm")
    assert not ss.group_has_pending_settlement(db, group)
    assert ss.group_has_confirmed_settlement(db, group)


# --- Concurrence réelle : deux connexions PostgreSQL (P-10) ------------------------


def _seed_committed(engine):
    """Données validées en base : le test suivant ouvre de vraies transactions."""
    with Session(engine) as s:
        debtor = User(username="conc_debtor", password_hash="x")
        creditor = User(username="conc_creditor", password_hash="x")
        s.add_all([debtor, creditor])
        s.flush()
        group = Group(name="Conc", admin_id=creditor.id)
        s.add(group)
        s.flush()
        s.add_all(
            [
                Membership(group_id=group.id, user_id=debtor.id),
                Membership(group_id=group.id, user_id=creditor.id),
            ]
        )
        expense = Expense(
            group_id=group.id,
            payer_id=creditor.id,
            created_by_id=creditor.id,
            description="x",
            amount_original=Decimal("10.00"),
            currency="DZD",
            amount_dzd=Decimal("10.00"),
            expense_date=date(2026, 1, 1),
        )
        s.add(expense)
        s.flush()
        s.add_all(
            [
                ExpenseShare(
                    expense_id=expense.id, user_id=u.id, amount_dzd=Decimal("5.00")
                )
                for u in (debtor, creditor)
            ]
        )
        settlement = Settlement(
            group_id=group.id,
            debtor_id=debtor.id,
            creditor_id=creditor.id,
            amount_dzd=Decimal("5.00"),
            status="PENDING",
        )
        s.add(settlement)
        s.commit()
        return {
            "group": group.id,
            "settlement": settlement.id,
            "debtor": debtor.id,
            "creditor": creditor.id,
        }


def test_concurrent_resolution_only_one_transition_wins(engine):
    """Le créancier confirme pendant que le débiteur annule : une seule réussit.

    Le débiteur tient le verrou du groupe ; la confirmation attend, puis découvre
    que le règlement est déjà annulé et est refusée (409), sans écraser le statut.
    """
    ids = _seed_committed(engine)
    holder = Session(engine)
    outcome: dict[str, str] = {}
    thread = None
    try:
        holder.scalar(select(Group).where(Group.id == ids["group"]).with_for_update())

        def confirm() -> None:
            with Session(engine) as s:
                creditor = s.get(User, ids["creditor"])
                try:
                    ss.resolve_settlement(s, ids["settlement"], creditor, "confirm")
                    outcome["confirm"] = "accepté"
                except ss.SettlementNotPending:
                    outcome["confirm"] = "refusé (409)"

        thread = threading.Thread(target=confirm)
        thread.start()
        thread.join(timeout=1.0)
        assert thread.is_alive(), "la confirmation aurait dû attendre le verrou"

        debtor = holder.get(User, ids["debtor"])
        ss.resolve_settlement(holder, ids["settlement"], debtor, "cancel")
        thread.join(timeout=10)
        assert not thread.is_alive()

        with Session(engine) as check:
            final = check.get(Settlement, ids["settlement"]).status
    finally:
        holder.close()
        if thread is not None:
            thread.join(timeout=10)
        with Session(engine) as cleanup:
            cleanup.execute(delete(Group).where(Group.id == ids["group"]))
            cleanup.execute(
                delete(User).where(User.id.in_([ids["debtor"], ids["creditor"]]))
            )
            cleanup.commit()

    assert outcome["confirm"] == "refusé (409)"
    assert final == "CANCELLED"
