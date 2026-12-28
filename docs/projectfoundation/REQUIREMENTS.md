# Gestion des Exigences — ColocDZ

> **Mise à jour (conception)** : les règles métier et les choix techniques marqués `[À VALIDER]` sont tranchés dans [BUSINESS_RULES.md](./BUSINESS_RULES.md), [ADR.md](./ADR.md) et [ARCHITECTURE.md](./ARCHITECTURE.md), qui prévalent. Les fonctionnalités bonus (multilingue, E2E, Docker) sont exclues. Restent à compléter : comptes GitHub, lien Kanban et confirmation des dates.

> **Statut** : Brouillon en cours de raffinement — la présence des exigences ci-dessous reflète le cadrage initial et reste soumise à validation pour les points marqués `[À VALIDER]`.

## Conventions de traçabilité

- **`[FAIT CONNU]`** : Exigence ou contrainte issue directement du cahier des charges *PROJETS GL 2025/2026* ou du cadrage validé du projet.
- **`[HYPOTHÈSE]`** : Choix technique ou hypothèse de conception cohérente avec la pile envisagée, restant à confirmer.
- **`[À VALIDER]`** : Détail fonctionnel, règle métier ou choix technique encore ouvert devant être arrêté avant l'implémentation.

---

## 1. Exigences Fonctionnelles (MVP)

Issues de la fiche *Projet 3 : ColocDZ* du cahier des charges *PROJETS GL 2025/2026*.  
Le tableau ci-dessous distingue ce qui est **explicitement exigé dans le MVP (`[FAIT CONNU]`)** des **détails fonctionnels qui restent à définir (`[À VALIDER]`)**.

| ID | Exigence | Source (*PROJETS GL 2025/2026*) | Statut de l'exigence | Détails fonctionnels à définir (`[À VALIDER]`) |
| --- | --- | --- | --- | --- |
| **EF-01** | Authentification des utilisateurs | MVP ColocDZ | `[FAIT CONNU]` (MVP obligatoire) | Champs requis à l'inscription, politique de complexité des mots de passe, durée de session / stratégie JWT. |
| **EF-02** | Création de groupes de dépenses | MVP ColocDZ | `[FAIT CONNU]` (MVP obligatoire) | Existence d'un rôle d'administrateur de groupe vs égalité entre membres, devise de référence par défaut (`DZD`), paramètres d'édition/archivage du groupe. |
| **EF-03** | Ajout de membres à un groupe | MVP ColocDZ | `[FAIT CONNU]` (MVP obligatoire) | Mode d'ajout ou d'invitation (email, code/lien d'invitation, obligation de compte inscrit), retrait ou départ d'un membre (notamment avec solde non nul). |
| **EF-04** | Saisie de dépenses partagées (parts égales ou personnalisées) | MVP ColocDZ | `[FAIT CONNU]` (MVP obligatoire) | Formats de parts personnalisées (montants fixes, pourcentages, poids), droits de modification/suppression d'une dépense (y compris après règlement), cas éventuel multi-payeurs. |
| **EF-05** | Conversion d'une dépense saisie en EUR/USD vers le DZD via Frankfurter API (`api.frankfurter.dev/v2`) avec mise en cache en base | Intégration externe ColocDZ | `[FAIT CONNU]` (Intégration obligatoire) | Date du taux appliqué (date de dépense vs saisie), durée de validité (TTL) du cache, comportement en cas d'indisponibilité/timeout de l'API, traçabilité du taux appliqué, tests des conversions `EUR/DZD` et `USD/DZD`. |
| **EF-06** | Calcul du tableau d'équilibre (soldes des membres) avec arithmétique exacte (centimes/dinars sans perte d'arrondi ; somme des parts = montant payé) | MVP & Contrainte 2 ColocDZ | `[FAIT CONNU]` (MVP & contrainte obligatoire) | Précision décimale retenue et règle d'affectation des centimes résiduels lors d'une division non exacte. |
| **EF-07** | Calcul du plan de remboursement simplifié visant à réduire le nombre total de transactions | MVP & Contrainte 1 ColocDZ | `[FAIT CONNU]` (MVP & contrainte obligatoire) | Portée du calcul (par groupe indépendamment vs multi-groupes), critère de déterminisme de l'algorithme, prise en compte des règlements en cours. |
| **EF-08** | Suivi du cycle d'un règlement (remboursement) | MVP (*plan de remboursement*) & Ciblage UML ColocDZ | `[FAIT CONNU]` pour l'exigence UML / `[À VALIDER]` pour l'étendue applicative | Le diagramme d'États-Transitions UML doit représenter le cycle de vie d'un règlement ; l'étendue exacte du suivi des règlements dans l'application (états, transitions, permissions et impact sur les soldes) reste à confirmer. |

### Questions fonctionnelles ouvertes à trancher (`[À VALIDER]`)

1. **Inscription et authentification (`EF-01`)** : informations demandées à l'inscription, règles de validation du mot de passe, gestion de l'expiration et du renouvellement de session.
2. **Groupes (`EF-02`)** : droits de gestion d'un groupe (créateur/administrateur vs tous les membres) et règles de modification ou clôture.
3. **Membres (`EF-03`)** : mécanisme d'ajout/invitation dans un groupe, nécessité ou non d'un compte existant, conditions de retrait ou de départ d'un membre.
4. **Dépenses et parts personnalisées (`EF-04`)** : types de répartition personnalisée supportés (montants exacts, pourcentages, coefficients/poids), règles de modification/suppression d'une dépense existante.
5. **Centimes résiduels (`EF-06`)** : règle déterministe d'attribution du reliquat lors d'une division à parts égales non exacte (ex. `100.00 DZD` entre `3` membres).
6. **Conversion des devises (`EF-05`)** : vérification par tests de `EUR/DZD` et `USD/DZD` sur `api.frankfurter.dev/v2`, choix de la date du taux, politique de cache en base (TTL), gestion d'une indisponibilité de l'API et données de traçabilité conservées sur chaque dépense.
7. **Simplification des dettes (`EF-07`)** : portée strictement par groupe (`[HYPOTHÈSE]`) ou transversale, ordre déterministe des remboursements générés.
8. **Suivi des règlements (`EF-08`)** : périmètre fonctionnel exact dans l'interface et l'API, états, transitions et permissions associés.

---

## 2. Exigences Non Fonctionnelles

Issues de la Section 2 du cahier des charges *PROJETS GL 2025/2026*.

### 2.1 Architecture, Pile Technique & Qualité

- **ENF-01** : **Architecture découplée et pile technique** (`[FAIT CONNU]` / choix à confirmer `[À VALIDER]`) :
  - **Backend** : Python avec séparation stricte des préoccupations en couches (`Routes/Controllers` → `Services / Logique Métier` → `Models/Repositories`) ; aucune logique métier complexe ne doit résider directement dans les routes (`[FAIT CONNU]`). Le cahier des charges autorise **FastAPI** ou **Django REST Framework** ; **FastAPI** est le choix envisagé pour le projet (`[HYPOTHÈSE]` à confirmer `[À VALIDER]`).
  - **Frontend** : **React** initialisé avec **Vite** (`[FAIT CONNU]`). Gestion de l'état via **Context API** de React ou **Zustand** (`[À VALIDER]`) ; framework UI **Tailwind CSS** ou **Material-UI** (`[À VALIDER]`).
  - **Base de données** : **PostgreSQL** hébergée gratuitement sans carte bancaire sur **Neon** ou **Supabase** (`[FAIT CONNU]` ; choix entre Neon et Supabase `[À VALIDER]`).
- **ENF-02** : **API RESTful documentée** (`[FAIT CONNU]`) : exposition d'une API RESTful documentée automatiquement (`/docs` via Swagger/OpenAPI sous FastAPI, ou `drf-spectacular` sous Django), respectant les verbes HTTP (`GET`, `POST`, `PUT`/`PATCH`, `DELETE`) et les codes de statut standards (`200`, `201`, `400`, `401`, `403`, `404`, `409`, `422`).
- **ENF-03** : **Conventions de codage (linting et formatage)** (`[FAIT CONNU]`) : utilisation obligatoire de `black` et `ruff` (ou `flake8`, choix `[À VALIDER]`) côté backend, ainsi que d'`ESLint` et `Prettier` côté frontend ; les fichiers de configuration de ces outils doivent être présents dans le dépôt GitHub.
- **ENF-04** : **Gestion des dépendances et de la configuration** (`[FAIT CONNU]`) :
  - **Dépendances** : fichier `requirements.txt` ou `pyproject.toml` propre et à jour pour le backend *(format `[À VALIDER]`)*, et fichier `package.json` propre et sans dépendances inutilisées pour le frontend.
  - **Configuration et secrets** : aucune information sensible (clé API, secret JWT, URL de base de données) ne doit apparaître en dur dans le code source ; utilisation obligatoire de variables d'environnement via `.env` (ignoré par Git) et fourniture d'un fichier modèle `.env.example` à jour.

### 2.2 Tests & Fiabilité

- **ENF-05** : **Tests unitaires** (`[FAIT CONNU]`) : au moins **5 tests unitaires** pertinents (`pytest`) ciblant exclusivement la logique métier pure (calculs financiers, algorithme de simplification, transitions d'états, validation de règles), indépendants, déterministes et exécutables sans base de données de production.
- **ENF-06** : **Tests d'intégration** (`[FAIT CONNU]`) : au moins **2 tests d'intégration** backend (`pytest` avec `TestClient` pour FastAPI) testant des endpoints critiques de bout en bout (requête HTTP, interaction avec une base de données de test, vérification de la réponse JSON et du statut HTTP).
- **ENF-07** : **Robustesse** (`[FAIT CONNU]`) : gestion propre des erreurs (formulaires invalides, réponses `400`/`401`/`403`/`404`/`409`/`422`, indisponibilité ou lenteur d'une API externe) côté backend et frontend, sans jamais planter ni afficher d'écran blanc.

### 2.3 Sécurité

- **ENF-08** : **Authentification JWT** (`[FAIT CONNU]`) : authentification basée sur des tokens **JWT** (*JSON Web Tokens*) avec une durée d'expiration définie *(durée exacte et éventuel mécanisme de rafraîchissement `[À VALIDER]`)*.
- **ENF-09** : **Hachage des mots de passe** (`[FAIT CONNU]`) : hachage systématique des mots de passe avec un algorithme robuste (`bcrypt` ou `argon2`, choix `[À VALIDER]`) ; le stockage en clair est strictement interdit.
- **ENF-10** : **Autorisation (RBAC & Ownership)** (`[FAIT CONNU]`) : protection stricte des routes côté serveur ; un utilisateur non authentifié ne peut accéder aux routes protégées, et un utilisateur A ne doit jamais pouvoir consulter, modifier ou supprimer les ressources privées d'un utilisateur B.
- **ENF-11** : **Protection contre les injections SQL et validation des entrées** (`[FAIT CONNU]`) :
  - Utilisation systématique de l'ORM (le cahier des charges autorise **SQLAlchemy** ou **Django ORM** ; **SQLAlchemy** est le choix cohérent avec notre backend **FastAPI** `[HYPOTHÈSE]`) sans aucune concaténation manuelle de requêtes SQL.
  - Validation stricte de toutes les entrées client côté frontend et côté backend via des schémas typés (**Pydantic** pour FastAPI `[FAIT CONNU]`).
- **ENF-12** : **CORS** (`[FAIT CONNU]`) : configuration stricte des *Cross-Origin Resource Sharing* autorisant uniquement l'URL du frontend déployé en production et les URL locales de développement (`localhost`).

### 2.4 Performance, Disponibilité & Contraintes d'Hébergement

- **ENF-13** : **Indexation SQL** (`[FAIT CONNU]`) : ajout d'index sur les clés étrangères et sur les colonnes fréquemment utilisées dans les clauses `WHERE` et `ORDER BY` des recherches.
- **ENF-14** : **Prévention des requêtes « N+1 »** (`[FAIT CONNU]`) : chargement efficace des objets liés (le cahier des charges cite `joinedload`/`selectinload` sous SQLAlchemy ou `select_related`/`prefetch_related` sous Django ORM ; `joinedload`/`selectinload` s'applique avec SQLAlchemy `[HYPOTHÈSE]`).
- **ENF-15** : **Retours visuels frontend** (`[FAIT CONNU]`) : affichage systématique d'indicateurs de chargement (*spinners*, *skeletons*) lors des appels API.
- **ENF-16** : **Contraintes du plan gratuit Render (Cold Start et stockage éphémère)** (`[FAIT CONNU]`) :
  - **Cold Start** : le backend gratuit s'endormant après 15 minutes d'inactivité (~30 s annoncées par le cahier, environ 1 minute mesurées en production), le backend doit exposer une route légère `GET /health` et le frontend doit afficher un message d'attente clair si la première requête met plusieurs secondes.
  - **Stockage éphémère des fichiers uploadés** : le système de fichiers du plan gratuit de Render étant éphémère, il est **interdit d'y sauvegarder d'éventuels fichiers uploadés** ; toute gestion d'images ou de médias (le cas échéant) doit passer par des URL externes ou un service gratuit dédié (ex. Cloudinary).

### 2.5 DevOps & Déploiement

- **ENF-17** : **Outils et hébergements 100 % gratuits sans carte bancaire** (`[FAIT CONNU]`) :
  - **Frontend** : **Vercel**, **Cloudflare Pages** ou **Firebase Hosting** *(choix final `[À VALIDER]`)*.
  - **Backend** : **Render** (Web Service gratuit).
  - **Base de données PostgreSQL** : **Neon** ou **Supabase** *(persistants gratuitement au-delà de 30 jours, contrairement à la base PostgreSQL gratuite de Render ; choix final `[À VALIDER]`)*.
- **ENF-18** : **Intégration Continue (GitHub Actions)** (`[FAIT CONNU]`) : pipeline déclenché automatiquement à chaque `push` ou `Pull Request` sur la branche principale (`main`), exécutant obligatoirement :
  1. Le **linting** (vérification du formatage et de la qualité du code Backend + Frontend).
  2. Les **tests** (exécution des tests unitaires et d'intégration via `pytest`).
  3. Le **build** frontend (`npm run build` sans erreur).  
  Les badges de statut du pipeline CI doivent être affichés dans le `README.md` du dépôt.

---

## 3. Fonctionnalités Optionnelles / Bonus (`[FAIT CONNU]` comme options — inclusion `[À VALIDER]`)

- Support multilingue Français / Arabe avec gestion RTL.
- Automatisation d'un ou deux scénarios critiques End-to-End (E2E) avec **Playwright** ou **Cypress**.
- Fourniture de `Dockerfile` et `docker-compose.yml` pour l'environnement de développement local.

---

## 4. Matrice de Traçabilité *(à compléter)*

> Cette matrice sera complétée une fois les documents de cas d'utilisation ([USE_CASES.md](./USE_CASES.md)), de règles métier ([BUSINESS_RULES.md](./BUSINESS_RULES.md)) et de stratégie de tests ([TESTING_STRATEGY.md](./TESTING_STRATEGY.md)) validés.

| ID Exigence | Cas d'utilisation | Règles métier | Tests associés |
| --- | --- | --- | --- |
| **EF-01** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
| **EF-02** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
| **EF-03** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
| **EF-04** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
| **EF-05** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
| **EF-06** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
| **EF-07** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
| **EF-08** | *À compléter après validation* | *À compléter après validation* | *À compléter après validation* |
