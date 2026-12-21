"""Tests d'intégration de GET /exchange-rates (PostgreSQL de test, Frankfurter simulé).

Fixtures attendues dans conftest.py (socle de Majide / authentification d'Asaël) :
- `client` : TestClient FastAPI branché sur la base de test migrée par Alembic ;
- `auth_headers` : en-tête `Authorization: Bearer <JWT>` d'un utilisateur connecté.
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.api.routes.exchange_rates import get_frankfurter_client
from app.clients.frankfurter import FetchedRate, FrankfurterError
from app.main import app

REQUESTED = "2026-12-01"


class FakeFrankfurter:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.calls = 0

    def fetch_rate(self, base, quote, on_date):
        self.calls += 1
        if self.fail:
            raise FrankfurterError("panne")
        return FetchedRate(Decimal("153.12345678"), on_date)


@pytest.fixture
def fake_frankfurter():
    fake = FakeFrankfurter()
    app.dependency_overrides[get_frankfurter_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_frankfurter_client, None)


def test_exchange_rate_requires_authentication(client):
    response = client.get(
        "/exchange-rates", params={"currency": "EUR", "date": REQUESTED}
    )
    assert response.status_code == 401


def test_rate_is_fetched_once_then_served_from_cache(
    client, auth_headers, fake_frankfurter
):
    params = {"currency": "EUR", "date": REQUESTED}
    first = client.get("/exchange-rates", params=params, headers=auth_headers)
    second = client.get("/exchange-rates", params=params, headers=auth_headers)

    assert first.status_code == 200
    assert first.json() == {"rate": "153.12345678", "rate_date": REQUESTED}
    assert second.json() == first.json()
    assert fake_frankfurter.calls == 1


def test_api_down_without_cache_returns_503(client, auth_headers, fake_frankfurter):
    fake_frankfurter.fail = True
    response = client.get(
        "/exchange-rates",
        params={"currency": "USD", "date": REQUESTED},
        headers=auth_headers,
    )
    assert response.status_code == 503


def test_invalid_currency_or_future_date_returns_422(
    client, auth_headers, fake_frankfurter
):
    bad_currency = client.get(
        "/exchange-rates",
        params={"currency": "GBP", "date": REQUESTED},
        headers=auth_headers,
    )
    future = (date.today() + timedelta(days=10)).isoformat()
    bad_date = client.get(
        "/exchange-rates",
        params={"currency": "EUR", "date": future},
        headers=auth_headers,
    )
    assert bad_currency.status_code == 422
    assert bad_date.status_code == 422
    assert fake_frankfurter.calls == 0
