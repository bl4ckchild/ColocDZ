# Stratégie de Tests — ColocDZ

> **Statut** : Plan de tests initial — aucun test n'est encore implémenté ni exécuté à ce stade.

## 1. Objectifs et exigences du cahier des charges (`[FAIT CONNU]`)

Issu de la Section 2.2 et de la Grille d'évaluation (Critère 1.3) :

| Type de test | Exigence minimale | Outil prévu | Portée |
| --- | --- | --- | --- |
| Tests Unitaires (TU) | **≥ 5 tests** pertinents | `pytest` | Logique métier pure, sans BDD de production |
| Tests d'Intégration (TI) | **≥ 2 tests** backend | `pytest` + `TestClient` | Endpoints critiques avec BDD de test |
| Robustesse | Gestion propre 4xx/5xx et panne API | Frontend + Backend | Pas d'écran blanc ni crash serveur |
| Tests E2E *(Optionnel/Bonus)* | 1 à 2 scénarios critiques | Playwright ou Cypress | `[À VALIDER]` |

## 2. Cibles prioritaires pour les Tests Unitaires (logique métier pure)

Exemples de cas à couvrir une fois les règles métier validées (`[HYPOTHÈSE]`) :
1. **Simplification des dettes** :
   - Chaîne simple (`A -> B : 500`, `B -> C : 500` devient `A -> C : 500`).
   - Cas d'équilibre nul (tous soldes à `0.00`).
   - Cas multi-membres avec réduction du nombre de transactions.
   - Gestion des règlements confirmés vs en attente (`[À VALIDER]`).
2. **Arithmétique exacte (`Decimal`)** :
   - Division à parts égales non exacte (ex. `100.00 / 3`) vérifiant que `sum(parts) == montant_paye` sans perte de centimes.
   - Validation des parts personnalisées (rejet si la somme ne correspond pas exactement au total).
3. **Conversion de devises** :
   - Conversion EUR/USD → DZD avec précision décimale et vérification du comportement si le taux provient du cache ou de l'API.
4. **Transitions d'état d'un Règlement** :
   - Transitions autorisées acceptées et transitions illégales rejetées.

## 3. Cibles prioritaires pour les Tests d'Intégration

- Flux authentifié complet : création de groupe → ajout de membres → ajout d'une dépense (dont cas devise étrangère avec mock de l'API Frankfurter) → consultation des soldes et du plan de remboursement.
- Contrôles de sécurité et d'autorisation : accès refusé (`401` sans JWT, `403` si l'utilisateur n'appartient pas au groupe), validation Pydantic (`422` sur montant négatif ou parts incohérentes).

## 4. Intégration Continue (CI — `[FAIT CONNU]`)

Conformément à la Section 2.5.2, le pipeline GitHub Actions sur `main` devra exécuter automatiquement :
1. **Linting** : `black` + `ruff` (ou `flake8`) et `ESLint` + `Prettier`.
2. **Tests** : `pytest` (unitaires + intégration sur base de test isolée).
3. **Build** : `npm run build` côté frontend.
