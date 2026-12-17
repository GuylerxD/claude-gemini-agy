

---
## Claude -> Gemini (gemini-4-hydrogen-high, accept-edits, pytest)

[build-hh-1 · build-hh-1]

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

## Gemini reply (status SUCCESS, 66s, conversation 931c1d71-421e-4ce2-a5f4-52c98fd6c637, tokens in 31644 out 14500 thinking 9501, Gemini quota left weekly 47.56 -> 47.42, 5h 77.83 -> 77.29)

1. Implemented `split_bill` and `format_summary` in [src/splitbill.py](file:///home/deck/agy-experiments/work/build-hh-1/src/splitbill.py) using only the Python standard library (`decimal.Decimal` with `ROUND_HALF_UP` for bill tax/tip and exact integer `divmod` for item splits and largest-remainder tax/tip spreading). Added input validation raising `ValueError` for invalid `people`, sharers, `price_cents`, and percentages, and handled zero-subtotal bills without division by zero. Added unit tests in [tests/test_splitbill.py](file:///home/deck/agy-experiments/work/build-hh-1/tests/test_splitbill.py) covering every rule, error condition, invariant, and summary formatting requirement in [DESIGN.md](file:///home/deck/agy-experiments/work/build-hh-1/DESIGN.md).

2. Ambiguities in [DESIGN.md](file:///home/deck/agy-experiments/work/build-hh-1/DESIGN.md) and choices made (no intentional deviations):
- `format_summary` specifies `"Total: $<sum>"` without explicitly repeating `<dollars>.<cents>`; formatted `<sum>` as `$<dollars>.<cents>` (e.g., `Total: $12.10`) to match the per-person lines.
- Duplicate names inside an item's `shared_by` list are not addressed; deduplicated `shared_by` against `people` so each sharer counts once in `people` order.
- Percentage validation only mentions "negative or not a number"; explicitly rejected `bool` values and non-finite `Decimal` values (`NaN`, `Infinity`) with `ValueError`.

3. `33 passed in 0.06s`

