# Design note: `split_bill`

Goal: split a restaurant bill between people, exactly, in whole cents.

## API (file `src/splitbill.py`)

```python
def split_bill(items: list[dict], people: list[str], tip_percent=0, tax_percent=0) -> dict[str, int]
def format_summary(shares: dict[str, int]) -> str
```

- `items`: each is `{"name": str, "price_cents": int, "shared_by": list[str]}`. An empty `shared_by` means everyone in `people`.
- `people`: the diners, in seating order. This order breaks every tie below.
- `tip_percent`, `tax_percent`: numbers or numeric strings, e.g. `18`, `8.875`, `"7.25"`. Use `decimal.Decimal(str(x))`, never float maths.
- Returns `{person: total_cents}` for every person in `people`, in `people` order (dict insertion order). A person with no items gets 0.

## Rules
1. **Item split.** Each item's `price_cents` is divided equally among its sharers. Leftover cents go one each to the sharers who come first in `people` order (not `shared_by` order).
2. **Subtotal** of a person = sum of their item shares. Bill subtotal = sum of all `price_cents`.
3. **Bill tax** = bill subtotal x tax_percent / 100, rounded to a whole cent, half up (ROUND_HALF_UP). **Bill tip** = bill subtotal x tip_percent / 100, rounded the same way. Tip is on the pre-tax subtotal.
4. **Spreading tax and tip.** Tax is spread over people in proportion to their subtotals, by the largest remainder method: each person first gets the floor of their exact share; the cents still missing go one each to the people with the largest fractional parts; equal fractions are broken by `people` order. Tip is spread the same way, separately.
5. If the bill subtotal is 0, tax and tip are 0 and everyone owes 0 (no division by zero).
6. **Invariant:** the returned values always sum to exactly subtotal + tax + tip.

## Errors (raise `ValueError` with a clear message)
- `people` empty, or a name appears twice.
- An item's sharer is not in `people`.
- `price_cents` not an int (bool doesn't count as int) or negative.
- A percent that is negative or not a number.

## `format_summary`
One line per person, `"<name>: $<dollars>.<cents>"` (e.g. `Ann: $12.05`), in dict order, then a final line `"Total: $<sum>"`. Lines joined with `\n`, no trailing newline.

## Tests
Add tests in `tests/test_splitbill.py` covering every rule and every error above.
