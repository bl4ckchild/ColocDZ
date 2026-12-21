"""Client HTTP de l'API Frankfurter (api.frankfurter.dev/v2, sans clé)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

import httpx


class FrankfurterError(Exception):
    """Erreur réseau, HTTP ou de format lors d'un appel à Frankfurter."""


@dataclass(frozen=True)
class FetchedRate:
    rate: Decimal
    rate_date: date


class FrankfurterClient:
    """Récupère le taux d'une paire de devises à une date donnée.

    `GET {base_url}/rate/{base}/{quote}?date=YYYY-MM-DD` renvoie
    `{"date": ..., "base": ..., "quote": ..., "rate": ...}`. La date renvoyée
    est celle du dernier taux disponible à la date demandée.
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 10.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._transport = transport

    def fetch_rate(self, base: str, quote: str, on_date: date) -> FetchedRate:
        url = f"{self._base_url}/rate/{base}/{quote}"
        try:
            with httpx.Client(
                timeout=self._timeout, transport=self._transport
            ) as client:
                response = client.get(url, params={"date": on_date.isoformat()})
        except httpx.HTTPError as exc:
            raise FrankfurterError(f"Appel Frankfurter impossible : {exc}") from exc

        if response.status_code != 200:
            raise FrankfurterError(
                f"Frankfurter a répondu avec le statut {response.status_code}"
            )
        return self._parse(response, base, quote, on_date)

    @staticmethod
    def _parse(
        response: httpx.Response, base: str, quote: str, on_date: date
    ) -> FetchedRate:
        try:
            # parse_float=Decimal : jamais de float pour un taux financier.
            payload = response.json(parse_float=Decimal)
            rate = Decimal(payload["rate"])
            rate_date = date.fromisoformat(payload["date"])
            same_pair = (
                str(payload["base"]).upper() == base
                and str(payload["quote"]).upper() == quote
            )
        except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
            raise FrankfurterError("Réponse Frankfurter invalide") from exc

        if not same_pair:
            raise FrankfurterError("Paire de devises inattendue dans la réponse")
        if not rate.is_finite() or rate <= 0:
            raise FrankfurterError("Taux invalide dans la réponse")
        if rate_date > on_date:
            raise FrankfurterError("Date du taux postérieure à la date demandée")
        return FetchedRate(rate=rate, rate_date=rate_date)
