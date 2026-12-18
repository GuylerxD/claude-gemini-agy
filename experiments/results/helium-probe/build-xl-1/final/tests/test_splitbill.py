from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_empty_shared_by_splits_everyone_and_preserves_people_order():
    items = [{"name": "bread", "price_cents": 100, "shared_by": []}]
    result = split_bill(items, ["Ann", "Bob", "Cam"])
    assert list(result.keys()) == ["Ann", "Bob", "Cam"]
    assert result == {"Ann": 34, "Bob": 33, "Cam": 33}


def test_item_leftover_cents_follow_people_order_not_shared_by_order():
    items = [{"name": "fries", "price_cents": 100, "shared_by": ["Cam", "Bob", "Ann"]}]
    result = split_bill(items, ["Ann", "Bob", "Cam"])
    assert result == {"Ann": 34, "Bob": 33, "Cam": 33}


def test_person_with_no_items_gets_zero():
    items = [{"name": "pasta", "price_cents": 1200, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann", "Bob"], tip_percent=20, tax_percent=10)
    assert result == {"Ann": 1560, "Bob": 0}


def test_tax_and_tip_round_half_up_on_pretax_subtotal():
    # 105 cents * 10% = 10.5 -> 11 (ROUND_HALF_UP, not banker's rounding to 10)
    items = [{"name": "tea", "price_cents": 105, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann"], tip_percent="10", tax_percent=10)
    assert result == {"Ann": 105 + 11 + 11}


def test_largest_remainder_for_tax_and_tip_separately():
    # Equal subtotals: 100 each, total 300.
    # Tax 1% = 3 -> 1 each; Tip 0.34% -> 1.02 -> 1 -> goes to Ann (tie broken by people order).
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Cam"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cam"], tip_percent="0.34", tax_percent="0.67")
    # tax = round_half_up(300 * 0.67 / 100) = round_half_up(2.01) = 2 -> Ann 1, Bob 1, Cam 0
    # tip = round_half_up(300 * 0.34 / 100) = round_half_up(1.02) = 1 -> Ann 1, Bob 0, Cam 0
    assert result == {"Ann": 102, "Bob": 101, "Cam": 100}


def test_largest_remainder_favors_larger_fraction():
    # Subtotals: Ann=1, Bob=2, Cam=2 (total=5). Tax=20% => tax=1 cent.
    # Exact shares: Ann=0.2, Bob=0.4, Cam=0.4. Bob gets the cent (largest remainder, tie before Cam).
    items = [
        {"name": "a", "price_cents": 1, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 2, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 2, "shared_by": ["Cam"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cam"], tax_percent=20)
    assert result == {"Ann": 1, "Bob": 3, "Cam": 2}


def test_zero_subtotal_returns_zeros():
    assert split_bill([], ["Ann", "Bob"], tip_percent=18, tax_percent=8.875) == {"Ann": 0, "Bob": 0}
    items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    assert split_bill(items, ["Ann", "Bob"], tip_percent="20", tax_percent="10") == {"Ann": 0, "Bob": 0}


def test_invariant_sum_equals_subtotal_plus_tax_plus_tip():
    items = [
        {"name": "pizza", "price_cents": 1999, "shared_by": []},
        {"name": "salad", "price_cents": 850, "shared_by": ["Bob", "Cam"]},
        {"name": "soda", "price_cents": 275, "shared_by": ["Ann"]},
    ]
    people = ["Ann", "Bob", "Cam"]
    result = split_bill(items, people, tip_percent="18.5", tax_percent="8.875")
    subtotal = sum(item["price_cents"] for item in items)
    tax = int((Decimal(subtotal) * Decimal("8.875") / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    tip = int((Decimal(subtotal) * Decimal("18.5") / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    assert sum(result.values()) == subtotal + tax + tip


def test_error_empty_people():
    with pytest.raises(ValueError):
        split_bill([], [])


def test_error_duplicate_people():
    with pytest.raises(ValueError):
        split_bill([], ["Ann", "Bob", "Ann"])


def test_error_unknown_sharer():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Zoe"]}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, 10.5, "100", True, False, None])
def test_error_invalid_price_cents(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize("bad_pct", [-1, "-0.01", "abc", None, True, float("nan"), float("inf")])
def test_error_invalid_percent(bad_pct):
    with pytest.raises(ValueError):
        split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"], tip_percent=bad_pct)
    with pytest.raises(ValueError):
        split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"], tax_percent=bad_pct)


def test_format_summary():
    summary = format_summary({"Ann": 1205, "Bob": 0, "Cam": 99})
    assert summary == "Ann: $12.05\nBob: $0.00\nCam: $0.99\nTotal: $13.04"
    assert not summary.endswith("\n")
