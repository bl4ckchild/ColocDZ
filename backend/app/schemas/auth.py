"""Schémas Pydantic de l'authentification (règle P-01)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# P-01 : 3 à 30 caractères parmi a-z, 0-9 et _ (même règle que la contrainte SQL).
USERNAME_PATTERN = r"^[a-z0-9_]{3,30}$"


class UserCreate(BaseModel):
    username: str = Field(pattern=USERNAME_PATTERN, examples=["ali_23"])
    # P-01 : 8 caractères minimum. La borne haute évite de faire hacher par Argon2
    # des chaînes arbitrairement longues (protection contre le déni de service).
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
