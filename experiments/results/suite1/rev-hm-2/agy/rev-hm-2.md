

---
## Claude -> Gemini (gemini-4-hydrogen-medium, plan)

[rev-hm-2 · rev-hm-2]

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

## Gemini reply (status SUCCESS, 44s, conversation 4fa2f41a-95b7-43f4-9d43-4689c3538875, tokens in 16343 out 9996 thinking 7896, Gemini quota left weekly 52.11 -> 52.02, 5h 96.02 -> 95.68)

```json
[
  {
    "file": "loans/store.py",
    "line": 64,
    "severity": "high",
    "title": "SQL injection in book search",
    "scenario": "Calling store.search(\"O'Reilly\") raises sqlite3.OperationalError due to the unescaped apostrophe, and passing query=\"' OR '1'='1\" injects SQL into the WHERE clause and returns all books regardless of title."
  },
  {
    "file": "loans/store.py",
    "line": 76,
    "severity": "high",
    "title": "Per-call Lock fails to synchronize reserve_copy",
    "scenario": "Two threads concurrently call lib.checkout(\"978-0-123\", \"C1\") and lib.checkout(\"978-0-123\", \"C2\") for the same available book. Each thread creates its own local threading.Lock(), so both read available=True and both lend out the same single copy."
  },
  {
    "file": "loans/store.py",
    "line": 128,
    "severity": "high",
    "title": "Path traversal in export_member_csv",
    "scenario": "A member created with name=\"../outside\" causes store.export_member_csv(member.name, rows) to resolve EXPORT_DIR / \"../outside.csv\" and write outside EXPORT_DIR, allowing arbitrary .csv file creation or overwrite."
  },
  {
    "file": "loans/store.py",
    "line": 115,
    "severity": "high",
    "title": "Loaded loans collide with next_loan_id",
    "scenario": "Save a store containing loan_id=1, restart the process, call store.load(), and then call lib.checkout(...). _next_loan_id is still 1, so next_loan_id() returns 1 and overwrites the existing loan in store.loans."
  },
  {
    "file": "loans/service.py",
    "line": 46,
    "severity": "high",
    "title": "Due date off by one day on checkout",
    "scenario": "Calling lib.checkout(\"978-0-123\", \"C1\", now=datetime(2026, 1, 1, 10, 0)) sets due to 2026-01-21 10:00 (LOAN_DAYS - 1 = 20 days) instead of 2026-01-22 10:00 as required by the spec."
  },
  {
    "file": "loans/service.py",
    "line": 53,
    "severity": "high",
    "title": "Naive vs aware datetime comparison crashes is_overdue",
    "scenario": "Calling lib.checkout(\"978-0-123\", \"C1\") (which sets due using UTC-aware utcnow()) followed by lib.is_overdue(loan) compares naive datetime.now() with aware loan.due and raises TypeError: can't compare offset-naive and offset-aware datetimes."
  },
  {
    "file": "loans/service.py",
    "line": 62,
    "severity": "high",
    "title": "Negative grace-period fines and wrong cap",
    "scenario": "For a loan 1 day late (within GRACE_DAYS=2), fine_cents returns 25 - 50 = -25 instead of 0. For a loan 100 days late, it caps at MAX_FINE_CENTS (1000) before subtracting grace days and returns 950 instead of 1000."
  },
  {
    "file": "loans/service.py",
    "line": 69,
    "severity": "high",
    "title": "Inverted overdue check in renew",
    "scenario": "Calling lib.renew(loan.loan_id, now=loan.due - timedelta(days=5)) on a non-overdue loan raises LoanError(\"overdue loans cannot be renewed\") because loan.due > now is True, while an actually overdue loan (loan.due < now) is allowed to renew."
  },
  {
    "file": "loans/service.py",
    "line": 83,
    "severity": "high",
    "title": "return_book silently swallows all errors",
    "scenario": "Calling lib.return_book(9999) for a non-existent loan or calling lib.return_book(loan.loan_id) twice silently catches KeyError and LoanError and returns None, violating the spec that callers must see these errors."
  },
  {
    "file": "loans/service.py",
    "line": 94,
    "severity": "high",
    "title": "send_reminder never raises after 3 failed attempts",
    "scenario": "When mailer.send raises ConnectionError on all 3 iterations of range(3) (attempt 0, 1, 2), attempt == 3 is never true, so the loop exits and send_reminder returns None instead of raising ConnectionError."
  },
  {
    "file": "loans/models.py",
    "line": 29,
    "severity": "medium",
    "title": "Member defines __eq__ without __hash__",
    "scenario": "With at least one open loan, calling lib.members_with_open_loans() executes seen.add(member) in loans/service.py:104 and crashes with TypeError: unhashable type: 'Member'."
  },
  {
    "file": "loans/models.py",
    "line": 20,
    "severity": "medium",
    "title": "Mutable default tags list shared across Members",
    "scenario": "Calling m1 = lib.join(\"C1\", \"Alice\"); m2 = lib.join(\"C2\", \"Bob\"); m1.add_tag(\"vip\") mutates the shared default list, so m2.tags also becomes [\"vip\"]."
  },
  {
    "file": "loans/store.py",
    "line": 88,
    "severity": "medium",
    "title": "Store.save omits Loan.history",
    "scenario": "After checkout and renew append entries to loan.history, calling store.save() and store.load() drops the history field, so the loaded Loan has an empty history list."
  },
  {
    "file": "loans/report.py",
    "line": 19,
    "severity": "medium",
    "title": "Dictionary mutated during iteration in drop_unborrowed",
    "scenario": "Calling drop_unborrowed({\"978-0-1\": 0, \"978-0-2\": 3}) deletes \"978-0-1\" while iterating over counts and raises RuntimeError: dictionary changed size during iteration."
  },
  {
    "file": "loans/report.py",
    "line": 26,
    "severity": "medium",
    "title": "top_books sorts ascending instead of descending",
    "scenario": "With book A borrowed 10 times and 5 other books borrowed 1-2 times each, top_books(lib, n=5) sorts ascending without reverse=True and returns the 5 least-borrowed books instead of the most-borrowed."
  }
]
```

I suspected `cache_key` in `loans/models.py:56-59` for using `hashlib.md5(...).hexdigest()[:16]` and `SORT_COLUMNS.get(sort, "title")` in `loans/store.py:63` for interpolating `column` into SQL, as well as `Counter.most_common(n)` in `loans/report.py:35`; all three are fine because `cache_key` explicitly passes `usedforsecurity=False` only for an in-process `(query, sort)` cache key, `column` comes from a fixed allowlist dictionary rather than raw user input, and `Counter.most_common(n)` already orders descending.

