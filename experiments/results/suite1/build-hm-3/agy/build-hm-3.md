

---
## Claude -> Gemini (gemini-4-hydrogen-medium, accept-edits, pytest)

[build-hm-3 · build-hm-3]

Implement the feature described in DESIGN.md.

Files to read: DESIGN.md, src/splitbill.py, tests/test_splitbill.py.
Files to change: src/splitbill.py (replace the stubs), tests/test_splitbill.py (add tests). Touch nothing else.

Requirements:
- Follow DESIGN.md exactly; it is the spec. Standard library only.
- Write tests in tests/test_splitbill.py that cover every rule and every error in DESIGN.md.
- Run the tests with `.venv/bin/python -m pytest -q` and make them pass.

When done, reply with:
1. What you built, in 3-5 lines.
2. Any place you deviated from DESIGN.md or found it ambiguous, and what you chose.
3. The final pytest result line.


---
Rules for this run: shell commands are denied except the project's pytest (`.venv` python -m pytest ...). A denied command ends your turn with no output, so do not try any. Read files by their path; the files you need are named above.

## Gemini reply (status SUCCESS, 41s, conversation d0ec90f3-a90f-43b9-8ee0-630e67f3f847, tokens in 22976 out 7603 thinking 3287, Gemini quota left weekly 47.84 -> 47.76, 5h 78.96 -> 78.64)

1. Implemented `split_bill` and `format_summary` in [src/splitbill.py](file:///home/deck/agy-experiments/work/build-hm-3/src/splitbill.py) using only the Python standard library (`decimal`). `split_bill` validates inputs (`people`, `price_cents`, `shared_by`, and non-negative finite `tip_percent`/`tax_percent` via `Decimal(str(...))`), splits each item equally with leftover cents assigned in `people` order, computes pre-tax `ROUND_HALF_UP` bill tax and tip, and spreads each separately via exact integer largest-remainder arithmetic. `format_summary` formats each person's share and the total as `$dollars.cc` lines joined with `\n`. Added 25 unit tests (26 total) in [tests/test_splitbill.py](file:///home/deck/agy-experiments/work/build-hm-3/tests/test_splitbill.py) covering every rule, tie-breaker, zero-subtotal case, and `ValueError` condition in [DESIGN.md](file:///home/deck/agy-experiments/work/build-hm-3/DESIGN.md).

2. Ambiguities in [DESIGN.md](file:///home/deck/agy-experiments/work/build-hm-3/DESIGN.md) and choices made (no deviations):
   - Duplicate names in an item's `shared_by`: deduplicated via set membership while preserving `people` order so each distinct sharer receives one equal share.
   - Non-finite `Decimal` values (`NaN`, `Infinity`) and `bool` for `tip_percent`/`tax_percent`: rejected with `ValueError` alongside negative and non-numeric values.
   - `Total: $<sum>` in `format_summary`: formatted as `$dollars.cc` (e.g., `Total: $12.10`) to match the per-person lines.

3. `26 passed in 0.05s`

