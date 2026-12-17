"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, label: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a non-negative number, got bool")
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{label} must be a number, got {value!r}") from exc
    if not dec.is_finite() or dec < 0:
        raise ValueError(f"{label} must be a non-negative finite number, got {value!r}")
    return dec


def _spread_amount(total_amount: int, subtotals: list[int], bill_subtotal: int) -> list[int]:
    if total_amount == 0 or bill_subtotal == 0:
        return [0] * len(subtotals)
    floors = [(total_amount * sub) // bill_subtotal for sub in subtotals]
    remainders = [(total_amount * sub) % bill_subtotal for sub in subtotals]
    missing = total_amount - sum(floors)
    order = sorted(range(len(subtotals)), key=lambda i: (-remainders[i], i))
    for i in order[:missing]:
        floors[i] += 1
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
    bill_subtotal = 0

    for item in items:
        price = item["price_cents"]
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise ValueError(f"price_cents must be a non-negative int, got {price!r}")

        raw_shared = item["shared_by"]
        for sharer in raw_shared:
            if sharer not in people_set:
                raise ValueError(f"sharer {sharer!r} is not in people")

        if not raw_shared:
            sharers = people
        else:
            sharer_set = set(raw_shared)
            sharers = [person for person in people if person in sharer_set]

        base, rem = divmod(price, len(sharers))
        for idx, sharer in enumerate(sharers):
            subtotals[sharer] += base + (1 if idx < rem else 0)
        bill_subtotal += price

    if bill_subtotal == 0:
        return {person: 0 for person in people}

    subtotal_dec = Decimal(bill_subtotal)
    bill_tax = int((subtotal_dec * tax_dec / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    bill_tip = int((subtotal_dec * tip_dec / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    sub_list = [subtotals[person] for person in people]
    taxes = _spread_amount(bill_tax, sub_list, bill_subtotal)
    tips = _spread_amount(bill_tip, sub_list, bill_subtotal)

    return {
        person: sub_list[i] + taxes[i] + tips[i]
        for i, person in enumerate(people)
    }


def _format_cents(cents: int) -> str:
    return f"${cents // 100}.{cents % 100:02d}"


def format_summary(shares: dict[str, int]) -> str:
    """Format per-person shares and total as a multi-line summary."""
    lines = [f"{name}: {_format_cents(cents)}" for name, cents in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
