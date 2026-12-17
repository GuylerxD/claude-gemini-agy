import pytest

from src.splitbill import format_summary, split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}


def test_empty_shared_by_means_everyone_and_people_order_breaks_item_ties():
    items = [{"name": "fries", "price_cents": 100, "shared_by": []}]
    result = split_bill(items, ["Ann", "Bob", "Cal"])
    assert result == {"Ann": 34, "Bob": 33, "Cal": 33}
    assert list(result.keys()) == ["Ann", "Bob", "Cal"]


def test_item_tie_broken_by_people_order_not_shared_by_order():
    items = [{"name": "pizza", "price_cents": 1000, "shared_by": ["Cal", "Ann", "Bob"]}]
    result = split_bill(items, ["Ann", "Bob", "Cal"])
    assert result == {"Ann": 334, "Bob": 333, "Cal": 333}


def test_person_with_no_items_gets_zero():
    items = [{"name": "salad", "price_cents": 800, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann", "Bob"], tip_percent=10, tax_percent=5)
    assert result == {"Ann": 920, "Bob": 0}


def test_tax_and_tip_half_up_on_pretax_subtotal():
    # 105 cents * 10% = 10.5 -> ROUND_HALF_UP -> 11
    # 105 cents * 5% = 5.25 -> ROUND_HALF_UP -> 5
    items = [{"name": "tea", "price_cents": 105, "shared_by": ["Ann"]}]
    result = split_bill(items, ["Ann"], tip_percent="10", tax_percent=5)
    assert result == {"Ann": 105 + 11 + 5}


def test_largest_remainder_spreading_and_tie_break():
    # Subtotals: Ann=100, Bob=100, Cal=100 (bill=300)
    # Tax: 100% -> 300? No, let's pick 1 cent tax: 1% of 100?
    # Bill = 300, tax_percent = 1/3? Use 300 cents, tax_percent = "1.666" -> 5 cents tax.
    # 5 * 100 / 300 = 1.666... each -> floor 1, remainder 200 each -> tie broken by people order: Ann=2, Bob=2, Cal=1
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 100, "shared_by": ["Bob"]},
        {"name": "c", "price_cents": 100, "shared_by": ["Cal"]},
    ]
    result = split_bill(items, ["Ann", "Bob", "Cal"], tax_percent="1.666", tip_percent=0)
    assert result == {"Ann": 102, "Bob": 102, "Cal": 101}
    assert sum(result.values()) == 305


def test_tax_and_tip_spread_separately():
    # Ann=100, Bob=200 (bill=300)
    # tax_percent = 1 -> tax = 3 (Ann: 1, Bob: 2)
    # tip_percent = "1.666" -> tip = 5 (Ann: 5*100/300=1.666->2, Bob: 5*200/300=3.333->3)
    items = [
        {"name": "a", "price_cents": 100, "shared_by": ["Ann"]},
        {"name": "b", "price_cents": 200, "shared_by": ["Bob"]},
    ]
    result = split_bill(items, ["Ann", "Bob"], tip_percent="1.666", tax_percent=1)
    assert result == {"Ann": 103, "Bob": 205}
    assert sum(result.values()) == 300 + 3 + 5


def test_zero_subtotal_no_division_by_zero():
    result = split_bill([], ["Ann", "Bob"], tip_percent=20, tax_percent=8.875)
    assert result == {"Ann": 0, "Bob": 0}


def test_zero_price_item():
    items = [{"name": "water", "price_cents": 0, "shared_by": []}]
    result = split_bill(items, ["Ann", "Bob"], tip_percent=18, tax_percent=8.875)
    assert result == {"Ann": 0, "Bob": 0}


@pytest.mark.parametrize(
    "people",
    [
        [],
        ["Ann", "Ann"],
    ],
)
def test_invalid_people_raises(people):
    with pytest.raises(ValueError):
        split_bill([], people)


def test_unknown_sharer_raises():
    items = [{"name": "soup", "price_cents": 500, "shared_by": ["Eve"]}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann", "Bob"])


@pytest.mark.parametrize("bad_price", [-1, 5.0, "500", True, False, None])
def test_invalid_price_cents_raises(bad_price):
    items = [{"name": "soup", "price_cents": bad_price, "shared_by": []}]
    with pytest.raises(ValueError):
        split_bill(items, ["Ann"])


@pytest.mark.parametrize("bad_percent", [-1, "-0.01", "abc", None, True, float("nan"), float("inf")])
def test_invalid_percent_raises(bad_percent):
    with pytest.raises(ValueError):
        split_bill([], ["Ann"], tip_percent=bad_percent)
    with pytest.raises(ValueError):
        split_bill([], ["Ann"], tax_percent=bad_percent)


def test_format_summary():
    shares = {"Ann": 1205, "Bob": 0, "Cal": 99}
    expected = "Ann: $12.05\nBob: $0.00\nCal: $0.99\nTotal: $13.04"
    assert format_summary(shares) == expected
