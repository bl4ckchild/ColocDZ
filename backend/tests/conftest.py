"""Fixtures de test. Les tests de base de données exigent TEST_DATABASE_URL."""

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import get_settings


@pytest.fixture(scope="session")
def engine():
    settings = get_settings()
    url = settings.test_database_url
    if not url:
        pytest.skip("TEST_DATABASE_URL non défini : tests de base de données ignorés")
    # Garde-fou : le schéma de cette base est effacé, jamais celle de développement.
    if url == settings.database_url or not url.split("?")[0].endswith("_test"):
        pytest.fail(
            "TEST_DATABASE_URL doit viser une base distincte finissant par _test"
        )

    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")  # teste aussi la migration elle-même
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    """Session isolée : tout est annulé à la fin de chaque test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db):
    """Client HTTP dont les routes utilisent la session de test isolée."""
    from fastapi.testclient import TestClient

    from app.core.database import get_db
    from app.main import app

    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    """En-tête `Authorization` d'un utilisateur inscrit et connecté."""
    user = {"username": "rate_user", "password": "motdepasse123"}
    client.post("/auth/register", json=user)
    token = client.post("/auth/login", data=user).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
