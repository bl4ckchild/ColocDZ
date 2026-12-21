"""Schémas Pydantic des groupes et de leurs membres (UC-02, UC-03, §7)."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.auth import USERNAME_PATTERN

# Même borne que la colonne `groups.name VARCHAR(100)` ; espaces de bord retirés
# pour refuser un nom composé uniquement d'espaces.
GroupName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class GroupCreate(BaseModel):
    name: GroupName = Field(examples=["Coloc Bab Ezzouar"])


class MemberAdd(BaseModel):
    # §7 : ajout par `username` exact d'un compte existant (règle P-01).
    username: str = Field(pattern=USERNAME_PATTERN, examples=["ali_23"])


class MemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    is_admin: bool
    joined_at: datetime


class GroupRead(BaseModel):
    """Résumé d'un groupe, pour la liste « Mes groupes »."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    admin_id: int
    created_at: datetime
    member_count: int
    is_admin: bool


class GroupDetail(GroupRead):
    """Groupe et ses membres actifs (le départ d'un membre arrive avec S2-2)."""

    members: list[MemberRead]
