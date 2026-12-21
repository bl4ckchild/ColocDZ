"""Calculs financiers purs de ColocDZ (RM-01, RM-02, RM-04).

Ce module ne touche ni la base de données ni le réseau : il reçoit des valeurs,
retourne des valeurs, et ne lève que des `ValueError` métier. Tous les montants
sont des `Decimal` en DZD, arrondis au centime. `float` est refusé partout.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


class InvalidAmountError(ValueError):
    """Montant, taux ou part invalide (règle RM-02)."""


@dataclass(frozen=True)
class Transfer:
    """Un virement proposé : `debtor_id` paie `amount` à `creditor_id`."""

    debtor_id: int
    creditor_id: int
    amount: Decimal


@dataclass(frozen=True)
class ExpenseRecord:
    """Une dépense réduite à ce qui compte pour les soldes."""

    payer_id: int
    amount_dzd: Decimal
    shares: Mapping[int, Decimal]


@dataclass(frozen=True)
class SettlementRecord:
    """Un règlement. Seul le statut CONFIRMED modifie les soldes."""

    debtor_id: int
    creditor_id: int
    amount_dzd: Decimal
    confirmed: bool


def _to_cents(amount: Decimal) -> int:
    """Decimal au centime exact -> entier. Refuse float et sous-centimes."""
    if not isinstance(amount, Decimal):
        raise InvalidAmountError(f"Decimal attendu, reçu {type(amount).__name__}")
    cents = amount * 100
    if cents != cents.to_integral_value():
        raise InvalidAmountError(f"{amount} n'est pas un multiple de 0,01")
    return int(cents)


def _from_cents(cents: int) -> Decimal:
    return (Decimal(cents) / 100).quantize(CENT)


def convert_to_dzd(amount: Decimal, rate: Decimal) -> Decimal:
    """Convertit un montant en DZD, arrondi au centime `ROUND_HALF_UP` (P-03)."""
    if not isinstance(amount, Decimal) or not isinstance(rate, Decimal):
        raise InvalidAmountError("amount et rate doivent être des Decimal")
    if amount <= 0 or rate <= 0:
        raise InvalidAmountError("Le montant et le taux doivent être > 0")
    return (amount * rate).quantize(CENT, rounding=ROUND_HALF_UP)


def split_equally(
    amount_dzd: Decimal, participant_ids: Iterable[int]
) -> dict[int, Decimal]:
    """Répartition égale au centime. Le reliquat va un centime par un centime
    aux participants dans l'ordre croissant des identifiants (RM-02).

    Refus si un participant recevrait moins de 0,01 DZD (P-05).
    """
    ids = sorted(set(participant_ids))
    if not ids:
        raise InvalidAmountError("Au moins un participant est requis")
    total = _to_cents(amount_dzd)
    if total <= 0:
        raise InvalidAmountError("Le montant doit être > 0")
    base, remainder = divmod(total, len(ids))
    if base < 1:
        raise InvalidAmountError(
            "Répartition impossible : moins de 0,01 DZD par participant"
        )
    return {
        member_id: _from_cents(base + (1 if index < remainder else 0))
        for index, member_id in enumerate(ids)
    }


def validate_custom_shares(
    amount_dzd: Decimal, shares: Mapping[int, Decimal]
) -> dict[int, Decimal]:
    """Valide des parts saisies à la main : chacune > 0, somme exacte (RM-02)."""
    if not shares:
        raise InvalidAmountError("Au moins une part est requise")
    total = _to_cents(amount_dzd)
    if total <= 0:
        raise InvalidAmountError("Le montant doit être > 0")
    cents = {member_id: _to_cents(share) for member_id, share in shares.items()}
    if any(value <= 0 for value in cents.values()):
        raise InvalidAmountError("Chaque part doit être strictement positive")
    if sum(cents.values()) != total:
        raise InvalidAmountError(
            "La somme des parts doit égaler exactement le montant de la dépense"
        )
    return {member_id: _from_cents(value) for member_id, value in sorted(cents.items())}


def compute_balances(
    member_ids: Iterable[int],
    expenses: Sequence[ExpenseRecord],
    settlements: Sequence[SettlementRecord] = (),
) -> dict[int, Decimal]:
    """Soldes finaux (RM-04). Positif : doit recevoir. Négatif : doit payer.

    solde = total payé − total des parts + règlements confirmés émis
            − règlements confirmés reçus
    Les règlements non confirmés sont ignorés. La somme des soldes vaut 0.
    """
    balances = {member_id: 0 for member_id in member_ids}

    def add(member_id: int, cents: int) -> None:
        if member_id not in balances:
            raise InvalidAmountError(f"Membre inconnu : {member_id}")
        balances[member_id] += cents

    for expense in expenses:
        paid = _to_cents(expense.amount_dzd)
        shares = {m: _to_cents(s) for m, s in expense.shares.items()}
        if sum(shares.values()) != paid:
            raise InvalidAmountError("Parts incohérentes avec le montant de la dépense")
        add(expense.payer_id, paid)
        for member_id, share in shares.items():
            add(member_id, -share)

    for settlement in settlements:
        if not settlement.confirmed:
            continue
        cents = _to_cents(settlement.amount_dzd)
        add(settlement.debtor_id, cents)
        add(settlement.creditor_id, -cents)

    return {
        member_id: _from_cents(value) for member_id, value in sorted(balances.items())
    }


def simplify_debts(balances: Mapping[int, Decimal]) -> list[Transfer]:
    """Plan de remboursement glouton et déterministe (RM-01, ADR-001).

    À chaque tour, le plus gros créditeur reçoit du plus gros débiteur le
    maximum possible. Égalités départagées par identifiant croissant.
    Réduit le nombre de virements, sans garantir le minimum global.
    """
    remaining = {m: _to_cents(b) for m, b in balances.items() if _to_cents(b) != 0}
    if sum(remaining.values()) != 0:
        raise InvalidAmountError("La somme des soldes doit être nulle")

    plan: list[Transfer] = []
    while remaining:
        creditor = min(
            (m for m, v in remaining.items() if v > 0), key=lambda m: (-remaining[m], m)
        )
        debtor = min(
            (m for m, v in remaining.items() if v < 0), key=lambda m: (remaining[m], m)
        )
        amount = min(remaining[creditor], -remaining[debtor])
        plan.append(Transfer(debtor, creditor, _from_cents(amount)))
        remaining[creditor] -= amount
        remaining[debtor] += amount
        remaining = {m: v for m, v in remaining.items() if v != 0}
    return plan
