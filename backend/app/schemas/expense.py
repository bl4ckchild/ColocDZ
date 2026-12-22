"""Schémas Pydantic des dépenses (UC-04, UC-05, RM-02, RM-03).

Contrat : les montants et les taux circulent en chaînes (`"100.00"`), jamais en
nombres JSON. Un nombre en entrée est refusé (422) plutôt que converti : un
flottant a déjà perdu de la précision avant d'arriver dans l'API.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    model_validator,
)

CENT = Decimal("0.01")
RATE_UNIT = Decimal("0.00000001")  # NUMERIC(18,8)


def _require_string_amount(value: object) -> object:
    if isinstance(value, bool) or not isinstance(value, str | Decimal):
        raise ValueError('Le montant doit être une chaîne de caractères, ex. "100.00"')
    return value


# NUMERIC(12,2) : 10 chiffres avant la virgule, 2 après, strictement positif.
Money = Annotated[
    Decimal,
    BeforeValidator(_require_string_amount),
    Field(gt=0, max_digits=12, decimal_places=2, examples=["100.00"]),
]

Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


class ShareInput(BaseModel):
    user_id: int
    amount_dzd: Money  # P-04 : les parts personnalisées sont saisies en DZD


class ExpenseCreate(BaseModel):
    description: Description = Field(examples=["Courses"])
    amount: Money
    currency: Literal["DZD", "EUR", "USD"]
    expense_date: date
    payer_id: int
    split_type: Literal["equal", "custom"]
    participants: list[int] | None = None  # avec split_type = "equal"
    shares: list[ShareInput] | None = None  # avec split_type = "custom"

    @model_validator(mode="after")
    def _check_split(self) -> Self:
        if self.split_type == "equal":
            if not self.participants:
                raise ValueError("`participants` est requis avec split_type=equal")
            if self.shares is not None:
                raise ValueError("`shares` n'est pas accepté avec split_type=equal")
            ids = self.participants
        else:
            if not self.shares:
                raise ValueError("`shares` est requis avec split_type=custom")
            if self.participants is not None:
                raise ValueError(
                    "`participants` n'est pas accepté avec split_type=custom"
                )
            ids = [share.user_id for share in self.shares]
        if len(set(ids)) != len(ids):
            raise ValueError("Un membre ne peut apparaître qu'une seule fois")
        return self


def _money(value: Decimal) -> str:
    return format(value.quantize(CENT), "f")


class ShareRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    amount_dzd: Decimal

    @field_serializer("amount_dzd")
    def _serialize_amount(self, value: Decimal) -> str:
        return _money(value)


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
    shares: list[ShareRead]

    @field_serializer("amount_original", "amount_dzd")
    def _serialize_amount(self, value: Decimal) -> str:
        return _money(value)

    @field_serializer("exchange_rate")
    def _serialize_rate(self, value: Decimal | None) -> str | None:
        return None if value is None else format(value.quantize(RATE_UNIT), "f")
