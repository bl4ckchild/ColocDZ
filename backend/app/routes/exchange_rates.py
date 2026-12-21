"""GET /exchange-rates?currency=EUR&date=YYYY-MM-DD (200, 422, 503)."""

from datetime import date as Date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.clients.frankfurter import FrankfurterClient
from app.core.config import get_settings
from app.core.deps import get_current_user, get_db
from app.repositories.exchange_rate_repository import ExchangeRateRepository
from app.schemas.exchange_rate import ExchangeRateOut
from app.services.exchange_rate_service import (
    ExchangeRateService,
    InvalidRateRequest,
    RateUnavailable,
)

router = APIRouter(
    prefix="/exchange-rates",
    tags=["exchange-rates"],
    dependencies=[Depends(get_current_user)],
)


def get_frankfurter_client() -> FrankfurterClient:
    settings = get_settings()
    return FrankfurterClient(
        base_url=settings.frankfurter_api_url,
        timeout=settings.frankfurter_timeout_seconds,
    )


def get_exchange_rate_service(
    db: Session = Depends(get_db),
    client: FrankfurterClient = Depends(get_frankfurter_client),
) -> ExchangeRateService:
    return ExchangeRateService(ExchangeRateRepository(db), client)


@router.get("", response_model=ExchangeRateOut)
def read_exchange_rate(
    currency: Literal["EUR", "USD"] = Query(...),
    on_date: Date = Query(..., alias="date"),
    service: ExchangeRateService = Depends(get_exchange_rate_service),
) -> ExchangeRateOut:
    try:
        result = service.get_rate(currency, on_date)
    except InvalidRateRequest as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RateUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail="Taux de change indisponible pour le moment. Réessayez plus tard.",
        ) from exc
    return ExchangeRateOut(rate=result.rate, rate_date=result.rate_date)
