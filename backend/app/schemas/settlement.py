"""Schémas Pydantic des règlements (UC-08, UC-09, BUSINESS_RULES §6).

Contrat (ARCHITECTURE.md §6.3) : le montant entre et sort en chaîne, ex. `"33.33"`.
Un nombre JSON est refusé en 422, comme pour les dépenses.
"""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer

from app.schemas.expense import CENT, Money

SettlementStatusName = Literal["PENDING", "CONFIRMED", "REJECTED", "CANCELLED"]


class SettlementCreate(BaseModel):
    creditor_id: int = Field(description="Membre à qui vous versez la somme.")
    amount: Money = Field(
        description="Doit égaler exactement le virement correspondant du plan."
    )


class SettlementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    group_id: int
    debtor_id: int
    debtor_username: str
    creditor_id: int
    creditor_username: str
    amount_dzd: Decimal
    status: SettlementStatusName
    created_at: datetime
    resolved_at: datetime | None

    @field_serializer("amount_dzd")
    def _serialize_amount(self, value: Decimal) -> str:
        return format(value.quantize(CENT), "f")
