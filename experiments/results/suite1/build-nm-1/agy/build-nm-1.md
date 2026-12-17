

---
## Claude -> Gemini (gemini-4-neon-medium, accept-edits, pytest)

[build-nm-1 · build-nm-1]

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

## Gemini reply (status SUCCESS, 79s, conversation 630f6b0d-f7aa-467e-a87e-8379b2d279b9, tokens in 24979 out 10617 thinking 5736, Gemini quota left weekly 47.76 -> 47.56, 5h 78.64 -> 77.83)

1. **What was built**
   - Implemented `split_bill` and `format_summary` in [splitbill.py](file:///home/deck/agy-experiments/work/build-nm-1/src/splitbill.py) using only the Python standard library (`decimal` with `ROUND_HALF_UP`, exact integer floor/remainder arithmetic for largest-remainder spreading).
   - Validated `people` (non-empty, unique), `price_cents` (non-negative `int`, rejecting `bool`), item sharers (must exist in `people`, empty means everyone), and `tip_percent`/`tax_percent` (finite non-negative numbers/numeric strings via `Decimal(str(x))`).
   - Spread tax and tip separately over diners in proportion to subtotals using exact integer remainders with ties broken by `people` order, handling zero-subtotal bills without division by zero.
   - Added 41 tests in [test_splitbill.py](file:///home/deck/agy-experiments/work/build-nm-1/tests/test_splitbill.py) covering every rule, invariant, error case, and summary formatting requirement in [DESIGN.md](file:///home/deck/agy-experiments/work/build-nm-1/DESIGN.md).

2. **Ambiguities / choices**
   - **Duplicate names inside an item's `shared_by`**: [DESIGN.md](file:///home/deck/agy-experiments/work/build-nm-1/DESIGN.md) specifies duplicate names as an error only for `people`, not `shared_by`. I chose to deduplicate `shared_by` (after verifying every sharer is in `people`) so a person isn't double-counted for the same item.
   - **Non-finite percents (`NaN`, `Infinity`) and booleans**: `Decimal(str(x))` accepts `"NaN"`/`"Infinity"` without raising `InvalidOperation`; I explicitly rejected non-finite `Decimal` values and `bool` inputs with `ValueError`.
   - **`Total: $<sum>` formatting in `format_summary`**: Formatted `<sum>` as `<dollars>.<cents>` (e.g. `Total: $12.10`) to match the per-person lines.

3. **Pytest result**
   `41 passed in 0.08s`

