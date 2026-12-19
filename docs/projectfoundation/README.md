# Documentation — ColocDZ

Ce dossier regroupe l'ensemble de la documentation d'ingénierie, de conception et de gestion de projet du projet **ColocDZ** (Projet 3 — *Projets GL 2026 V2*).

> **Note de statut** : L'ensemble des documents présents dans ce dossier sont **en cours de rédaction**. La présence d'un fichier dans `docs/` ne signifie pas que son contenu est définitif ni validé.

## Conventions de rédaction

Pour garantir la traçabilité des choix tout au long du projet, les documents utilisent les marqueurs suivants :

- **`[FAIT CONNU]`** : Élément issu directement du cahier des charges (*Projets GL 2026 V2*), du contexte fourni ou de l'état observé du dépôt.
- **`[HYPOTHÈSE]`** : Hypothèse de travail formulée à ce stade, nécessitant confirmation technique ou fonctionnelle.
- **`[À VALIDER]`** : Décision métier, technique ou organisationnelle encore ouverte, soumise à validation de l'équipe ou de l'encadrement.

## Index des documents

### Cadrage & Exigences
- [PROJECT_CHARTER.md](./PROJECT_CHARTER.md) — Charte du projet (contexte, vision, objectifs, parties prenantes, périmètre, contraintes, hypothèses, risques).
- [REQUIREMENTS.md](./REQUIREMENTS.md) — Gestion des exigences fonctionnelles (MVP) et non fonctionnelles.
- [BUSINESS_RULES.md](./BUSINESS_RULES.md) — Règles métier détaillées (simplification des dettes, arithmétique exacte, conversion de devises, règlements).
- [USE_CASES.md](./USE_CASES.md) — Cas d'utilisation et acteurs du système.

### Modélisation & Architecture
- [uml/README.md](./uml/README.md) — Index des 6 diagrammes UML attendus (à construire et valider séparément).
- [ARCHITECTURE.md](./ARCHITECTURE.md) — Architecture logicielle, intégration externe, sécurité et performance.
- [ADR.md](./ADR.md) — Journal des décisions d'architecture (*Architecture Decision Records*).
- [DATABASE_DESIGN.md](./DATABASE_DESIGN.md) — Conception de la base de données PostgreSQL, types financiers, indexation et stratégie de seeding.


### Qualité, Déploiement & Gestion de Projet
- [TESTING_STRATEGY.md](./TESTING_STRATEGY.md) — Stratégie de tests (unitaires, intégration, robustesse, CI).
- [DEPLOYMENT.md](./DEPLOYMENT.md) — Guide de déploiement sur plateformes gratuites sans carte bancaire.
- [PROJECT_MANAGEMENT.md](./PROJECT_MANAGEMENT.md) — Organisation Agile (2 sprints de 2 semaines), workflow GitHub et jalons.
- [SPRINT_1.md](./SPRINT_1.md) — Modèle de rapport du Sprint 1 (Semaines 1–2).
- [SPRINT_2.md](./SPRINT_2.md) — Modèle de rapport du Sprint 2 (Semaines 3–4).
