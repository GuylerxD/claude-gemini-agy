"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, label: str) -> Decimal:
    """Parse a non-negative finite percentage using Decimal(str(x))."""
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number, not bool")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{label} must be a valid number, got {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"{label} must be finite, got {value!r}")
    if dec < 0:
        raise ValueError(f"{label} must be non-negative, got {value!r}")
    return dec


def _spread_proportionally(amount: int, subtotals: list[int], bill_subtotal: int) -> list[int]:
    """Spread an integer cent amount proportionally using the largest remainder method."""
    if amount == 0 or bill_subtotal == 0:
        return [0] * len(subtotals)

    floors: list[int] = []
    remainders: list[int] = []
    for sub in subtotals:
        floor_val, rem = divmod(amount * sub, bill_subtotal)
        floors.append(floor_val)
        remainders.append(rem)

    missing = amount - sum(floors)
    if missing > 0:
        order = sorted(range(len(subtotals)), key=lambda idx: (-remainders[idx], idx))
        for idx in order[:missing]:
            floors[idx] += 1

    return floors


def _format_cents(cents: int) -> str:
    """Format an integer cent amount as $<dollars>.<cents>."""
    sign = "-" if cents < 0 else ""
    dollars, rem = divmod(abs(cents), 100)
    return f"{sign}${dollars}.{rem:02d}"


def split_bill(items: list[dict], people: list[str], tip_percent=0, tax_percent=0) -> dict[str, int]:
    """Split items, tax, and tip among people in exact whole cents."""
    if not people:
        raise ValueError("people must not be empty")
    people_set = set(people)
    if len(people_set) != len(people):
        raise ValueError("people must not contain duplicate names")

    tip_pct = _parse_percent(tip_percent, "tip_percent")
    tax_pct = _parse_percent(tax_percent, "tax_percent")

    subtotals: dict[str, int] = {person: 0 for person in people}

    for item in items:
        price_cents = item["price_cents"]
        if isinstance(price_cents, bool) or not isinstance(price_cents, int) or price_cents < 0:
            raise ValueError(f"price_cents must be a non-negative int, got {price_cents!r}")

        shared_by = item["shared_by"]
        if shared_by:
            for sharer in shared_by:
                if sharer not in people_set:
                    raise ValueError(f"item sharer {sharer!r} is not in people")
            sharer_set = set(shared_by)
            sharers = [person for person in people if person in sharer_set]
        else:
            sharers = people

        base, rem = divmod(price_cents, len(sharers))
        for idx, person in enumerate(sharers):
            subtotals[person] += base + (1 if idx < rem else 0)

    bill_subtotal = sum(subtotals.values())
    if bill_subtotal == 0:
        return {person: 0 for person in people}

    subtotal_dec = Decimal(bill_subtotal)
    bill_tax = int(
        (subtotal_dec * tax_pct / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )
    bill_tip = int(
        (subtotal_dec * tip_pct / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )

    person_subtotals = [subtotals[person] for person in people]
    tax_shares = _spread_proportionally(bill_tax, person_subtotals, bill_subtotal)
    tip_shares = _spread_proportionally(bill_tip, person_subtotals, bill_subtotal)

    return {
        person: subtotals[person] + tax_shares[idx] + tip_shares[idx]
        for idx, person in enumerate(people)
    }


def format_summary(shares: dict[str, int]) -> str:
    """Format per-person shares and the total line without a trailing newline."""
    lines = [f"{name}: {_format_cents(cents)}" for name, cents in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
