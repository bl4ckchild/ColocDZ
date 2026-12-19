"""Tests d'intégration : contraintes du schéma, appliquées par PostgreSQL lui-même."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.models import (
    Expense,
    ExpenseShare,
    Group,
    Membership,
    Settlement,
    SettlementStatus,
    User,
)

EXPECTED_TABLES = {
    "users",
    "groups",
    "memberships",
    "expenses",
    "expense_shares",
    "settlements",
    "exchange_rates",
}


def make_user(db, username: str) -> User:
    user = User(username=username, password_hash="x")
    db.add(user)
    db.flush()
    return user


def make_group(db, admin: User) -> Group:
    group = Group(name="Coloc", admin_id=admin.id)
    db.add(group)
    db.flush()
    return group


def make_expense(db, group, user, **overrides) -> Expense:
    fields = {
        "group_id": group.id,
        "payer_id": user.id,
        "created_by_id": user.id,
        "description": "Courses",
        "amount_original": Decimal("100.00"),
        "currency": "DZD",
        "amount_dzd": Decimal("100.00"),
        "expense_date": date(2026, 12, 1),
    }
    expense = Expense(**{**fields, **overrides})
    db.add(expense)
    db.flush()
    return expense


def test_migration_creates_all_tables(engine):
    assert EXPECTED_TABLES <= set(inspect(engine).get_table_names())


def test_username_must_match_format(db):
    db.add(User(username="Ab", password_hash="x"))  # trop court et majuscule
    with pytest.raises(IntegrityError):
        db.flush()


def test_username_is_unique(db):
    make_user(db, "ali")
    db.add(User(username="ali", password_hash="x"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_only_one_pending_settlement_per_group(db):
    ali, sara = make_user(db, "ali"), make_user(db, "sara")
    group = make_group(db, ali)
    db.add(
        Settlement(
            group_id=group.id,
            debtor_id=sara.id,
            creditor_id=ali.id,
            amount_dzd=Decimal("50.00"),
        )
    )
    db.flush()
    db.add(
        Settlement(
            group_id=group.id,
            debtor_id=sara.id,
            creditor_id=ali.id,
            amount_dzd=Decimal("20.00"),
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_new_pending_allowed_once_previous_is_resolved(db):
    ali, sara = make_user(db, "ali"), make_user(db, "sara")
    group = make_group(db, ali)
    first = Settlement(
        group_id=group.id,
        debtor_id=sara.id,
        creditor_id=ali.id,
        amount_dzd=Decimal("50.00"),
    )
    db.add(first)
    db.flush()
    first.status = SettlementStatus.CONFIRMED
    db.flush()
    db.add(
        Settlement(
            group_id=group.id,
            debtor_id=sara.id,
            creditor_id=ali.id,
            amount_dzd=Decimal("20.00"),
        )
    )
    db.flush()  # ne doit pas lever d'erreur


def test_settlement_parties_must_differ(db):
    ali = make_user(db, "ali")
    group = make_group(db, ali)
    db.add(
        Settlement(
            group_id=group.id,
            debtor_id=ali.id,
            creditor_id=ali.id,
            amount_dzd=Decimal("10.00"),
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_foreign_currency_expense_requires_rate(db):
    ali = make_user(db, "ali")
    group = make_group(db, ali)
    with pytest.raises(IntegrityError):
        make_expense(
            db,
            group,
            ali,
            currency="EUR",
            amount_original=Decimal("10.00"),
            amount_dzd=Decimal("1500.00"),
        )


def test_foreign_currency_expense_with_rate_is_accepted(db):
    ali = make_user(db, "ali")
    group = make_group(db, ali)
    expense = make_expense(
        db,
        group,
        ali,
        currency="EUR",
        amount_original=Decimal("10.00"),
        exchange_rate=Decimal("150.12340000"),
        rate_date=date(2026, 12, 1),
        amount_dzd=Decimal("1501.23"),
    )
    assert expense.exchange_rate == Decimal("150.12340000")


def test_share_must_be_strictly_positive(db):
    ali = make_user(db, "ali")
    group = make_group(db, ali)
    expense = make_expense(db, group, ali)
    db.add(
        ExpenseShare(expense_id=expense.id, user_id=ali.id, amount_dzd=Decimal("0.00"))
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_deleting_a_group_deletes_its_data(db):
    ali, sara = make_user(db, "ali"), make_user(db, "sara")
    group = make_group(db, ali)
    db.add(Membership(group_id=group.id, user_id=ali.id))
    expense = make_expense(db, group, ali)
    db.add(
        ExpenseShare(
            expense_id=expense.id, user_id=sara.id, amount_dzd=Decimal("100.00")
        )
    )
    db.flush()
    db.delete(group)
    db.flush()
    assert db.query(Expense).count() == 0
    assert db.query(ExpenseShare).count() == 0
    assert db.query(Membership).count() == 0
