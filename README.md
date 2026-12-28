# ColocDZ

[![CI](https://github.com/bl4ckchild/Colocdz/actions/workflows/ci.yml/badge.svg)](https://github.com/bl4ckchild/Colocdz/actions/workflows/ci.yml)

Application web de gestion des dépenses partagées entre colocataires, amis ou membres d'un même groupe : saisie des dépenses (parts égales ou personnalisées, en DZD, EUR ou USD), soldes de chacun, plan de remboursement simplifié et suivi des règlements confirmés par le bénéficiaire.

Projet universitaire de Génie logiciel (Projet 3, *Projets GL 2026 V2*).

## Application en ligne

| Élément | Lien |
| --- | --- |
| Frontend (Vercel) | <https://coloc-dz-three.vercel.app> |
| API (Render) | <https://colocdz-api-7wf1.onrender.com> |
| Documentation de l'API (OpenAPI) | <https://colocdz-api-7wf1.onrender.com/docs> |
| Tableau Kanban | <https://github.com/users/bl4ckchild/projects/1> |

> L'API est hébergée sur l'offre gratuite de Render : après 15 minutes d'inactivité, le premier chargement peut prendre jusqu'à une minute. L'application affiche un message d'attente pendant ce temps.

## Comptes de démonstration

Quatre comptes sont créés par le script de seeding (voir plus bas) : `amine`, `sara`, `yacine`, `lina`.
Mot de passe commun : `demo-colocdz-2026`.

Les taux de change du script sont des valeurs fictives, réservées à la démonstration.

## Équipe

| Membre | GitHub | Rôle principal |
| --- | --- | --- |
| Majide | [bl4ckchild](https://github.com/bl4ckchild) | Socle, modèle de données, calculs financiers, dépenses, règlements, déploiement |
| Asaël | [Asael-blip](https://github.com/Asael-blip) | Authentification, groupes, soldes et plan de remboursement |
| Rayan | [dzourayan16-cell](https://github.com/dzourayan16-cell) | CI, taux de change Frankfurter, écrans des dépenses, modification et gel, seeding |

## Pile technique

- Backend : Python, FastAPI, SQLAlchemy, Alembic, Pydantic, Argon2, JWT. Architecture en couches Routes, Services, Models.
- Frontend : React, Vite, Tailwind CSS, Context API.
- Base de données : PostgreSQL (Neon). Montants en `Decimal` et `NUMERIC(12,2)`.
- Taux de change : [Frankfurter](https://api.frankfurter.dev/v2), mis en cache en base.
- CI : GitHub Actions (black, ruff, pytest sur PostgreSQL, ESLint, Prettier, build).

## Installation locale

Prérequis : Python 3.12 ou plus, Node 22, PostgreSQL.

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # puis renseigner DATABASE_URL, TEST_DATABASE_URL et JWT_SECRET
createdb colocdz && createdb colocdz_test
alembic upgrade head          # crée le schéma
python seed.py                # données de démonstration (relançable)
uvicorn app.main:app --reload # http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
cp .env.example .env          # VITE_API_BASE_URL=http://localhost:8000
npm ci
npm run dev                   # http://localhost:5173
```

### Tests et qualité

```bash
cd backend && black --check . && ruff check . && pytest
cd frontend && npm run lint && npx prettier --check . && npm run build
```

Les tests de base de données utilisent `TEST_DATABASE_URL` (le nom doit finir par `_test`, son schéma est effacé à chaque session).

## Documentation

Tout est regroupé dans [`docs/`](docs/projectfoundation/README.md) : exigences, règles métier, architecture, [ADR](docs/projectfoundation/ADR.md), [guide de déploiement](docs/projectfoundation/DEPLOYMENT.md), [diagrammes UML](docs/uml/README.md), gestion de projet et rapports de sprint.
