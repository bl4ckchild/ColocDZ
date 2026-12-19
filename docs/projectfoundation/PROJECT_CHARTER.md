# Charte du Projet (Project Charter) — ColocDZ

> **Mise à jour (conception)** : les règles métier et les choix techniques marqués `[À VALIDER]` sont tranchés dans [BUSINESS_RULES.md](./BUSINESS_RULES.md), [ADR.md](./ADR.md) et [ARCHITECTURE.md](./ARCHITECTURE.md), qui prévalent. Les fonctionnalités bonus (multilingue, E2E, Docker) sont exclues. Restent à compléter : comptes GitHub, lien Kanban et confirmation des dates.

> **Version** : 0.1 (Premier brouillon d'initialisation)  
> **Statut** : En attente de revue et validation  
> **Légende de traçabilité** :  
> - `[FAIT CONNU]` : Information issue directement du cahier des charges (*Projets GL 2026 V2*), de la demande de projet ou de l'état constaté du dépôt.  
> - `[HYPOTHÈSE]` : Hypothèse de travail initiale devant être confirmée.  
> - `[À VALIDER]` : Décision métier, technique ou organisationnelle ouverte restant à trancher.

---

## 1. Contexte et Problème à Résoudre

### Contexte (`[FAIT CONNU]`)
- **Cadre académique** : **ColocDZ** (Projet 3 du cahier des charges *Projets GL 2026 V2*) est un projet de Génie Logiciel réalisé par une équipe de **3 étudiants** sur une durée de **4 semaines à temps partiel**, découpée en **2 sprints de 2 semaines**.
- **État actuel du dépôt** : Le dépôt Git (`origin` : `git@github.com:bl4ckchild/Colocdz.git`, branche courante `docs/project-foundation`) contient le `README.md`, un `.gitignore` couvrant Python, Node.js/React/Vite, les fichiers d'environnement (tout en conservant `.env.example`) et les caches/configurations locales, ainsi que ce dossier documentaire initial. Aucun code applicatif n'est encore développé.

### Problème à résoudre (`[FAIT CONNU]`)
- **Problème identifié par le sujet (`[FAIT CONNU]`)** : Dans une colocation ou lors d'un voyage en groupe d'étudiants, les membres avancent régulièrement des dépenses communes (courses, factures, transport, hébergement, etc.), parfois dans des devises différentes (DZD, EUR, USD). Le suivi manuel devient vite source d'erreurs d'arrondi, de conflits et de remboursements croisés redondants (ex. A doit 500 DA à B et B doit 500 DA à C).
- **Besoin (`[FAIT CONNU]`)** : Disposer d'une application web collaborative (façon Tricount / Splitwise) permettant de consigner les dépenses partagées, de calculer des soldes exacts sans perte de centimes, de convertir les dépenses en devises étrangères vers le DZD au taux du jour et de proposer un plan de remboursement visant à réduire le nombre total de transactions.
- **Périmètre confirmé (`[FAIT CONNU]`)** : Le `README.md` présente désormais ColocDZ exclusivement comme une application de gestion des dépenses partagées et de simplification des dettes entre membres d'un groupe, sans ambiguïté avec une plateforme générale de gestion de colocation.

---

## 2. Vision du Produit

- **Énoncé de vision (`[HYPOTHÈSE]` de positionnement produit)** :  
  Pour les colocataires et groupes d'étudiants (y compris en déplacement) qui souhaitent partager leurs frais sans ambiguïté ni calculs manuels, **ColocDZ** vise à offrir une application web fiable, accessible en ligne et transparente qui enregistre les dépenses communes (en DZD ou converties depuis EUR/USD), maintient des soldes exacts au centime près et simplifie les dettes grâce à un plan visant à réduire le nombre de remboursements.
- **Compétences GL ciblées par le sujet (`[FAIT CONNU]`)** :
  - Algorithmique pure (optimisation de graphe de dettes).
  - Précision décimale financière (`Decimal` vs `float`).
  - Tests unitaires rigoureux.

---

## 3. Objectifs du Projet

### Objectifs fonctionnels (`[FAIT CONNU]` / `[À VALIDER]`)
1. `[FAIT CONNU]` Permettre l'authentification sécurisée des utilisateurs (JWT + hachage `bcrypt`/`argon2`).
2. `[FAIT CONNU]` Permettre la création de groupes de dépenses et l'ajout de membres *(modalités d'ajout/gouvernance `[À VALIDER]`)*.
3. `[FAIT CONNU]` Permettre la saisie de dépenses partagées à **parts égales** ou **parts personnalisées**, avec support de la saisie en **EUR/USD** convertie vers le **DZD** via l'API gratuite **Frankfurter** (`api.frankfurter.dev/v2`) et mise en cache en base de données *(règles de conversion et de cache `[À VALIDER]`)*.
4. `[FAIT CONNU]` Garantir une **arithmétique financière exacte** (aucune perte d'arrondi ; la somme des parts égale toujours exactement le montant payé ; *règle de reliquat `[À VALIDER]`*).
5. `[FAIT CONNU]` Calculer un **tableau d'équilibre** et un **plan de remboursement simplifié** visant à réduire le nombre total de virements entre membres.
6. `[FAIT CONNU]` Encadrer et tracer le **cycle de vie d'un règlement** *(états, transitions et permissions `[À VALIDER]` lors de la conception des règles métier)*.

### Objectifs d'ingénierie et de livraison (`[FAIT CONNU]`)
1. Mettre en place une architecture découplée (`Routes` → `Services` → `Models`) documentée automatiquement via OpenAPI (`/docs`).
2. Produire les **6 diagrammes UML** fidèles au code réel, le journal `docs/ADR.md`, le guide `docs/DEPLOYMENT.md` et les rapports `docs/SPRINT_1.md` et `docs/SPRINT_2.md`.
3. Atteindre au minimum **5 tests unitaires** (`pytest`) sur la logique métier pure et **2 tests d'intégration** backend, intégrés dans un pipeline **GitHub Actions** (linting + tests + build).
4. Déployer l'application en ligne sur des **offres 100 % gratuites sans carte bancaire** pour la démonstration et la soutenance finale à l'issue des 4 semaines.

---

## 4. Parties Prenantes

| Partie prenante | Rôle / Intérêt | Statut |
| --- | --- | --- |
| **Équipe projet (3 étudiants)** | Conception, modélisation UML, développement Backend/Frontend, tests, CI/CD, déploiement et soutenance orale (audit de code individuel) | `[FAIT CONNU]` (identités et répartition `[À VALIDER]`) |
| **Encadrant(s) / Jury (*Projets GL 2026 V2*)** | Validation du jalon de Semaine 1, évaluation finale sur 100 points (Ingénierie 40, Fonctionnel/Déploiement 35, Gestion de projet/UML/Soutenance 25) | `[FAIT CONNU]` |
| **Utilisateurs finaux cibles** | Colocataires et groupes d'étudiants (notamment en voyage) souhaitant suivre et solder leurs dépenses communes | `[FAIT CONNU]` |
| **Fournisseurs d'infrastructure & API externes** | GitHub (code/CI/Kanban), Render (Backend), Neon ou Supabase (PostgreSQL), Vercel/Cloudflare/Firebase (Frontend), Frankfurter API (taux de change) | `[FAIT CONNU]` |

---

## 5. Périmètre Fonctionnel

### 5.1 Inclus dans le MVP (`[FAIT CONNU]` / `[À VALIDER]`)
- `[FAIT CONNU]` Authentification des utilisateurs (inscription, connexion, protection des routes par JWT).
- `[FAIT CONNU]` Création et consultation de groupes de dépenses.
- `[FAIT CONNU]` Ajout de membres à un groupe *(modalités `[À VALIDER]`)*.
- `[FAIT CONNU]` Saisie et consultation de dépenses partagées :
  - Répartition à parts égales ou personnalisées.
  - Conversion EUR/USD → DZD via `api.frankfurter.dev/v2` avec mise en cache PostgreSQL *(politique de date, cache et repli `[À VALIDER]`)*.
  - Exactitude décimale garantie (`sum(parts) == montant payé`).
- `[FAIT CONNU]` Tableau d'équilibre des soldes du groupe.
- `[FAIT CONNU]` Calcul d'un plan de remboursement simplifié visant à réduire le nombre total de transactions.
- `[FAIT CONNU]` Enregistrement et suivi du cycle d'un règlement *(états, transitions et permissions `[À VALIDER]`)*.
- `[FAIT CONNU]` Route technique `GET /health` et gestion UX du *cold start* de Render.

### 5.2 Exclu du MVP (`[FAIT CONNU]` / `[HYPOTHÈSE]`)
- **Paiement en ligne réel / intégration bancaire** (ex. CIB, Edahabia, Stripe) : ColocDZ calcule et trace les règlements, il n'exécute pas de virement bancaire réel (`[HYPOTHÈSE]` cohérente avec le sujet et l'absence de services payants).
- **Gestion complète de colocation hors dépenses** (calendrier de ménage, gestion des baux, états des lieux, messagerie/chat temps réel, gestion des tâches ménagères) : hors périmètre du Projet 3 (`[FAIT CONNU]`).
- **Application mobile native** (iOS/Android) : le produit est une application web responsive (`[FAIT CONNU]`).
- **OCR / scan automatique de tickets de caisse** et stockage local de pièces jointes sur le serveur Render éphémère (`[FAIT CONNU]` pour l'interdiction de stockage local sur Render ; usage éventuel d'URL externe non prévu au MVP `[HYPOTHÈSE]`).

### 5.3 Éléments optionnels / bonus (`[À VALIDER]`)
- Support multilingue Français / Arabe avec gestion RTL.
- Tests End-to-End automatisés (Playwright ou Cypress).
- Configuration Docker / `docker-compose.yml` pour le développement local.

---

## 6. Contraintes Techniques et Organisationnelles

### 6.1 Contraintes techniques (`[FAIT CONNU]` / choix provisoires `[À VALIDER]`)
- **Stack envisagée *(provisoire — `[HYPOTHÈSE]` / `[À VALIDER]` sur les choix précis)*** :
  - Backend : **Python / FastAPI** *(envisagé dans le contexte projet ; le cahier des charges autorise FastAPI ou Django REST Framework — ORM/migrations SQLAlchemy & Alembic provisoires `[HYPOTHÈSE]`)*.
  - Frontend : **React / Vite** *(imposé pour React + Vite `[FAIT CONNU]` ; librairie UI Tailwind CSS vs Material-UI et gestion d'état Context API vs Zustand provisoires `[À VALIDER]`)*.
  - Base de données : **PostgreSQL** (`[FAIT CONNU]`).
- **Hébergement 100 % gratuit, sans carte bancaire (`[FAIT CONNU]`)** :
  - Backend sur **Render** (Web Service gratuit : mise en veille après 15 min d'inactivité avec *cold start* ~30s, système de fichiers éphémère).
  - PostgreSQL sur **Neon** ou **Supabase** *(persistance > 30 jours, contrairement à Render PostgreSQL gratuit ; choix définitif entre Neon et Supabase provisoire `[À VALIDER]`)*.
  - Frontend sur **Vercel**, **Cloudflare Pages** ou **Firebase Hosting** *(choix définitif provisoire `[À VALIDER]`)*.
- **API externe gratuite sans clé (`[FAIT CONNU]`)** : `api.frankfurter.dev/v2` avec cache en base.
- **Qualité & Sécurité (`[FAIT CONNU]`)** :
  - Linting/formatage obligatoires (`black` + `ruff` ou `flake8` *[choix provisoire `[À VALIDER]`]*, `ESLint` + `Prettier`), format des dépendances backend (`requirements.txt` ou `pyproject.toml` *[choix provisoire `[À VALIDER]`]*).
  - ORM sans SQL concaténé, schémas typés (Pydantic si FastAPI), JWT avec expiration *(politique d'expiration `[À VALIDER]`)*, hachage `bcrypt` ou `argon2` *(choix provisoire `[À VALIDER]`)*, contrôle strict d'appartenance (ownership), CORS restreint, aucun secret commité.
  - Indexation SQL et prévention des requêtes N+1.

### 6.2 Contraintes organisationnelles (`[FAIT CONNU]`)
- **Durée** : 4 semaines à temps partiel, 2 sprints de 2 semaines.
- **Jalon de fin de Semaine 1** : dépôt GitHub initialisé, premier jet des 6 diagrammes UML commité, tableau Kanban public structuré.
- **Collaboration Git** : branches dédiées, fusion vers `main` par Pull Requests relues et approuvées par au moins un autre membre, contribution équilibrée des 3 étudiants.
- **Audit individuel en soutenance** : chaque membre doit maîtriser le code produit (navigation, modification en direct, diagnostic d'un bug simulé).

---

## 7. Hypothèses Initiales (`[HYPOTHÈSE]`)

Les hypothèses suivantes guident le démarrage documentaire et devront être confirmées, testées ou invalidées :

1. **Portée de la simplification des dettes** : La simplification des dettes est calculée indépendamment par groupe (et non de manière transversale entre plusieurs groupes distincts).
2. **Devise de référence et stabilité des soldes passés** : Le DZD serait la devise de référence d'un groupe ; une dépense saisie en EUR ou USD serait convertie une fois et son taux appliqué serait figé afin de ne pas altérer rétroactivement les soldes passés *(les modalités exactes de date, cache et traçabilité restent `[À VALIDER]`)*.
3. **Comptes des membres** : Tous les membres d'un groupe possèdent un compte utilisateur authentifié dans l'application (pas de membres anonymes sans compte dans un premier temps).
4. **ORM & Migrations (provisoire)** : SQLAlchemy et Alembic seraient utilisés avec FastAPI pour répondre aux exigences de migrations, d'indexation et de chargement optimisé (`joinedload`/`selectinload`).
5. **Exploitabilité opérationnelle de Frankfurter pour `EUR/DZD` et `USD/DZD`** : Il est `[FAIT CONNU]` que `api.frankfurter.dev/v2` référence la devise `DZD`, mais l'hypothèse que les conversions `EUR/DZD` et `USD/DZD` répondent de manière fiable, exploitable et suffisamment précise pour le flux applicatif reste à confirmer par des tests techniques avant l'implémentation.

---

## 8. Risques Initiaux

| ID | Risque | Type | Probabilité / Impact | Piste d'atténuation envisagée | Statut |
| --- | --- | --- | --- | --- | --- |
| R-01 | Échec, limitation ou latence lors des conversions `EUR/DZD` et `USD/DZD` via `api.frankfurter.dev/v2` | Technique | À évaluer / Élevé | Tester explicitement les conversions `EUR/DZD` et `USD/DZD` dès la Semaine 1 ; mettre en cache les taux en base ; définir un timeout court et une politique de repli (`ADR-002`). | `[À VALIDER]` |
| R-02 | Erreurs d'arrondi ou d'invariant financier (`sum(parts) != montant`) | Métier / Technique | Moyenne / Critique | Utiliser exclusivement `Decimal` côté Python et un type exact en base ; définir la règle de répartition des centimes résiduels avant de coder ; couvrir par tests unitaires stricts. | `[À VALIDER]` |
| R-03 | Dérive de périmètre (*scope creep*) sur 4 semaines à temps partiel (ex. fonctionnalités de colocation hors dépenses) | Organisationnel | Moyenne / Élevé | Aligner strictement le backlog sur le MVP du Projet 3 ; geler les bonus tant que le cœur métier et le déploiement ne sont pas stables. | `[HYPOTHÈSE]` |
| R-04 | Incohérence entre les 6 diagrammes UML et le code final | Documentation / Évaluation | Moyenne / Moyen | Construire les UML par itérations, les relire lors des PR de fin de sprint et les mettre à jour avant la soutenance. | `[FAIT CONNU]` (exigence) |
| R-05 | Problèmes de déploiement gratuit (*cold start* Render ~30s, CORS, expiration BDD) | Infrastructure | Élevée / Moyen | Utiliser Neon ou Supabase (non Render DB), implémenter `GET /health` + message d'attente frontend, tester le déploiement dès le Sprint 1. | `[FAIT CONNU]` (contraintes) |
| R-06 | Déséquilibre de contribution ou maîtrise insuffisante d'une partie du code lors de l'audit individuel | Équipe | Moyenne / Élevé | Imposer des Pull Requests croisées avec relecture obligatoire et répartir les tâches backend/frontend entre les 3 membres. | `[FAIT CONNU]` (exigence) |
| R-07 | Ambiguïté non résolue sur le cycle de vie d'un Règlement ou les droits de modification de dépenses | Métier | Élevée / Moyen | Trancher explicitement ces règles métier avec l'équipe avant d'écrire les diagrammes UML et les modèles ORM. | `[À VALIDER]` |

---

## 9. Décisions Ouvertes Avant Validation de la Charte (`[À VALIDER]`)

### 9.1 Décisions métier à valider
1. **Cycle de vie d'un Règlement** : Le cycle de vie du règlement (états, transitions autorisées, permissions par rôle/acteur et moment d'impact sur les soldes) **sera défini lors de la conception des règles métier** ([BUSINESS_RULES.md](./BUSINESS_RULES.md)) ; aucun état ni permission n'est figé à ce stade.
2. **Conversion des devises (Frankfurter API — `EUR/DZD` et `USD/DZD`)** : Bien que `api.frankfurter.dev/v2` référence `DZD`, **les conversions `EUR/DZD` et `USD/DZD` doivent être testées**, et les règles suivantes restent à trancher :
   - **Date du taux** : quel taux appliquer (taux du jour de la dépense saisie, taux au moment de l'enregistrement, ou traitement des dépenses antidatées) ?
   - **Indisponibilité de l'API** : comportement en cas de panne, d'erreur HTTP ou de timeout de Frankfurter (refus de la saisie en devise étrangère vs mode dégradé).
   - **Utilisation d'un taux en cache** : durée de validité (TTL) du cache en base de données, granularité du cache (par date et paire de devises) et autorisation ou non d'utiliser le dernier taux connu en cache lorsque l'API est indisponible.
   - **Traçabilité du taux appliqué** : informations exactes à persister sur chaque dépense convertie (montant et devise d'origine, montant converti en DZD, taux appliqué, date du taux, source `API` vs `cache`) pour garantir la vérifiabilité des soldes.
3. **Arithmétique et gouvernance de groupe** :
   - Règle d'affectation des centimes résiduels lors d'une division non exacte et formats de parts personnalisées acceptés (montants fixes, pourcentages, poids).
   - Portée et critère de déterminisme de l'algorithme de simplification des dettes.
   - Droits d'édition/suppression de dépenses et gouvernance d'un groupe (rôles éventuels, mécanisme d'ajout de membres, départ d'un membre au solde non nul).

### 9.2 Choix techniques provisoires à arrêter définitivement
4. **Hébergement gratuit** : choix définitif entre **Neon** et **Supabase** (PostgreSQL), et entre **Vercel**, **Cloudflare Pages** et **Firebase Hosting** (Frontend).
5. **Pile et outillage** : confirmation définitive de **FastAPI** (+ SQLAlchemy/Alembic) et choix entre **Tailwind CSS** vs **Material-UI**, **Context API** vs **Zustand**, `ruff` vs `flake8`, `requirements.txt` vs `pyproject.toml`, `bcrypt` vs `argon2`, et politique d'expiration JWT.
6. **Représentation financière en base** : `NUMERIC(12, 2)` vs stockage en centimes entiers (`BIGINT`).
7. **Fonctionnalités optionnelles / bonus** : inclusion ou exclusion du multilingue FR/AR avec RTL, des tests E2E (Playwright/Cypress) et de Docker/`docker-compose`.

### 9.3 Informations organisationnelles à compléter
8. **Équipe et calendrier** : **Les informations de l'équipe** (identités des 3 membres, comptes GitHub, répartition des rôles), **les dates des sprints** (Sprint 1 et Sprint 2) et le lien du tableau Kanban public **restent à compléter** ([PROJECT_MANAGEMENT.md](./PROJECT_MANAGEMENT.md)).
