import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_empty_shared_by_and_person_with_no_items_and_order():
    items = [
        {"name": "salad", "price_cents": 600, "shared_by": ["Bob", "Ann"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert list(result.keys()) == ["Ann", "Bob", "Cara"]
    assert result == {"Ann": 300, "Bob": 300, "Cara": 0}


def test_item_split_leftover_uses_people_order_not_shared_by_order():
    # 100 cents split 3 ways -> 34, 33, 33 in people order (Ann, Bob, Cara),
    # even though shared_by is ["Cara", "Bob", "Ann"].
    items = [
        {"name": "pie", "price_cents": 100, "shared_by": ["Cara", "Bob", "Ann"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"])
    assert result == {"Ann": 34, "Bob": 33, "Cara": 33}


def test_tax_and_tip_round_half_up_on_pretax_subtotal():
    # Subtotal = 50 cents.
    # Tax = 5% -> 2.5 cents -> ROUND_HALF_UP -> 3 cents.
    # Tip = 15% -> 7.5 cents -> ROUND_HALF_UP -> 8 cents (on pre-tax 50, not 53).
    # Total = 50 + 3 + 8 = 61 cents.
    items = [{"name": "tea", "price_cents": 50, "shared_by": []}]
    result = split_bill(items, ["Ann"], tip_percent=15, tax_percent=5)
    assert result == {"Ann": 61}


def test_numeric_string_and_float_percents():
    items = [{"name": "dinner", "price_cents": 10000, "shared_by": []}]
    # 8.875% of 10000 = 887.5 -> 888; 7.25% of 10000 = 725
    result = split_bill(items, ["Ann"], tip_percent="7.25", tax_percent=8.875)
    assert result == {"Ann": 10000 + 888 + 725}


def test_largest_remainder_spreading_and_tie_breaking():
    # Subtotals: Ann=100, Bob=200, Cara=200 (total=500).
    # Tax = 1% of 500 = 5 -> exact shares: Ann=1.0, Bob=2.0, Cara=2.0 (no remainder).
    # Tip = 1.4% of 500 = 7 -> exact shares:
    #   Ann: 7 * 100 / 500 = 1.4 (floor 1, rem 0.4)
    #   Bob: 7 * 200 / 500 = 2.8 (floor 2, rem 0.8)
    #   Cara: 7 * 200 / 500 = 2.8 (floor 2, rem 0.8)
    # Missing = 7 - (1 + 2 + 2) = 2 -> Bob and Cara get +1 each.
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 200, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 200, "shared_by": ["Cara"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"], tip_percent="1.4", tax_percent=1)
    assert result == {"Ann": 102, "Bob": 205, "Cara": 205}
    assert sum(result.values()) == 500 + 5 + 7


def test_largest_remainder_equal_fractions_broken_by_people_order():
    # Subtotals: Ann=100, Bob=100, Cara=100 (total=300).
    # Tip = 10% -> 30 (exact 10 each). Tax = 1.333... no, let's use 33.33% or simple:
    # Subtotal = 300. Tax = 2 cents (tax_percent = "0.67" -> 300*0.0067 = 2.01 -> 2).
    # Exact tax shares: 2/3 each -> floor 0, rem 2/3 each. Missing = 2 -> Ann and Bob get 1 each.
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Cara"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cara"], tip_percent=0, tax_percent="0.67")
    assert result == {"Ann": 101, "Bob": 101, "Cara": 100}


def test_tax_and_tip_spread_separately():
    # Verify tax and tip are spread independently, not summed before spreading.
    # Subtotals: Ann=100, Bob=100 (total=200).
    # Tax = 0.5% of 200 = 1 -> exact 0.5 each -> Ann gets +1, Bob gets 0.
    # Tip = 0.5% of 200 = 1 -> exact 0.5 each -> Ann gets +1, Bob gets 0.
    # Separately: Ann gets 102, Bob gets 100. (Together 2 would give 101, 101!)
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
    ]
    result = split_bill(items, ["Ann", "Bob"], tip_percent="0.5", tax_percent="0.5")
    assert result == {"Ann": 102, "Bob": 100}


def test_zero_subtotal_no_division_by_zero():
    assert split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}
    items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    assert split_bill(items, ["Ann", "Bob"], tip_percent=18, tax_percent=8.875) == {"Ann": 0, "Bob": 0}


def test_errors_people():
    with pytest.raises(ValueError):
        split_bill([], [])
    with pytest.raises(ValueError):
        split_bill([], ["Ann", "Ann"])


def test_errors_sharer_not_in_people():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Ghost"]}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize("bad_price", [-1, 5.0, "500", True, False, None])
def test_errors_invalid_price_cents(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize("bad_pct", [-1, "-0.01", "abc", True, False, None, float("nan"), float("inf")])
def test_errors_invalid_percent(bad_pct):
    items = [{"name": "soup", "price_cents": 500, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tip_percent=bad_pct)
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tax_percent=bad_pct)


def test_format_summary():
    shares = {"Ann": 1205, "Bob": 5, "Cara": 0}
    expected = "Ann: $12.05\nBob: $0.05\nCara: $0.00\nTotal: $12.10"
    out = format_summary(shares)
    assert out == expected
    assert not out.endswith("\n")
