"""Données de démonstration : `python seed.py` (relançable sans doublons)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    Expense,
    ExpenseShare,
    Group,
    Membership,
    Settlement,
    SettlementStatus,
    User,
)
from app.repositories.exchange_rate_repository import ExchangeRateRepository
from app.services.calculations import (
    ExpenseRecord,
    compute_balances,
    convert_to_dzd,
    simplify_debts,
    split_equally,
    validate_custom_shares,
)
from app.services.exchange_rate_service import today_algiers

PASSWORD = "demo-colocdz-2026"
# Taux FICTIFS, mis en cache pour fonctionner sans appel réseau.
RATES = {"EUR": Decimal("150.00000000"), "USD": Decimal("135.00000000")}


def get_user(db: Session, username: str) -> User:
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        user = User(username=username, password_hash=hash_password(PASSWORD))
        db.add(user)
        db.flush()
    return user


def cache_rates(db: Session) -> None:
    cache = ExchangeRateRepository(db)
    day = today_algiers() - timedelta(days=3)
    for currency, rate in RATES.items():
        if cache.get(currency, "DZD", day) is None:
            cache.save(currency, "DZD", day, rate, day)


def seed_group(db: Session, name: str, users: list[User], status: str) -> None:
    admin = users[0]
    query = select(Group).where(Group.name == name, Group.admin_id == admin.id)
    if db.scalar(query):
        return
    group = Group(name=name, admin_id=admin.id)
    db.add(group)
    db.flush()
    db.add_all(Membership(group_id=group.id, user_id=u.id) for u in users)

    ids = [u.id for u in users]
    day = today_algiers() - timedelta(days=3)
    cache = ExchangeRateRepository(db)
    records = []
    for description, amount, currency, custom in (
        ("Courses", Decimal("4500.00"), "DZD", False),
        ("Internet", Decimal("30.00"), "EUR", True),
        ("Abonnement vidéo", Decimal("12.00"), "USD", False),
    ):
        rate = rate_date = None
        total = amount
        if currency != "DZD":
            cached = cache.get(currency, "DZD", day)
            rate, rate_date = cached.rate, cached.rate_date
            total = convert_to_dzd(amount, rate)
        if custom:
            part = (total / 4).quantize(Decimal("0.01"))
            parts = {user_id: part for user_id in ids[1:]}
            parts[ids[0]] = total - part * len(ids[1:])
            shares = validate_custom_shares(total, parts)
        else:
            shares = split_equally(total, ids)
        expense = Expense(
            group_id=group.id,
            payer_id=admin.id,
            created_by_id=admin.id,
            description=description,
            amount_original=amount,
            currency=currency,
            exchange_rate=rate,
            rate_date=rate_date,
            amount_dzd=total,
            expense_date=day,
        )
        expense.shares = [
            ExpenseShare(user_id=user_id, amount_dzd=share)
            for user_id, share in shares.items()
        ]
        db.add(expense)
        records.append(ExpenseRecord(admin.id, total, shares))

    # Le règlement reprend exactement un virement du plan (RM-01).
    transfer = simplify_debts(compute_balances(ids, records))[0]
    resolved = datetime.now(UTC) if status == SettlementStatus.CONFIRMED else None
    db.add(
        Settlement(
            group_id=group.id,
            debtor_id=transfer.debtor_id,
            creditor_id=transfer.creditor_id,
            amount_dzd=transfer.amount,
            status=status,
            resolved_at=resolved,
        ),
    )


def main() -> None:
    with SessionLocal() as db:
        cache_rates(db)  # en premier : `save` valide la transaction
        amine, sara, yacine, lina = (
            get_user(db, name) for name in ("amine", "sara", "yacine", "lina")
        )
        seed_group(db, "Coloc Sétif", [amine, sara, yacine], "CONFIRMED")
        seed_group(db, "Coloc Alger", [sara, lina, amine], "PENDING")
        db.commit()
    print("Données de démonstration prêtes.")


if __name__ == "__main__":
    main()
