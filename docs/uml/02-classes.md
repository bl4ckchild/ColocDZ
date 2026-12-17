# Diagramme de classes

```mermaid
classDiagram
    class User {
        +int id
        +str username
        +str password_hash
        +datetime created_at
    }
    class Group {
        +int id
        +str name
        +int admin_id
        +datetime created_at
    }
    class Membership {
        +int group_id
        +int user_id
        +datetime joined_at
        +datetime left_at
    }
    class Expense {
        +int id
        +int group_id
        +int payer_id
        +int created_by_id
        +str description
        +Decimal amount_original
        +Currency currency
        +Decimal exchange_rate
        +date rate_date
        +Decimal amount_dzd
        +date expense_date
    }
    class ExpenseShare {
        +int expense_id
        +int user_id
        +Decimal amount_dzd
    }
    class Settlement {
        +int id
        +int group_id
        +int debtor_id
        +int creditor_id
        +Decimal amount_dzd
        +SettlementStatus status
        +datetime created_at
        +datetime resolved_at
        +confirm(actor_id)
        +reject(actor_id)
        +cancel(actor_id)
    }
    class ExchangeRate {
        +Currency base
        +Currency quote
        +Decimal rate
        +date requested_date
        +date rate_date
        +datetime fetched_at
    }
    class Currency {
        <<enumeration>>
        DZD
        EUR
        USD
    }
    class SettlementStatus {
        <<enumeration>>
        PENDING
        CONFIRMED
        REJECTED
        CANCELLED
    }
    User "1" --> "0..*" Group : administre
    User "1" --> "0..*" Membership
    Group "1" *-- "1..*" Membership
    Group "1" *-- "0..*" Expense
    Group "1" *-- "0..*" Settlement
    User "1" --> "0..*" Expense : paie
    User "1" --> "0..*" Expense : saisit
    Expense "1" *-- "1..*" ExpenseShare
    User "1" --> "0..*" ExpenseShare : doit
    User "1" --> "0..*" Settlement : débiteur
    User "1" --> "0..*" Settlement : créancier
    Expense ..> Currency
    ExchangeRate ..> Currency
    Settlement ..> SettlementStatus
```
