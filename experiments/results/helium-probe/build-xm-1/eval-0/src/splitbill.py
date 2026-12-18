"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative number, got {value!r}")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{name} must be a non-negative number, got {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    if dec < 0:
        raise ValueError(f"{name} must not be negative, got {value!r}")
    return dec


def _spread_largest_remainder(total_cents: int, weights: list[int], weight_sum: int) -> list[int]:
    """Spread total_cents across indices proportionally to weights using exact integer arithmetic."""
    shares: list[int] = []
    remainders: list[int] = []
    for w in weights:
        q, r = divmod(total_cents * w, weight_sum)
        shares.append(q)
        remainders.append(r)

    missing = total_cents - sum(shares)
    if missing:
        order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
        for i in order[:missing]:
            shares[i] += 1
    return shares


def _format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    dollars, rem = divmod(abs(cents), 100)
    return f"{sign}${dollars}.{rem:02d}"


def split_bill(items: list[dict], people: list[str], tip_percent=0, tax_percent=0) -> dict[str, int]:
    if not people:
        raise ValueError("people must not be empty")

    people_index: dict[str, int] = {}
    for idx, person in enumerate(people):
        if person in people_index:
            raise ValueError(f"duplicate person name: {person!r}")
        people_index[person] = idx

    tip_pct = _parse_percent(tip_percent, "tip_percent")
    tax_pct = _parse_percent(tax_percent, "tax_percent")

    subtotals = [0] * len(people)

    for item in items:
        price = item["price_cents"]
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise ValueError(f"price_cents must be a non-negative int, got {price!r}")

        shared_by = item["shared_by"]
        if not shared_by:
            sharer_indices = list(range(len(people)))
        else:
            seen: set[int] = set()
            for name in shared_by:
                if name not in people_index:
                    raise ValueError(f"sharer {name!r} is not in people")
                seen.add(people_index[name])
            sharer_indices = sorted(seen)

        q, r = divmod(price, len(sharer_indices))
        for pos, idx in enumerate(sharer_indices):
            subtotals[idx] += q + (1 if pos < r else 0)

    bill_subtotal = sum(subtotals)
    if bill_subtotal == 0:
        return {person: 0 for person in people}

    bill_tax = int(
        (Decimal(bill_subtotal) * tax_pct / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    bill_tip = int(
        (Decimal(bill_subtotal) * tip_pct / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )

    tax_shares = _spread_largest_remainder(bill_tax, subtotals, bill_subtotal)
    tip_shares = _spread_largest_remainder(bill_tip, subtotals, bill_subtotal)

    return {
        person: subtotals[i] + tax_shares[i] + tip_shares[i]
        for i, person in enumerate(people)
    }


def format_summary(shares: dict[str, int]) -> str:
    lines = [f"{name}: {_format_cents(cents)}" for name, cents in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
