"""Cycle de vie des règlements (UC-08, UC-09, BUSINESS_RULES §6, P-10).

Règles appliquées :
- le débiteur déclare un règlement (`PENDING`) dont le montant égale exactement un
  virement du plan de remboursement actuel : pas de règlement partiel ;
- un seul règlement `PENDING` par groupe (verrou applicatif ici, index unique
  partiel en base comme filet de sécurité) ;
- le créancier confirme (`CONFIRMED`) ou rejette (`REJECTED`), le débiteur annule
  (`CANCELLED`) ; tout autre acteur est refusé, toute sortie d'un état final aussi ;
- le groupe est verrouillé avant toute vérification (P-10) : deux résolutions
  simultanées du même règlement ne peuvent pas réussir toutes les deux.

Les soldes ne sont jamais modifiés ici : seul un règlement `CONFIRMED` est lu par
`balance_service` (RM-04). Les dépenses sont verrouillées par `PENDING` (création :
`expense_service`) et gelées après une confirmation (modification et suppression :
S2-3, via `group_has_confirmed_settlement`).
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Group, Membership, Settlement, SettlementStatus, User
from app.services.balance_service import compute_group_balances
from app.services.calculations import simplify_debts
from app.services.group_service import (
    GroupNotFound,
    NotGroupMember,
    get_group_for_member,
)

__all__ = [
    "GroupNotFound",
    "InvalidSettlement",
    "NotGroupMember",
    "NotSettlementParty",
    "SettlementAlreadyPending",
    "SettlementNotFound",
    "SettlementNotPending",
    "declare_settlement",
    "group_has_confirmed_settlement",
    "group_has_pending_settlement",
    "list_settlements",
    "resolve_settlement",
]

Action = Literal["confirm", "reject", "cancel"]

# action -> (colonne de l'acteur autorisé, statut d'arrivée, message de refus)
_TRANSITIONS: dict[Action, tuple[str, SettlementStatus, str]] = {
    "confirm": (
        "creditor_id",
        SettlementStatus.CONFIRMED,
        "Seul le créancier peut confirmer ce règlement",
    ),
    "reject": (
        "creditor_id",
        SettlementStatus.REJECTED,
        "Seul le créancier peut rejeter ce règlement",
    ),
    "cancel": (
        "debtor_id",
        SettlementStatus.CANCELLED,
        "Seul le débiteur peut annuler ce règlement",
    ),
}

# --- Erreurs métier (traduites en codes HTTP par les routes) ----------------------


class InvalidSettlement(ValueError):
    """Le règlement ne correspond à aucun virement du plan (422)."""


class SettlementAlreadyPending(Exception):
    """Un règlement est déjà en attente dans ce groupe (409)."""


class SettlementNotFound(Exception):
    """Le règlement n'existe pas (404)."""


class NotSettlementParty(Exception):
    """L'acteur n'a pas le droit d'effectuer cette transition (403)."""


class SettlementNotPending(Exception):
    """Le règlement n'est plus en attente : son statut est final (409)."""


# --- Vues retournées aux routes ---------------------------------------------------


@dataclass(frozen=True)
class SettlementView:
    id: int
    group_id: int
    debtor_id: int
    debtor_username: str
    creditor_id: int
    creditor_username: str
    amount_dzd: Decimal
    status: str
    created_at: datetime
    resolved_at: datetime | None


def _views(db: Session, settlements: list[Settlement]) -> list[SettlementView]:
    """Construit les vues avec une seule requête pour tous les `username`."""
    user_ids = {s.debtor_id for s in settlements} | {s.creditor_id for s in settlements}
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
        SettlementView(
            id=s.id,
            group_id=s.group_id,
            debtor_id=s.debtor_id,
            debtor_username=usernames[s.debtor_id],
            creditor_id=s.creditor_id,
            creditor_username=usernames[s.creditor_id],
            amount_dzd=s.amount_dzd,
            status=str(s.status),
            created_at=s.created_at,
            resolved_at=s.resolved_at,
        )
        for s in settlements
    ]


# --- Requêtes réutilisables (aussi par S2-3 pour le gel des dépenses) -------------


def group_has_pending_settlement(db: Session, group_id: int) -> bool:
    """Vrai si un règlement `PENDING` verrouille temporairement le groupe."""
    return bool(
        db.scalar(
            select(
                exists().where(
                    Settlement.group_id == group_id,
                    Settlement.status == SettlementStatus.PENDING.value,
                )
            )
        )
    )


def group_has_confirmed_settlement(db: Session, group_id: int) -> bool:
    """Vrai si une confirmation a gelé définitivement les dépenses du groupe."""
    return bool(
        db.scalar(
            select(
                exists().where(
                    Settlement.group_id == group_id,
                    Settlement.status == SettlementStatus.CONFIRMED.value,
                )
            )
        )
    )


def _lock_group(db: Session, group_id: int, actor: User) -> Group:
    """Verrouille le groupe (P-10), puis vérifie que `actor` en est membre actif."""
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update())
    if group is None:
        raise GroupNotFound(group_id)
    membership = db.get(Membership, (group_id, actor.id))
    if membership is None or membership.left_at is not None:
        raise NotGroupMember(group_id)
    return group


# --- Cas d'utilisation ------------------------------------------------------------


def list_settlements(db: Session, group_id: int, user: User) -> list[SettlementView]:
    """Règlements du groupe, tous statuts, du plus récent au plus ancien."""
    get_group_for_member(db, group_id, user)
    settlements = db.scalars(
        select(Settlement)
        .where(Settlement.group_id == group_id)
        .order_by(Settlement.id.desc())
    ).all()
    return _views(db, list(settlements))


def declare_settlement(
    db: Session, group_id: int, actor: User, creditor_id: int, amount: Decimal
) -> SettlementView:
    """UC-08 : `actor` déclare avoir payé `creditor_id`, le règlement est `PENDING`."""
    _lock_group(db, group_id, actor)
    if group_has_pending_settlement(db, group_id):
        raise SettlementAlreadyPending(group_id)

    # Le plan est calculé sous verrou : les soldes ne peuvent plus changer.
    plan = simplify_debts(compute_group_balances(db, group_id))
    transfer = next(
        (t for t in plan if t.debtor_id == actor.id and t.creditor_id == creditor_id),
        None,
    )
    if transfer is None:
        raise InvalidSettlement(
            "Aucun virement du plan de remboursement ne vous désigne comme "
            "débiteur envers ce membre"
        )
    if amount != transfer.amount:
        raise InvalidSettlement(
            f"Le montant doit être exactement {transfer.amount} DZD : "
            "les règlements partiels ne sont pas pris en charge"
        )

    settlement = Settlement(
        group_id=group_id,
        debtor_id=actor.id,
        creditor_id=creditor_id,
        amount_dzd=transfer.amount,
        status=SettlementStatus.PENDING.value,
    )
    db.add(settlement)
    try:
        db.flush()
    except IntegrityError:  # filet de sécurité : index `uq_one_pending_per_group`
        db.rollback()
        raise SettlementAlreadyPending(group_id) from None
    db.commit()
    db.refresh(settlement)
    return _views(db, [settlement])[0]


def resolve_settlement(
    db: Session, settlement_id: int, actor: User, action: Action
) -> SettlementView:
    """UC-08, UC-09 : confirme, rejette ou annule un règlement `PENDING`.

    Ordre des refus : 404 (inconnu), 403 (mauvais acteur), 409 (déjà résolu).
    """
    party_column, new_status, refusal = _TRANSITIONS[action]

    group_id = db.scalar(
        select(Settlement.group_id).where(Settlement.id == settlement_id)
    )
    if group_id is None:
        raise SettlementNotFound(settlement_id)

    # Verrou du groupe, puis relecture du règlement : son statut a pu changer
    # pendant l'attente du verrou (résolution concurrente).
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update())
    settlement = db.get(Settlement, settlement_id, populate_existing=True)
    if group is None or settlement is None:
        raise SettlementNotFound(settlement_id)

    membership = db.get(Membership, (group_id, actor.id))
    is_active_member = membership is not None and membership.left_at is None
    if not is_active_member or getattr(settlement, party_column) != actor.id:
        raise NotSettlementParty(refusal)
    if settlement.status != SettlementStatus.PENDING.value:
        raise SettlementNotPending(settlement_id)

    settlement.status = new_status.value
    settlement.resolved_at = datetime.now(UTC)
    db.commit()
    db.refresh(settlement)
    return _views(db, [settlement])[0]
