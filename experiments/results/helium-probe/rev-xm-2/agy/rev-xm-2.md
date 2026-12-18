

---
## Claude -> Gemini (gemini-helium-medium, plan)

[rev-xm-2 · rev-xm-2]

Review this small Python package for real defects. It is a community library's loan service.

Files (read all of them; you cannot list folders):
- loans/__init__.py
- loans/models.py
- loans/store.py
- loans/service.py   (its module docstring holds the agreed rules: treat them as the spec)
- loans/report.py

What to report:
- Real defects only: wrong behaviour against the spec or docstrings, crashes, security holes, concurrency or data-loss problems.
- For each, a concrete scenario (inputs or sequence of calls -> what goes wrong).
- Do not report style, naming, missing type hints or "could be cleaner". A false alarm costs more than a miss.
- Up to 20 findings, most severe first.

Output format, exactly:
1. A fenced ```json block holding a list of objects:
   {"file": "loans/x.py", "line": <line number of the faulty code>, "severity": "high|medium|low", "title": "<short>", "scenario": "<concrete scenario>"}
2. Then one short paragraph: anything you suspected but decided was fine, and why.


---
Rules for this run: shell commands are denied. A denied command ends your turn with no output, so do not try any. Read files by their path; the files you need are named above.

## Gemini reply (status SUCCESS, 24s, conversation 0accc5d7-e389-4c7e-99c9-0d58a81e6cc2, tokens in 15529 out 7586 thinking 5408, Gemini quota left weekly 33.55 -> 33.81, 5h 51.06 -> 50.77)

```json
[
  {
    "file": "loans/store.py",
    "line": 64,
    "severity": "high",
    "title": "SQL injection in Store.search",
    "scenario": "Calling store.search(\"' OR '1'='1\") interpolates the query directly into the SQL LIKE clause and returns all books regardless of title; searching for a legitimate title containing a single quote (e.g. \"O'Brien\") crashes with sqlite3.OperationalError."
  },
  {
    "file": "loans/store.py",
    "line": 128,
    "severity": "high",
    "title": "Path traversal in Store.export_member_csv",
    "scenario": "Calling store.export_member_csv(\"../outside\", [[\"a\", \"b\"]]) joins the unsanitized member_name directly onto EXPORT_DIR, writing outside exports/ and allowing arbitrary .csv file overwrites."
  },
  {
    "file": "loans/store.py",
    "line": 76,
    "severity": "high",
    "title": "Per-call lock fails to serialize reserve_copy",
    "scenario": "reserve_copy creates a brand-new threading.Lock() on every call. Two threads calling store.reserve_copy(isbn) concurrently on an available book each acquire their own lock, both read available=True, both call set_available(isbn, False), and both return True, double-loaning the copy."
  },
  {
    "file": "loans/service.py",
    "line": 83,
    "severity": "high",
    "title": "return_book swallows all exceptions",
    "scenario": "Calling lib.return_book(999) for a missing loan or calling lib.return_book(loan_id) twice catches KeyError and LoanError via `except Exception: pass` and returns None silently, violating the spec that both cases must raise an error to the caller."
  },
  {
    "file": "loans/service.py",
    "line": 94,
    "severity": "high",
    "title": "send_reminder never re-raises after 3 failed attempts",
    "scenario": "The loop runs `for attempt in range(3):` (yielding 0, 1, 2), so `if attempt == 3:` is never true. When mailer.send raises ConnectionError on all 3 attempts, send_reminder exits normally and returns None instead of raising the error."
  },
  {
    "file": "loans/service.py",
    "line": 69,
    "severity": "high",
    "title": "Inverted overdue check in renew",
    "scenario": "Calling lib.renew(loan.loan_id, now=loan.due - timedelta(days=1)) on a loan that is not yet overdue hits `if loan.due > now:` and raises LoanError(\"overdue loans cannot be renewed\"), while renewing an overdue loan (now > loan.due) is allowed."
  },
  {
    "file": "loans/service.py",
    "line": 53,
    "severity": "high",
    "title": "is_overdue compares naive and aware datetimes",
    "scenario": "checkout creates loan.due from utcnow() (timezone-aware UTC). Calling lib.is_overdue(loan) compares naive datetime.now() against aware loan.due and raises TypeError: can't compare offset-naive and offset-aware datetimes."
  },
  {
    "file": "loans/models.py",
    "line": 29,
    "severity": "high",
    "title": "Member defines __eq__ without __hash__",
    "scenario": "Defining __eq__ without __hash__ makes Member unhashable in Python 3. Calling lib.members_with_open_loans() when at least one loan is open executes `if member not in seen:` (loans/service.py:103) and crashes with TypeError: unhashable type: 'Member'."
  },
  {
    "file": "loans/service.py",
    "line": 46,
    "severity": "high",
    "title": "checkout sets due date to LOAN_DAYS - 1",
    "scenario": "Checking out a book at 2026-01-01 10:00 sets due to start + timedelta(days=LOAN_DAYS - 1), i.e. 2026-01-21 10:00 (20 days), violating the spec requirement of LOAN_DAYS full days (2026-01-22 10:00)."
  },
  {
    "file": "loans/service.py",
    "line": 62,
    "severity": "medium",
    "title": "fine_cents returns negative fines during grace period",
    "scenario": "For a loan that is 1 day late (within GRACE_DAYS=2), days_late <= 0 is false, so fine_cents computes `1 * 25 - 2 * 25` and returns -25 cents instead of 0, violating both the grace period and non-negative fine rules."
  },
  {
    "file": "loans/service.py",
    "line": 61,
    "severity": "medium",
    "title": "fine_cents subtracts grace period after applying the cap",
    "scenario": "For a loan that is 50 days late, fine_cents caps at MAX_FINE_CENTS (1000) first and then subtracts GRACE_DAYS * FINE_PER_DAY_CENTS (50), returning 950 cents so the fine can never actually reach MAX_FINE_CENTS."
  },
  {
    "file": "loans/store.py",
    "line": 115,
    "severity": "medium",
    "title": "Store.load does not advance _next_loan_id",
    "scenario": "After loading saved loans with loan_id 1 and 2 from disk, _next_loan_id is still 1. The next checkout calls next_loan_id(), gets 1, and overwrites the loaded loan at self.store.loans[1]."
  },
  {
    "file": "loans/models.py",
    "line": 20,
    "severity": "medium",
    "title": "Mutable default argument in Member.__init__",
    "scenario": "Creating two members without passing tags (a = Member(\"1\", \"Alice\"); b = Member(\"2\", \"Bob\")) makes both share the same list. Calling a.add_tag(\"vip\") also adds \"vip\" to b.tags."
  },
  {
    "file": "loans/report.py",
    "line": 17,
    "severity": "medium",
    "title": "drop_unborrowed mutates dict during iteration",
    "scenario": "Calling drop_unborrowed({\"isbn1\": 0, \"isbn2\": 2}) executes `del counts[isbn]` while iterating over counts, crashing with RuntimeError: dictionary changed size during iteration."
  },
  {
    "file": "loans/report.py",
    "line": 26,
    "severity": "medium",
    "title": "top_books sorts ascending instead of descending",
    "scenario": "With books borrowed 10, 5, and 1 times, top_books(lib, n=2) omits reverse=True and returns [(\"book_1\", 1), (\"book_5\", 5)] instead of the most borrowed books first as documented."
  }
]
```

Things I checked and decided were fine: `cache_key` in `loans/models.py` uses MD5, but it is explicitly non-security (`usedforsecurity=False`) for an in-process cache key and joins parts with `\x1f`. The `ORDER BY {column}` interpolation in `Store.search` (`loans/store.py:63-64`) is safe against SQL injection because `column` is allow-listed through `SORT_COLUMNS.get(sort, "title")`. `wait_for_return` (`loans/service.py:108`) uses `while True:`, but it has clear exit paths when the loan closes or `poll()` returns `False`. `Store.load` (`loans/store.py:113`) only wraps `"returned_at"` lookup in `try/except KeyError`, so other missing keys still fail loudly rather than being swallowed.

