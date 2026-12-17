# Diagramme de séquence : ajout d'une dépense en devise

```mermaid
sequenceDiagram
    autonumber
    actor U as Membre
    participant FE as Frontend React
    participant R as Route FastAPI
    participant S as ExpenseService
    participant DB as PostgreSQL
    participant F as Frankfurter API
    U->>FE: Saisit une dépense en EUR ou USD
    FE->>R: POST /groups/{id}/expenses (JWT)
    alt JWT absent, invalide ou expiré
        R-->>FE: 401
    else Données invalides (Pydantic)
        R-->>FE: 422
    else Requête authentifiée et bien formée
        R->>S: create_expense(user, group_id, data)
        S->>DB: Vérifier l'appartenance active au groupe
        DB-->>S: Résultat
        alt Utilisateur non membre
            S-->>R: AccessDenied
            R-->>FE: 403
        else Utilisateur membre
            S->>DB: Chercher le taux en cache (devise, date)
            DB-->>S: Taux ou rien
            opt Aucun taux valide en cache
                S->>F: GET /v2/rate/{devise}/DZD?date= (timeout 10 s)
                alt Réponse 200
                    F-->>S: taux et date
                    S->>DB: Enregistrer le taux
                else Erreur ou timeout
                    F--xS: échec
                end
            end
            alt Aucun taux disponible
                S-->>R: RateUnavailable
                R-->>FE: 503
                FE-->>U: Message d'erreur, saisie conservée
            else Taux disponible
                S->>S: Convertir (Decimal) et répartir
                alt Parts ou participants invalides
                    S-->>R: InvalidShares
                    R-->>FE: 422
                else Parts valides
                    S->>DB: BEGIN, SELECT groupe FOR UPDATE
                    S->>DB: Revérifier les membres actifs (auteur, payeur, participants)
                    S->>DB: Chercher un règlement PENDING
                    DB-->>S: Résultats
                    alt Un membre est parti entre-temps
                        S->>DB: ROLLBACK
                        S-->>R: MembershipChanged
                        R-->>FE: 409
                    else Règlement PENDING
                        S->>DB: ROLLBACK
                        S-->>R: GroupLocked
                        R-->>FE: 409
                    else Aucun
                        S->>DB: INSERT Expense et ExpenseShare, COMMIT
                        S-->>R: Dépense créée
                        R-->>FE: 201
                    end
                    FE-->>U: Résultat affiché
                end
            end
        end
    end
```
