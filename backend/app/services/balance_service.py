"""Soldes et plan de remboursement d'un groupe (UC-07, RM-01, RM-04).

Les soldes sont calculés à la demande et jamais stockés. Ce module charge les
données et délègue tous les calculs aux fonctions pures de `calculations`.
"""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Expense,
    ExpenseShare,
    Membership,
    Settlement,
    SettlementStatus,
    User,
)
from app.services.calculations import (
    ExpenseRecord,
    SettlementRecord,
    compute_balances,
    simplify_debts,
)
from app.services.group_service import (
    GroupNotFound,
    NotGroupMember,
    get_group_for_member,
)

__all__ = [
    "GroupNotFound",
    "NotGroupMember",
    "compute_group_balances",
    "get_settlement_plan",
    "list_balances",
]


# --- Vues retournées aux routes ---------------------------------------------------


@dataclass(frozen=True)
class BalanceView:
    user_id: int
    username: str
    balance_dzd: Decimal


@dataclass(frozen=True)
class TransferView:
    debtor_id: int
    debtor_username: str
    creditor_id: int
    creditor_username: str
    amount_dzd: Decimal


# --- Chargement -------------------------------------------------------------------


def _load_expenses(db: Session, group_id: int) -> list[ExpenseRecord]:
    # Une seule requête : une dépense et ses parts sont toujours lues dans le même
    # état, même si une autre requête les modifie au même moment.
    rows = db.execute(
        select(
            Expense.id,
            Expense.payer_id,
            Expense.amount_dzd,
            ExpenseShare.user_id,
            ExpenseShare.amount_dzd.label("share_dzd"),
        )
        .join(ExpenseShare, ExpenseShare.expense_id == Expense.id)
        .where(Expense.group_id == group_id)
    ).all()
    expenses: dict[int, tuple[int, Decimal]] = {}
    shares: dict[int, dict[int, Decimal]] = defaultdict(dict)
    for row in rows:
        expenses[row.id] = (row.payer_id, row.amount_dzd)
        shares[row.id][row.user_id] = row.share_dzd
    return [
        ExpenseRecord(payer_id, amount_dzd, shares[expense_id])
        for expense_id, (payer_id, amount_dzd) in expenses.items()
    ]


def _load_settlements(db: Session, group_id: int) -> list[SettlementRecord]:
    """Règlements CONFIRMED, les seuls qui modifient les soldes (RM-04)."""
    rows = db.execute(
        select(
            Settlement.debtor_id, Settlement.creditor_id, Settlement.amount_dzd
        ).where(
            Settlement.group_id == group_id,
            Settlement.status == SettlementStatus.CONFIRMED.value,
        )
    ).all()
    return [
        SettlementRecord(r.debtor_id, r.creditor_id, r.amount_dzd, confirmed=True)
        for r in rows
    ]


# --- Cas d'utilisation ------------------------------------------------------------


def compute_group_balances(db: Session, group_id: int) -> dict[int, Decimal]:
    """Solde final de chaque membre, anciens membres compris. Somme nulle.

    Sans contrôle d'accès : l'appelant s'en charge. Pour décider d'une écriture
    (règlement, départ, suppression), appeler après avoir verrouillé le groupe (P-10).
    """
    expenses = _load_expenses(db, group_id)
    settlements = _load_settlements(db, group_id)
    # Les membres partis restent nécessaires : leurs dépenses sont conservées (P-08).
    # Lus en dernier, pour inclure un membre ajouté pendant les requêtes précédentes.
    member_ids = db.scalars(
        select(Membership.user_id).where(Membership.group_id == group_id)
    ).all()
    return compute_balances(member_ids, expenses, settlements)


def list_balances(db: Session, group_id: int, user: User) -> list[BalanceView]:
    """UC-07 : soldes des membres actifs, triés par identifiant."""
    get_group_for_member(db, group_id, user)
    balances = compute_group_balances(db, group_id)
    members = db.execute(
        select(User.id, User.username, Membership.left_at)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.group_id == group_id, User.id.in_(balances))
        .order_by(User.id)
    ).all()
    return [
        BalanceView(m.id, m.username, balances[m.id])
        for m in members
        # Un membre ne part qu'avec un solde nul (§7). S'il ne l'était pas, le
        # montrer : la somme affichée doit toujours valoir zéro.
        if m.left_at is None or balances[m.id] != 0
    ]


def get_settlement_plan(db: Session, group_id: int, user: User) -> list[TransferView]:
    """UC-07 : virements proposés pour solder le groupe (RM-01)."""
    get_group_for_member(db, group_id, user)
    plan = simplify_debts(compute_group_balances(db, group_id))
    user_ids = {t.debtor_id for t in plan} | {t.creditor_id for t in plan}
    usernames = {
        row.id: row.username
        for row in db.execute(
            select(User.id, User.username).where(User.id.in_(user_ids))
        )
    }
    return [
        TransferView(
            debtor_id=t.debtor_id,
            debtor_username=usernames[t.debtor_id],
            creditor_id=t.creditor_id,
            creditor_username=usernames[t.creditor_id],
            amount_dzd=t.amount,
        )
        for t in plan
    ]
