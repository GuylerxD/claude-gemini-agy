"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, label: str) -> Decimal:
    """Parse a non-negative finite percentage using Decimal."""
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a non-negative number, got {value!r}")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{label} must be a non-negative number, got {value!r}") from exc
    if not dec.is_finite() or dec < 0:
        raise ValueError(f"{label} must be a non-negative finite number, got {value!r}")
    return dec


def _validate_people(people: list[str]) -> set[str]:
    """Validate that people is non-empty and contains no duplicates."""
    if not people:
        raise ValueError("people must not be empty")
    seen: set[str] = set()
    for person in people:
        if person in seen:
            raise ValueError(f"duplicate person in people: {person!r}")
        seen.add(person)
    return seen


def _spread_amount(total_cents: int, subtotals: list[int], bill_subtotal: int) -> list[int]:
    """Spread total_cents over people in proportion to subtotals via largest remainder."""
    if total_cents == 0 or bill_subtotal == 0:
        return [0] * len(subtotals)

    floors: list[int] = []
    remainders: list[int] = []
    for sub in subtotals:
        floor_val, rem = divmod(total_cents * sub, bill_subtotal)
        floors.append(floor_val)
        remainders.append(rem)

    missing = total_cents - sum(floors)
    order = sorted(range(len(subtotals)), key=lambda i: (-remainders[i], i))
    for idx in order[:missing]:
        floors[idx] += 1
    return floors


def _format_cents(cents: int) -> str:
    """Format integer cents as $<dollars>.<cents>."""
    if cents < 0:
        abs_c = -cents
        return f"-${abs_c // 100}.{abs_c % 100:02d}"
    return f"${cents // 100}.{cents % 100:02d}"


def split_bill(items: list[dict], people: list[str], tip_percent=0, tax_percent=0) -> dict[str, int]:
    """Split items, tax, and tip among people in whole cents."""
    people_set = _validate_people(people)
    tip_pct = _parse_percent(tip_percent, "tip_percent")
    tax_pct = _parse_percent(tax_percent, "tax_percent")

    subtotals_map = {person: 0 for person in people}
    bill_subtotal = 0

    for item in items:
        price = item["price_cents"]
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise ValueError(f"price_cents must be a non-negative int, got {price!r}")

        shared_by = item["shared_by"]
        if shared_by:
            for sharer in shared_by:
                if sharer not in people_set:
                    raise ValueError(f"sharer {sharer!r} is not in people")
            sharer_set = set(shared_by)
            sharers = [person for person in people if person in sharer_set]
        else:
            sharers = list(people)

        quotient, remainder = divmod(price, len(sharers))
        for idx, person in enumerate(sharers):
            subtotals_map[person] += quotient + (1 if idx < remainder else 0)
        bill_subtotal += price

    if bill_subtotal == 0:
        return {person: 0 for person in people}

    hundred = Decimal(100)
    bill_tax = int((Decimal(bill_subtotal) * tax_pct / hundred).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    bill_tip = int((Decimal(bill_subtotal) * tip_pct / hundred).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    subtotals_list = [subtotals_map[person] for person in people]
    tax_shares = _spread_amount(bill_tax, subtotals_list, bill_subtotal)
    tip_shares = _spread_amount(bill_tip, subtotals_list, bill_subtotal)

    return {
        person: subtotals_list[idx] + tax_shares[idx] + tip_shares[idx]
        for idx, person in enumerate(people)
    }


def format_summary(shares: dict[str, int]) -> str:
    """Format per-person shares and total as a multi-line currency summary."""
    lines = [f"{name}: {_format_cents(cents)}" for name, cents in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
