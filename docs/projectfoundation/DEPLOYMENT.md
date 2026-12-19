# Guide de Déploiement — ColocDZ

> **Statut** : Squelette préparatoire (Section 3.3.4 du cahier des charges). Aucun environnement n'est déployé à ce stade.

## 1. Architecture cible sur offres 100 % gratuites sans carte bancaire (`[FAIT CONNU]`)

| Composant | Plateforme prévue | Statut du choix |
| --- | --- | --- |
| Frontend (React/Vite) | **Vercel** | Retenu |
| Backend (FastAPI) | **Render** (Web Service gratuit) | `[FAIT CONNU]` (Section 2.5.3) |
| Base de données PostgreSQL | **Neon** | Retenu |

## 2. Contraintes d'hébergement à prendre en compte (`[FAIT CONNU]`)

- **Render gratuit — Cold Start** : Mise en veille après 15 min d'inactivité (~30s au réveil). Nécessite une route `GET /health` côté backend et un message d'attente clair côté frontend.
- **Render gratuit — Système de fichiers éphémère** : Aucun fichier uploadé ne doit être stocké localement sur le serveur.
- **Base de données** : Éviter le PostgreSQL gratuit de Render (expiration après 30 jours) au profit de **Neon** ou **Supabase**.
- **Secrets** : Utilisation stricte de variables d'environnement configurées sur les plateformes ; fournir un `.env.example` complet dans le dépôt.

## 3. Variables d'environnement requises (`[HYPOTHÈSE]` — à finaliser lors de l'implémentation)

### Backend
- `DATABASE_URL` : URL de connexion PostgreSQL (TLS requis en production).
- `SECRET_KEY` / `JWT_SECRET` : Clé secrète de signature JWT.
- `JWT_ALGORITHM` / `ACCESS_TOKEN_EXPIRE_MINUTES` : Paramètres d'expiration JWT.
- `CORS_ORIGINS` : Liste des origines autorisées (URL production frontend + `localhost`).
- `FRANKFURTER_API_URL` : `https://api.frankfurter.dev/v2` (et timeout configuré).

### Frontend
- `VITE_API_BASE_URL` : URL publique du backend Render.

## 4. Procédure étape par étape

*À compléter au fur et à mesure de la mise en place des services (Neon/Supabase, Render, Vercel/Cloudflare/Firebase) et de l'exécution des migrations/seed.*

1. Provisionnement de la base PostgreSQL (Neon ou Supabase) + récupération de `DATABASE_URL`.
2. Déploiement du Backend FastAPI sur Render + configuration des variables d'environnement + exécution des migrations Alembic et du script de seeding.
3. Déploiement du Frontend React/Vite + configuration de `VITE_API_BASE_URL`.
4. Vérification de bout en bout (`GET /health`, `/docs`, CORS, comptes de démonstration).
