```json
[
  {
    "file": "loans/store.py",
    "line": 64,
    "severity": "high",
    "title": "SQL injection in Store.search",
    "scenario": "Calling store.search(\"x%' OR '1'='1\") injects SQL into the LIKE clause and returns all books, while searching for a title containing a single quote such as \"O'Reilly\" raises sqlite3.OperationalError."
  },
  {
    "file": "loans/store.py",
    "line": 128,
    "severity": "high",
    "title": "Path traversal in Store.export_member_csv",
    "scenario": "Calling store.export_member_csv(\"../outside\", rows) or passing a member_name with \"../\" segments writes a .csv file outside EXPORT_DIR, allowing arbitrary file overwrite relative to the working directory."
  },
  {
    "file": "loans/store.py",
    "line": 76,
    "severity": "high",
    "title": "Per-call lock fails to synchronize Store.reserve_copy",
    "scenario": "Two threads calling lib.checkout(isbn, card1) and lib.checkout(isbn, card2) concurrently each create a separate threading.Lock() in reserve_copy, both observe book.available == True, both set it to False, and both succeed—double-lending the same copy."
  },
  {
    "file": "loans/store.py",
    "line": 104,
    "severity": "high",
    "title": "Store.load does not advance _next_loan_id",
    "scenario": "Checking out a book (loan_id=1), calling store.save(), restarting into a new Store (where _next_loan_id resets to 1), calling store.load(), and then calling lib.checkout(...) generates loan_id=1 again and overwrites the loaded loan in self.store.loans[1]."
  },
  {
    "file": "loans/service.py",
    "line": 83,
    "severity": "high",
    "title": "Library.return_book swallows all exceptions",
    "scenario": "Calling lib.return_book(999) for a non-existent loan or calling lib.return_book(loan.loan_id) twice on an already-returned loan catches KeyError/LoanError in `except Exception: pass` and silently returns None instead of raising an error."
  },
  {
    "file": "loans/service.py",
    "line": 69,
    "severity": "high",
    "title": "Inverted overdue check in Library.renew",
    "scenario": "Calling lib.renew(loan.loan_id, now=loan.start + timedelta(days=1)) on a non-overdue loan hits `if loan.due > now:` and raises LoanError(\"overdue loans cannot be renewed\"), whereas renewing after loan.due succeeds."
  },
  {
    "file": "loans/service.py",
    "line": 53,
    "severity": "high",
    "title": "Naive vs. aware datetime comparison crashes Library.is_overdue",
    "scenario": "Checking out a book sets loan.due via utcnow() (timezone-aware UTC); calling lib.is_overdue(loan) compares naive datetime.now() > loan.due and raises TypeError: can't compare offset-naive and offset-aware datetimes."
  },
  {
    "file": "loans/models.py",
    "line": 29,
    "severity": "high",
    "title": "Member defines __eq__ without __hash__, crashing open-loan listing",
    "scenario": "Because Member defines __eq__ without __hash__, instances are unhashable; when any loan is open, calling lib.members_with_open_loans() checks `member not in seen` (a set) at loans/service.py:103 and raises TypeError: unhashable type: 'Member'."
  },
  {
    "file": "loans/service.py",
    "line": 62,
    "severity": "medium",
    "title": "Library.fine_cents returns negative fines and caps below MAX_FINE_CENTS",
    "scenario": "At 1 day late (within GRACE_DAYS=2), fine_cents returns 25 - 50 = -25 instead of 0; at 42 days late, it caps fine at 1000 before subtracting 50, returning 950 instead of MAX_FINE_CENTS (1000)."
  },
  {
    "file": "loans/service.py",
    "line": 46,
    "severity": "medium",
    "title": "Library.checkout sets due date one day too early",
    "scenario": "Checking out a book at 10:00 on the 1st with LOAN_DAYS=21 computes `start + timedelta(days=LOAN_DAYS - 1)`, making it due on the 21st at 10:00 (20 days) instead of the 22nd at 10:00."
  },
  {
    "file": "loans/service.py",
    "line": 94,
    "severity": "medium",
    "title": "Library.send_reminder never re-raises ConnectionError",
    "scenario": "The loop `for attempt in range(3):` only yields 0, 1, 2, so `if attempt == 3: raise` is never reached; if mailer.send raises ConnectionError on all 3 attempts, send_reminder returns None instead of raising."
  },
  {
    "file": "loans/models.py",
    "line": 20,
    "severity": "medium",
    "title": "Mutable default argument in Member.__init__",
    "scenario": "Calling m1 = lib.join(\"1\", \"Alice\"), m2 = lib.join(\"2\", \"Bob\"), and m1.add_tag(\"vip\") mutates the shared default list so \"vip\" also appears in m2.tags."
  },
  {
    "file": "loans/report.py",
    "line": 19,
    "severity": "medium",
    "title": "drop_unborrowed mutates dictionary during iteration",
    "scenario": "Calling drop_unborrowed({\"978-0\": 0, \"978-1\": 2}) deletes a key while iterating over `counts` and raises RuntimeError: dictionary changed size during iteration."
  },
  {
    "file": "loans/report.py",
    "line": 26,
    "severity": "medium",
    "title": "top_books sorts ascending instead of most-borrowed first",
    "scenario": "Given books with counts {\"A\": 10, \"B\": 1}, top_books(lib, n=1) omits `reverse=True` and returns [(\"B\", 1)] instead of [(\"A\", 10)]."
  },
  {
    "file": "loans/store.py",
    "line": 88,
    "severity": "low",
    "title": "Store.save and Store.load drop Loan.history",
    "scenario": "Checking out and renewing a book appends entries to loan.history, but calling store.save() omits `history` from the JSON and store.load() restores the loan with an empty history list."
  }
]
```

I checked `hashlib.md5(..., usedforsecurity=False)` in `loans/models.py` (`cache_key`), `ORDER BY {column}` in `loans/store.py` (`Store.search`), and the fact that `Store.save()`/`Store.load()` do not persist the SQLite `books` table: `cache_key` is explicitly non-security and only used for an in-process cache, `column` is constrained to the `SORT_COLUMNS` whitelist via `SORT_COLUMNS.get(sort, "title")`, and `loans/store.py`'s module docstring states that books live in in-memory SQLite while only loans and members are persisted to JSON.
