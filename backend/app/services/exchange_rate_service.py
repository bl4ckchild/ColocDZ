"""Service de taux de change : cache PostgreSQL d'abord, Frankfurter ensuite."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Literal, Protocol
from zoneinfo import ZoneInfo

from app.clients.frankfurter import FetchedRate, FrankfurterError

QUOTE_CURRENCY = "DZD"
FOREIGN_CURRENCIES = ("EUR", "USD")
RATE_PRECISION = Decimal("0.00000001")  # NUMERIC(18,8)
ALGIERS = ZoneInfo("Africa/Algiers")


class InvalidRateRequest(ValueError):
    """Devise non acceptée ou date future (P-02) : à traduire en 422."""


class RateUnavailable(Exception):
    """Aucun taux en cache et Frankfurter indisponible : à traduire en 503."""


@dataclass(frozen=True)
class RateResult:
    rate: Decimal
    rate_date: date
    source: Literal["cache", "api"]


class RateRepository(Protocol):
    def get(
        self, base: str, quote: str, requested_date: date
    ) -> FetchedRate | None: ...

    def save(
        self,
        base: str,
        quote: str,
        requested_date: date,
        rate: Decimal,
        rate_date: date,
    ) -> FetchedRate: ...


class RateFetcher(Protocol):
    def fetch_rate(self, base: str, quote: str, on_date: date) -> FetchedRate: ...


def today_algiers() -> date:
    """Date du jour en Algérie (évite de refuser « aujourd'hui » après minuit)."""
    return datetime.now(ALGIERS).date()


class ExchangeRateService:
    def __init__(
        self,
        repository: RateRepository,
        fetcher: RateFetcher,
        today: Callable[[], date] = today_algiers,
    ) -> None:
        self._repository = repository
        self._fetcher = fetcher
        self._today = today

    def get_rate(self, currency: str, requested_date: date) -> RateResult:
        currency = currency.upper()
        if currency not in FOREIGN_CURRENCIES:
            raise InvalidRateRequest("Devise acceptée : EUR ou USD")
        if requested_date > self._today():
            raise InvalidRateRequest("La date ne peut pas être future")

        cached = self._repository.get(currency, QUOTE_CURRENCY, requested_date)
        if cached is not None:
            return RateResult(cached.rate, cached.rate_date, "cache")

        try:
            fetched = self._fetcher.fetch_rate(currency, QUOTE_CURRENCY, requested_date)
            rate = fetched.rate.quantize(RATE_PRECISION, rounding=ROUND_HALF_UP)
        except (FrankfurterError, InvalidOperation) as exc:
            raise RateUnavailable("Taux de change indisponible") from exc
        if rate <= 0:
            raise RateUnavailable("Taux de change indisponible")

        stored = self._repository.save(
            currency, QUOTE_CURRENCY, requested_date, rate, fetched.rate_date
        )
        return RateResult(stored.rate, stored.rate_date, "api")
