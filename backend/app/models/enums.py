from enum import StrEnum


class Currency(StrEnum):
    DZD = "DZD"
    EUR = "EUR"
    USD = "USD"


class SettlementStatus(StrEnum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
