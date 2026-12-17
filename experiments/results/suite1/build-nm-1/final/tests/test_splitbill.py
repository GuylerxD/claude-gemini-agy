from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_people_order_preserved_and_zero_item_person():
    items = [
        {"name": "pasta", "price_cents": 1200, "shared_by": ["Cara"]},
        {"name": "salad", "price_cents": 800, "shared_by": ["Ann"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert result == {"Ann": 800, "Bob": 0, "Cara": 1200}
    assert list(result.keys()) == ["Ann", "Bob", "Cara"]


def test_item_split_empty_shared_by_means_everyone():
    items = [{"name": "nachos", "price_cents": 1000, "shared_by": []}]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert result == {"Ann": 334, "Bob": 333, "Cara": 333}


def test_item_split_leftover_cents_follow_people_order_not_shared_by_order():
    items = [{"name": "wine", "price_cents": 101, "shared_by": ["Cara", "Ann"]}]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert result == {"Ann": 51, "Bob": 0, "Cara": 50}


def test_item_split_multiple_leftover_cents():
    items = [{"name": "fries", "price_cents": 101, "shared_by": ["Cara", "Bob", "Ann"]}]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert result == {"Ann": 34, "Bob": 34, "Cara": 33}


def test_item_split_duplicate_sharer_in_shared_by_not_double_counted():
    items = [{"name": "cake", "price_cents": 100, "shared_by": ["Bob", "Ann", "Bob"]}]
    result = split_bill(items, ["Ann", "Bob"])
    assert result == {"Ann": 50, "Bob": 50}


def test_tax_and_tip_round_half_up_and_tip_is_pre_tax():
    # Subtotal = 10 cents; 25% -> 2.5 -> ROUND_HALF_UP gives 3 (not 2 as ROUND_HALF_EVEN would).
    # Tax = 3, Tip = 3 (computed on pre-tax subtotal 10, not 13). Total = 16.
    items = [{"name": "mint", "price_cents": 10, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann"], tip_percent=25, tax_percent=25)
    assert result == {"Ann": 16}


def test_percent_types_int_float_string_decimal():
    items = [{"name": "meal", "price_cents": 1000, "shared_by": ["Ann"]}]
    # 1000 * 8.875 / 100 = 88.75 -> 89; 1000 * 18.25 / 100 = 182.5 -> 183
    expected = {"Ann": 1000 + 89 + 183}
    assert split_bill(items, ["Ann"], tip_percent="18.25", tax_percent=8.875) == expected
    assert split_bill(items, ["Ann"], tip_percent=Decimal("18.25"), tax_percent="8.875") == expected


def test_largest_remainder_favors_larger_fraction_over_people_order():
    # Subtotals: Ann=10, Bob=20, Cara=70 (total=100).
    # Tax = 1% -> 1 cent. Exact shares: 0.1, 0.2, 0.7 -> Cara gets the cent.
    items = [
        {"name": "a", "price_cents": 10, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 20, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 70, "shared_by": ["Cara"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"], tax_percent=1)
    assert result == {"Ann": 10, "Bob": 20, "Cara": 71}


def test_largest_remainder_tie_broken_by_people_order():
    # Subtotals: Ann=10, Bob=20, Cara=70 (total=100).
    # Tax = 2% -> 2 cents. Exact shares: 0.2, 0.4, 1.4.
    # Floors: 0, 0, 1. Remainders: 0.2, 0.4, 0.4 -> tie between Bob and Cara -> Bob wins.
    items = [
        {"name": "a", "price_cents": 10, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 20, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 70, "shared_by": ["Cara"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"], tax_percent=2)
    assert result == {"Ann": 10, "Bob": 21, "Cara": 71}


def test_tax_and_tip_spread_separately():
    # Subtotals: Ann=1, Bob=1 (total=2).
    # Tax = 50% -> 1 cent -> 0.5 each -> tie goes to Ann (tax: 1, 0).
    # Tip = 50% -> 1 cent -> 0.5 each -> tie goes to Ann (tip: 1, 0).
    # If combined (2 cents), they would get (1, 1) instead.
    items = [
        {"name": "a", "price_cents": 1, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 1, "shared_by": ["Bob"]},
    ]
    result = split_bill(items, ["Ann", "Bob"], tip_percent=50, tax_percent=50)
    assert result == {"Ann": 3, "Bob": 1}


def test_zero_subtotal_empty_items_and_zero_price_items():
    assert split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=8.875) == {"Ann": 0, "Bob": 0}
    items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    assert split_bill(items, ["Ann", "Bob"], tip_percent=18, tax_percent="7.25") == {"Ann": 0, "Bob": 0}


@pytest.mark.parametrize(
    ("prices", "tip", "tax"),
    [
        ([333, 444, 555], 18, 8.875),
        ([1, 2, 3, 5, 8], "15.5", "7.25"),
        ([1999, 2501, 750], 20, 0),
        ([100, 100, 100], 0, "9.375"),
    ],
)
def test_invariant_sum_equals_subtotal_plus_tax_plus_tip(prices, tip, tax):
    people = ["Ann", "Bob", "Cara", "Dan"]
    items = [
        {"name": f"item{i}", "price_cents": p, "shared_by": people[: (i % len(people)) + 1]}
        for i, p in enumerate(prices)
    ]
    result = split_bill(items, people, tip_percent=tip, tax_percent=tax)

    subtotal = sum(prices)
    expected_tax = int(
        (Decimal(subtotal) * Decimal(str(tax)) / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    expected_tip = int(
        (Decimal(subtotal) * Decimal(str(tip)) / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    assert sum(result.values()) == subtotal + expected_tax + expected_tip


def test_error_empty_people():
    with pytest.raises(ValueError, match="empty"):
        split_bill([], [])


def test_error_duplicate_people():
    with pytest.raises(ValueError, match="Duplicate"):
        split_bill([], ["Ann", "Bob", "Ann"])


def test_error_unknown_sharer():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Ann", "Ghost"]}]
    with pytest.raises(ValueError, match="Ghost"):
        split_bill(items, ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, -100, 5.0, "500", None, True, False])
def test_error_invalid_price_cents(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": ["Ann"]}]
    with pytest.raises(ValueError, match="price_cents"):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize(
    "bad_percent",
    [-1, -0.01, "-5", "abc", "", None, True, False, float("nan"), float("inf"), float("-inf"), "NaN", "Infinity"],
)
def test_error_invalid_tip_and_tax_percent(bad_percent):
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Ann"]}]
    with pytest.raises(ValueError, match="tip_percent"):
        split_bill(items, ["Ann"], tip_percent=bad_percent)
    with pytest.raises(ValueError, match="tax_percent"):
        split_bill(items, ["Ann"], tax_percent=bad_percent)


def test_format_summary_basic_and_order():
    shares = {"Bob": 1205, "Ann": 5, "Cara": 0}
    summary = format_summary(shares)
    assert summary == "Bob: $12.05\nAnn: $0.05\nCara: $0.00\nTotal: $12.10"
    assert not summary.endswith("\n")


def test_format_summary_with_split_bill():
    items = [
        {"name": "burger", "price_cents": 1500, "shared_by": ["Ann"]},
        {"name": "fries", "price_cents": 500, "shared_by": []},
    ]
    shares = split_bill(items, ["Ann", "Bob"], tip_percent=20, tax_percent=10)
    # Subtotal: Ann=1750, Bob=250 (total=2000). Tax=200 (175, 25), Tip=400 (350, 50).
    assert shares == {"Ann": 2275, "Bob": 325}
    assert format_summary(shares) == "Ann: $22.75\nBob: $3.25\nTotal: $26.00"
