# Guide de Déploiement — ColocDZ

> **Statut** : procédure rédigée avant le premier déploiement ; à confirmer et corriger au fil de la mise en place réelle (ticket S1-10). Les URL publiques sont à renseigner une fois les services créés.

## 1. Architecture cible sur offres 100 % gratuites sans carte bancaire (`[FAIT CONNU]`)

| Composant | Plateforme | Statut du choix |
| --- | --- | --- |
| Frontend (React/Vite) | **Vercel** | Retenu |
| Backend (FastAPI) | **Render** (Web Service gratuit) | `[FAIT CONNU]` (Section 2.5.3) |
| Base de données PostgreSQL | **Neon** | Retenu |

## 2. Contraintes d'hébergement (`[FAIT CONNU]`)

- **Render gratuit — Cold Start** : mise en veille après 15 min d'inactivité (~30 s au réveil). Le backend expose `GET /health` et le frontend affiche un message d'attente.
- **Render gratuit — système de fichiers éphémère** : aucun fichier uploadé n'est stocké sur le serveur.
- **Base de données** : Neon (le PostgreSQL gratuit de Render expire après 30 jours).
- **Secrets** : uniquement des variables d'environnement configurées sur les plateformes ; `.env` n'est jamais commité, `.env.example` est tenu à jour.

## 3. Variables d'environnement

### Backend (Render)

| Variable | Rôle |
| --- | --- |
| `DATABASE_URL` | URL Neon commençant par `postgresql+psycopg://`, avec `?sslmode=require` |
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

## 4. Procédure étape par étape

### Étape 1 — Base de données (Neon)
1. Créer un compte et un projet Neon (sans carte bancaire), région la plus proche disponible.
2. Copier la chaîne de connexion PostgreSQL : c'est la valeur de `DATABASE_URL` (avec `sslmode=require`), en remplaçant le début `postgresql://` par `postgresql+psycopg://`.

### Étape 2 — Backend (Render)
1. Créer un **Web Service** relié au dépôt GitHub, offre **Free**.
2. Paramètres :
   - **Root Directory** : `backend`
   - **Build Command** : `pip install -r requirements.txt`
   - **Start Command** : `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path** : `/health`
   - Ajouter la variable `PYTHON_VERSION` = `3.12.3`.
3. Renseigner les variables du tableau Backend. Mettre provisoirement `CORS_ORIGINS=http://localhost:5173` (l'URL Vercel n'existe pas encore).
4. Lancer le déploiement. Vérifier `https://<backend>.onrender.com/health` et `https://<backend>.onrender.com/docs`.

### Étape 3 — Frontend (Vercel)
1. Importer le dépôt dans Vercel (offre Hobby).
2. Paramètres : **Root Directory** `frontend`, preset **Vite**, build `npm run build`, sortie `dist`.
3. Ajouter `VITE_API_BASE_URL` (URL du backend Render, sans `/` final), puis déployer.
4. `frontend/vercel.json` renvoie toutes les routes vers `index.html` (application monopage).

### Étape 4 — Boucler le CORS
1. Retourner sur Render et mettre à jour `CORS_ORIGINS` avec l'URL Vercel de production **et** `http://localhost:5173`.
2. Redéployer le backend (Render redémarre à chaque changement de variable).

### Étape 5 — Données de démonstration
> À faire après le ticket S2-4 (`seed.py` n’existe pas encore).

1. Depuis la machine locale, avec `DATABASE_URL` pointant vers Neon : `python seed.py` dans `backend/`.
2. Le script peut être relancé sans créer de doublons. Les comptes de démonstration sont listés dans le `README.md`.

### Étape 6 — Vérification de bout en bout
- `GET /health` répond ; `/docs` s'affiche.
- Connexion avec un compte de démonstration depuis l'URL Vercel (aucune erreur CORS dans la console).
- Ajout d'une dépense en EUR (appel Frankfurter) puis consultation des soldes.
- Après 15 min d'inactivité : le frontend affiche le message d'attente pendant le réveil du backend, sans écran blanc.

## 5. Intégration continue

Le workflow `.github/workflows/ci.yml` s'exécute à chaque `push` et à chaque Pull Request vers `main` : linting (black, ruff, ESLint, Prettier), migrations Alembic et tests `pytest` sur PostgreSQL 16, puis `npm run build`. Le badge de statut est affiché dans le `README.md`.
