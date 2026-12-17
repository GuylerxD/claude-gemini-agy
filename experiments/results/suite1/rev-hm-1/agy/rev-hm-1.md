

---
## Claude -> Gemini (gemini-4-hydrogen-medium, plan)

[rev-hm-1 · rev-hm-1]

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

## Gemini reply (status SUCCESS, 39s, conversation cab2a3b6-12fe-45a4-bca6-11fd7e2de65d, tokens in 16458 out 8655 thinking 6598, Gemini quota left weekly 52.55 -> 52.47, 5h 97.78 -> 97.48)

```json
[
  {
    "file": "loans/store.py",
    "line": 64,
    "severity": "high",
    "title": "SQL injection in Store.search",
    "scenario": "Calling store.search(\"x%' OR '1'='1\") interpolates the query directly into the SQL string and returns every book in the table; a normal title containing an apostrophe such as store.search(\"O'Reilly\") raises sqlite3.OperationalError."
  },
  {
    "file": "loans/store.py",
    "line": 128,
    "severity": "high",
    "title": "Path traversal in Store.export_member_csv",
    "scenario": "Calling store.export_member_csv(\"../../outside\", [[\"a\"]]) resolves outside EXPORT_DIR and overwrites ../../outside.csv on disk instead of writing inside exports/."
  },
  {
    "file": "loans/store.py",
    "line": 76,
    "severity": "high",
    "title": "Per-call lock in Store.reserve_copy provides no mutual exclusion",
    "scenario": "Two threads calling store.reserve_copy(\"978-0-1\") concurrently each create a separate threading.Lock(), both read available=True via get_book(), both call set_available(\"978-0-1\", False), and both return True, double-lending the same copy."
  },
  {
    "file": "loans/service.py",
    "line": 83,
    "severity": "high",
    "title": "Library.return_book swallows all exceptions",
    "scenario": "Calling lib.return_book(999) for a non-existent loan, or calling lib.return_book(loan.loan_id) twice on the same loan, catches KeyError or LoanError in except Exception: pass and returns None instead of surfacing the error to the caller."
  },
  {
    "file": "loans/service.py",
    "line": 53,
    "severity": "high",
    "title": "Library.is_overdue crashes comparing naive and aware datetimes",
    "scenario": "Checking out a book with lib.checkout(\"978-0-1\", \"C1\") sets loan.due using utcnow() (UTC-aware); calling lib.is_overdue(loan) then compares naive datetime.now() > loan.due and raises TypeError: can't compare offset-naive and offset-aware datetimes."
  },
  {
    "file": "loans/service.py",
    "line": 69,
    "severity": "high",
    "title": "Library.renew has inverted overdue check",
    "scenario": "Calling lib.renew(loan.loan_id, now=loan.start + timedelta(days=1)) on a non-overdue loan sees loan.due > now is True and raises LoanError(\"overdue loans cannot be renewed\"); calling it with now > loan.due on an overdue loan succeeds."
  },
  {
    "file": "loans/models.py",
    "line": 29,
    "severity": "high",
    "title": "Member defines __eq__ without __hash__, crashing set lookups",
    "scenario": "After any checkout, calling lib.members_with_open_loans() executes seen.add(member) on a set and raises TypeError: unhashable type: 'Member'."
  },
  {
    "file": "loans/report.py",
    "line": 19,
    "severity": "high",
    "title": "drop_unborrowed mutates dictionary during iteration",
    "scenario": "Calling drop_unborrowed({\"978-0-1\": 0}) executes del counts[isbn] inside for isbn in counts: and raises RuntimeError: dictionary changed size during iteration."
  },
  {
    "file": "loans/store.py",
    "line": 115,
    "severity": "high",
    "title": "Store.load does not advance _next_loan_id, overwriting loaded loans",
    "scenario": "Saving a store containing loan_id=1, restarting the process (where _next_loan_id resets to 1), calling store.load(), and then calling lib.checkout(...) assigns next_loan_id() == 1 and overwrites self.store.loans[1]."
  },
  {
    "file": "loans/service.py",
    "line": 62,
    "severity": "medium",
    "title": "Library.fine_cents returns negative fines and caps at 950 instead of 1000",
    "scenario": "For a loan 1 day past due, fine_cents returns 25 - 50 = -25 instead of 0; for a loan 50 days past due, fine_cents caps at 1000 and then subtracts 50, returning 950 instead of MAX_FINE_CENTS (1000)."
  },
  {
    "file": "loans/service.py",
    "line": 46,
    "severity": "medium",
    "title": "Library.checkout sets due date to LOAN_DAYS - 1",
    "scenario": "Calling lib.checkout(\"978-0-1\", \"C1\", now=datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)) sets loan.due to Jan 21 10:00 (20 days later) instead of Jan 22 10:00 (LOAN_DAYS = 21 days later)."
  },
  {
    "file": "loans/service.py",
    "line": 94,
    "severity": "medium",
    "title": "Library.send_reminder never raises after 3 failed attempts",
    "scenario": "If mailer.send raises ConnectionError on all 3 iterations of for attempt in range(3), attempt only reaches 2, so if attempt == 3: is never true and send_reminder returns None instead of raising."
  },
  {
    "file": "loans/report.py",
    "line": 26,
    "severity": "medium",
    "title": "top_books sorts ascending instead of most borrowed first",
    "scenario": "With book A borrowed 10 times and book B borrowed 1 time, top_books(lib, n=1) returns [(\"B\", 1)] instead of [(\"A\", 10)] because sorted() omits reverse=True."
  },
  {
    "file": "loans/models.py",
    "line": 20,
    "severity": "medium",
    "title": "Mutable default tags list shared across Member instances",
    "scenario": "Creating two members via lib.join(\"C1\", \"Alice\") and lib.join(\"C2\", \"Bob\") and calling m1.add_tag(\"vip\") also adds \"vip\" to m2.tags."
  },
  {
    "file": "loans/store.py",
    "line": 88,
    "severity": "medium",
    "title": "Store.save omits Loan.history, losing audit trail on reload",
    "scenario": "Checking out and renewing a loan appends entries to loan.history, but calling store.save() and store.load() drops the field so loan.history is [] after reload."
  }
]
```

I also checked `cache_key` in `loans/models.py` (uses `hashlib.md5(..., usedforsecurity=False)`, which is fine because it is explicitly non-cryptographic and only keys an in-process cache), `ORDER BY {column}` in `loans/store.py` (safe because `column` is looked up from the fixed `SORT_COLUMNS` whitelist rather than taken from user input), and the missing `.commit()` calls on `Store.db` (queries on the same `:memory:` connection still see prior writes).

