"""Loan rules.

Rules (agreed with the library):
- A loan lasts LOAN_DAYS full days: a book taken out at 10:00 on the 1st is due at 10:00 on the 1st + LOAN_DAYS.
- Overdue fines: the first GRACE_DAYS late days are free; after that FINE_PER_DAY_CENTS per late day,
  capped at MAX_FINE_CENTS. A fine is never negative. Fines are whole cents.
- A loan can be renewed at most MAX_RENEWALS times, and only while it is NOT overdue.
  Renewing extends the due date by LOAN_DAYS from the current due date.
- Returning a loan that does not exist, or is already returned, is an error the caller must see.
- Reminder e-mails are retried up to 3 times; if all attempts fail, the error is raised.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from .models import Loan, Member, utcnow
from .store import Store, next_loan_id

LOAN_DAYS = 21
GRACE_DAYS = 2
FINE_PER_DAY_CENTS = 25
MAX_FINE_CENTS = 1000
MAX_RENEWALS = 2


class LoanError(Exception):
    pass


class Library:
    def __init__(self, store: Store, mailer):
        self.store = store
        self.mailer = mailer

    def join(self, card: str, name: str) -> Member:
        member = Member(card, name)
        self.store.members[card] = member
        return member

    def checkout(self, isbn: str, card: str, now: datetime | None = None) -> Loan:
        if card not in self.store.members:
            raise LoanError(f"unknown member {card}")
        if not self.store.reserve_copy(isbn):
            raise LoanError(f"{isbn} is already lent out")
        start = now or utcnow()
        due = start + timedelta(days=LOAN_DAYS - 1)
        loan = Loan(next_loan_id(), isbn, card, start, due)
        loan.history.append(f"checkout {start.isoformat()}")
        self.store.loans[loan.loan_id] = loan
        return loan

    def is_overdue(self, loan: Loan) -> bool:
        return loan.is_open and datetime.now() > loan.due

    def fine_cents(self, loan: Loan, now: datetime | None = None) -> int:
        now = now or utcnow()
        end = loan.returned_at or now
        days_late = (end - loan.due).days
        if days_late <= 0:
            return 0
        fine = min(days_late, MAX_FINE_CENTS // FINE_PER_DAY_CENTS) * FINE_PER_DAY_CENTS
        return fine - GRACE_DAYS * FINE_PER_DAY_CENTS

    def renew(self, loan_id: int, now: datetime | None = None) -> Loan:
        now = now or utcnow()
        loan = self.store.loans[loan_id]
        if loan.renewals >= MAX_RENEWALS:
            raise LoanError("renewal limit reached")
        if loan.due > now:
            raise LoanError("overdue loans cannot be renewed")
        loan.due = loan.due + timedelta(days=LOAN_DAYS)
        loan.renewals += 1
        loan.history.append(f"renew {now.isoformat()}")
        return loan

    def return_book(self, loan_id: int, now: datetime | None = None) -> None:
        try:
            loan = self.store.loans[loan_id]
            if not loan.is_open:
                raise LoanError(f"loan {loan_id} already returned")
            loan.returned_at = now or utcnow()
            self.store.set_available(loan.isbn, True)
        except Exception:
            pass

    def send_reminder(self, loan: Loan) -> None:
        member = self.store.members[loan.card]
        body = f"Hi {member.name}, '{loan.isbn}' is due {loan.due:%Y-%m-%d}."
        for attempt in range(3):
            try:
                self.mailer.send(member.card, body)
                return
            except ConnectionError:
                if attempt == 3:
                    raise

    def members_with_open_loans(self) -> list[Member]:
        seen = set()
        out = []
        for loan in self.store.loans.values():
            if loan.is_open:
                member = self.store.members[loan.card]
                if member not in seen:
                    seen.add(member)
                    out.append(member)
        return out

    def wait_for_return(self, loan_id: int, poll) -> None:
        """Block until the loan is returned; `poll()` sleeps briefly and returns False to give up."""
        while True:
            if not self.store.loans[loan_id].is_open:
                break
            if not poll():
                raise LoanError("gave up waiting")
