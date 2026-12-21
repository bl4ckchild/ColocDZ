"""Logique métier des dépenses (UC-04, UC-05, RM-02, RM-03, P-02, P-04 à P-07, P-10).

Création d'une dépense, dans cet ordre :
1. contrôles sans verrou : date non future, accès au groupe ;
2. taux de change (appel réseau possible, donc AVANT le verrou) ;
3. calcul des parts (fonctions pures de `calculations`) ;
4. verrou `SELECT ... FOR UPDATE` sur le groupe (P-10), puis re-vérification sous
   verrou : appartenance de l'acteur, aucun règlement `PENDING`, membres actifs ;
5. insertion de la dépense et de ses parts dans une seule transaction.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import exists, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Expense,
    ExpenseShare,
    Group,
    Membership,
    Settlement,
    SettlementStatus,
    User,
)
from app.services.calculations import (
    InvalidAmountError,
    convert_to_dzd,
    split_equally,
    validate_custom_shares,
)
from app.services.exchange_rate_service import (
    ExchangeRateService,
    InvalidRateRequest,
    today_algiers,
)
from app.services.group_service import (
    GroupNotFound,
    NotGroupMember,
    get_group_for_member,
)

MAX_AMOUNT_DZD = Decimal("9999999999.99")  # limite de NUMERIC(12,2)

__all__ = [
    "GroupLocked",
    "GroupNotFound",
    "InvalidExpense",
    "InvalidRateRequest",
    "MembershipChanged",
    "NotGroupMember",
    "create_expense",
    "list_expenses",
]

# --- Erreurs métier (traduites en codes HTTP par les routes) ----------------------


class InvalidExpense(ValueError):
    """Données de la dépense refusées (422)."""


class GroupLocked(Exception):
    """Un règlement est en attente : les dépenses du groupe sont verrouillées (409)."""


class MembershipChanged(Exception):
    """Un membre désigné a quitté le groupe entre-temps (409)."""


# --- Vues retournées aux routes ---------------------------------------------------


@dataclass(frozen=True)
class ShareView:
    user_id: int
    username: str
    amount_dzd: Decimal


@dataclass(frozen=True)
class ExpenseView:
    id: int
    group_id: int
    description: str
    amount_original: Decimal
    currency: str
    exchange_rate: Decimal | None
    rate_date: date | None
    amount_dzd: Decimal
    expense_date: date
    payer_id: int
    payer_username: str
    created_by_id: int
    created_at: datetime
    shares: list[ShareView]


def _views(db: Session, expenses: list[Expense]) -> list[ExpenseView]:
    """Construit les vues avec une seule requête pour tous les `username`."""
    user_ids = {e.payer_id for e in expenses}
    user_ids |= {s.user_id for e in expenses for s in e.shares}
    usernames = (
        {
            row.id: row.username
            for row in db.execute(
                select(User.id, User.username).where(User.id.in_(user_ids))
            )
        }
        if user_ids
        else {}
    )
    return [
        ExpenseView(
            id=e.id,
            group_id=e.group_id,
            description=e.description,
            amount_original=e.amount_original,
            currency=e.currency,
            exchange_rate=e.exchange_rate,
            rate_date=e.rate_date,
            amount_dzd=e.amount_dzd,
            expense_date=e.expense_date,
            payer_id=e.payer_id,
            payer_username=usernames[e.payer_id],
            created_by_id=e.created_by_id,
            created_at=e.created_at,
            shares=[
                ShareView(s.user_id, usernames[s.user_id], s.amount_dzd)
                for s in sorted(e.shares, key=lambda s: s.user_id)
            ],
        )
        for e in expenses
    ]


# --- Cas d'utilisation ------------------------------------------------------------


def list_expenses(db: Session, group_id: int, user: User) -> list[ExpenseView]:
    """UC-05 : dépenses du groupe, de la plus récente à la plus ancienne."""
    get_group_for_member(db, group_id, user)
    expenses = db.scalars(
        select(Expense)
        .options(selectinload(Expense.shares))
        .where(Expense.group_id == group_id)
        .order_by(Expense.expense_date.desc(), Expense.id.desc())
    ).all()
    return _views(db, list(expenses))


def create_expense(
    db: Session,
    rate_service: ExchangeRateService,
    group_id: int,
    actor: User,
    *,
    description: str,
    amount: Decimal,
    currency: str,
    expense_date: date,
    payer_id: int,
    participants: list[int] | None = None,
    shares: dict[int, Decimal] | None = None,
) -> ExpenseView:
    """UC-04 : enregistre une dépense et ses parts dans une même transaction."""
    # 1. Contrôles sans verrou (évite un appel réseau pour un non-membre).
    if expense_date > today_algiers():
        raise InvalidExpense("La date de la dépense ne peut pas être future")  # P-02
    get_group_for_member(db, group_id, actor)

    # 2. Conversion en DZD (RM-03). Le taux est mis en cache par son propre service ;
    #    l'appel réseau se fait avant le verrou pour ne pas le tenir pendant 10 s.
    if currency == "DZD":
        exchange_rate, rate_date, amount_dzd = None, None, amount
    else:
        rate = rate_service.get_rate(currency, expense_date)
        exchange_rate, rate_date = rate.rate, rate.rate_date
        amount_dzd = convert_to_dzd(amount, rate.rate)  # P-03
    if amount_dzd > MAX_AMOUNT_DZD:
        raise InvalidExpense("Le montant converti dépasse la limite autorisée")

    # 3. Parts en DZD (RM-02) : égales (P-05) ou saisies (P-04).
    try:
        if shares is None:
            computed = split_equally(amount_dzd, participants or [])
        else:
            computed = validate_custom_shares(amount_dzd, shares)
    except InvalidAmountError as exc:
        raise InvalidExpense(str(exc)) from exc

    # 4. Verrou du groupe (P-10), puis vérifications sous verrou.
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update())
    if group is None:
        raise GroupNotFound(group_id)
    actor_membership = db.get(Membership, (group_id, actor.id))
    if actor_membership is None or actor_membership.left_at is not None:
        raise NotGroupMember(group_id)
    if db.scalar(
        select(
            exists().where(
                Settlement.group_id == group_id,
                Settlement.status == SettlementStatus.PENDING.value,
            )
        )
    ):
        raise GroupLocked(group_id)

    involved = {payer_id, *computed}
    memberships = {
        m.user_id: m
        for m in db.scalars(
            select(Membership).where(
                Membership.group_id == group_id, Membership.user_id.in_(involved)
            )
        )
    }
    for user_id in sorted(involved):
        membership = memberships.get(user_id)
        if membership is None:  # P-07 : jamais membre de ce groupe
            raise InvalidExpense(f"L'utilisateur {user_id} n'est pas membre du groupe")
        if membership.left_at is not None:  # a quitté pendant la saisie
            raise MembershipChanged(user_id)

    # 5. Insertion atomique : la dépense et toutes ses parts, ou rien.
    expense = Expense(
        group_id=group_id,
        payer_id=payer_id,
        created_by_id=actor.id,
        description=description,
        amount_original=amount,
        currency=currency,
        exchange_rate=exchange_rate,
        rate_date=rate_date,
        amount_dzd=amount_dzd,
        expense_date=expense_date,
    )
    db.add(expense)
    db.flush()
    db.add_all(
        ExpenseShare(expense_id=expense.id, user_id=user_id, amount_dzd=share)
        for user_id, share in computed.items()
    )
    db.commit()
    db.refresh(expense)
    return _views(db, [expense])[0]
