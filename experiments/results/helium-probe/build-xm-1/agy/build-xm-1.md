

---
## Claude -> Gemini (gemini-helium-medium, accept-edits, pytest)

[build-xm-1 · build-xm-1]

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

## Gemini reply (status SUCCESS, 29s, conversation 0af8279a-676b-41db-b00d-9b141c314c96, tokens in 22285 out 7633 thinking 2789, Gemini quota left weekly 32.84 -> 32.84, 5h 48.22 -> 47.22)

1. **What was built:**
   - Implemented `split_bill` in [splitbill.py](file:///home/deck/agy-experiments/work/build-xm-1/src/splitbill.py) using only the Python standard library (`decimal.Decimal` with `ROUND_HALF_UP` for bill tax/tip totals from `Decimal(str(x))`, and exact integer `divmod` arithmetic for item splits and largest-remainder tax/tip spreading).
   - Added input validation raising `ValueError` for empty/duplicate `people`, unknown `shared_by` names, invalid/negative/bool `price_cents`, and invalid/negative/non-finite/bool `tip_percent` or `tax_percent`.
   - Implemented `format_summary` to format each entry as `<name>: $<dollars>.<cents>` in dict order, followed by `Total: $<sum>`, joined with `\n` and no trailing newline.
   - Added tests in [test_splitbill.py](file:///home/deck/agy-experiments/work/build-xm-1/tests/test_splitbill.py) covering every rule, invariant, edge case, error condition, and `format_summary`.

2. **Ambiguities / choices:**
   - **Duplicate names inside an item's `shared_by`:** `DESIGN.md` does not explicitly specify whether to reject or deduplicate them; I deduplicated them into a set sorted by `people` order.
   - **Non-finite and bool percents:** Rejected `bool`, `NaN`, and `Infinity` (alongside negative and non-numeric values) with `ValueError`.
   - **Largest-remainder arithmetic:** Used exact integer `divmod(total_cents * subtotal, bill_subtotal)` so fractional-part comparisons never suffer from decimal truncation on repeating fractions (e.g., `1/3`).
   - **Negative values in `format_summary`:** Handled optional leading `-` (e.g., `-$1.05`) defensively even though `split_bill` only returns non-negative values.

3. **Final pytest result:**
   `48 passed in 0.06s`

