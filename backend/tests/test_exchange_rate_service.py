from datetime import date
from decimal import Decimal

import pytest

from app.clients.frankfurter import FetchedRate, FrankfurterError
from app.services.calculations import convert_to_dzd
from app.services.exchange_rate_service import (
    ExchangeRateService,
    InvalidRateRequest,
    RateUnavailable,
)

TODAY = date(2026, 12, 18)
REQUESTED = date(2026, 12, 17)


class FakeRepository:
    def __init__(self):
        self.rows: dict[tuple, FetchedRate] = {}

    def get(self, base, quote, requested_date):
        return self.rows.get((base, quote, requested_date))

    def save(self, base, quote, requested_date, rate, rate_date):
        stored = self.rows.setdefault(
            (base, quote, requested_date), FetchedRate(rate, rate_date)
        )
        return stored


class FakeFetcher:
    def __init__(self, rate="153.123456789", rate_date=REQUESTED, fail=False):
        self.result = FetchedRate(Decimal(rate), rate_date)
        self.fail = fail
        self.calls = 0

    def fetch_rate(self, base, quote, on_date):
        self.calls += 1
        if self.fail:
            raise FrankfurterError("panne")
        return self.result


def make_service(repository=None, fetcher=None):
    return ExchangeRateService(
        repository or FakeRepository(), fetcher or FakeFetcher(), today=lambda: TODAY
    )


def test_cache_miss_calls_api_and_stores_rate_rounded_to_8_decimals():
    repository, fetcher = FakeRepository(), FakeFetcher()
    result = make_service(repository, fetcher).get_rate("EUR", REQUESTED)
    assert result.source == "api"
    assert result.rate == Decimal("153.12345679")  # ROUND_HALF_UP à 8 décimales
    assert repository.get("EUR", "DZD", REQUESTED) is not None
    assert fetcher.calls == 1


def test_cache_hit_does_not_call_api():
    repository, fetcher = FakeRepository(), FakeFetcher()
    service = make_service(repository, fetcher)
    service.get_rate("USD", REQUESTED)
    second = service.get_rate("USD", REQUESTED)
    assert second.source == "cache"
    assert fetcher.calls == 1


def test_api_down_with_cached_rate_still_answers():
    repository = FakeRepository()
    repository.rows[("EUR", "DZD", REQUESTED)] = FetchedRate(
        Decimal("150.00000000"), date(2026, 12, 16)
    )
    fetcher = FakeFetcher(fail=True)
    result = make_service(repository, fetcher).get_rate("EUR", REQUESTED)
    assert result.rate == Decimal("150.00000000")
    assert result.rate_date == date(2026, 12, 16)
    assert fetcher.calls == 0


def test_api_down_without_cache_raises_rate_unavailable_and_stores_nothing():
    repository = FakeRepository()
    service = make_service(repository, FakeFetcher(fail=True))
    with pytest.raises(RateUnavailable):
        service.get_rate("EUR", REQUESTED)
    assert repository.rows == {}


@pytest.mark.parametrize("currency", ["DZD", "GBP", ""])
def test_unsupported_currency_is_rejected(currency):
    with pytest.raises(InvalidRateRequest):
        make_service().get_rate(currency, REQUESTED)


def test_future_date_is_rejected_but_today_is_accepted():
    service = make_service()
    with pytest.raises(InvalidRateRequest):
        service.get_rate("EUR", date(2026, 12, 19))
    assert service.get_rate("EUR", TODAY).rate > 0


def test_convert_to_dzd_uses_round_half_up():
    # 0,01 EUR x 150,5 = 1,505 -> 1,51 (l'arrondi bancaire donnerait 1,50)
    assert convert_to_dzd(Decimal("0.01"), Decimal("150.5")) == Decimal("1.51")


def test_convert_to_dzd_is_exact_to_the_cent():
    assert convert_to_dzd(Decimal("10.00"), Decimal("153.12345678")) == Decimal(
        "1531.23"
    )
    assert convert_to_dzd(Decimal("9999999999.99"), Decimal("153.12345678")) == (
        Decimal("1531234567798.47")
    )
