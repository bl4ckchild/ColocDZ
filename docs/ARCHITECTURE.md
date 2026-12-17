# Architecture Technique — ColocDZ

> **Statut** : Architecture technique MVP alignée sur le cahier des charges *PROJETS GL 2025/2026* et les choix technologiques validés. Les éléments encore non arrêtés restent signalés comme provisoires (`[À VALIDER]`).

## 1. Pile technologique

| Couche | Technologie | Statut |
| --- | --- | --- |
| Backend | Python / FastAPI | `[FAIT CONNU]` (cadrage projet) |
| ORM | SQLAlchemy | **Validé MVP** |
| Migrations | Alembic | **Validé MVP** |
| Validation des schémas | Pydantic | `[FAIT CONNU]` (Section 2.3.2 pour FastAPI) |
| Frontend | React + Vite | `[FAIT CONNU]` (cadrage projet + Section 2.1) |
| Gestion d'état Frontend | React Context API | **Validé MVP** |
| UI Framework | Tailwind CSS | **Validé MVP** |
| Base de données | PostgreSQL hébergée sur **Neon** | **Validé MVP** |
| Client HTTP externe | `httpx` | **Validé MVP** |
| API externe | Frankfurter API (`api.frankfurter.dev/v2`) | `[FAIT CONNU]` |
| Hébergement Backend | Render (Web Service gratuit) | `[FAIT CONNU]` (Section 2.5.3) |
| Hébergement Frontend | Vercel | **Validé MVP** |

## 2. Architecture en couches du Backend (`[FAIT CONNU]`)

Conformément à la Section 2.1.1 du cahier des charges, aucune logique métier complexe ne doit résider dans les routes :

1. **Couche Présentation / API (`Routes` / `Routers` + schémas Pydantic)** :
   - Gère uniquement la réception des requêtes HTTP, la validation des entrées/sorties via Pydantic, l'extraction de l'utilisateur authentifié (JWT) et la construction des réponses HTTP (`200`, `201`, `400`, `401`, `403`, `404`, `409`, `422`).
   - **Les calculs financiers (`Decimal`, répartition des parts, soldes) et l'algorithme de simplification des dettes ne doivent pas être implémentés dans les Routes.**
2. **Couche Logique Métier (`Services`)** :
   - Porte l'ensemble de la logique métier (calcul des parts exactes en `Decimal`, calcul des soldes, algorithme glouton de simplification des dettes, transitions du cycle de vie d'un règlement, règles de gouvernance, conversion de devises et cache) et orchestre les accès aux données.
3. **Couche Accès aux Données (`Models` / `Repositories`)** :
   - Modèles ORM SQLAlchemy, requêtes optimisées (`joinedload`/`selectinload` pour éviter le problème N+1), gestion transactionnelle et indexation PostgreSQL.

## 3. Intégration Externe & Tolérance aux Pannes (Frankfurter API)

- **Source** : `api.frankfurter.dev/v2` (sans clé ni carte bancaire).
- **Client HTTP et timeout** :
  - Utilisation de **`httpx`** côté backend pour les appels à Frankfurter.
  - Timeout configuré à **10 secondes**.
- **Stratégie de cache et gestion d'indisponibilité** :
  - Les taux récupérés sont mis en cache dans PostgreSQL (Neon) par paire de devises et par date afin d'éviter les appels répétés.
  - En cas d'indisponibilité de l'API (erreur réseau, erreur HTTP ou dépassement du timeout de 10 secondes), le service utilise un **taux valide déjà présent dans le cache**, conformément aux règles métier ([BUSINESS_RULES.md](./BUSINESS_RULES.md)).
  - Si aucun taux valide n'est disponible en cache, le backend **refuse l'ajout de la dépense en devise étrangère** et retourne une erreur explicite au frontend (code `503`).
- **Vérification technique préalable (`[HYPOTHÈSE]`)** : les conversions effectives `EUR/DZD` et `USD/DZD` sur `api.frankfurter.dev/v2` restent à tester techniquement avant l'implémentation du service de change.

## 4. Sécurité

- **Authentification** :
  - JWT avec **access token uniquement**, d'une durée de validité de **30 minutes**.
  - **Pas de refresh token** dans le MVP.
- **Mots de passe** : hachage systématique avec **Argon2** ; aucun stockage en clair.
- **Autorisations (`[FAIT CONNU]`)** : vérification stricte côté serveur de l'authentification, de l'appartenance au groupe et des droits requis sur chaque ressource.
- **Protection contre les injections & validation (`[FAIT CONNU]`)** : usage exclusif de l'ORM SQLAlchemy (aucun SQL concaténé) et validation stricte des entrées via Pydantic côté backend et validation côté frontend.
- **CORS (`[FAIT CONNU]`)** : restriction stricte à l'URL du frontend déployé en production et aux origines `localhost` de développement.
- **Configuration (`[FAIT CONNU]`)** : secrets et paramètres sensibles gérés exclusivement via variables d'environnement (`.env` ignoré par Git, `.env.example` maintenu à jour).

## 5. Performance, Disponibilité & Hébergement Gratuit

- **Endpoint santé et réveil du backend (*Cold Start*)** :
  - Le backend expose une route légère **`GET /health`**.
  - Sur l'offre gratuite de **Render**, le service backend peut être mis en veille après une période d'inactivité et nécessiter un temps de réveil variable (*cold start*, sans délai garanti).
  - Le frontend doit afficher un **indicateur de chargement** (*spinner* / *skeleton*) et un **message d'attente explicite** lors du réveil du backend, sans jamais provoquer d'écran blanc.
- **Système de fichiers éphémère (`[FAIT CONNU]`)** : aucun stockage local persistant de fichiers uploadés sur Render.
- **Optimisation SQL (`[FAIT CONNU]`)** : indexation des clés étrangères et colonnes filtrées/triées, et chargement optimisé via `joinedload`/`selectinload` (prévention N+1).
- **Documentation OpenAPI (`[FAIT CONNU]`)** : exposée automatiquement sur `/docs`.
- **Outillage** : `black` + `ruff`, `requirements.txt`, `ESLint` + `Prettier`.

## 6. Contrat d'API

Toutes les routes sauf `/health`, inscription et connexion exigent `Authorization: Bearer <JWT>`. Les montants circulent en chaînes (`"100.00"`), jamais en nombres flottants.

| Méthode et route | Entrée | Succès | Erreurs principales | Responsable |
| --- | --- | --- | --- | --- |
| `GET /health` | | 200 | | Majide |
| `POST /auth/register` | username, password | 201 | 409, 422 | Asaël |
| `POST /auth/login` | formulaire username, password | 200 `access_token` | 401 | Asaël |
| `GET /auth/me` | | 200 | 401 | Asaël |
| `POST /groups` | name | 201 | 422 | Asaël |
| `GET /groups`, `GET /groups/{id}` | | 200 | 403, 404 | Asaël |
| `POST /groups/{id}/members` | username | 201 | 403, 404, 409 | Asaël |
| `DELETE /groups/{id}/members/me` | | 204 | 403, 409 | Asaël |
| `DELETE /groups/{id}` | | 204 | 403, 409 | Asaël |
| `GET /exchange-rates?currency=EUR&date=` | | 200 rate, rate_date | 422, 503 | Rayan |
| `GET /groups/{id}/expenses` | | 200 | 403 | Majide |
| `POST /groups/{id}/expenses` | description, amount, currency, expense_date, payer_id, split_type (`equal`/`custom`), participants ou shares | 201 | 403, 409, 422, 503 | Majide |
| `PUT`, `DELETE /groups/{id}/expenses/{eid}` | idem création | 200, 204 | 403, 404, 409 | Rayan |
| `GET /groups/{id}/balances` | | 200 | 403 | Asaël |
| `GET /groups/{id}/settlement-plan` | | 200 | 403 | Asaël |
| `GET /groups/{id}/settlements` | | 200 | 403 | Majide |
| `POST /groups/{id}/settlements` | creditor_id, amount | 201 | 403, 409, 422 | Majide |
| `POST /settlements/{sid}/confirm`, `reject`, `cancel` | | 200 | 403, 404, 409 | Majide |
