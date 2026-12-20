"""Logique métier des groupes et des membres (UC-02, UC-03, BUSINESS_RULES §7).

Règles appliquées :
- le créateur d'un groupe en devient automatiquement l'administrateur et le premier
  membre ;
- seul un membre actif (`left_at` vide) peut consulter un groupe (ADR-003) ;
- seul l'administrateur ajoute un membre, par `username` exact d'un compte existant ;
- un ancien membre rajouté retrouve son appartenance : `left_at` remis à vide (P-08).
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models import Group, Membership, User
from app.services.auth_service import get_user_by_username

# --- Erreurs métier (traduites en codes HTTP par les routes) ----------------------


class GroupNotFound(Exception):
    """Le groupe n'existe pas (404)."""


class NotGroupMember(Exception):
    """L'utilisateur n'est pas membre actif du groupe (403)."""


class NotGroupAdmin(Exception):
    """L'action est réservée à l'administrateur du groupe (403)."""


class UserNotFound(Exception):
    """Aucun compte ne porte ce username (404)."""


class AlreadyMember(Exception):
    """L'utilisateur est déjà membre actif du groupe (409)."""


# --- Vues retournées aux routes ---------------------------------------------------


@dataclass(frozen=True)
class MemberView:
    user_id: int
    username: str
    is_admin: bool
    joined_at: datetime


@dataclass(frozen=True)
class GroupView:
    id: int
    name: str
    admin_id: int
    created_at: datetime
    member_count: int
    is_admin: bool


@dataclass(frozen=True)
class GroupDetailView(GroupView):
    members: list[MemberView]


# --- Requêtes internes ------------------------------------------------------------


def _active_membership(db: Session, group_id: int, user_id: int) -> Membership | None:
    return db.scalar(
        select(Membership).where(
            Membership.group_id == group_id,
            Membership.user_id == user_id,
            Membership.left_at.is_(None),
        )
    )


def _active_members(db: Session, group: Group) -> list[MemberView]:
    # joinedload : un seul aller-retour pour les appartenances et leurs comptes (N+1).
    memberships = db.scalars(
        select(Membership)
        .options(joinedload(Membership.user))
        .where(Membership.group_id == group.id, Membership.left_at.is_(None))
        # L'administrateur d'abord, puis par ordre d'arrivée (ordre stable).
        .order_by(
            Membership.user_id != group.admin_id,
            Membership.joined_at,
            Membership.user_id,
        )
    ).all()
    return [
        MemberView(
            user_id=m.user_id,
            username=m.user.username,
            is_admin=m.user_id == group.admin_id,
            joined_at=m.joined_at,
        )
        for m in memberships
    ]


def _detail(db: Session, group: Group, user: User) -> GroupDetailView:
    members = _active_members(db, group)
    return GroupDetailView(
        id=group.id,
        name=group.name,
        admin_id=group.admin_id,
        created_at=group.created_at,
        member_count=len(members),
        is_admin=group.admin_id == user.id,
        members=members,
    )


def get_group_for_member(db: Session, group_id: int, user: User) -> Group:
    """Groupe dont `user` est membre actif. 404 s'il n'existe pas, 403 sinon.

    Point de contrôle d'accès réutilisable par les autres services du groupe
    (dépenses, soldes, règlements).
    """
    group = db.get(Group, group_id)
    if group is None:
        raise GroupNotFound(group_id)
    if _active_membership(db, group_id, user.id) is None:
        raise NotGroupMember(group_id)
    return group


# --- Cas d'utilisation ------------------------------------------------------------


def create_group(db: Session, name: str, creator: User) -> GroupDetailView:
    """UC-02 : le créateur devient administrateur et premier membre du groupe."""
    group = Group(name=name, admin_id=creator.id)
    db.add(group)
    db.flush()  # attribue group.id
    db.add(Membership(group_id=group.id, user_id=creator.id))
    db.commit()
    db.refresh(group)
    return _detail(db, group, creator)


def list_user_groups(db: Session, user: User) -> list[GroupView]:
    """Groupes dont `user` est membre actif, du plus récent au plus ancien."""
    member_count = (
        select(func.count())
        .where(Membership.group_id == Group.id, Membership.left_at.is_(None))
        .correlate(Group)
        .scalar_subquery()
    )
    rows = db.execute(
        select(Group, member_count)
        .join(Membership, Membership.group_id == Group.id)
        .where(Membership.user_id == user.id, Membership.left_at.is_(None))
        .order_by(Group.created_at.desc(), Group.id.desc())
    ).all()
    return [
        GroupView(
            id=group.id,
            name=group.name,
            admin_id=group.admin_id,
            created_at=group.created_at,
            member_count=count,
            is_admin=group.admin_id == user.id,
        )
        for group, count in rows
    ]


def get_group_detail(db: Session, group_id: int, user: User) -> GroupDetailView:
    group = get_group_for_member(db, group_id, user)
    return _detail(db, group, user)


def add_member(db: Session, group_id: int, actor: User, username: str) -> MemberView:
    """UC-03 : l'administrateur ajoute un compte existant par son `username` exact."""
    # Verrou sur la ligne du groupe (P-10) : sérialise l'ajout avec un départ ou la
    # suppression du groupe qui se produiraient en même temps.
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update())
    if group is None:
        raise GroupNotFound(group_id)
    if _active_membership(db, group_id, actor.id) is None:
        raise NotGroupMember(group_id)
    if group.admin_id != actor.id:
        raise NotGroupAdmin(group_id)

    target = get_user_by_username(db, username)
    if target is None:
        raise UserNotFound(username)

    membership = db.get(Membership, (group_id, target.id))
    if membership is not None and membership.left_at is None:
        raise AlreadyMember(username)
    if membership is not None:
        membership.left_at = None  # P-08 : un rajout remet `left_at` à vide
    else:
        membership = Membership(group_id=group_id, user_id=target.id)
        db.add(membership)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AlreadyMember(username) from exc
    db.refresh(membership)
    return MemberView(
        user_id=target.id,
        username=target.username,
        is_admin=target.id == group.admin_id,
        joined_at=membership.joined_at,
    )
