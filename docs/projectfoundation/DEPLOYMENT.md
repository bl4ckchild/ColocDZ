# Guide de Déploiement — ColocDZ

> **Statut** : déploiement réalisé et vérifié manuellement (ticket S1-10).

## 1. Architecture d'hébergement

| Composant | Plateforme | Statut |
| --- | --- | --- |
| Frontend (React/Vite) | **Vercel** | Déployé |
| Backend (FastAPI) | **Render** (Web Service gratuit) | Déployé |
| Base de données PostgreSQL | **Neon** | Configurée |

### 1.1 URL publiques de production

| Composant | URL |
| --- | --- |
| Frontend (Vercel) | https://coloc-drozc9uxs-coloc-dz.vercel.app |
| Backend (Render) | https://colocdz-api-7wf1.onrender.com |
| Vérification API | https://colocdz-api-7wf1.onrender.com/health |
| Documentation API | https://colocdz-api-7wf1.onrender.com/docs |

## 2. Contraintes d'hébergement

- **Render gratuit — Cold Start** : mise en veille après une période d'inactivité. Le réveil du backend peut prendre environ une minute. Le backend expose `GET /health` et le frontend affiche un message d'attente.
- **Render gratuit — système de fichiers éphémère** : aucun fichier uploadé n'est stocké durablement sur le serveur.
- **Base de données** : Neon héberge la base PostgreSQL.
- **Secrets** : uniquement des variables d'environnement configurées sur les plateformes ; `.env` n'est jamais commité, `.env.example` est tenu à jour.

## 3. Variables d'environnement

### Backend (Render)

| Variable | Rôle |
| --- | --- |
| `DATABASE_URL` | URL Neon commençant par `postgresql+psycopg://`, avec les paramètres de connexion fournis par Neon, notamment `sslmode=require` et éventuellement `channel_binding=require`. |
| `JWT_SECRET` | Clé de signature JWT (valeur aléatoire longue, propre à la production) |
| `JWT_ALGORITHM` | Algorithme JWT (`HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` (ADR-003) |
| `CORS_ORIGINS` | URL du frontend Vercel et origines `localhost` de développement |
| `FRANKFURTER_API_URL` | `https://api.frankfurter.dev/v2` |
| `FRANKFURTER_TIMEOUT_SECONDS` | `10` (ADR-002) |

### Frontend (Vercel)

| Variable | Rôle |
| --- | --- |
| `VITE_API_BASE_URL` | URL publique du backend Render |

## 4. Procédure de déploiement

### Étape 1 — Base de données (Neon)

1. Créer un compte et un projet Neon.
2. Copier la chaîne de connexion PostgreSQL.
3. Pour SQLAlchemy, remplacer le préfixe `postgresql://` par `postgresql+psycopg://`.
4. Conserver les paramètres fournis par Neon, notamment `sslmode=require` et `channel_binding=require` lorsqu'ils sont présents.

### Étape 2 — Backend (Render)

1. Créer un **Web Service** relié au dépôt GitHub, offre **Free**.
2. Paramètres :
   - **Root Directory** : `backend`
   - **Build Command** : `pip install -r requirements.txt`
   - **Start Command** : `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path** : `/health`
   - Variable `PYTHON_VERSION` : `3.12.3`.
3. Renseigner les variables du tableau Backend.
4. Configurer `CORS_ORIGINS` avec l'URL Vercel de production et `http://localhost:5173`.
5. Vérifier `/health` et `/docs`.

### Étape 3 — Frontend (Vercel)

1. Importer le dépôt dans Vercel (offre Hobby).
2. Paramètres : **Root Directory** `frontend`, preset **Vite**, build `npm run build`, sortie `dist`.
3. Ajouter `VITE_API_BASE_URL` avec l'URL du backend Render, sans `/` final.
4. Déployer.

### Étape 4 — Vérification de bout en bout

- `GET /health` répond correctement et `/docs` s'affiche.
- Création d'un compte et d'un groupe depuis l'URL Vercel.
- Ajout d'une dépense en EUR et vérification de la conversion en DZD.
- Rafraîchissement de la page : les données restent présentes.
- Après une période d'inactivité, le backend peut nécessiter environ une minute pour redémarrer.

### Étape 5 — Données de démonstration

> À faire après le ticket S2-4 (`seed.py` n'existe pas encore).

1. Depuis la machine locale, avec `DATABASE_URL` pointant vers Neon : `python seed.py` dans `backend/`.
2. Le script peut être relancé sans créer de doublons. Les comptes de démonstration seront documentés dans le `README.md`.

## 5. Intégration continue

Le workflow `.github/workflows/ci.yml` s'exécute à chaque `push` et à chaque Pull Request vers `main` : linting (black, ruff, ESLint, Prettier), migrations Alembic et tests `pytest` sur PostgreSQL 16, puis `npm run build`. Le badge de statut est affiché dans le `README.md`.
