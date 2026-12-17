"""Claude's reference implementation of DESIGN.md, used only to validate the hidden tests."""
from __future__ import annotations
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


def _pct(x, label):
    if isinstance(x, bool):
        raise ValueError(f"{label} must be a number")
    try:
        d = Decimal(str(x))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{label} must be a number, got {x!r}")
    if not d.is_finite() or d < 0:
        raise ValueError(f"{label} must be a non-negative number, got {x!r}")
    return d


def _spread(amount, weights, people):
    total = sum(weights.values())
    if amount == 0 or total == 0:
        return {p: 0 for p in people}
    # Exact integer arithmetic. (v1 used Decimal division: at 28 significant digits a big share keeps fewer
    # fraction digits than a small one, so exact ties like 341.333... vs 8.333... broke against people order.)
    qr = {p: divmod(amount * weights[p], total) for p in people}
    base = {p: qr[p][0] for p in people}
    missing = amount - sum(base.values())
    order = sorted(range(len(people)), key=lambda i: (-qr[people[i]][1], i))
    for i in order[:missing]:
        base[people[i]] += 1
    return base


def split_bill(items, people, tip_percent=0, tax_percent=0):
    if not people:
        raise ValueError("people is empty")
    if len(set(people)) != len(people):
        raise ValueError("duplicate person")
    tip, tax = _pct(tip_percent, "tip_percent"), _pct(tax_percent, "tax_percent")
    pos = {p: i for i, p in enumerate(people)}
    sub = {p: 0 for p in people}
    for it in items:
        price = it["price_cents"]
        if not isinstance(price, int) or isinstance(price, bool) or price < 0:
            raise ValueError(f"bad price_cents {price!r}")
        sharers = it.get("shared_by") or list(people)
        for s in sharers:
            if s not in pos:
                raise ValueError(f"unknown sharer {s!r}")
        sharers = sorted(set(sharers), key=pos.__getitem__)
        q, r = divmod(price, len(sharers))
        for i, s in enumerate(sharers):
            sub[s] += q + (1 if i < r else 0)
    bill = sum(sub.values())
    rnd = lambda d: int(d.quantize(Decimal(1), rounding=ROUND_HALF_UP))
    tax_c, tip_c = rnd(Decimal(bill) * tax / 100), rnd(Decimal(bill) * tip / 100)
    if bill == 0:
        tax_c = tip_c = 0
    ts, ps = _spread(tax_c, sub, people), _spread(tip_c, sub, people)
    return {p: sub[p] + ts[p] + ps[p] for p in people}


def format_summary(shares):
    f = lambda c: f"${c // 100}.{c % 100:02d}"
    return "\n".join([f"{n}: {f(c)}" for n, c in shares.items()] + [f"Total: {f(sum(shares.values()))}"])
