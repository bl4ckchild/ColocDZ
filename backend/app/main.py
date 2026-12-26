"""Point d'entrée de l'API ColocDZ."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    auth,
    balances,
    exchange_rates,
    expenses,
    groups,
    health,
    settlements,
)
from app.core.config import get_settings


def create_app() -> FastAPI:
    app = FastAPI(title="ColocDZ API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(groups.router)
    app.include_router(expenses.router)
    app.include_router(balances.router)
    app.include_router(settlements.router)
    app.include_router(exchange_rates.router)
    return app


app = create_app()
