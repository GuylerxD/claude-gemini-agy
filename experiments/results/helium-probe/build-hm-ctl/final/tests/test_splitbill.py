import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_people_order_and_zero_for_no_items():
    items = [{"name": "fries", "price_cents": 400, "shared_by": ["Bob"]}]
    res = split_bill(items, ["Ann", "Bob", "Cal"])
    assert list(res.keys()) == ["Ann", "Bob", "Cal"]
    assert res == {"Ann": 0, "Bob": 400, "Cal": 0}


def test_item_split_leftover_uses_people_order_not_shared_by_order():
    items = [{"name": "pizza", "price_cents": 1000, "shared_by": ["Cal", "Bob", "Ann"]}]
    res = split_bill(items, ["Ann", "Bob", "Cal"])
    assert res == {"Ann": 334, "Bob": 333, "Cal": 333}

    # Subset of people, shared_by reversed relative to people order
    items2 = [{"name": "cake", "price_cents": 101, "shared_by": ["Cal", "Ann"]}]
    res2 = split_bill(items2, ["Ann", "Bob", "Cal"])
    assert res2 == {"Ann": 51, "Bob": 0, "Cal": 50}


def test_tax_and_tip_round_half_up_and_tip_on_pretax():
    # Subtotal = 105 cents.
    # tax_percent = 10 -> 10.5 cents -> ROUND_HALF_UP -> 11 cents.
    # tip_percent = 10 -> 10.5 cents -> ROUND_HALF_UP -> 11 cents (on pre-tax 105, not 116).
    items = [{"name": "tea", "price_cents": 105, "shared_by": []}]
    res = split_bill(items, ["Ann"], tip_percent=10, tax_percent=10)
    assert res == {"Ann": 105 + 11 + 11}


def test_numeric_string_and_float_percents():
    # Subtotal = 10000 ($100.00), tax = 8.875% -> 887.5 -> 888, tip = "7.25"% -> 725
    items = [{"name": "dinner", "price_cents": 10000, "shared_by": []}]
    res = split_bill(items, ["Ann"], tip_percent="7.25", tax_percent=8.875)
    assert res == {"Ann": 10000 + 888 + 725}


def test_largest_remainder_spreading_and_tie_breaking():
    # Equal subtotals (100 each), tax = 1 cent -> Ann gets it by people order.
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Cal"]},
    ]
    # Subtotal = 300. tax_percent = 0.5 -> 1.5 -> 2 cents.
    # Exact shares: 2/3 each -> floor 0, rem 2/3 each -> 2 missing cents go to Ann, Bob.
    res = split_bill(items, ["Ann", "Bob", "Cal"], tax_percent=0.5)
    assert res == {"Ann": 101, "Bob": 101, "Cal": 100}


def test_largest_remainder_unequal_remainders():
    # Ann: 100, Bob: 200, Cal: 700 (subtotal 1000).
    # tax_percent = 0.4 -> 4 cents.
    # Exact tax: Ann 0.4, Bob 0.8, Cal 2.8 -> floors: 0, 0, 2 (sum=2, missing=2).
    # Remainders: Cal 0.8, Bob 0.8, Ann 0.4 -> Bob and Cal get +1 each.
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 200, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 700, "shared_by": ["Cal"]},
    ]
    res = split_bill(items, ["Ann", "Bob", "Cal"], tax_percent=0.4)
    assert res == {"Ann": 100, "Bob": 201, "Cal": 703}
    assert sum(res.values()) == 1004


def test_tax_and_tip_spread_separately():
    # Ann: 100, Bob: 100 (subtotal 200).
    # tax = 1 cent (0.5%), tip = 1 cent (0.5%).
    # If spread separately, Ann gets the 1 tax cent AND the 1 tip cent (both tie-broken to Ann).
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
    ]
    res = split_bill(items, ["Ann", "Bob"], tip_percent=0.5, tax_percent=0.5)
    assert res == {"Ann": 102, "Bob": 100}


def test_zero_subtotal_with_tax_and_tip():
    assert split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}
    items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    assert split_bill(items, ["Ann", "Bob"], tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0}


def test_invariant_total_sum():
    items = [
        {"name": "starter", "price_cents": 1299, "shared_by": ["Ann", "Bob"]},
        {"name": "main1", "price_cents": 2450, "shared_by": ["Ann"]},
        {"name": "main2", "price_cents": 1875, "shared_by": ["Cal"]},
        {"name": "dessert", "price_cents": 999, "shared_by": []},
    ]
    res = split_bill(items, ["Ann", "Bob", "Cal"], tip_percent="18.5", tax_percent="8.875")
    # Subtotal = 6623
    # Tax = round_half_up(6623 * 8.875 / 100) = round_half_up(587.79125) = 588
    # Tip = round_half_up(6623 * 18.5 / 100) = round_half_up(1225.255) = 1225
    assert sum(res.values()) == 6623 + 588 + 1225


def test_errors_people():
    with pytest.raises(ValueError):
        split_bill([], [])
    with pytest.raises(ValueError):
        split_bill([], ["Ann", "Ann"])


def test_errors_unknown_sharer():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Eve"]}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, -100, 12.5, "500", True, False, None])
def test_errors_invalid_price_cents(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize("bad_pct", [-1, "-0.01", "abc", "", None, True, False, float("nan"), float("inf"), float("-inf")])
def test_errors_invalid_percent(bad_pct):
    items = [{"name": "soup", "price_cents": 500, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tip_percent=bad_pct)
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"], tax_percent=bad_pct)


def test_format_summary():
    shares = {"Ann": 1205, "Bob": 0, "Cal": 75}
    expected = "Ann: $12.05\nBob: $0.00\nCal: $0.75\nTotal: $12.80"
    out = format_summary(shares)
    assert out == expected
    assert not out.endswith("\n")
