from decimal import Decimal
import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_empty_shared_by_and_person_order_preserved():
    items = [
        {"name": "pizza", "price_cents": 1000, "shared_by": []},
        {"name": "soda", "price_cents": 300, "shared_by": ["Bob"]},
    ]
    result = split_bill(items, ["Cal", "Ann", "Bob"])
    assert list(result.keys()) == ["Cal", "Ann", "Bob"]
    # 1000 / 3 = 333 rem 1 -> Cal gets 334, Ann 333, Bob 333 + 300 = 633
    assert result == {"Cal": 334, "Ann": 333, "Bob": 633}


def test_person_with_no_items_gets_zero():
    items = [{"name": "salad", "price_cents": 600, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann", "Bob"], tip_percent=20, tax_percent=10)
    assert result == {"Ann": 780, "Bob": 0}


def test_item_split_remainder_uses_people_order_not_shared_by_order():
    items = [{"name": "fries", "price_cents": 101, "shared_by": ["Cal", "Ann"]}]
    result = split_bill(items, ["Ann", "Bob", "Cal"])
    assert result == {"Ann": 51, "Bob": 0, "Cal": 50}


def test_tax_and_tip_round_half_up_and_tip_is_pre_tax():
    # Subtotal = 50; 5% tax = 2.5 -> 3 (ROUND_HALF_UP, not banker's 2)
    # 5% tip on pre-tax 50 = 2.5 -> 3
    items = [{"name": "tea", "price_cents": 50, "shared_by": ["Ann"]}]
    assert split_bill(items, ["Ann"], tip_percent=5, tax_percent=5) == {"Ann": 56}


def test_percent_accepts_int_float_string_and_decimal():
    items = [{"name": "meal", "price_cents": 10000, "shared_by": ["Ann"]}]
    assert split_bill(items, ["Ann"], tip_percent=18, tax_percent="7.25") == {"Ann": 12525}
    assert split_bill(items, ["Ann"], tip_percent=8.875, tax_percent=Decimal("10.5")) == {"Ann": 11938}


def test_largest_remainder_spreading_for_unequal_subtotals():
    # Subtotals: Ann=100, Bob=200, Cal=300 (bill=600)
    # Tax = 5 cents (5/600): exact shares 0.833, 1.666, 2.5
    # Floors: 0, 1, 2 (missing 2). Remainders: 500, 400, 300 -> Ann & Bob get +1
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 200, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 300, "shared_by": ["Cal"]},
    ]
    # 5 / 600 = 0.8333...%; use 0.8333% -> 600 * 0.008333 = 4.9998 -> 5 cents
    result = split_bill(items, ["Ann", "Bob", "Cal"], tax_percent="0.8333")
    assert result == {"Ann": 101, "Bob": 202, "Cal": 302}
    assert sum(result.values()) == 605


def test_tax_and_tip_spread_separately_with_tie_break_by_people_order():
    # Subtotals: Ann=100, Bob=100 (bill=200)
    # Tax = 0.5% -> 1 cent -> Ann gets +1 (tie broken by people order)
    # Tip = 0.5% -> 1 cent -> Ann gets +1 (spread separately from tax!)
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
    ]
    result = split_bill(items, ["Ann", "Bob"], tip_percent="0.5", tax_percent="0.5")
    assert result == {"Ann": 102, "Bob": 100}


def test_zero_subtotal_with_tax_and_tip():
    assert split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}
    items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    assert split_bill(items, ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}


def test_invariant_sum_matches_subtotal_plus_tax_plus_tip():
    items = [
        {"name": "x", "price_cents": 1234, "shared_by": ["Ann", "Cal"]},
        {"name": "y", "price_cents": 567, "shared_by": ["Bob", "Cal"]},
        {"name": "z", "price_cents": 89, "shared_by": []},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cal"], tip_percent="18.75", tax_percent="8.875")
    subtotal = 1234 + 567 + 89  # 1890
    # tax: 1890 * 8.875 / 100 = 167.7375 -> 168
    # tip: 1890 * 18.75 / 100 = 354.375 -> 354
    assert sum(result.values()) == subtotal + 168 + 354


@pytest.mark.parametrize("people", [[], ["Ann", "Bob", "Ann"]])
def test_error_invalid_people(people):
    with pytest.raises(ValueError):
        split_bill([], people)


def test_error_sharer_not_in_people():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Eve"]}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, 10.5, "100", None, True, False])
def test_error_invalid_price_cents(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize(
    "bad_percent",
    [-1, "-0.01", "abc", "", None, True, False, float("nan"), float("inf"), float("-inf")],
)
def test_error_invalid_tip_or_tax_percent(bad_percent):
    items = [{"name": "soup", "price_cents": 500, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tip_percent=bad_percent)
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tax_percent=bad_percent)


def test_format_summary():
    shares = {"Ann": 1205, "Bob": 9, "Cal": 0}
    expected = "Ann: $12.05\nBob: $0.09\nCal: $0.00\nTotal: $12.14"
    output = format_summary(shares)
    assert output == expected
    assert not output.endswith("\n")
