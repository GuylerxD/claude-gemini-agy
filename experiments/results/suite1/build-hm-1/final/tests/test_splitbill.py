from decimal import Decimal
import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_empty_shared_by_splits_among_all_and_preserves_people_order():
    items = [{"name": "pizza", "price_cents": 1000, "shared_by": []}]
    result = split_bill(items, ["Cal", "Ann", "Bob"])
    assert list(result.keys()) == ["Cal", "Ann", "Bob"]
    assert result == {"Cal": 334, "Ann": 333, "Bob": 333}


def test_item_remainder_uses_people_order_not_shared_by_order():
    items = [{"name": "nachos", "price_cents": 101, "shared_by": ["Cal", "Bob"]}]
    result = split_bill(items, ["Ann", "Bob", "Cal"])
    assert result == {"Ann": 0, "Bob": 51, "Cal": 50}


def test_person_with_no_items_gets_zero_even_with_tax_and_tip():
    items = [{"name": "salad", "price_cents": 1000, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann", "Bob"], tip_percent=20, tax_percent=10)
    assert result == {"Ann": 1300, "Bob": 0}


def test_tax_and_tip_round_half_up_and_tip_is_pre_tax():
    # Subtotal = 100 cents.
    # Tax: 100 * 2.5 / 100 = 2.5 -> rounds half up to 3.
    # Tip (pre-tax): 100 * 1.5 / 100 = 1.5 -> rounds half up to 2.
    # Total = 100 + 3 + 2 = 105.
    items = [{"name": "tea", "price_cents": 100, "shared_by": []}]
    assert split_bill(items, ["Ann"], tip_percent="1.5", tax_percent=2.5) == {"Ann": 105}


def test_percent_accepts_int_float_str_decimal():
    items = [{"name": "meal", "price_cents": 1000, "shared_by": []}]
    assert split_bill(items, ["Ann"], tip_percent=18, tax_percent="8.875") == {"Ann": 1269}
    assert split_bill(items, ["Ann"], tip_percent=Decimal("18"), tax_percent=8.875) == {"Ann": 1269}


def test_largest_remainder_spreading_and_tie_break():
    # Subtotals: Ann=100, Bob=200, Cal=300 (bill subtotal=600)
    # Tax 10 cents (exact: 10/6=1.666..., 20/6=3.333..., 30/6=5.0)
    # Floors: 1, 3, 5 (sum=9, missing=1); largest remainder is Ann (4/6 > 2/6 > 0) -> Ann=2, Bob=3, Cal=5
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 200, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 300, "shared_by": ["Cal"]},
    ]
    # 10 / 600 = 1.666...% -> use 1.67% on 600 = 10.02 -> 10 cents tax
    result = split_bill(items, ["Ann", "Bob", "Cal"], tax_percent="1.67")
    assert result == {"Ann": 102, "Bob": 203, "Cal": 305}

    # Tie-break in people order when fractional parts are equal
    equal_items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Cal"]},
    ]
    # Tax on 300 at 0.34% = 1.02 -> 1 cent; Tip on 300 at 0.67% = 2.01 -> 2 cents
    # Tax (1 cent): Ann gets 1. Tip (2 cents): Ann and Bob get 1 each.
    tie_result = split_bill(equal_items, ["Ann", "Bob", "Cal"], tip_percent="0.67", tax_percent="0.34")
    assert tie_result == {"Ann": 102, "Bob": 101, "Cal": 100}


def test_zero_subtotal_no_division_by_zero():
    assert split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}
    items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    assert split_bill(items, ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}


def test_invariant_sum_equals_subtotal_plus_tax_plus_tip():
    items = [
        {"name": "app", "price_cents": 733, "shared_by": ["Bob", "Cal"]},
        {"name": "main1", "price_cents": 1599, "shared_by": ["Ann"]},
        {"name": "main2", "price_cents": 1250, "shared_by": []},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cal"], tip_percent="17.5", tax_percent="8.875")
    subtotal = 733 + 1599 + 1250  # 3582
    # tax: 3582 * 8.875 / 100 = 317.9025 -> 318
    # tip: 3582 * 17.5 / 100 = 626.85 -> 627
    assert sum(result.values()) == subtotal + 318 + 627


def test_errors_people():
    with pytest.raises(ValueError):
        split_bill([], [])
    with pytest.raises(ValueError):
        split_bill([], ["Ann", "Bob", "Ann"])


def test_errors_sharer_not_in_people():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Dan"]}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, 10.5, "100", True, False, None])
def test_errors_bad_price_cents(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize("bad_pct", [-1, "-0.01", "abc", None, True, False, float("nan"), float("inf"), "-inf"])
def test_errors_bad_percents(bad_pct):
    items = [{"name": "soup", "price_cents": 500, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tip_percent=bad_pct)
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tax_percent=bad_pct)


def test_format_summary():
    shares = {"Ann": 1205, "Bob": 5, "Cal": 0}
    summary = format_summary(shares)
    assert summary == "Ann: $12.05\nBob: $0.05\nCal: $0.00\nTotal: $12.10"
    assert not summary.endswith("\n")
