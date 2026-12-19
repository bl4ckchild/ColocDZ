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

- Santé : http://localhost:8000/health
- Documentation OpenAPI : http://localhost:8000/docs

## Qualité

```bash
black . --check
ruff check .
pytest
```
