"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def _parse_percent(value: object, label: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a non-negative number, got {value!r}")
    try:
        dec = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{label} must be a non-negative number, got {value!r}") from exc
    if not dec.is_finite() or dec < 0:
        raise ValueError(f"{label} must be a non-negative finite number, got {value!r}")
    return dec


def _spread(total_cents: int, subtotals: list[int], bill_subtotal: int) -> list[int]:
    if total_cents == 0:
        return [0] * len(subtotals)

    floors = [(total_cents * sub) // bill_subtotal for sub in subtotals]
    remainders = [(total_cents * sub) % bill_subtotal for sub in subtotals]
    missing = total_cents - sum(floors)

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
    if not people:
        raise ValueError("people must not be empty")

    people_set: set[str] = set()
    for person in people:
        if person in people_set:
            raise ValueError(f"Duplicate person in people: {person!r}")
        people_set.add(person)

    tip_dec = _parse_percent(tip_percent, "tip_percent")
    tax_dec = _parse_percent(tax_percent, "tax_percent")

    subtotals_by_person: dict[str, int] = {person: 0 for person in people}
    bill_subtotal = 0

    for item in items:
        price = item["price_cents"]
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise ValueError(
                f"price_cents must be a non-negative int, got {price!r}"
            )

        raw_sharers = item["shared_by"]
        if not raw_sharers:
            sharers = list(people)
        else:
            sharer_set: set[str] = set()
            for sharer in raw_sharers:
                if sharer not in people_set:
                    raise ValueError(f"Item sharer {sharer!r} is not in people")
                sharer_set.add(sharer)
            sharers = [person for person in people if person in sharer_set]

        base, rem = divmod(price, len(sharers))
        for idx, sharer in enumerate(sharers):
            subtotals_by_person[sharer] += base + (1 if idx < rem else 0)
        bill_subtotal += price

    if bill_subtotal == 0:
        return {person: 0 for person in people}

    bill_tax = int(
        (Decimal(bill_subtotal) * tax_dec / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    bill_tip = int(
        (Decimal(bill_subtotal) * tip_dec / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )

    subtotal_list = [subtotals_by_person[person] for person in people]
    tax_shares = _spread(bill_tax, subtotal_list, bill_subtotal)
    tip_shares = _spread(bill_tip, subtotal_list, bill_subtotal)

    return {
        person: subtotal_list[i] + tax_shares[i] + tip_shares[i]
        for i, person in enumerate(people)
    }


def _format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    dollars, rem = divmod(abs(cents), 100)
    return f"{sign}${dollars}.{rem:02d}"


def format_summary(shares: dict[str, int]) -> str:
    lines = [f"{name}: {_format_cents(cents)}" for name, cents in shares.items()]
    lines.append(f"Total: {_format_cents(sum(shares.values()))}")
    return "\n".join(lines)
