# Rapport de Sprint 2 — ColocDZ

> **Période réelle** : du 26 au 28 décembre 2026, avec une légère avance sur les prévisions de l'équipe (une semaine à 10 jours) et bien en deçà des 2 semaines du cahier des charges (Section 3.4.2).
> **Statut** : 8 tickets sur 8 clos. Application en ligne : <https://coloc-dz-three.vercel.app> (API et `/docs` : <https://colocdz-api-7wf1.onrender.com>).

## 1. Objectifs du Sprint 2

- Terminer le cœur métier : soldes, plan de remboursement simplifié, règlements confirmés par le bénéficiaire.
- Compléter la gestion des dépenses (modification, suppression, gel) et des groupes (quitter, supprimer).
- Livrer une démonstration immédiate : script de seeding et comptes de démonstration.
- Fiabiliser l'expérience (erreurs, chargements, responsive) et finaliser les livrables (README, UML, rapports, diapositives).

## 2. Tâches accomplies par membre

| Ticket | Contenu | Pts | Réalisé par |
| --- | --- | --- | --- |
| S2-5 | API des règlements, cycle de vie, verrous | 3 | Majide |
| S2-7 | Filet contre l'écran blanc, page introuvable, modification et suppression des dépenses dans l'interface | | Tous |
| S2-8 | README, documents mis à jour, rapports, diapositives | | Tous |
| S2-1 | Soldes et plan de remboursement, API et écrans | 3 | Asaël |
| S2-2 | Quitter et supprimer un groupe | 2 | Asaël |
| S2-6 | Écrans des règlements | 2 | Asaël |
| S2-3 | Modification, suppression et gel des dépenses (API) | 3 | Rayan |
| S2-4 | Script de seeding et comptes de démonstration | 2 | Rayan |

S2-3 et S2-4 ont été livrées dans une seule PR (#35). Les tickets S2-1, S2-2 et S2-5 à S2-6 sont fusionnés dans `main` avec CI verte (245 tests backend).

## 3. Obstacles rencontrés

- **Retard hérité** : environ 2 semaines perdues à cause des tests (examens) pendant cette période. Le sprint a donc été condensé du 26 au 28 décembre.
- **Concurrence sur les règlements** : empêcher deux règlements simultanés ou une modification pendant un règlement a exigé un verrou de ligne sur le groupe et un index unique partiel, validés par un test à deux connexions réelles.

## 4. Changement de Cap et Leçons Apprises

### Écarts par rapport au plan

| Sujet | Prévu | Réalisé | Raison |
| --- | --- | --- | --- |
| Modification et suppression des dépenses | S2-3 : API et gel | L'interface (boutons Modifier et Supprimer, réservés à l'auteur et à l'administrateur) manquait : ajoutée dans S2-7. | Constaté à l'audit de fin de sprint : l'API existait, mais aucun écran ne l'utilisait. |
| Règlements | Un cycle d'états | 4 états, un seul règlement en attente par groupe, montant égal à un virement exact du plan, dépenses figées après le premier règlement confirmé. | Garantir la cohérence des soldes. |
| Durée du sprint | 2 semaines | 3 jours (du 26 au 28 décembre), avec une légère avance sur les prévisions. | Retard dû aux examens, avec S2-1 déjà commencé par Asaël le 24 décembre. |
| Écran blanc | Gestion d'erreurs API | Ajout d'un `ErrorBoundary` React et d'une page « introuvable ». | Exigence de robustesse du cahier (2.2.3). |

### Leçons apprises

- Vérifier un ticket « API et écrans » écran par écran avant de le clore : S2-3 était marqué terminé alors que l'interface manquait.
- Découper les tickets par couche (API, puis écrans) évite ce piège et rend la revue plus rapide.
- Écrire le test de concurrence réel (deux connexions) a révélé que le verrou était indispensable : un simple test séquentiel ne l'aurait pas vu.
- Planifier avec la charge scolaire réelle : deux sprints plus courts auraient été annoncés dès le départ.
- Garder la documentation vivante : plusieurs documents de conception avaient divergé du code (délai de réveil de Render, durées des sprints) et ont été corrigés en fin de projet.
