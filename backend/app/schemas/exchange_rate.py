from datetime import date
from decimal import Decimal

from pydantic import BaseModel, field_serializer


class ExchangeRateOut(BaseModel):
    rate: Decimal
    rate_date: date

    @field_serializer("rate")
    def serialize_rate(self, value: Decimal) -> str:
        # Les montants et taux circulent en chaînes, jamais en flottants.
        return format(value, "f")
