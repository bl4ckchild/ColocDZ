# Journal des décisions d'architecture

## ADR-001 : Modélisation financière et concurrence
**Statut** : accepté.

**Contexte** : précision exacte, réduction des virements, soldes stables pendant un remboursement.

| Question | Alternative | Retenu | Raison |
| --- | --- | --- | --- |
| Montants | Centimes en `BIGINT` | `NUMERIC(12,2)` + `Decimal` | Lisible, exact, pas de conversion |
| Simplification | Minimum exact par sous-ensembles (coût exponentiel) | Glouton | Simple, au plus n-1 virements |
| Concurrence | Isolation `SERIALIZABLE` avec reprise | `SELECT ... FOR UPDATE` sur le groupe | Une ligne à verrouiller, pas de boucle de reprise |
| Un seul `PENDING` | Vérification applicative seule | Index unique partiel | Garanti par la base |

**Conséquences** : le glouton ne garantit pas le minimum (soldes +600, +400, -400, -300, -300 : 4 virements au lieu de 3). Les écritures d'un même groupe sont sérialisées, sans effet notable à cette échelle.

## ADR-002 : Frankfurter, cache et performance
**Statut** : accepté, paires DZD à tester.

**Alternatives** : appel à chaque saisie ; cache mémoire (perdu à chaque mise en veille de Render) ; cache en base.

**Décision** : cache PostgreSQL par paire et date demandée, client `httpx` avec délai de 10 s. Sans taux disponible, réponse `503` et aucune écriture. Index sur les clés étrangères, `selectinload` pour les parts.

**Conséquences** : un taux mis en cache est définitif pour la date demandée.

## ADR-003 : Sécurité et hébergement gratuit
**Statut** : accepté.

| Question | Alternative | Retenu |
| --- | --- | --- |
| Hachage | bcrypt | Argon2 |
| Session | Access + refresh token | Access token de 30 min |
| Stockage du token | `localStorage`, cookie `HttpOnly` | `sessionStorage` |
| Base | Supabase | Neon |
| Frontend | Cloudflare Pages, Firebase | Vercel |

**Autorisation** : chaque route de groupe vérifie l'appartenance active ; les actions d'administrateur et de règlement vérifient l'identité de l'acteur.

**Conséquences** : un script injecté (XSS) pourrait lire le token ; le risque est limité par sa durée et l'échappement de React. Le cookie `HttpOnly` serait plus sûr mais impose une protection CSRF entre deux domaines. Reconnexion après 30 min. Réveil de Render géré par `/health` et un message d'attente.
