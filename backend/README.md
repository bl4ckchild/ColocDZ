# Backend ColocDZ

API FastAPI. Architecture en couches : `app/api` (routes), `app/services` (logique métier), `app/models` (accès aux données).

## Lancer en local

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Base de données (PostgreSQL)

Créer deux bases locales : `colocdz` (développement) et `colocdz_test` (tests, le nom doit finir par `_test`).

```bash
createdb colocdz
createdb colocdz_test
```

Dans `.env`, renseigner `DATABASE_URL` et `TEST_DATABASE_URL` (voir `.env.example`), puis :

```bash
alembic upgrade head   # crée les 7 tables
alembic check          # doit afficher : No new upgrade operations detected
```

Après une modification d'un modèle : `alembic revision --autogenerate -m "description"`, relire le fichier généré, puis `alembic upgrade head`.

Les tests de base de données sont ignorés si `TEST_DATABASE_URL` est absent. Le schéma de cette base est effacé à chaque session de tests : ne jamais pointer vers `colocdz`.

## Routes

- Santé : http://localhost:8000/health
- Documentation OpenAPI : http://localhost:8000/docs

## Authentification (S1-4)

| Route | Entrée | Succès | Erreurs |
| --- | --- | --- | --- |
| `POST /auth/register` | JSON `username`, `password` | 201 utilisateur (sans mot de passe) | 409 username pris, 422 format invalide |
| `POST /auth/login` | formulaire `username`, `password` | 200 `access_token`, `token_type` | 401 |
| `GET /auth/me` | `Authorization: Bearer <JWT>` | 200 utilisateur courant | 401 |

- Mots de passe hachés avec Argon2 ; JWT HS256 valable 30 minutes, sans refresh token (ADR-003).
- `JWT_SECRET` doit être défini en production (voir `.env.example`). Sans lui, une clé aléatoire est générée au démarrage et les tokens deviennent invalides à chaque redémarrage.
- Pour protéger une nouvelle route : ajouter le paramètre `current_user: CurrentUser` (importé de `app.api.deps`). Il renvoie 401 si le token est absent, invalide ou expiré.
- Dans `/docs`, le bouton « Authorize » permet de se connecter pour tester les routes protégées.

## Groupes et membres (S1-5)

Toutes ces routes exigent `Authorization: Bearer <JWT>` (401 sinon).

| Route | Entrée | Succès | Erreurs |
| --- | --- | --- | --- |
| `POST /groups` | JSON `name` (1 à 100 caractères) | 201 groupe et membres | 422 |
| `GET /groups` | | 200 groupes où l'utilisateur est membre actif | |
| `GET /groups/{id}` | | 200 groupe et membres actifs | 403 non-membre, 404 |
| `POST /groups/{id}/members` | JSON `username` exact | 201 membre ajouté | 403 non-membre ou non-administrateur, 404 groupe ou utilisateur, 409 déjà membre, 422 |

- Le créateur devient administrateur et premier membre (§7). Seul l'administrateur ajoute un membre.
- Un ancien membre rajouté voit son `left_at` remis à vide (P-08). L'ajout verrouille la ligne du groupe (P-10).
- Pour contrôler l'accès à une ressource d'un groupe (dépenses, soldes, règlements) : `group_service.get_group_for_member(db, group_id, user)` lève `GroupNotFound` (404) ou `NotGroupMember` (403).

## Soldes et plan de remboursement (S2-1)

Ces routes exigent `Authorization: Bearer <JWT>` (401 sinon).

| Route | Succès | Erreurs |
| --- | --- | --- |
| `GET /groups/{id}/balances` | 200 solde de chaque membre actif, somme nulle | 403 non-membre, 404 |
| `GET /groups/{id}/settlement-plan` | 200 virements proposés, liste vide si tout est réglé | 403 non-membre, 404 |

- Calcul à la demande, rien n'est stocké. Seuls les règlements `CONFIRMED` comptent (RM-04).
- Pour vérifier un solde avant une écriture (règlement, départ, suppression du groupe) : verrouiller le groupe (P-10), puis appeler `balance_service.compute_group_balances(db, group_id)`.

## Quitter et supprimer un groupe (S2-2)

Ces routes exigent `Authorization: Bearer <JWT>` (401 sinon).

| Route | Succès | Erreurs |
| --- | --- | --- |
| `DELETE /groups/{id}/members/me` | 204 | 403 non-membre ou administrateur, 404, 409 solde non nul ou règlement `PENDING` du membre |
| `DELETE /groups/{id}` | 204 | 403 non-membre ou non-administrateur, 404, 409 un solde non nul ou un règlement `PENDING` dans le groupe |

- Un départ renseigne `left_at` : les dépenses et l'historique du membre sont conservés (P-08).
- La suppression est définitive et efface toutes les données du groupe (`ON DELETE CASCADE`).
- Les deux opérations verrouillent la ligne du groupe avant leurs vérifications (P-10).

## Qualité

```bash
black . --check
ruff check .
pytest
```
