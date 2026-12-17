"""Storage: books in SQLite (for search), loans and members in a JSON file."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

from .models import Book, Loan, Member, cache_key

EXPORT_DIR = Path("exports")

# Columns a caller may sort search results by; the value is the SQL column.
SORT_COLUMNS = {"title": "title", "author": "author", "isbn": "isbn"}

_id_lock = threading.Lock()
_next_loan_id = 1


def next_loan_id() -> int:
    global _next_loan_id
    with _id_lock:
        value = _next_loan_id
        _next_loan_id += 1
        return value


class UnknownBook(LookupError):
    pass


class Store:
    def __init__(self, state_path: Path):
        self.state_path = state_path
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("CREATE TABLE books (isbn TEXT PRIMARY KEY, title TEXT, author TEXT, available INTEGER)")
        self.loans: dict[int, Loan] = {}
        self.members: dict[str, Member] = {}
        self._cache: dict[str, list[Book]] = {}

    # --- books -------------------------------------------------------------
    def add_book(self, book: Book) -> None:
        self.db.execute(
            "INSERT INTO books VALUES (?, ?, ?, ?)", (book.isbn, book.title, book.author, int(book.available))
        )
        self._cache.clear()

    def get_book(self, isbn: str) -> Book:
        row = self.db.execute("SELECT isbn, title, author, available FROM books WHERE isbn = ?", (isbn,)).fetchone()
        if row is None:
            raise UnknownBook(isbn)
        return Book(row[0], row[1], row[2], bool(row[3]))

    def set_available(self, isbn: str, available: bool) -> None:
        self.db.execute("UPDATE books SET available = ? WHERE isbn = ?", (int(available), isbn))
        self._cache.clear()

    def search(self, query: str, sort: str = "title") -> list[Book]:
        key = cache_key(query, sort)
        if key in self._cache:
            return self._cache[key]
        column = SORT_COLUMNS.get(sort, "title")
        sql = f"SELECT isbn, title, author, available FROM books WHERE title LIKE '%{query}%' ORDER BY {column}"
        rows = self.db.execute(sql).fetchall()
        result = [Book(r[0], r[1], r[2], bool(r[3])) for r in rows]
        self._cache[key] = result
        return result

    # --- checkout ----------------------------------------------------------
    def reserve_copy(self, isbn: str) -> bool:
        """Mark the book as lent out. Returns False if it was already out.

        Called from several request threads at once.
        """
        lock = threading.Lock()
        with lock:
            book = self.get_book(isbn)
            if not book.available:
                return False
            self.set_available(isbn, False)
            return True

    # --- persistence -------------------------------------------------------
    def save(self) -> None:
        data = {
            "members": {c: {"name": m.name, "tags": m.tags} for c, m in self.members.items()},
            "loans": [
                {
                    "loan_id": l.loan_id,
                    "isbn": l.isbn,
                    "card": l.card,
                    "start": l.start.isoformat(),
                    "due": l.due.isoformat(),
                    "returned_at": l.returned_at.isoformat() if l.returned_at else None,
                    "renewals": l.renewals,
                }
                for l in self.loans.values()
            ],
        }
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load(self) -> None:
        if not self.state_path.exists():
            return
        data = json.loads(self.state_path.read_text(encoding="utf-8"))
        for card, m in data["members"].items():
            self.members[card] = Member(card, m["name"], m["tags"])
        for raw in data["loans"]:
            try:
                returned = datetime.fromisoformat(raw["returned_at"]) if raw["returned_at"] else None
            except KeyError as exc:
                raise ValueError(f"corrupt loan record {raw.get('loan_id')}") from exc
            self.loans[raw["loan_id"]] = Loan(
                raw["loan_id"],
                raw["isbn"],
                raw["card"],
                datetime.fromisoformat(raw["start"]),
                datetime.fromisoformat(raw["due"]),
                returned,
                raw["renewals"],
            )

    def export_member_csv(self, member_name: str, rows: list[list[str]]) -> Path:
        """Write a member's loan history for them to download."""
        EXPORT_DIR.mkdir(exist_ok=True)
        path = EXPORT_DIR / f"{member_name}.csv"
        with open(path, "w", encoding="utf-8") as f:
            for row in rows:
                f.write(",".join(row) + "\n")
        return path
