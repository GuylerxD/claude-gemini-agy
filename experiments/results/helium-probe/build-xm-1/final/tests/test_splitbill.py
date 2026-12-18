from decimal import Decimal, ROUND_HALF_UP
import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_people_order_preserved_and_zero_for_person_with_no_items():
    items = [{"name": "salad", "price_cents": 1000, "shared_by": ["Cara"]}]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert list(result.keys()) == ["Ann", "Bob", "Cara"]
    assert result == {"Ann": 0, "Bob": 0, "Cara": 1000}


def test_empty_shared_by_means_everyone_and_leftovers_follow_people_order():
    items = [{"name": "bread", "price_cents": 100, "shared_by": []}]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert result == {"Ann": 34, "Bob": 33, "Cara": 33}


def test_item_split_leftovers_use_people_order_not_shared_by_order():
    items = [{"name": "pizza", "price_cents": 1000, "shared_by": ["Cara", "Bob", "Ann"]}]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert result == {"Ann": 334, "Bob": 333, "Cara": 333}

    # Partial subset out of order
    items2 = [{"name": "pie", "price_cents": 5, "shared_by": ["Cara", "Bob"]}]
    assert split_bill(items2, ["Ann", "Bob", "Cara"]) == {"Ann": 0, "Bob": 3, "Cara": 2}


def test_duplicate_sharer_in_item_is_deduplicated():
    items = [{"name": "tea", "price_cents": 300, "shared_by": ["Bob", "Ann", "Bob"]}]
    assert split_bill(items, ["Ann", "Bob"]) == {"Ann": 150, "Bob": 150}


def test_tax_and_tip_round_half_up_and_tip_is_pre_tax():
    # Subtotal = 100, tax_percent = 0.5 -> 0.5 cents -> ROUND_HALF_UP -> 1 cent
    # tip_percent = 2.5 -> 2.5 cents -> ROUND_HALF_UP -> 3 cents (NOT on 101)
    items = [{"name": "mint", "price_cents": 100, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann"], tip_percent=2.5, tax_percent=0.5)
    assert result == {"Ann": 104}

    # Subtotal = 1000, tax 10% (100), tip 20% pre-tax (200), total 1300 (not 1320)
    items2 = [{"name": "meal", "price_cents": 1000, "shared_by": ["Ann"]}]
    assert split_bill(items2, ["Ann"], tip_percent=20, tax_percent=10) == {"Ann": 1300}


def test_decimal_string_and_float_percents():
    # 1000 * 8.875 / 100 = 88.75 -> 89; 1000 * 7.25 / 100 = 72.5 -> 73 (ROUND_HALF_UP)
    items = [{"name": "burger", "price_cents": 1000, "shared_by": ["Ann"]}]
    assert split_bill(items, ["Ann"], tip_percent="7.25", tax_percent=8.875) == {"Ann": 1162}
    # Verify exact float->str Decimal conversion avoids binary float drift
    # 1000 * 1.15 / 100 = 11.5 -> ROUND_HALF_UP -> 12
    assert split_bill(items, ["Ann"], tip_percent=1.15, tax_percent=0) == {"Ann": 1012}


def test_largest_remainder_favors_bigger_fraction_over_people_order():
    # Subtotals: Ann=1, Bob=3, sum=4. Tax=10% -> 0.4 -> 0; Tax=25% -> 1 cent.
    # Exact shares of 1 cent: Ann=0.25, Bob=0.75. Bob gets the extra cent.
    items = [
        {"name": "a", "price_cents": 1, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 3, "shared_by": ["Bob"]},
    ]
    assert split_bill(items, ["Ann", "Bob"], tax_percent=25) == {"Ann": 1, "Bob": 4}


def test_largest_remainder_tie_breaks_by_people_order():
    # Equal subtotals of 100 each (sum 300). Tax = 1 cent (0.333...% -> 1 cent at 0.34% -> 1.02 -> 1).
    # Exact shares of 1 cent: 1/3 each. Ann gets the extra cent.
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Cara"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"], tax_percent="0.34")
    assert result == {"Ann": 101, "Bob": 100, "Cara": 100}


def test_tax_and_tip_spread_separately():
    # Subtotals: Ann=100, Bob=100, Cara=100 (sum=300).
    # Tax = 0.5% -> 1.5 -> 2 cents -> Ann:+1, Bob:+1, Cara:+0.
    # Tip = 0.5% -> 1.5 -> 2 cents -> Ann:+1, Bob:+1, Cara:+0.
    # (If combined as 4 cents, Cara would get +1 instead of Ann getting +2.)
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Cara"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"], tip_percent="0.5", tax_percent="0.5")
    assert result == {"Ann": 102, "Bob": 102, "Cara": 100}


def test_zero_subtotal_no_division_by_zero():
    assert split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}
    zero_items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    assert split_bill(zero_items, ["Ann", "Bob"], tip_percent=18, tax_percent=8.875) == {
        "Ann": 0,
        "Bob": 0,
    }


def test_total_invariant_holds():
    items = [
        {"name": "appetizer", "price_cents": 1399, "shared_by": []},
        {"name": "pasta", "price_cents": 2150, "shared_by": ["Bob", "Ann"]},
        {"name": "steak", "price_cents": 4501, "shared_by": ["Cara"]},
        {"name": "wine", "price_cents": 3700, "shared_by": ["Ann", "Cara"]},
    ]
    people = ["Ann", "Bob", "Cara", "Dan"]
    tip = "18.5"
    tax = "8.875"
    result = split_bill(items, people, tip_percent=tip, tax_percent=tax)

    subtotal = sum(i["price_cents"] for i in items)
    expected_tax = int((Decimal(subtotal) * Decimal(tax) / 100).quantize(Decimal("1"), ROUND_HALF_UP))
    expected_tip = int((Decimal(subtotal) * Decimal(tip) / 100).quantize(Decimal("1"), ROUND_HALF_UP))
    assert sum(result.values()) == subtotal + expected_tax + expected_tip
    assert result["Dan"] > 0  # shared the appetizer


def test_error_empty_people():
    with pytest.raises(ValueError, match="empty"):
        split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], [])


def test_error_duplicate_people():
    with pytest.raises(ValueError, match="duplicate"):
        split_bill([], ["Ann", "Bob", "Ann"])


def test_error_unknown_sharer():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Ann", "Ghost"]}]
    with pytest.raises(ValueError, match="Ghost"):
        split_bill(items, ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, -100, True, False, 5.0, "500", None])
def test_error_invalid_price_cents(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize("bad_pct", [-0.01, -5, "-1", "abc", "", None, True, False, "NaN", "Infinity", float("nan"), float("inf")])
def test_error_invalid_tip_percent(bad_pct):
    with pytest.raises(ValueError):
        split_bill([], ["Ann"], tip_percent=bad_pct)


@pytest.mark.parametrize("bad_pct", [-0.01, -5, "-1", "abc", "", None, True, False, "NaN", "Infinity", float("nan"), float("inf")])
def test_error_invalid_tax_percent(bad_pct):
    with pytest.raises(ValueError):
        split_bill([], ["Ann"], tax_percent=bad_pct)


def test_format_summary():
    shares = {"Ann": 1205, "Bob": 500, "Cara": 0}
    assert format_summary(shares) == "Ann: $12.05\nBob: $5.00\nCara: $0.00\nTotal: $17.05"


def test_format_summary_empty():
    assert format_summary({}) == "Total: $0.00"
