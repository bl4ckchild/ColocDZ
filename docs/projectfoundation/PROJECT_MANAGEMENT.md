# Gestion de projet (Agile)

## 1. Paramètres

- **Durée** : 4 semaines à temps partiel, 2 sprints de 2 semaines.
- **Durées réelles** : le Sprint 1 a eu lieu du 14 au 24 décembre 2026 (10 jours) et le Sprint 2 du 26 au 28 décembre 2026, au lieu de 2 semaines chacun, à cause de la charge scolaire et d'un retard d'environ 2 semaines dû aux examens. Détails dans les rapports de sprint.
- **Jalon obligatoire de fin de semaine 1** : dépôt GitHub initialisé, premier jet des diagrammes UML commité, tableau Kanban public structuré.

## 2. Équipe

| Membre | Compte GitHub | Responsabilités |
| --- | --- | --- |
| Majide | `bl4ckchild` | Socle, modèle de données, calculs financiers, dépenses, règlements et verrous |
| Asaël | `Asael-blip` | Authentification, groupes, soldes et plan |
| Rayan | `dzourayan16-cell` | CI, déploiement, Frankfurter, modification des dépenses, démo |

## 3. Git et GitHub

- **Dépôt** : `git@github.com:bl4ckchild/Colocdz.git` (public pour l'évaluation).
- **Kanban public** : [GitHub Projects](https://github.com/users/bl4ckchild/projects/1). Statuts : `À faire`, `En cours`, `En revue`, `Terminé`, `Annulé`.
- **Branches** : `feat/<nom>`, `fix/<nom>`, `docs/<nom>`.
- **Pull Requests** vers `main`, CI verte et relecture obligatoires : Asaël relit Majide, Rayan relit Asaël, Majide relit Rayan.

## 4. Sprint 1

| Ticket | Responsable | Points | Dépend de | Terminé quand |
| --- | --- | --- | --- | --- |
| S1-1 Squelette, linters, `/health` | Majide | 2 | | Backend et frontend démarrent |
| S1-2 Modèles et migration initiale | Majide | 2 | S1-1 | `alembic upgrade head` crée les 7 tables |
| S1-3 CI avec PostgreSQL | Rayan | 2 | S1-2 | Badge vert |
| S1-4 Authentification, API et écrans | Asaël | 3 | S1-2 | Tests 201 et 401 verts |
| S1-5 Groupes et membres, API et écrans | Asaël | 3 | S1-4 | Test 403 pour un non-membre |
| S1-6 Calculs purs : répartition, soldes, glouton | Majide | 3 | S1-1 | Au moins 5 tests unitaires verts |
| S1-7 Client Frankfurter et cache | Rayan | 2 | S1-2 | EUR, USD, week-end et panne testés |
| S1-8 Dépenses : API et transaction | Majide | 3 | S1-5, S1-6, S1-7 | Test d'intégration vert |
| S1-9 Dépenses : écrans | Rayan | 2 | S1-8 | Saisie possible de bout en bout |
| S1-10 Premier déploiement (repris par Majide, Rayan étant bloqué) | Majide | 3 | S1-4 | `/health` répond en ligne |

## 5. Sprint 2

| Ticket | Responsable | Points | Dépend de | Terminé quand |
| --- | --- | --- | --- | --- |
| S2-1 Soldes et plan, API et écrans | Asaël | 3 | S1-8 | Somme des soldes nulle |
| S2-2 Quitter et supprimer un groupe | Asaël | 2 | S2-1 | Refus 409 testés |
| S2-3 Modification, suppression et gel | Rayan | 3 | S1-8 | Cas du membre parti testé |
| S2-4 Script de seed et comptes de démo | Rayan | 2 | S1-8 | Base peuplée en une commande |
| S2-5 Règlements : API et verrous | Majide | 3 | S2-1 | Transitions illégales refusées |
| S2-6 Règlements : écrans | Asaël | 2 | S2-5 | Parcours complet possible |
| S2-7 Erreurs, chargements, responsive | Tous | | S2-6 | Aucun écran blanc |
| S2-8 README, UML, rapports, diapos | Tous | | S2-7 | Liste du cahier cochée |

Charge estimée (hors tickets communs) : Majide 13 points, Asaël 13, Rayan 14.

## 6. Livrables de suivi

- [SPRINT_1.md](./SPRINT_1.md) et [SPRINT_2.md](./SPRINT_2.md), avec « Changement de Cap et Leçons Apprises ».
- Soutenance : 8 à 12 diapositives, démonstration en ligne, audit individuel du code.
