"""Modification et suppression d'une dépense, et gel (S2-3, P-06, P-09, P-10)."""

from datetime import date
from decimal import Decimal

from sqlalchemy import delete, exists, select
from sqlalchemy.orm import Session

from app.models import (
    Expense,
    ExpenseShare,
    Group,
    Membership,
    Settlement,
    SettlementStatus,
    User,
)
from app.services import expense_service as es
from app.services.calculations import (
    InvalidAmountError,
    convert_to_dzd,
    split_equally,
    validate_custom_shares,
)
from app.services.exchange_rate_service import ExchangeRateService, today_algiers
from app.services.group_service import get_group_for_member


class ExpenseNotFound(Exception):
    pass


class NotAllowed(Exception):
    """Ni l'auteur de la dépense, ni l'administrateur du groupe."""


class ExpenseConflict(Exception):
    """L'état du groupe interdit l'opération (409)."""


def _find(db: Session, group_id: int, expense_id: int) -> Expense:
    expense = db.scalar(
        select(Expense)
        .where(Expense.id == expense_id, Expense.group_id == group_id)
        .execution_options(populate_existing=True),
    )
    if expense is None:
        raise ExpenseNotFound(expense_id)
    return expense


def _has_settlement(db: Session, group_id: int, status: SettlementStatus) -> bool:
    condition = exists().where(
        Settlement.group_id == group_id,
        Settlement.status == status.value,
    )
    return db.scalar(select(condition))


def _memberships(db: Session, group_id: int) -> dict[int, Membership]:
    query = select(Membership).where(Membership.group_id == group_id)
    return {m.user_id: m for m in db.scalars(query)}


def _lock_for_write(
    db: Session,
    group_id: int,
    expense_id: int,
    actor: User,
) -> Expense:
    """Verrouille le groupe puis vérifie que la dépense est modifiable."""
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update())
    if group is None:
        raise es.GroupNotFound(group_id)
    members = _memberships(db, group_id)
    membership = members.get(actor.id)
    if membership is None or membership.left_at is not None:
        raise es.NotGroupMember(group_id)
    expense = _find(db, group_id, expense_id)
    if actor.id not in (expense.created_by_id, group.admin_id):
        raise NotAllowed(expense_id)
    if _has_settlement(db, group_id, SettlementStatus.PENDING):
        raise ExpenseConflict("Un règlement est en attente dans ce groupe")
    if _has_settlement(db, group_id, SettlementStatus.CONFIRMED):
        raise ExpenseConflict("Dépenses gelées : un règlement a été confirmé")
    involved = {expense.payer_id, *(s.user_id for s in expense.shares)}
    if any(members[user_id].left_at is not None for user_id in involved):
        raise ExpenseConflict("Cette dépense implique un membre qui a quitté le groupe")
    return expense


def _money_fields(expense: Expense) -> tuple[Decimal, str, date]:
    return expense.amount_original, expense.currency, expense.expense_date


def update_expense(
    db: Session,
    rate_service: ExchangeRateService,
    group_id: int,
    expense_id: int,
    actor: User,
    *,
    description: str,
    amount: Decimal,
    currency: str,
    expense_date: date,
    payer_id: int,
    participants: list[int] | None = None,
    shares: dict[int, Decimal] | None = None,
) -> es.ExpenseView:
    if expense_date > today_algiers():
        raise es.InvalidExpense("La date de la dépense ne peut pas être future")
    get_group_for_member(db, group_id, actor)
    current = _find(db, group_id, expense_id)
    before = _money_fields(current)
    exchange_rate, rate_date = current.exchange_rate, current.rate_date
    amount_dzd = current.amount_dzd
    # P-06 : nouvelle conversion seulement si montant, devise ou date changent.
    # L'appel réseau éventuel a lieu avant le verrou.
    if before != (amount, currency, expense_date):
        if currency == "DZD":
            exchange_rate, rate_date, amount_dzd = None, None, amount
        else:
            rate = rate_service.get_rate(currency, expense_date)
            exchange_rate, rate_date = rate.rate, rate.rate_date
            amount_dzd = convert_to_dzd(amount, rate.rate)
    if amount_dzd > es.MAX_AMOUNT_DZD:
        raise es.InvalidExpense("Le montant converti dépasse la limite autorisée")
    try:
        if shares is None:
            computed = split_equally(amount_dzd, participants or [])
        else:
            computed = validate_custom_shares(amount_dzd, shares)
    except InvalidAmountError as exc:
        raise es.InvalidExpense(str(exc)) from exc

    expense = _lock_for_write(db, group_id, expense_id, actor)
    if _money_fields(expense) != before:
        raise ExpenseConflict("La dépense a changé entre-temps. Actualisez la liste")
    members = _memberships(db, group_id)
    for user_id in sorted({payer_id, *computed}):
        if user_id not in members:
            raise es.InvalidExpense(
                f"L'utilisateur {user_id} n'est pas membre du groupe",
            )
        if members[user_id].left_at is not None:
            raise es.MembershipChanged(user_id)

    expense.description = description
    expense.payer_id = payer_id
    expense.amount_original = amount
    expense.currency = currency
    expense.expense_date = expense_date
    expense.exchange_rate = exchange_rate
    expense.rate_date = rate_date
    expense.amount_dzd = amount_dzd
    db.execute(delete(ExpenseShare).where(ExpenseShare.expense_id == expense.id))
    db.expire(expense, ["shares"])
    db.add_all(
        ExpenseShare(expense_id=expense.id, user_id=user_id, amount_dzd=share)
        for user_id, share in computed.items()
    )
    db.commit()
    db.refresh(expense)
    return es._views(db, [expense])[0]


def delete_expense(db: Session, group_id: int, expense_id: int, actor: User) -> None:
    db.delete(_lock_for_write(db, group_id, expense_id, actor))
    db.commit()
