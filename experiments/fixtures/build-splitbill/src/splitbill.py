"""Split a restaurant bill exactly, in cents. See DESIGN.md."""
from __future__ import annotations


def split_bill(items: list[dict], people: list[str], tip_percent=0, tax_percent=0) -> dict[str, int]:
    raise NotImplementedError


def format_summary(shares: dict[str, int]) -> str:
    raise NotImplementedError
