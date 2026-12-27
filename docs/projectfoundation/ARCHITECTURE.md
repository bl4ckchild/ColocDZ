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

### 6.1 Format JSON des dépenses

Conventions : montants et taux en chaînes (un nombre JSON est refusé en 422) ; clés en anglais ; erreurs sous la forme `{"detail": "message"}` pour toutes les routes (le frontend lit `detail` comme texte).

**Entrée : `POST /groups/{id}/expenses`.** Le champ `amount` est exprimé dans `currency`. Les parts personnalisées sont saisies en DZD (P-04). `participants` n'est accepté qu'avec `equal`, `shares` qu'avec `custom`, et un membre ne peut apparaître qu'une fois.

```json
{
  "description": "Courses",
  "amount": "100.00",
  "currency": "DZD",
  "expense_date": "2026-12-20",
  "payer_id": 1,
  "split_type": "equal",
  "participants": [1, 2, 3]
}
```

```json
{
  "description": "Restaurant",
  "amount": "100.00",
  "currency": "DZD",
  "expense_date": "2026-12-20",
  "payer_id": 2,
  "split_type": "custom",
  "shares": [
    {"user_id": 1, "amount_dzd": "40.00"},
    {"user_id": 2, "amount_dzd": "60.00"}
  ]
}
```

**Sortie : 201 de la création et éléments de `GET /groups/{id}/expenses`** (triés par `expense_date` décroissante puis `id` décroissant, sans pagination). `shares` est trié par `user_id` et sa somme vaut `amount_dzd`.

```json
{
  "id": 12,
  "group_id": 3,
  "description": "Courses",
  "amount_original": "100.00",
  "currency": "DZD",
  "exchange_rate": null,
  "rate_date": null,
  "amount_dzd": "100.00",
  "expense_date": "2026-12-20",
  "payer_id": 1,
  "payer_username": "ali_23",
  "created_by_id": 1,
  "created_at": "2026-12-20T21:14:05.123456Z",
  "shares": [
    {"user_id": 1, "username": "ali_23", "amount_dzd": "33.34"},
    {"user_id": 2, "username": "sara_dz", "amount_dzd": "33.33"},
    {"user_id": 3, "username": "karim", "amount_dzd": "33.33"}
  ]
}
```

Pour une dépense en devise, seuls ces champs changent. `rate_date` est la date du taux réellement utilisé : elle peut précéder `expense_date` (week-end).

```json
"amount_original": "10.00",
"currency": "EUR",
"exchange_rate": "150.12340000",
"rate_date": "2026-12-19",
"amount_dzd": "1501.23"
```

**Erreurs de `POST`.** 403 non-membre ; 404 groupe inconnu ; 409 règlement `PENDING` en cours, ou membre parti pendant la saisie ; 422 données invalides (date future, parts, membre jamais présent dans le groupe, montant converti trop grand) ; 503 aucun taux disponible. La date et les parts sont validées avant la réservation du groupe, l'appel à Frankfurter avant le verrou, et l'appartenance des membres sous le verrou.

### 6.2 Format JSON des soldes et du plan

**`GET /groups/{id}/balances`** : un élément par membre actif, trié par `user_id`. Positif : doit recevoir ; négatif : doit payer (RM-04). La somme vaut toujours `0.00`.

```json
[
  {"user_id": 1, "username": "ali_23", "balance_dzd": "66.66"},
  {"user_id": 2, "username": "sara_dz", "balance_dzd": "-33.33"},
  {"user_id": 3, "username": "karim", "balance_dzd": "-33.33"}
]
```

**`GET /groups/{id}/settlement-plan`** : virements proposés, dans l'ordre de l'algorithme glouton (RM-01). Liste vide si tout est réglé.

```json
[
  {
    "debtor_id": 2,
    "debtor_username": "sara_dz",
    "creditor_id": 1,
    "creditor_username": "ali_23",
    "amount_dzd": "33.33"
  }
]
```

**Erreurs.** 403 non-membre ; 404 groupe inconnu.

### 6.3 Format JSON des règlements

Un règlement suit le cycle `PENDING` → `CONFIRMED`, `REJECTED` ou `CANCELLED` (BUSINESS_RULES §6). Les statuts finaux ne changent plus. Seul `CONFIRMED` modifie les soldes.

**`POST /groups/{id}/settlements`** : le **débiteur** déclare un règlement. `amount` est une chaîne et doit égaler **exactement** le virement correspondant de `GET /groups/{id}/settlement-plan` (aucun règlement partiel). Le débiteur est toujours l'utilisateur connecté.

```json
{"creditor_id": 1, "amount": "33.33"}
```

**Sortie : 201 de la déclaration, 200 des trois transitions, éléments de `GET /groups/{id}/settlements`** (tous statuts, du plus récent au plus ancien, `id` décroissant).

```json
{
  "id": 7,
  "group_id": 3,
  "debtor_id": 2,
  "debtor_username": "sara_dz",
  "creditor_id": 1,
  "creditor_username": "ali_23",
  "amount_dzd": "33.33",
  "status": "PENDING",
  "created_at": "2026-12-27T10:15:00.123456Z",
  "resolved_at": null
}
```

`resolved_at` reste `null` tant que le règlement est `PENDING`, puis vaut la date de la transition.

**Transitions** (corps vide) :

| Route | Qui | Résultat |
| --- | --- | --- |
| `POST /settlements/{sid}/confirm` | le créancier | `CONFIRMED` : les soldes sont mis à jour et les dépenses du groupe ne sont plus modifiables ni supprimables |
| `POST /settlements/{sid}/reject` | le créancier | `REJECTED` : soldes inchangés |
| `POST /settlements/{sid}/cancel` | le débiteur | `CANCELLED` : soldes inchangés |

**Erreurs.** Déclaration : 403 non-membre ; 404 groupe inconnu ; 409 un règlement est déjà `PENDING` ; 422 le créancier ou le montant ne correspond à aucun virement du plan (le message indique le montant attendu). Transitions : 403 mauvais acteur ou membre parti ; 404 règlement inconnu ; 409 règlement déjà résolu. Tant qu'un règlement est `PENDING`, `POST /groups/{id}/expenses` répond 409 ; il redevient possible dès la résolution. Le groupe est verrouillé (`SELECT ... FOR UPDATE`, P-10) avant chaque déclaration et chaque transition : deux résolutions simultanées ne peuvent pas réussir toutes les deux.
