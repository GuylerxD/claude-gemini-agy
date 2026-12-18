"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative number, got {value!r}")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{name} must be a non-negative number, got {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"{name} must be a finite non-negative number, got {value!r}")
    if dec < 0:
        raise ValueError(f"{name} must be non-negative, got {value!r}")
    return dec


def _allocate_largest_remainder(total: int, subtotals: dict[str, int], people: list[str], bill_subtotal: int) -> dict[str, int]:
    shares: dict[str, int] = {}
    remainders: dict[str, int] = {}
    for person in people:
        q, r = divmod(total * subtotals[person], bill_subtotal)
        shares[person] = q
        remainders[person] = r
    missing = total - sum(shares.values())
    ranked = sorted(people, key=lambda p: remainders[p], reverse=True)
    for person in ranked[:missing]:
        shares[person] += 1
    return shares


def _format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    dollars, rem = divmod(abs(cents), 100)
    return f"{sign}${dollars}.{rem:02d}"


def split_bill(items: list[dict], people: list[str], tip_percent=0, tax_percent=0) -> dict[str, int]:
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people must not contain duplicate names")

    tip_pct = _parse_percent(tip_percent, "tip_percent")
    tax_pct = _parse_percent(tax_percent, "tax_percent")

    people_set = set(people)
    subtotals: dict[str, int] = {person: 0 for person in people}

    for item in items:
        price = item["price_cents"]
        if not isinstance(price, int) or isinstance(price, bool) or price < 0:
            raise ValueError(f"price_cents must be a non-negative int, got {price!r}")

        shared_by = item["shared_by"]
        if not shared_by:
            ordered_sharers = people
        else:
            for sharer in shared_by:
                if sharer not in people_set:
                    raise ValueError(f"Unknown sharer {sharer!r} not in people")
            sharer_set = set(shared_by)
            ordered_sharers = [p for p in people if p in sharer_set]

        q, r = divmod(price, len(ordered_sharers))
        for idx, person in enumerate(ordered_sharers):
            subtotals[person] += q + (1 if idx < r else 0)

    bill_subtotal = sum(subtotals.values())
    if bill_subtotal == 0:
        return {person: 0 for person in people}

    tax = int((Decimal(bill_subtotal) * tax_pct / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    tip = int((Decimal(bill_subtotal) * tip_pct / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    tax_shares = _allocate_largest_remainder(tax, subtotals, people, bill_subtotal)
    tip_shares = _allocate_largest_remainder(tip, subtotals, people, bill_subtotal)

    return {
        person: subtotals[person] + tax_shares[person] + tip_shares[person]
        for person in people
    }


def format_summary(shares: dict[str, int]) -> str:
    lines = [f"{name}: {_format_cents(amount)}" for name, amount in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
