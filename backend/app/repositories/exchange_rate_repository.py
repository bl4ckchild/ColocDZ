"""Accès PostgreSQL au cache des taux de change (table exchange_rates)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.clients.frankfurter import FetchedRate
from app.models import ExchangeRate


class ExchangeRateRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, base: str, quote: str, requested_date: date) -> FetchedRate | None:
        row = self._db.execute(
            select(ExchangeRate).where(
                ExchangeRate.base_currency == base,
                ExchangeRate.quote_currency == quote,
                ExchangeRate.requested_date == requested_date,
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        return FetchedRate(rate=row.rate, rate_date=row.rate_date)

    def save(
        self,
        base: str,
        quote: str,
        requested_date: date,
        rate: Decimal,
        rate_date: date,
    ) -> FetchedRate:
        """Insère le taux ; si une requête concurrente l'a déjà inséré, il est conservé.

        Un taux en cache est définitif pour la date demandée (ADR-002).
        Cette méthode valide la transaction : le taux doit survivre même si la
        dépense qui l'a demandé est ensuite refusée.
        """
        statement = (
            pg_insert(ExchangeRate)
            .values(
                base_currency=base,
                quote_currency=quote,
                requested_date=requested_date,
                rate_date=rate_date,
                rate=rate,
            )
            .on_conflict_do_nothing(
                index_elements=["base_currency", "quote_currency", "requested_date"]
            )
        )
        self._db.execute(statement)
        self._db.commit()
        stored = self.get(base, quote, requested_date)
        if stored is None:
            raise RuntimeError("Taux introuvable après insertion")
        return stored
