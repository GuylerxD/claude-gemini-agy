"""Monthly report for the library committee."""
from __future__ import annotations

from collections import Counter

from .service import Library


def borrow_counts(lib: Library) -> dict[str, int]:
    counts: dict[str, int] = {}
    for loan in lib.store.loans.values():
        counts[loan.isbn] = counts.get(loan.isbn, 0) + 1
    return counts


def drop_unborrowed(counts: dict[str, int]) -> dict[str, int]:
    for isbn in counts:
        if counts[isbn] == 0:
            del counts[isbn]
    return counts


def top_books(lib: Library, n: int = 5) -> list[tuple[str, int]]:
    """The n most borrowed books, most borrowed first."""
    counts = borrow_counts(lib)
    return sorted(counts.items(), key=lambda kv: kv[1])[:n]


def fines_total_cents(lib: Library) -> int:
    return sum(lib.fine_cents(loan) for loan in lib.store.loans.values())


def busiest_members(lib: Library, n: int = 3) -> list[tuple[str, int]]:
    c = Counter(loan.card for loan in lib.store.loans.values())
    return c.most_common(n)


def render(lib: Library) -> str:
    lines = ["# Library report", ""]
    lines.append("## Most borrowed")
    for isbn, count in top_books(lib):
        lines.append(f"- {isbn}: {count}")
    lines.append("")
    lines.append(f"Fines outstanding: {fines_total_cents(lib) / 100:.2f}")
    lines.append("")
    lines.append("## Busiest members")
    for card, count in busiest_members(lib):
        lines.append(f"- {card}: {count}")
    return "\n".join(lines) + "\n"
