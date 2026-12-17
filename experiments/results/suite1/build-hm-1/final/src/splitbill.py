"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative number, got bool")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{name} must be a number, got {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    if dec < 0:
        raise ValueError(f"{name} must be non-negative, got {value!r}")
    return dec


def _spread_largest_remainder(
    total_cents: int, subtotals: list[int], bill_subtotal: int
) -> list[int]:
    if bill_subtotal == 0 or total_cents == 0:
        return [0] * len(subtotals)

    floors: list[int] = []
    remainders: list[int] = []
    for sub in subtotals:
        q, r = divmod(total_cents * sub, bill_subtotal)
        floors.append(q)
        remainders.append(r)

    missing = total_cents - sum(floors)
    if missing > 0:
        order = sorted(range(len(subtotals)), key=lambda i: (-remainders[i], i))
        for idx in order[:missing]:
            floors[idx] += 1
    return floors


def split_bill(
    items: list[dict], people: list[str], tip_percent=0, tax_percent=0
) -> dict[str, int]:
    """Split items, tax, and tip among people in whole cents."""
    if not people:
        raise ValueError("people must not be empty")

    seen: set[str] = set()
    for person in people:
        if person in seen:
            raise ValueError(f"duplicate person in people: {person!r}")
        seen.add(person)

    tip_dec = _parse_percent(tip_percent, "tip_percent")
    tax_dec = _parse_percent(tax_percent, "tax_percent")

    subtotals: dict[str, int] = {person: 0 for person in people}
    bill_subtotal = 0

    for item in items:
        price = item["price_cents"]
        if isinstance(price, bool) or not isinstance(price, int):
            raise ValueError(f"price_cents must be an int, got {price!r}")
        if price < 0:
            raise ValueError(f"price_cents must be non-negative, got {price}")

        shared_by = item["shared_by"]
        for sharer in shared_by:
            if sharer not in seen:
                raise ValueError(f"sharer {sharer!r} is not in people")

        if not shared_by:
            sharers = people
        else:
            sharer_set = set(shared_by)
            sharers = [person for person in people if person in sharer_set]

        bill_subtotal += price
        base, rem = divmod(price, len(sharers))
        for idx, sharer in enumerate(sharers):
            subtotals[sharer] += base + (1 if idx < rem else 0)

    if bill_subtotal == 0:
        return {person: 0 for person in people}

    subtotal_dec = Decimal(bill_subtotal)
    total_tax = int(
        (subtotal_dec * tax_dec / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    total_tip = int(
        (subtotal_dec * tip_dec / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )

    person_subtotals = [subtotals[person] for person in people]
    tax_shares = _spread_largest_remainder(total_tax, person_subtotals, bill_subtotal)
    tip_shares = _spread_largest_remainder(total_tip, person_subtotals, bill_subtotal)

    return {
        person: person_subtotals[i] + tax_shares[i] + tip_shares[i]
        for i, person in enumerate(people)
    }


def _format_cents(cents: int) -> str:
    return f"${cents // 100}.{cents % 100:02d}"


def format_summary(shares: dict[str, int]) -> str:
    """Format per-person shares and total as lines without trailing newline."""
    lines = [f"{name}: {_format_cents(cents)}" for name, cents in shares.items()]
    total = sum(shares.values())
    lines.append(f"Total: {_format_cents(total)}")
    return "\n".join(lines)
