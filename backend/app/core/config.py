"""Configuration de l'application, lue depuis les variables d'environnement."""

import secrets
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Origines autorisées par CORS, séparées par des virgules.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Format : postgresql+psycopg://utilisateur:motdepasse@hote:5432/base
    database_url: str = "postgresql+psycopg://localhost:5432/colocdz"
    test_database_url: str | None = None

    # JWT (ADR-003) : access token seul, valable 30 minutes, pas de refresh token.
    # Sans JWT_SECRET, une clé aléatoire est tirée au démarrage : pratique en local
    # et en CI, mais les tokens deviennent invalides à chaque redémarrage.
    # En production, JWT_SECRET doit donc être défini (variable d'environnement).
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Frankfurter (RM-03, ADR-002) : délai maximal de 10 secondes.
    frankfurter_api_url: str = "https://api.frankfurter.dev/v2"
    frankfurter_timeout_seconds: float = 10.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
