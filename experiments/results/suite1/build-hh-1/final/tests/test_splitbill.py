from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_people_order_preserved_and_non_sharer_gets_zero():
    items = [{"name": "fries", "price_cents": 400, "shared_by": ["Bob"]}]
    result = split_bill(items, ["Carol", "Ann", "Bob"])
    assert list(result.keys()) == ["Carol", "Ann", "Bob"]
    assert result == {"Carol": 0, "Ann": 0, "Bob": 400}


def test_item_split_leftover_cents_follow_people_order_not_shared_by_order():
    items = [
        {"name": "dip", "price_cents": 101, "shared_by": ["Carol", "Bob"]},
        {"name": "chips", "price_cents": 100, "shared_by": []},
    ]
    # dip (101 / 2): Bob=51, Carol=50 (Bob precedes Carol in people order)
    # chips (100 / 3): Ann=34, Bob=33, Carol=33 (Ann precedes Bob and Carol)
    result = split_bill(items, ["Ann", "Bob", "Carol"])
    assert result == {"Ann": 34, "Bob": 84, "Carol": 83}


def test_tax_and_tip_round_half_up_and_tip_is_pre_tax():
    # 100 cents * 1.5% = 1.5 -> 2; 100 cents * 2.5% = 2.5 -> 3 (ROUND_HALF_UP, not half-even)
    result = split_bill(
        [{"name": "tea", "price_cents": 100, "shared_by": []}],
        ["Ann"],
        tip_percent=2.5,
        tax_percent="1.5",
    )
    assert result == {"Ann": 105}

    # Verify tip is on pre-tax subtotal, not post-tax:
    # subtotal=1000, tax=10% -> 100, tip=10% -> 100 (not 110)
    result2 = split_bill(
        [{"name": "meal", "price_cents": 1000, "shared_by": []}],
        ["Ann"],
        tip_percent=10,
        tax_percent="10",
    )
    assert result2 == {"Ann": 1200}


def test_decimal_percent_types_supported():
    result = split_bill(
        [{"name": "meal", "price_cents": 10000, "shared_by": []}],
        ["Ann"],
        tip_percent="18",
        tax_percent=8.875,
    )
    # tax: 10000 * 8.875 / 100 = 887.5 -> 888
    # tip: 10000 * 18 / 100 = 1800
    assert result == {"Ann": 10000 + 888 + 1800}


def test_largest_remainder_favors_larger_fractional_part():
    # Subtotals: Ann=100, Bob=300, Carol=600 (total=1000)
    # tax=0.8% -> 8 cents
    # Exact shares: Ann=0.8 (floor 0, rem 800), Bob=2.4 (floor 2, rem 400), Carol=4.8 (floor 4, rem 800)
    # Missing = 2 -> Ann and Carol get +1 even though Bob is before Carol in people order
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 300, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 600, "shared_by": ["Carol"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Carol"], tax_percent="0.8")
    assert result == {"Ann": 101, "Bob": 302, "Carol": 605}


def test_largest_remainder_ties_broken_by_people_order():
    # Subtotals: Ann=100, Bob=400, Carol=100 (total=600)
    # tax=0.5% -> 3 cents
    # Exact shares: Ann=0.5 (floor 0, rem 300), Bob=2.0 (floor 2, rem 0), Carol=0.5 (floor 0, rem 300)
    # Missing = 1 -> Ann and Carol tie; Ann comes first in people order
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 400, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Carol"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Carol"], tax_percent="0.5")
    assert result == {"Ann": 101, "Bob": 402, "Carol": 100}


def test_tax_and_tip_are_spread_separately():
    # Subtotals: Ann=100, Bob=100 (total=200)
    # tax=0.5% -> 1 cent -> Ann gets 1, Bob gets 0
    # tip=0.5% -> 1 cent -> Ann gets 1, Bob gets 0
    # Total: Ann=102, Bob=100 (if combined as 2 cents, they'd get 101, 101)
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
    ]
    result = split_bill(items, ["Ann", "Bob"], tip_percent="0.5", tax_percent="0.5")
    assert result == {"Ann": 102, "Bob": 100}


def test_zero_subtotal_returns_zeros_without_division_by_zero():
    assert split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}
    assert split_bill(
        [{"name": "water", "price_cents": 0, "shared_by": []}],
        ["Ann", "Bob"],
        tip_percent="18",
        tax_percent="8.875",
    ) == {"Ann": 0, "Bob": 0}


def test_invariant_total_equals_subtotal_plus_tax_plus_tip():
    people = ["Ann", "Bob", "Carol", "Dave"]
    items = [
        {"name": "appetizer", "price_cents": 1299, "shared_by": ["Carol", "Ann", "Bob"]},
        {"name": "entree1", "price_cents": 2450, "shared_by": ["Ann"]},
        {"name": "entree2", "price_cents": 1875, "shared_by": ["Bob", "Dave"]},
        {"name": "dessert", "price_cents": 901, "shared_by": []},
    ]
    for tip, tax in [(0, 0), (15, "7.25"), (18.5, 8.875), ("20", "10.125")]:
        shares = split_bill(items, people, tip_percent=tip, tax_percent=tax)
        subtotal = sum(item["price_cents"] for item in items)
        expected_tax = int((Decimal(subtotal) * Decimal(str(tax)) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        expected_tip = int((Decimal(subtotal) * Decimal(str(tip)) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        assert sum(shares.values()) == subtotal + expected_tax + expected_tip


@pytest.mark.parametrize("people", [[], ["Ann", "Bob", "Ann"]])
def test_invalid_people_raises(people):
    with pytest.raises(ValueError):
        split_bill([], people)


def test_unknown_sharer_raises():
    with pytest.raises(ValueError):
        split_bill([{"name": "soup", "price_cents": 500, "shared_by": ["Dave"]}], ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, -100, 12.5, "500", None, True, False])
def test_invalid_price_cents_raises(bad_price):
    with pytest.raises(ValueError):
        split_bill([{"name": "soup", "price_cents": bad_price, "shared_by": []}], ["Ann"])


@pytest.mark.parametrize(
    "bad_percent",
    [-1, -0.01, "-5", "abc", "", None, True, False, float("nan"), float("inf"), "-Infinity"],
)
def test_invalid_percents_raise(bad_percent):
    with pytest.raises(ValueError):
        split_bill([], ["Ann"], tip_percent=bad_percent)
    with pytest.raises(ValueError):
        split_bill([], ["Ann"], tax_percent=bad_percent)


def test_format_summary():
    shares = {"Ann": 1205, "Bob": 0, "Carol": 5}
    expected = "Ann: $12.05\nBob: $0.00\nCarol: $0.05\nTotal: $12.10"
    formatted = format_summary(shares)
    assert formatted == expected
    assert not formatted.endswith("\n")


def test_format_summary_empty():
    assert format_summary({}) == "Total: $0.00"
