# Cas d'utilisation

Diagramme : [uml/01-use-case.svg](./uml/01-use-case.svg). Règles : [BUSINESS_RULES.md](./BUSINESS_RULES.md).

**Acteurs** : Visiteur, Membre, Administrateur (créateur du groupe), Débiteur, Créancier, Frankfurter API.

| ID | Cas | Acteur | Règles |
| --- | --- | --- | --- |
| UC-01 | S'inscrire, se connecter | Visiteur | P-01 |
| UC-02 | Créer un groupe | Membre | §7 |
| UC-03 | Ajouter un membre par `username` | Administrateur | §7 |
| UC-04 | Ajouter une dépense | Membre | RM-02, RM-03 |
| UC-05 | Consulter les dépenses | Membre | |
| UC-06 | Modifier, supprimer une dépense | Auteur, Administrateur | §7, P-09 |
| UC-07 | Consulter soldes et plan | Membre | RM-01, RM-04 |
| UC-08 | Déclarer, annuler un règlement | Débiteur | §6 |
| UC-09 | Confirmer, rejeter un règlement | Créancier | §6 |
| UC-10 | Quitter un groupe | Membre ordinaire | §7, P-08 |
| UC-11 | Supprimer un groupe | Administrateur | §7 |

### UC-04 : Ajouter une dépense
- **Préconditions** : membre actif, aucun règlement `PENDING`.
- **Nominal** : saisie, conversion si devise étrangère, répartition, enregistrement.
- **Erreurs** : non-membre (403), verrou (409), parts incohérentes (422), taux indisponible (503).
- **Postcondition** : dépense et parts enregistrées ensemble.

### UC-08 : Déclarer un règlement
- **Préconditions** : acteur débiteur d'une transaction du plan, aucun autre `PENDING`.
- **Nominal** : choix de la transaction, création en `PENDING`, verrou des dépenses.
- **Erreurs** : montant différent du plan (422), `PENDING` existant (409).

### UC-09 : Confirmer ou rejeter
- **Préconditions** : acteur créancier, statut `PENDING`.
- **Nominal** : confirmation (soldes mis à jour, gel des dépenses) ou rejet (soldes inchangés).
- **Erreurs** : autre acteur (403), statut déjà final (409).
