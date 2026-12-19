# Backend ColocDZ

API FastAPI. Architecture en couches : `app/api` (routes), `app/services` (logique métier), `app/models` (accès aux données).

## Lancer en local

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Base de données (PostgreSQL)

Créer deux bases locales : `colocdz` (développement) et `colocdz_test` (tests, le nom doit finir par `_test`).

```bash
createdb colocdz
createdb colocdz_test
```

Dans `.env`, renseigner `DATABASE_URL` et `TEST_DATABASE_URL` (voir `.env.example`), puis :

```bash
alembic upgrade head   # crée les 7 tables
alembic check          # doit afficher : No new upgrade operations detected
```

Après une modification d'un modèle : `alembic revision --autogenerate -m "description"`, relire le fichier généré, puis `alembic upgrade head`.

Les tests de base de données sont ignorés si `TEST_DATABASE_URL` est absent. Le schéma de cette base est effacé à chaque session de tests : ne jamais pointer vers `colocdz`.

## Routes

- Santé : http://localhost:8000/health
- Documentation OpenAPI : http://localhost:8000/docs

## Qualité

```bash
black . --check
ruff check .
pytest
```
