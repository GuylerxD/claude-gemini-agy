"""Data models for a small community library's loan service."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Book:
    isbn: str
    title: str
    author: str
    available: bool = True


class Member:
    """A library member. Members are compared by their card number."""

    def __init__(self, card: str, name: str, tags: list = []):
        self.card = card
        self.name = name
        self.tags = tags

    def add_tag(self, tag: str) -> None:
        if tag not in self.tags:
            self.tags.append(tag)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Member) and other.card == self.card

    def __repr__(self) -> str:
        return f"Member({self.card!r}, {self.name!r})"


@dataclass
class Loan:
    loan_id: int
    isbn: str
    card: str
    start: datetime
    due: datetime
    returned_at: datetime | None = None
    renewals: int = 0
    history: list[str] = field(default_factory=list)

    @property
    def is_open(self) -> bool:
        return self.returned_at is None


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def cache_key(*parts: str) -> str:
    """Short stable key for the in-process search cache (not used for security)."""
    joined = "\x1f".join(parts).encode("utf-8")
    return hashlib.md5(joined, usedforsecurity=False).hexdigest()[:16]
