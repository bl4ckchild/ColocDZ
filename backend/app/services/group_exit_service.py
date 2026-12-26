"""Départ d'un membre et suppression d'un groupe (UC-10, UC-11, BUSINESS_RULES §7).

Règles appliquées :
- un membre ordinaire ne part qu'avec un solde nul et sans règlement `PENDING` le
  concernant ; l'administrateur ne peut pas quitter son groupe ;
- l'appartenance est conservée avec `left_at`, comme tout l'historique (P-08) ;
- seul l'administrateur supprime le groupe, si tous les soldes sont nuls et si aucun
  règlement n'y est `PENDING` ; la suppression est définitive ;
- le groupe est verrouillé avant toute vérification (P-10).
"""

from datetime import UTC, datetime

from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.models import Group, Membership, Settlement, SettlementStatus, User
from app.services.balance_service import compute_group_balances
from app.services.group_service import GroupNotFound, NotGroupAdmin, NotGroupMember

__all__ = [
    "AdminCannotLeave",
    "GroupNotFound",
    "GroupNotSettled",
    "MemberNotSettled",
    "NotGroupAdmin",
    "NotGroupMember",
    "PendingSettlement",
    "delete_group",
    "leave_group",
]


# --- Erreurs métier (traduites en codes HTTP par les routes) ----------------------


class AdminCannotLeave(Exception):
    """L'administrateur garde son rôle tant que le groupe existe (403)."""


class PendingSettlement(Exception):
    """Un règlement en attente empêche l'opération (409)."""


class MemberNotSettled(Exception):
    """Le solde du membre n'est pas nul (409)."""


class GroupNotSettled(Exception):
    """Au moins un solde du groupe n'est pas nul (409)."""


# --- Requêtes internes ------------------------------------------------------------


def _lock_group(db: Session, group_id: int, actor: User) -> tuple[Group, Membership]:
    """Verrouille le groupe (P-10), puis vérifie que `actor` en est membre actif."""
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update())
    if group is None:
        raise GroupNotFound(group_id)
    membership = db.get(Membership, (group_id, actor.id))
    if membership is None or membership.left_at is not None:
        raise NotGroupMember(group_id)
    return group, membership


def _has_pending(db: Session, group_id: int, user_id: int | None = None) -> bool:
    """Règlement `PENDING` dans le groupe, ou seulement ceux de `user_id`."""
    pending = exists().where(
        Settlement.group_id == group_id,
        Settlement.status == SettlementStatus.PENDING.value,
    )
    if user_id is not None:
        pending = pending.where(
            or_(Settlement.debtor_id == user_id, Settlement.creditor_id == user_id)
        )
    return bool(db.scalar(select(pending)))


# --- Cas d'utilisation ------------------------------------------------------------


def leave_group(db: Session, group_id: int, actor: User) -> None:
    """UC-10 : un membre ordinaire quitte le groupe, son historique est conservé."""
    group, membership = _lock_group(db, group_id, actor)
    if group.admin_id == actor.id:
        raise AdminCannotLeave(group_id)
    if _has_pending(db, group_id, actor.id):
        raise PendingSettlement(group_id)
    if compute_group_balances(db, group_id)[actor.id] != 0:
        raise MemberNotSettled(group_id)
    membership.left_at = datetime.now(UTC)
    db.commit()


def delete_group(db: Session, group_id: int, actor: User) -> None:
    """UC-11 : l'administrateur supprime définitivement le groupe et ses données."""
    group, _ = _lock_group(db, group_id, actor)
    if group.admin_id != actor.id:
        raise NotGroupAdmin(group_id)
    if _has_pending(db, group_id):
        raise PendingSettlement(group_id)
    if any(balance != 0 for balance in compute_group_balances(db, group_id).values()):
        raise GroupNotSettled(group_id)
    # Dépenses, parts, règlements et appartenances : `ON DELETE CASCADE` en base.
    db.delete(group)
    db.commit()
