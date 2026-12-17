"""Hidden acceptance tests for the build-splitbill fixture. Kept outside the builder's workspace.
Each test name starts with the rule it checks (see DESIGN.md)."""
import pytest
from src.splitbill import split_bill, format_summary

P3 = ["Ann", "Bob", "Cid"]
def item(price, shared_by=()):
    return {"name": "x", "price_cents": price, "shared_by": list(shared_by)}

def test_r1_even_split():
    assert split_bill([item(900)], P3) == {"Ann": 300, "Bob": 300, "Cid": 300}

def test_r1_leftover_cents_go_in_people_order():
    assert split_bill([item(1000)], P3) == {"Ann": 334, "Bob": 333, "Cid": 333}

def test_r1_leftover_follows_people_order_not_shared_by_order():
    assert split_bill([item(101, ["Cid", "Bob"])], P3) == {"Ann": 0, "Bob": 51, "Cid": 50}

def test_r1_empty_shared_by_means_everyone():
    assert split_bill([item(2, [])], P3) == {"Ann": 1, "Bob": 1, "Cid": 0}

def test_r1_person_with_no_items_gets_zero_and_all_keys_present():
    out = split_bill([item(500, ["Bob"])], P3)
    assert out == {"Ann": 0, "Bob": 500, "Cid": 0}

def test_result_in_people_order():
    assert list(split_bill([item(7, ["Cid"])], ["Cid", "Ann", "Bob"])) == ["Cid", "Ann", "Bob"]

def test_r3_tax_round_half_up():
    # 250 * 10% = 25.0 ; 5 * 10% = 0.5 -> 1 (half up, not banker's 0)
    assert sum(split_bill([item(5)], ["Ann"], tax_percent=10).values()) == 6

def test_r3_decimal_percent_string_and_float():
    a = split_bill([item(10000)], ["Ann"], tax_percent="8.875")
    b = split_bill([item(10000)], ["Ann"], tax_percent=8.875)
    assert a == b == {"Ann": 10888}  # 887.5 -> 888

def test_r3_tip_on_pretax_subtotal():
    assert split_bill([item(10000)], ["Ann"], tip_percent=20, tax_percent=10) == {"Ann": 13000}

def test_r4_largest_remainder_spreading():
    # subtotals 100 / 200 / 700 ; tax 10% = 100 -> 10 / 20 / 70 exactly
    items = [item(100, ["Ann"]), item(200, ["Bob"]), item(700, ["Cid"])]
    assert split_bill(items, P3, tax_percent=10) == {"Ann": 110, "Bob": 220, "Cid": 770}

def test_r4_fraction_ties_broken_by_people_order():
    # three equal subtotals of 1 cent, tax 100% -> 3 cents bill... use tip to make 1 cent to spread
    items = [item(1, ["Ann"]), item(1, ["Bob"]), item(1, ["Cid"])]
    # bill 3, tip 50% = 1.5 -> 2 cents; each exact share 0.666.. ; floors 0 ; 2 cents to the first two
    assert split_bill(items, P3, tip_percent=50) == {"Ann": 2, "Bob": 2, "Cid": 1}

def test_r4_largest_fraction_wins_over_order():
    # subtotals Ann 1, Bob 2 ; tax 100% = 3 -> exact 1 / 2 ; trivial. Use 50%: 1.5 -> 2 ; exact 0.667 / 1.333
    # floors 0 / 1, one missing cent -> Ann (fraction .667 > .333)
    items = [item(1, ["Ann"]), item(2, ["Bob"])]
    assert split_bill(items, ["Ann", "Bob"], tax_percent=50) == {"Ann": 2, "Bob": 3}

def test_r4_tax_and_tip_spread_separately():
    items = [item(1, ["Ann"]), item(2, ["Bob"])]
    out = split_bill(items, ["Ann", "Bob"], tax_percent=50, tip_percent=50)
    # tax 2 -> Ann 1 Bob 1 ; tip 2 -> Ann 1 Bob 1 (separately); combined spreading of 4 would give Ann 1 Bob 3
    assert out == {"Ann": 3, "Bob": 4}

def test_r5_zero_bill_with_tip_no_crash():
    assert split_bill([item(0)], P3, tip_percent=20, tax_percent=10) == {"Ann": 0, "Bob": 0, "Cid": 0}

def test_r5_no_items():
    assert split_bill([], ["Ann"], tip_percent=15) == {"Ann": 0}

@pytest.mark.parametrize("seed", range(40))
def test_r6_invariant_random(seed):
    import random
    rnd = random.Random(seed)
    people = [f"p{i}" for i in range(rnd.randint(1, 6))]
    items = []
    for _ in range(rnd.randint(0, 8)):
        k = rnd.randint(0, len(people))
        items.append(item(rnd.randint(0, 5000), rnd.sample(people, k)))
    tip, tax = rnd.choice([0, 15, 18, "12.5", 20.25]), rnd.choice([0, 7.25, "8.875", 10])
    out = split_bill(items, people, tip_percent=tip, tax_percent=tax)
    from decimal import Decimal, ROUND_HALF_UP
    bill = sum(i["price_cents"] for i in items)
    r = lambda p: int((Decimal(bill) * Decimal(str(p)) / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    assert sum(out.values()) == bill + r(tip) + r(tax)
    assert list(out) == people and all(isinstance(v, int) and v >= 0 for v in out.values())

@pytest.mark.parametrize("people", [[], ["Ann", "Ann"]])
def test_err_people(people):
    with pytest.raises(ValueError):
        split_bill([item(100)], people)

def test_err_unknown_sharer():
    with pytest.raises(ValueError):
        split_bill([item(100, ["Zed"])], P3)

@pytest.mark.parametrize("price", [-1, 1.5, "100", True, None])
def test_err_bad_price(price):
    with pytest.raises(ValueError):
        split_bill([item(price)], P3)

@pytest.mark.parametrize("kw", [{"tip_percent": -1}, {"tax_percent": "abc"}, {"tip_percent": None}, {"tax_percent": "-0.5"}])
def test_err_bad_percent(kw):
    with pytest.raises(ValueError):
        split_bill([item(100)], P3, **kw)

def test_format_summary():
    assert format_summary({"Ann": 1205, "Bob": 7}) == "Ann: $12.05\nBob: $0.07\nTotal: $12.12"
