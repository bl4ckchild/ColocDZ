"""Tests unitaires des calculs purs (S1-6). Aucune base de données requise."""

import random
from decimal import Decimal as D

import pytest

from app.services.calculations import (
    ExpenseRecord,
    InvalidAmountError,
    SettlementRecord,
    Transfer,
    compute_balances,
    convert_to_dzd,
    simplify_debts,
    split_equally,
    validate_custom_shares,
)

# --- répartition égale -----------------------------------------------------------


def test_equal_split_gives_leftover_cents_to_lowest_ids():
    shares = split_equally(D("100.00"), [3, 1, 2])
    assert shares == {1: D("33.34"), 2: D("33.33"), 3: D("33.33")}
    assert sum(shares.values()) == D("100.00")


def test_equal_split_exact_division():
    assert split_equally(D("90.00"), [1, 2, 3]) == {
        1: D("30.00"),
        2: D("30.00"),
        3: D("30.00"),
    }


def test_equal_split_three_cents_among_three():
    assert split_equally(D("0.03"), [1, 2, 3]) == {
        1: D("0.01"),
        2: D("0.01"),
        3: D("0.01"),
    }


def test_equal_split_refused_below_one_cent_each():
    with pytest.raises(InvalidAmountError):
        split_equally(D("0.02"), [1, 2, 3])


@pytest.mark.parametrize("amount", [D("0"), D("-5.00"), D("10.005")])
def test_equal_split_rejects_invalid_amounts(amount):
    with pytest.raises(InvalidAmountError):
        split_equally(amount, [1, 2])


def test_equal_split_rejects_float_and_empty():
    with pytest.raises(InvalidAmountError):
        split_equally(10.0, [1, 2])  # type: ignore[arg-type]
    with pytest.raises(InvalidAmountError):
        split_equally(D("10.00"), [])


def test_equal_split_always_sums_to_amount():
    rng = random.Random(7)
    for _ in range(500):
        cents = rng.randint(1, 10_000_000)
        n = rng.randint(1, 12)
        if cents < n:
            continue
        shares = split_equally(D(cents) / 100, range(1, n + 1))
        assert sum(shares.values()) == D(cents) / 100
        assert max(shares.values()) - min(shares.values()) <= D("0.01")


# --- parts personnalisées --------------------------------------------------------


def test_custom_shares_accepted_when_sum_is_exact():
    result = validate_custom_shares(D("100.00"), {2: D("60.00"), 1: D("40.00")})
    assert result == {1: D("40.00"), 2: D("60.00")}


@pytest.mark.parametrize(
    "shares",
    [
        {1: D("50.00"), 2: D("49.99")},  # somme trop petite
        {1: D("50.00"), 2: D("50.01")},  # somme trop grande
        {1: D("100.00"), 2: D("0.00")},  # part nulle
        {1: D("110.00"), 2: D("-10.00")},  # part négative
        {},  # aucune part
    ],
)
def test_custom_shares_rejected(shares):
    with pytest.raises(InvalidAmountError):
        validate_custom_shares(D("100.00"), shares)


# --- conversion ------------------------------------------------------------------


def test_conversion_rounds_half_up():
    assert convert_to_dzd(D("1.00"), D("0.005")) == D("0.01")  # 0.005 -> 0.01
    assert convert_to_dzd(D("10.00"), D("150.12345")) == D("1501.23")
    assert convert_to_dzd(D("10.00"), D("150.12355")) == D("1501.24")


def test_conversion_rejects_bad_inputs():
    with pytest.raises(InvalidAmountError):
        convert_to_dzd(D("10.00"), D("0"))
    with pytest.raises(InvalidAmountError):
        convert_to_dzd(10.0, D("150"))  # type: ignore[arg-type]


# --- soldes ----------------------------------------------------------------------


def test_balances_from_expenses():
    expenses = [
        ExpenseRecord(1, D("90.00"), {1: D("30.00"), 2: D("30.00"), 3: D("30.00")}),
        ExpenseRecord(2, D("30.00"), {1: D("15.00"), 2: D("15.00")}),
    ]
    balances = compute_balances([1, 2, 3], expenses)
    assert balances == {1: D("45.00"), 2: D("-15.00"), 3: D("-30.00")}
    assert sum(balances.values()) == 0


def test_only_confirmed_settlements_change_balances():
    expenses = [ExpenseRecord(1, D("100.00"), {1: D("50.00"), 2: D("50.00")})]
    pending = SettlementRecord(2, 1, D("50.00"), confirmed=False)
    confirmed = SettlementRecord(2, 1, D("50.00"), confirmed=True)
    assert compute_balances([1, 2], expenses, [pending]) == {
        1: D("50.00"),
        2: D("-50.00"),
    }
    assert compute_balances([1, 2], expenses, [confirmed]) == {
        1: D("0.00"),
        2: D("0.00"),
    }


def test_balances_reject_inconsistent_expense_and_unknown_member():
    with pytest.raises(InvalidAmountError):
        compute_balances(
            [1, 2], [ExpenseRecord(1, D("10.00"), {1: D("4.00"), 2: D("5.00")})]
        )
    with pytest.raises(InvalidAmountError):
        compute_balances(
            [1], [ExpenseRecord(1, D("10.00"), {1: D("5.00"), 9: D("5.00")})]
        )


def test_balances_sum_is_always_zero():
    rng = random.Random(11)
    members = [1, 2, 3, 4, 5]
    expenses = []
    for _ in range(100):
        cents = rng.randint(100, 500_000)
        amount = D(cents) / 100
        participants = rng.sample(members, rng.randint(1, 5))
        expenses.append(
            ExpenseRecord(
                rng.choice(members), amount, split_equally(amount, participants)
            )
        )
    assert sum(compute_balances(members, expenses).values()) == D("0.00")


# --- simplification des dettes ---------------------------------------------------


def test_chain_is_collapsed():
    # A doit 500 à B, B doit 500 à C  ->  A paie C directement (exemple du cahier).
    plan = simplify_debts({1: D("-500.00"), 2: D("0.00"), 3: D("500.00")})
    assert plan == [Transfer(1, 3, D("500.00"))]


def test_plan_is_deterministic_and_ignores_input_order():
    balances = {1: D("50.00"), 2: D("50.00"), 3: D("-50.00"), 4: D("-50.00")}
    reordered = dict(reversed(list(balances.items())))
    assert simplify_debts(balances) == simplify_debts(reordered)
    # égalités : plus petit identifiant d'abord
    assert simplify_debts(balances)[0] == Transfer(3, 1, D("50.00"))


def test_plan_settles_everyone_with_positive_amounts():
    rng = random.Random(3)
    for _ in range(300):
        n = rng.randint(2, 10)
        cents = [rng.randint(-50_000, 50_000) for _ in range(n - 1)]
        cents.append(-sum(cents))
        balances = {i + 1: D(c) / 100 for i, c in enumerate(cents)}
        plan = simplify_debts(balances)
        after = dict(balances)
        for t in plan:
            assert t.amount > 0 and t.debtor_id != t.creditor_id
            after[t.debtor_id] += t.amount
            after[t.creditor_id] -= t.amount
        assert all(v == 0 for v in after.values())
        assert len(plan) <= n - 1  # borne du glouton


def test_greedy_is_not_optimal_on_known_counterexample():
    # Documente ADR-001 : le glouton donne 4 virements là où 3 suffiraient.
    balances = {1: D("6.00"), 2: D("4.00"), 3: D("-4.00"), 4: D("-3.00"), 5: D("-3.00")}
    assert len(simplify_debts(balances)) == 4


def test_zero_balances_give_empty_plan():
    assert simplify_debts({1: D("0.00"), 2: D("0.00")}) == []


def test_plan_rejects_non_zero_sum():
    with pytest.raises(InvalidAmountError):
        simplify_debts({1: D("10.00"), 2: D("-9.99")})
