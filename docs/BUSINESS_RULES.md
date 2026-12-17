# Règles Métier — ColocDZ

> **Statut** : Règles métier MVP arrêtées pour la conception (en attente de revue finale avant modélisation UML et implémentation).

## Conventions de traçabilité

- **`[FAIT CONNU]`** : Contrainte ou exigence explicitement imposée par le cahier des charges (*PROJETS GL 2025/2026* — Projet 3 : ColocDZ).
- **`[HYPOTHÈSE]`** : Hypothèse technique restant à confirmer par un test opérationnel (sans bloquer la conception métier).
- **Choix de conception MVP** : Décision métier arrêtée par l'équipe pour le périmètre MVP (non imposée dans le détail par le cahier des charges).

---

## 1. Principe directeur

ColocDZ est développé dans le cadre d'un projet universitaire de **quatre semaines**, par une équipe de **trois étudiants**.  
L'objectif est de livrer un **MVP simple, fonctionnel, fiable et sécurisé**.

- **Règle fondamentale** : choisir systématiquement la solution la plus simple qui satisfait les exigences du cahier des charges.
- **Maîtrise du périmètre** : aucun mécanisme complexe non indispensable au MVP ne doit être ajouté à ce stade. Les évolutions envisageables hors MVP sont listées séparément en fin de document et ne constituent pas des fonctionnalités à développer immédiatement.

---

## 2. RM-01 — Simplification des dettes

### Exigence du cahier des charges (`[FAIT CONNU]`)
- Réduire le nombre total de transactions de remboursement (ex. : si A doit 500 DA à B et B doit 500 DA à C, le système propose directement `A --> C : 500 DA`).

### Choix de conception MVP retenus
- **Portée par groupe** : le calcul des dettes est strictement indépendant pour chaque groupe.
- **Algorithme glouton (*Greedy*)** : associer les membres débiteurs aux membres créditeurs selon une approche gloutonne afin de réduire le nombre de transactions de remboursement, sans prétendre garantir le minimum mathématique global.
- **Déterminisme** : pour un même jeu de soldes, le système doit produire systématiquement le même plan de remboursement. Les égalités sont départagées selon un **ordre stable basé sur les identifiants des membres**.
- **Prise en compte des règlements** :
  - Seuls les règlements au statut **`CONFIRMED`** modifient les soldes finaux et le calcul du plan de remboursement.
  - Les règlements au statut **`PENDING`**, **`REJECTED`** ou **`CANCELLED`** n'affectent pas les soldes.

---

## 3. RM-02 — Arithmétique financière exacte

### Exigences du cahier des charges (`[FAIT CONNU]`)
- Gestion des centimes/dinars sans perte d'arrondi (`Decimal` vs `float`).
- **Invariant obligatoire** : la somme des parts d'une dépense doit toujours égaler exactement le montant payé (exprimé dans la devise de référence du calcul).

### Choix de conception MVP retenus
- **Types exacts** :
  - Utiliser `Decimal` en Python pour tous les calculs financiers.
  - Utiliser `NUMERIC(12, 2)` dans PostgreSQL pour tous les montants exprimés en DZD.
  - Interdire strictement l'utilisation de `float` dans tout calcul financier.
- **Validité des montants et des parts** :
  - Les montants des dépenses doivent être **strictement positifs** (`> 0`).
  - Les parts personnalisées se font uniquement par **saisie de montants fixes** dans le MVP (pas de saisie en pourcentages).
  - Chaque part attribuée à un membre doit être **strictement supérieure à zéro** (`> 0`).
  - Un membre qui ne participe pas à une dépense ne possède **aucune ligne de répartition** pour cette dépense.
  - Aucune part égale à zéro ou négative n'est autorisée.
  - La somme exacte des parts attribuées sur une dépense doit être égale au montant total de la dépense (en `DZD`).
- **Répartition égale et gestion du reliquat** :
  - Les répartitions égales sont calculées au centime près (`0,01 DZD`).
  - Lorsqu'un montant n'est pas divisible exactement, les centimes supplémentaires (reliquat) sont attribués **un par un selon l'ordre croissant des identifiants des membres** participants.
- **Distinction répartition / soldes cumulés** :
  - La répartition d'une dépense (calcul et arrondi au centime des parts individuelles) est une opération distincte du calcul des soldes cumulés du groupe (`RM-04`), qui agrège ensuite des valeurs déjà exactes en `Decimal`.

#### Exemple de répartition égale avec reliquat
Une dépense de **100,00 DZD** répartie équitablement entre trois membres A, B et C (avec `id(A) < id(B) < id(C)`) donne :
- Membre A : `33,34 DZD`
- Membre B : `33,33 DZD`
- Membre C : `33,33 DZD`

Total vérifié : `33,34 + 33,33 + 33,33 = 100,00 DZD`.

---

## 4. RM-03 — Conversion de devises et cache

### Exigences du cahier des charges (`[FAIT CONNU]`)
- Appel à l'API gratuite **Frankfurter API** (`api.frankfurter.dev/v2`, sans clé ni carte bancaire) pour convertir une dépense saisie en `EUR` ou `USD` vers le `DZD` au taux du jour, avec mise en cache en base de données pour éviter les appels répétés.

### Choix de conception MVP retenus
- **Devises acceptées** : `DZD`, `EUR` et `USD`.
- **Devise de référence** : le **`DZD`** est l'unique devise de référence pour le calcul des soldes et du plan de remboursement.
- **Date du taux appliqué** : la conversion d'une dépense saisie en `EUR` ou `USD` utilise le taux correspondant à la **date de la dépense**, en retenant le dernier taux disponible à cette date.
- **Traçabilité persistée** : pour chaque dépense en devise étrangère, le système conserve :
  - le montant initial ;
  - la devise d'origine (`EUR` ou `USD`) ;
  - le montant converti en `DZD` ;
  - le taux de change appliqué ;
  - la date du taux utilisé.
- **Mise en cache en base** : les taux de change récupérés sont mis en cache dans PostgreSQL par paire de devises et par date afin d'éviter des appels HTTP répétés pour une même paire et une même date.
- **Gestion d'indisponibilité** : si l'API Frankfurter est indisponible (erreur ou timeout) et qu'aucun taux valide n'est présent en cache pour la paire et la date demandées, le système **empêche temporairement l'enregistrement** de la dépense en devise étrangère et affiche un message d'erreur explicite.
- **Immutabilité des conversions passées** : une dépense déjà enregistrée n'est jamais recalculée automatiquement suite à une évolution ultérieure du taux de change.

> **Vérification technique préalable (`[HYPOTHÈSE]`)** : La disponibilité effective et le comportement des paires `EUR/DZD` et `USD/DZD` sur `api.frankfurter.dev/v2` (format de réponse, dates historiques et comportement réseau) doivent être vérifiés avant l'implémentation. À ce stade, ces deux paires n'ont pas encore été testées : il s'agit d'une vérification technique préalable et non d'une règle métier définitivement acquise.

---

## 5. RM-04 — Calcul des soldes individuels

### Convention retenue (Choix de conception MVP)
Tous les calculs sont effectués en **`DZD`** à l'aide du type **`Decimal`**.

Deux notions distinctes sont utilisées :

- **Solde issu des dépenses** :  
  `Solde issu des dépenses = Total payé par le membre − Total de ses parts attribuées`
- **Solde final après règlements confirmés** :  
  `Solde final = Solde issu des dépenses + Règlements confirmés émis − Règlements confirmés reçus`

Seuls les règlements au statut **`CONFIRMED`** modifient les soldes finaux.

### Interprétation du solde
- **Solde positif (`> 0`)** : le membre doit **recevoir** de l'argent (créditeur).
- **Solde négatif (`< 0`)** : le membre doit **payer** de l'argent (débiteur).
- **Solde nul (`= 0`)** : le membre n'a aucune dette nette.

### Invariant obligatoire
La somme des soldes finaux de tous les membres d'un groupe doit **toujours être égale à zéro** (`0,00 DZD`).

---

## 6. Cycle de vie d'un règlement

### Exigence du cahier des charges (`[FAIT CONNU]`)
- Le cycle de vie d'un règlement (*Settlement*) doit être modélisé par un diagramme d'États-Transitions UML.

### Statuts des règlements et impact sur les soldes (Choix de conception MVP)

| Statut | Signification | Impact sur les soldes |
| --- | --- | --- |
| **`PENDING`** | Règlement déclaré, en attente de confirmation | Aucun |
| **`CONFIRMED`** | Réception confirmée par le créancier | Oui |
| **`REJECTED`** | Règlement refusé par le créancier | Aucun |
| **`CANCELLED`** | Règlement annulé par le débiteur avant confirmation | Aucun |

### Montant et règles de déclaration
- Le montant d'un règlement déclaré doit **correspondre exactement au montant d'une transaction proposée dans le plan de remboursement actuel** (calculé selon `RM-01` à partir des soldes finaux).
- Les **règlements partiels ne sont pas pris en charge** dans le MVP : un débiteur ne peut déclarer ni un montant inférieur ni un montant supérieur à celui proposé pour la transaction concernée.
- Le montant doit être **strictement positif** (`> 0`) et exprimé en **`DZD`**.

### Permissions, verrouillage `PENDING` et règles de transition
- **Unicité du règlement en attente** : un seul règlement au statut **`PENDING`** est autorisé par groupe à un instant donné.
- **Déclaration (`PENDING`)** : le **débiteur** déclare le règlement (création à l'état `PENDING`).
- **Verrou temporaire pendant un règlement `PENDING`** :
  - Tant qu'un règlement est `PENDING` dans le groupe, **aucune opération susceptible de modifier les soldes du groupe n'est autorisée** : création d'une dépense, modification d'une dépense ou suppression d'une dépense.
  - Les autres membres peuvent toujours **consulter** les informations du groupe pendant ce verrou temporaire.
- **Résolution du règlement et levée du verrou** :
  - Le **créancier** peut confirmer (`PENDING` → `CONFIRMED`) ou refuser (`PENDING` → `REJECTED`) le règlement.
  - Le **débiteur** peut annuler un règlement encore en attente (`PENDING` → `CANCELLED`).
  - Dès que le règlement passe à `CONFIRMED`, `REJECTED` ou `CANCELLED`, le verrou temporaire est levé :
    - S'il est **`CONFIRMED`**, seule cette confirmation met à jour les soldes finaux, et la règle de **gel définitif des modifications et suppressions des dépenses** s'applique à l'ensemble du groupe (aucune dépense du groupe ne peut désormais être modifiée ou supprimée ; la création de nouvelles dépenses redevient autorisée).
    - S'il est **`REJECTED`** ou **`CANCELLED`**, les opérations sur les dépenses peuvent reprendre selon les règles habituelles du groupe (modification et suppression autorisées uniquement si aucun autre règlement n'a déjà été confirmé précédemment dans le groupe).
- **Immutabilité** : un règlement confirmé (`CONFIRMED`) ne peut être ni modifié ni supprimé directement.
- Aucun mécanisme supplémentaire de contestation avancée ou d'arbitrage n'est inclus dans le MVP.

---

## 7. Gouvernance des groupes et droits d'accès

### Création et rôles
- Le créateur d'un groupe devient automatiquement son **administrateur**.
- Les autres membres ont le rôle de **membre ordinaire**.
- Aucun système complexe de rôles ou de permissions granulaires n'est prévu dans le MVP.

### Ajout des membres
- Tous les membres d'un groupe doivent posséder un compte ColocDZ identifié par un **`username` unique**.
- L'administrateur ajoute un membre directement depuis l'application en recherchant son **`username` exact**, le sélectionne et l'ajoute au groupe.
- L'utilisateur ajouté devient immédiatement membre du groupe.
- Il n'existe pas de système d'invitation par e-mail ou par lien dans le MVP.

### Gestion des dépenses
- **Création** : tous les membres d'un groupe peuvent ajouter des dépenses, **sauf lorsqu'un règlement est au statut `PENDING` dans le groupe** (la création redevient autorisée dès la levée du verrou temporaire après passage à `CONFIRMED`, `REJECTED` ou `CANCELLED`).
- **Modification et suppression** :
  - Tant qu'aucun règlement n'a été confirmé (`CONFIRMED`) dans un groupe **et qu'aucun règlement n'y est `PENDING`**, l'auteur d'une dépense ou l'administrateur du groupe peut la modifier ou la supprimer.
  - Tant qu'un règlement `PENDING` est en cours dans le groupe, toute modification ou suppression de dépense est temporairement bloquée.
  - Dès qu'un premier règlement est confirmé (`CONFIRMED`) dans le groupe, **aucune dépense de ce groupe ne peut plus être modifiée ou supprimée** (gel définitif appliqué à l'ensemble du groupe, et non à une dépense particulière).
  - La **création de nouvelles dépenses redevient autorisée** après la confirmation, tant qu'aucun nouveau règlement `PENDING` n'est actif.
  - Toute correction nécessaire après une première confirmation doit passer par une nouvelle opération financière cohérente.

### Départ d'un membre et maintien de l'administrateur
- **Administrateur** :
  - L'administrateur ne peut pas quitter un groupe dans le MVP ; il conserve son rôle d'administrateur tant que le groupe existe.
  - Le transfert du rôle d'administrateur à un autre membre est **hors périmètre du MVP**.
- **Membre ordinaire** :
  - Un membre ordinaire ne peut quitter un groupe que si son solde final dans le groupe est **nul** (`0,00 DZD`) et qu'il n'a **aucun règlement en attente** (`PENDING`).
  - Lorsque ce membre quitte le groupe, les dépenses et l'historique qui lui sont associés sont **conservés** pour préserver l'intégrité des calculs passés.

### Suppression d'un groupe
- Seul l'**administrateur** du groupe peut supprimer celui-ci.
- La suppression est autorisée **uniquement lorsque** :
  1. tous les soldes finaux des membres du groupe sont égaux à zéro (`0,00 DZD`) ;
  2. aucun règlement n'est au statut **`PENDING`** dans le groupe.
- Un groupe comportant des dettes non réglées ne peut pas être supprimé.
- La suppression est **définitive** : elle entraîne la suppression des données appartenant exclusivement au groupe (dépenses, parts de dépenses, règlements, appartenances et autres données liées au groupe).
- Aucun mécanisme d'archivage ou de récupération n'est prévu dans le MVP.

---

## 8. Évolutions envisagées hors MVP *(informatif uniquement)*

Pour mémoire, les fonctionnalités suivantes sont explicitement exclues du MVP et ne doivent pas être développées dans le cadre des 4 semaines :
- Parts personnalisées par pourcentages, coefficients ou poids.
- Règlements partiels ou saisies libres hors plan de remboursement proposé.
- Règlements `PENDING` multiples simultanés dans un même groupe.
- Invitations de membres par lien de partage ou par e-mail, ou gestion de membres sans compte.
- Transfert du rôle d'administrateur à un autre membre.
- Archivage ou récupération d'un groupe supprimé.
- Mécanismes avancés de contestation ou d'arbitrage des règlements.

---

## 9. Précisions arrêtées à la conception

| ID | Règle |
| --- | --- |
| P-01 | `username` : 3 à 30 caractères (`a-z`, `0-9`, `_`), unique. Mot de passe : 8 caractères minimum. Pas d'email dans le MVP. |
| P-02 | La date d'une dépense ne peut pas être future. |
| P-03 | Conversion arrondie au centime avec `ROUND_HALF_UP`. |
| P-04 | Les parts personnalisées sont saisies en DZD. Pour une dépense en devise, l'interface affiche d'abord le montant converti. |
| P-05 | Répartition égale impossible (moins de 0,01 DZD par participant) : refus `422`. |
| P-06 | Modification d'une dépense : nouvelle conversion seulement si le montant, la devise ou la date change. |
| P-07 | Payeur et participants doivent être des membres actifs du groupe. |
| P-08 | Départ d'un membre : l'appartenance est conservée avec `left_at`. Un rajout remet `left_at` à vide. |
| P-09 | Une dépense impliquant un membre parti ne peut être ni modifiée ni supprimée (son solde ne serait plus nul). |
| P-10 | Toute écriture qui touche les soldes, les règlements, un départ ou la suppression du groupe verrouille d'abord la ligne du groupe (`SELECT ... FOR UPDATE`). |
| P-11 | Codes HTTP : `409` pour un conflit avec l'état (verrou `PENDING`, gel, solde non nul), `503` si aucun taux n'est disponible. |
