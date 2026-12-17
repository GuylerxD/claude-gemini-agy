"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, name: str) -> Decimal:
    """Parse a non-negative finite percentage from a number or numeric string."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative number, got bool")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{name} must be a non-negative number: {value!r}") from exc
    if not dec.is_finite() or dec < 0:
        raise ValueError(f"{name} must be a non-negative finite number: {value!r}")
    return dec


def _spread_proportionally(
    total_cents: int,
    subtotals: dict[str, int],
    people: list[str],
    bill_subtotal: int,
) -> dict[str, int]:
    """Spread total_cents across people in proportion to subtotals (largest remainder)."""
    floors: dict[str, int] = {}
    remainders: list[tuple[int, int, str]] = []

    for idx, person in enumerate(people):
        floor_val, rem_num = divmod(total_cents * subtotals[person], bill_subtotal)
        floors[person] = floor_val
        remainders.append((-rem_num, idx, person))

    missing = total_cents - sum(floors.values())
    if missing > 0:
        remainders.sort()
        for _, _, person in remainders[:missing]:
            floors[person] += 1

    return floors


def split_bill(
    items: list[dict],
    people: list[str],
    tip_percent=0,
    tax_percent=0,
) -> dict[str, int]:
    """Split a restaurant bill between people in whole cents."""
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people must not contain duplicate names")

    tip_dec = _parse_percent(tip_percent, "tip_percent")
    tax_dec = _parse_percent(tax_percent, "tax_percent")

    people_set = set(people)
    subtotals: dict[str, int] = {person: 0 for person in people}

    for item in items:
        price = item["price_cents"]
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise ValueError(f"price_cents must be a non-negative int: {price!r}")

        raw_shared_by = item["shared_by"]
        if not raw_shared_by:
            sharers = list(people)
        else:
            for sharer in raw_shared_by:
                if sharer not in people_set:
                    raise ValueError(f"sharer {sharer!r} is not in people")
            sharer_set = set(raw_shared_by)
            sharers = [person for person in people if person in sharer_set]

        base, rem = divmod(price, len(sharers))
        for idx, sharer in enumerate(sharers):
            subtotals[sharer] += base + (1 if idx < rem else 0)

    bill_subtotal = sum(subtotals.values())
    if bill_subtotal == 0:
        return {person: 0 for person in people}

    hundred = Decimal(100)
    bill_tax = int(
        (Decimal(bill_subtotal) * tax_dec / hundred).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    bill_tip = int(
        (Decimal(bill_subtotal) * tip_dec / hundred).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )

    tax_shares = _spread_proportionally(bill_tax, subtotals, people, bill_subtotal)
    tip_shares = _spread_proportionally(bill_tip, subtotals, people, bill_subtotal)

    return {
        person: subtotals[person] + tax_shares[person] + tip_shares[person]
        for person in people
    }


def _format_cents(cents: int) -> str:
    return f"${cents // 100}.{cents % 100:02d}"


def format_summary(shares: dict[str, int]) -> str:
    """Format per-person shares and total as a multi-line summary."""
    lines = [f"{person}: {_format_cents(cents)}" for person, cents in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
