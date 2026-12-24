"""Schémas Pydantic des soldes et du plan de remboursement (UC-07)."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

# Contrat (ARCHITECTURE.md §6) : les montants sortent en chaînes, ex. "-33.33".
MoneyOut = Annotated[
    Decimal, PlainSerializer(lambda value: format(value, ".2f"), return_type=str)
]


class BalanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    balance_dzd: MoneyOut = Field(
        description="Positif : le membre doit recevoir. Négatif : il doit payer."
    )


class TransferRead(BaseModel):
    """Un virement proposé : le débiteur paie le créancier."""

    model_config = ConfigDict(from_attributes=True)

    debtor_id: int
    debtor_username: str
    creditor_id: int
    creditor_username: str
    amount_dzd: MoneyOut
