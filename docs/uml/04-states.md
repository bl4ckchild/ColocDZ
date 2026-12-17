# Diagramme d'états-transitions : règlement

```mermaid
stateDiagram-v2
    [*] --> PENDING : déclarer [acteur = débiteur, montant = transaction du plan, aucun PENDING]
    PENDING --> CONFIRMED : confirmer [acteur = créancier]
    PENDING --> REJECTED : rejeter [acteur = créancier]
    PENDING --> CANCELLED : annuler [acteur = débiteur]
    CONFIRMED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
    note right of CONFIRMED
        Seul état pris en compte dans les soldes.
        Les états finaux n'acceptent aucune transition.
    end note
```
