"""Configuration de l'application, lue depuis les variables d'environnement."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Origines autorisées par CORS, séparées par des virgules.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Format : postgresql+psycopg://utilisateur:motdepasse@hote:5432/base
    database_url: str = "postgresql+psycopg://localhost:5432/colocdz"
    test_database_url: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
