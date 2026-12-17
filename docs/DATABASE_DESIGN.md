# Conception de la base de données

PostgreSQL (Neon), SQLAlchemy, migrations Alembic. Schéma de référence : voir la dernière section. En développement, seules les migrations Alembic créent les tables.

## Tables

| Table | Clé | Rôle |
| --- | --- | --- |
| `users` | `id` | Compte, `username` unique, mot de passe haché Argon2 |
| `groups` | `id` | Groupe et son administrateur (`admin_id`) |
| `memberships` | `(group_id, user_id)` | Appartenance, `left_at` si le membre est parti |
| `expenses` | `id` | Montant d'origine, devise, taux, date du taux, montant DZD |
| `expense_shares` | `(expense_id, user_id)` | Part en DZD de chaque participant |
| `settlements` | `id` | Remboursement et son statut |
| `exchange_rates` | `(base, quote, requested_date)` | Cache des taux |

Les soldes et le plan de remboursement sont calculés à la demande et jamais stockés.

## Choix

- Montants : `NUMERIC(12,2)`. Taux : `NUMERIC(18,8)`.
- Le cache a pour clé la date **demandée** ; `rate_date` garde la date du taux réellement fourni (les deux peuvent différer).
- Le gel des dépenses se déduit de l'existence d'un règlement `CONFIRMED` : aucune colonne supplémentaire.
- Statuts et devises : `VARCHAR` avec `CHECK`, plus simples à migrer qu'un `ENUM` natif.

## Intégrité et concurrence

- La base impose : montants positifs, cohérence devise/taux, débiteur différent du créancier.
- Index unique partiel `uq_one_pending_per_group` : un seul règlement `PENDING` par groupe.
- Le service impose : somme des parts égale au montant, membres actifs, gel.
- Test sur PostgreSQL 16 : sans verrou, une dépense a été acceptée pendant la déclaration d'un règlement ; avec `FOR UPDATE` sur le groupe, elle a été refusée.

## Index et N+1

Index sur les clés étrangères et sur `(group_id, expense_date)`, `(group_id, status)`. Listes de dépenses chargées avec `selectinload(Expense.shares)`.

## Données de démonstration (`seed.py`)

Exigé par le cahier (§3.2). Le script peuple la base en une commande et peut être relancé sans créer de doublons :
- 3 à 4 comptes de démonstration, mots de passe hachés, identifiants indiqués dans le README ;
- 2 groupes, avec des dépenses en DZD, EUR et USD, à parts égales et personnalisées ;
- des taux en cache, pour fonctionner sans appel réseau ;
- un groupe avec un règlement `CONFIRMED`, un autre avec un `PENDING`.

## Schéma SQL de référence

```sql
CREATE TABLE users (
  id            SERIAL PRIMARY KEY,
  username      VARCHAR(30)  NOT NULL UNIQUE CHECK (username ~ '^[a-z0-9_]{3,30}$'),
  password_hash VARCHAR(255) NOT NULL,
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE TABLE groups (
  id         SERIAL PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  admin_id   INT NOT NULL REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE memberships (
  group_id  INT NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
  user_id   INT NOT NULL REFERENCES users(id),
  joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  left_at   TIMESTAMPTZ,
  PRIMARY KEY (group_id, user_id)
);
CREATE TABLE expenses (
  id              SERIAL PRIMARY KEY,
  group_id        INT NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
  payer_id        INT NOT NULL REFERENCES users(id),
  created_by_id   INT NOT NULL REFERENCES users(id),
  description     VARCHAR(200) NOT NULL,
  amount_original NUMERIC(12,2) NOT NULL CHECK (amount_original > 0),
  currency        VARCHAR(3) NOT NULL CHECK (currency IN ('DZD','EUR','USD')),
  exchange_rate   NUMERIC(18,8) CHECK (exchange_rate > 0),
  rate_date       DATE,
  amount_dzd      NUMERIC(12,2) NOT NULL CHECK (amount_dzd > 0),
  expense_date    DATE NOT NULL,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK ((currency = 'DZD' AND exchange_rate IS NULL AND rate_date IS NULL AND amount_dzd = amount_original)
      OR (currency <> 'DZD' AND exchange_rate IS NOT NULL AND rate_date IS NOT NULL))
);
CREATE TABLE expense_shares (
  expense_id INT NOT NULL REFERENCES expenses(id) ON DELETE CASCADE,
  user_id    INT NOT NULL REFERENCES users(id),
  amount_dzd NUMERIC(12,2) NOT NULL CHECK (amount_dzd > 0),
  PRIMARY KEY (expense_id, user_id)
);
CREATE TABLE settlements (
  id          SERIAL PRIMARY KEY,
  group_id    INT NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
  debtor_id   INT NOT NULL REFERENCES users(id),
  creditor_id INT NOT NULL REFERENCES users(id),
  amount_dzd  NUMERIC(12,2) NOT NULL CHECK (amount_dzd > 0),
  status      VARCHAR(9) NOT NULL DEFAULT 'PENDING'
              CHECK (status IN ('PENDING','CONFIRMED','REJECTED','CANCELLED')),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  resolved_at TIMESTAMPTZ,
  CHECK (debtor_id <> creditor_id)
);
CREATE TABLE exchange_rates (
  base_currency  VARCHAR(3) NOT NULL,
  quote_currency VARCHAR(3) NOT NULL,
  requested_date DATE NOT NULL,
  rate_date      DATE NOT NULL,
  rate           NUMERIC(18,8) NOT NULL CHECK (rate > 0),
  fetched_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (base_currency, quote_currency, requested_date)
);

CREATE UNIQUE INDEX uq_one_pending_per_group ON settlements (group_id) WHERE status = 'PENDING';
CREATE INDEX ix_groups_admin           ON groups (admin_id);
CREATE INDEX ix_memberships_user       ON memberships (user_id);
CREATE INDEX ix_expenses_group_date    ON expenses (group_id, expense_date);
CREATE INDEX ix_expenses_payer         ON expenses (payer_id);
CREATE INDEX ix_expenses_creator       ON expenses (created_by_id);
CREATE INDEX ix_shares_user            ON expense_shares (user_id);
CREATE INDEX ix_settlements_group_stat ON settlements (group_id, status);
CREATE INDEX ix_settlements_debtor     ON settlements (debtor_id);
CREATE INDEX ix_settlements_creditor   ON settlements (creditor_id);
```
