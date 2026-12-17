"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, name: str) -> Decimal:
    """Parse a non-negative finite Decimal percentage from a number or numeric string."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative number, got bool")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{name} must be a number, got {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    if dec < 0:
        raise ValueError(f"{name} must not be negative, got {value!r}")
    return dec


def _spread_by_subtotal(total_cents: int, subtotals: list[int], bill_subtotal: int) -> list[int]:
    """Spread total_cents across people in proportion to subtotals using largest remainder."""
    if total_cents == 0 or bill_subtotal == 0:
        return [0] * len(subtotals)

    floors: list[int] = []
    remainders: list[int] = []
    for sub in subtotals:
        floor_share, rem = divmod(total_cents * sub, bill_subtotal)
        floors.append(floor_share)
        remainders.append(rem)

    missing = total_cents - sum(floors)
    if missing > 0:
        # Largest remainder first; ties broken by people order (smaller index).
        order = sorted(range(len(subtotals)), key=lambda i: (-remainders[i], i))
        for idx in order[:missing]:
            floors[idx] += 1

    return floors


def _format_cents(cents: int) -> str:
    """Format whole cents as $<dollars>.<cents>."""
    dollars, rem = divmod(cents, 100)
    return f"${dollars}.{rem:02d}"


def split_bill(
    items: list[dict],
    people: list[str],
    tip_percent=0,
    tax_percent=0,
) -> dict[str, int]:
    """Split a restaurant bill between people, exactly, in whole cents."""
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people must not contain duplicate names")

    tip_dec = _parse_percent(tip_percent, "tip_percent")
    tax_dec = _parse_percent(tax_percent, "tax_percent")

    people_index = {person: idx for idx, person in enumerate(people)}
    subtotals = [0] * len(people)
    bill_subtotal = 0

    for item in items:
        price = item.get("price_cents")
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise ValueError(f"price_cents must be a non-negative int, got {price!r}")

        shared_by = item.get("shared_by", [])
        if shared_by:
            sharer_indices_set: set[int] = set()
            for sharer in shared_by:
                if sharer not in people_index:
                    raise ValueError(f"sharer {sharer!r} is not in people")
                sharer_indices_set.add(people_index[sharer])
            sharer_indices = sorted(sharer_indices_set)
        else:
            sharer_indices = list(range(len(people)))

        base, extra = divmod(price, len(sharer_indices))
        for pos, person_idx in enumerate(sharer_indices):
            subtotals[person_idx] += base + (1 if pos < extra else 0)
        bill_subtotal += price

    if bill_subtotal == 0:
        return {person: 0 for person in people}

    subtotal_dec = Decimal(bill_subtotal)
    hundred = Decimal(100)
    bill_tax = int((subtotal_dec * tax_dec / hundred).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    bill_tip = int((subtotal_dec * tip_dec / hundred).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    tax_shares = _spread_by_subtotal(bill_tax, subtotals, bill_subtotal)
    tip_shares = _spread_by_subtotal(bill_tip, subtotals, bill_subtotal)

    return {
        person: subtotals[idx] + tax_shares[idx] + tip_shares[idx]
        for idx, person in enumerate(people)
    }


def format_summary(shares: dict[str, int]) -> str:
    """Format per-person shares and total as a multi-line summary string."""
    lines = [f"{name}: {_format_cents(cents)}" for name, cents in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
