from datetime import date
from decimal import Decimal

import httpx
import pytest

from app.clients.frankfurter import FrankfurterClient, FrankfurterError

BASE_URL = "https://api.frankfurter.dev/v2"
ON_DATE = date(2026, 12, 17)


def make_client(handler) -> FrankfurterClient:
    return FrankfurterClient(BASE_URL, transport=httpx.MockTransport(handler))


def ok_body(rate: str = "153.12345678", rate_date: str = "2026-12-17") -> bytes:
    return (
        f'{{"date": "{rate_date}", "base": "EUR", "quote": "DZD", "rate": {rate}}}'
    ).encode()


def test_fetch_rate_parses_rate_as_exact_decimal():
    client = make_client(lambda request: httpx.Response(200, content=ok_body()))
    fetched = client.fetch_rate("EUR", "DZD", ON_DATE)
    assert fetched.rate == Decimal("153.12345678")
    assert fetched.rate_date == ON_DATE


def test_fetch_rate_calls_rate_endpoint_with_date():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["date"] = request.url.params["date"]
        return httpx.Response(200, content=ok_body())

    make_client(handler).fetch_rate("EUR", "DZD", ON_DATE)
    assert seen == {"path": "/v2/rate/EUR/DZD", "date": "2026-12-17"}


def test_fetch_rate_accepts_earlier_rate_date_for_weekend():
    client = make_client(
        lambda request: httpx.Response(200, content=ok_body(rate_date="2026-12-11"))
    )
    fetched = client.fetch_rate("EUR", "DZD", date(2026, 12, 13))
    assert fetched.rate_date == date(2026, 12, 11)


@pytest.mark.parametrize("status_code", [400, 404, 422, 500, 503])
def test_fetch_rate_raises_on_http_error(status_code):
    client = make_client(lambda request: httpx.Response(status_code, json={}))
    with pytest.raises(FrankfurterError):
        client.fetch_rate("EUR", "DZD", ON_DATE)


def test_fetch_rate_raises_on_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timeout", request=request)

    with pytest.raises(FrankfurterError):
        make_client(handler).fetch_rate("EUR", "DZD", ON_DATE)


@pytest.mark.parametrize(
    "content",
    [
        b"not json",
        b'{"date": "2026-12-17", "base": "EUR", "quote": "DZD"}',
        b'{"date": "2026-12-17", "base": "EUR", "quote": "DZD", "rate": 0}',
        b'{"date": "2026-12-17", "base": "EUR", "quote": "DZD", "rate": -1.5}',
        b'{"date": "2026-12-17", "base": "USD", "quote": "DZD", "rate": 1.5}',
        b'{"date": "2026-12-18", "base": "EUR", "quote": "DZD", "rate": 1.5}',
        b"[]",
    ],
)
def test_fetch_rate_raises_on_invalid_payload(content):
    client = make_client(lambda request: httpx.Response(200, content=content))
    with pytest.raises(FrankfurterError):
        client.fetch_rate("EUR", "DZD", ON_DATE)
