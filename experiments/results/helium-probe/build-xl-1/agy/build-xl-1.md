

---
## Claude -> Gemini (gemini-helium-low, accept-edits, pytest)

[build-xl-1 · build-xl-1]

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

## Gemini reply (status SUCCESS, 21s, conversation a4a84f96-5c71-4e39-9909-9a88d5d85c37, tokens in 19954 out 5230 thinking 1338, Gemini quota left weekly 32.84 -> 32.84, 5h 47.22 -> 47.22)

1. **What I built:**
   - Implemented `split_bill` in [splitbill.py](file:///home/deck/agy-experiments/work/build-xl-1/src/splitbill.py) using only the Python standard library (`decimal.Decimal` with `ROUND_HALF_UP`).
   - Validates `people`, `tip_percent`/`tax_percent`, `price_cents`, and `shared_by`, raising `ValueError` with clear messages on invalid inputs.
   - Splits each item evenly with leftover cents assigned in `people` order, handles zero subtotals without division by zero, and spreads tax and tip separately using exact integer largest-remainder allocation with ties broken by `people` order.
   - Implemented `format_summary` in [splitbill.py](file:///home/deck/agy-experiments/work/build-xl-1/src/splitbill.py) and added 25 new tests in [test_splitbill.py](file:///home/deck/agy-experiments/work/build-xl-1/tests/test_splitbill.py) covering every rule, invariant, error case, and summary formatting.

2. **Ambiguities / choices:**
   - **Duplicate names inside `shared_by`:** [DESIGN.md](file:///home/deck/agy-experiments/work/build-xl-1/DESIGN.md) does not specify how to handle repeated names in a single item's `shared_by` list; I deduplicated them while filtering in `people` order so each person shares an item at most once.
   - **Non-finite percents (`NaN`, `inf`):** Rejected as invalid percents (`ValueError`) via `Decimal.is_finite()`, and `bool` values are explicitly rejected.
   - **Exact remainder comparison:** Used exact integer `divmod(total * subtotal, bill_subtotal)` instead of decimal division so largest-remainder comparisons are never affected by repeating decimal truncation.

3. **Final pytest result:**
   `26 passed in 0.04s`

