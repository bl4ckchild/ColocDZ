# Rapport de Sprint 1 — ColocDZ

> **Période réelle** : du 14 au 24 décembre 2026, soit 10 jours au lieu des 2 semaines prévues (Section 3.4.2 du cahier des charges).
> **Statut** : 10 tickets sur 10 clos. Application déployée : frontend <https://coloc-dz-three.vercel.app>, API <https://colocdz-api-7wf1.onrender.com> (documentation `/docs`).

## 1. Objectifs du Sprint 1

- Jalon de fin de Semaine 1 : dépôt GitHub, premier jet UML, Kanban structuré (fait, voir `docs/projectfoundation/`).
- Socle technique : squelette backend/frontend, linters, route `/health`, modèles SQLAlchemy et migration Alembic.
- Authentification JWT, groupes et membres (API et écrans).
- Cœur métier : calculs financiers purs en `Decimal`, client Frankfurter avec cache en base, API et écrans des dépenses.
- CI GitHub Actions (lint, tests, build) et premier déploiement en ligne (Neon, Render, Vercel).

## 2. Tâches accomplies par membre

| Ticket | Contenu | Pts | Réalisé par |
|---|---|---|---|
| S1-1 | Squelette, linters, `/health` | 2 | Majide |
| S1-2 | Modèles et migration initiale | 2 | Majide |
| S1-6 | Calculs purs (parts, soldes, simplification) | 3 | Majide |
| S1-8 | API des dépenses et transaction | 3 | Majide |
| S1-10 | Premier déploiement (**repris à Rayan**) | 3 | Majide |
| S1-4 | Authentification (API et écrans) | 3 | Asaël |
| S1-5 | Groupes et membres (API et écrans) | 3 | Asaël |
| S1-3 | CI avec PostgreSQL | 2 | Rayan |
| S1-7 | Client Frankfurter et cache (PR commune avec S1-3) | 2 | Rayan |
| S1-9 | Écrans des dépenses | 2 | Rayan |

**Reprise de S1-10.** Ce ticket était assigné à Rayan, qui s'est retrouvé bloqué sur l'hébergement. Majide l'a repris et réalisé : base Neon, backend Render, frontend Vercel, variables d'environnement, CORS. Asaël et Rayan ont testé le lien en ligne (connexion, création de groupe, conversion de devises). Le ticket est clos.

**Avance sur le Sprint 2.** Asaël a commencé S2-1 (soldes et plan de remboursement) dès le 24 décembre, avant la fin du Sprint 1.

## 3. Obstacles rencontrés

- **Charge scolaire** : le temps disponible a été réduit par la charge à l'école, d'où un sprint de 10 jours (du 14 au 24 décembre).
- **Hébergement bloqué** (Rayan, S1-10) : voir la reprise du ticket ci-dessus.
- **Configuration du déploiement** : `VITE_API_BASE_URL` pointait vers l'URL du tableau de bord Render au lieu de l'URL publique du service, et `CORS_ORIGINS` devait lister l'alias de production Vercel. Cette variable est figée au build : toute modification exige un redéploiement.
- **Environnement local** : Node 18 (incompatible avec Vite 8, Node 22 requis) et résolution DNS défaillante vers Neon sur un réseau Wi-Fi.

## 4. Changement de Cap et Leçons Apprises

### Modifications non prévues dans le cahier des charges

| Sujet | Cahier | Réalisé | Raison |
|---|---|---|---|
| Algorithme de dettes | « minimum de virements » | Glouton, qui réduit le nombre de virements sans garantir le minimum (ADR-001). Un contre-exemple mesuré donne 4 virements au lieu de 3. | Le minimum exact est NP-difficile ; le glouton est suffisant pour un MVP. |
| Règles métier | Non détaillées | Règles P-01 à P-11 ajoutées et validées (`BUSINESS_RULES.md` §9) : pas de dépense datée du futur, arrondi `ROUND_HALF_UP`, parts personnalisées en DZD, verrou `SELECT ... FOR UPDATE` sur le groupe, 409 pour conflit d'état, 503 si aucun taux. | Cas limites rencontrés pendant la conception. |
| Règlements | Un cycle d'états | 4 états (`PENDING`, `CONFIRMED`, `REJECTED`, `CANCELLED`), un seul `PENDING` par groupe (index unique partiel), montant égal à un virement exact du plan, dépenses figées après le premier règlement confirmé. | Garantir la cohérence des soldes. |
| Cold start Render | « ~30 s au réveil » | Réveil mesuré autour d'une minute. Délai d'abandon du frontend passé de 60 s à 90 s, message « jusqu'à une minute » (correctif non prévu, PR #30). | Écart observé en production. |
| Outils | ESLint | ESLint 9 (pas 10), `oxlint` retiré. | Compatibilité et exigence du cahier. |
| Déploiement | Rôle de Rayan | Repris par Majide. | Blocage sur l'hébergement. |
| Documentation de déploiement | Guide initial | Corrigée avec les vraies URL, `channel_binding` de Neon, `PYTHON_VERSION=3.12.3`, racine `backend` (PR #31). | Écarts constatés au déploiement réel. |

### Leçons apprises

- Le planning de 2 semaines supposait une disponibilité qui n'existait pas. Sprint 1 réalisé en 10 jours (du 14 au 24 décembre).
- **Sprint 2 démarré le 26 décembre, prévu sur une semaine à 10 jours**, à cause d'un retard d'environ 2 semaines accumulé à cause des tests (examens) pendant cette période. Priorités : règlements (S2-5, S2-6), modification et gel des dépenses (S2-3), seed (S2-4), puis finitions et documents (S2-7, S2-8).
- Un ticket bloqué sur un seul membre bloque le jalon : reprendre vite et prévenir l'équipe a évité de décaler le déploiement.
- Déployer tôt révèle des erreurs que le développement local masque (CORS, variables figées au build, délai de réveil). Prochain réflexe : tester le lien en production à chaque fusion majeure.
- Documenter les règles métier avant de coder (`BUSINESS_RULES.md`) a réduit les allers-retours et a permis des tests ciblés.
