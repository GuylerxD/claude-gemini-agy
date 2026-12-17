

---
## Claude -> Gemini (gemini-4-hydrogen-medium, accept-edits, pytest)

[build-hm-2 · build-hm-2]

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

## Gemini reply (status SUCCESS, 45s, conversation 30f8b03b-09d3-4504-a95d-ba0f315fbe86, tokens in 26511 out 8984 thinking 4611, Gemini quota left weekly 47.93 -> 47.84, 5h 79.33 -> 78.96)

1. **What was built:**
Implemented `split_bill` and `format_summary` in [splitbill.py](file:///home/deck/agy-experiments/work/build-hm-2/src/splitbill.py) using only the Python standard library (`decimal`). `split_bill` validates inputs, splits each item's `price_cents` across its sharers in `people` order, computes pre-tax bill tax and tip with `Decimal` (`ROUND_HALF_UP`), and spreads each separately via exact integer largest-remainder arithmetic. `format_summary` formats per-person totals and the overall total as `$<dollars>.<cents>` lines joined with `\n`. Added unit tests covering all rules and error conditions in [test_splitbill.py](file:///home/deck/agy-experiments/work/build-hm-2/tests/test_splitbill.py).

2. **Deviations or ambiguities:**
   - **Duplicate names in `shared_by`:** [DESIGN.md](file:///home/deck/agy-experiments/work/build-hm-2/DESIGN.md) does not specify whether duplicate names inside an item's `shared_by` list should error or be deduplicated; I deduplicated them (mapping to unique indices in `people` order) rather than double-charging a person or raising an error.
   - **Non-finite / boolean `tip_percent` and `tax_percent`:** Treated `bool` (`True`/`False`) and non-finite `Decimal` values (`NaN`, `Infinity`, `-Infinity`) as invalid numbers raising `ValueError`.
   - **`format_summary` total format:** Formatted `Total: $<sum>` using the same `$<dollars>.<cents>` format as person lines (e.g. `Total: $12.14`).

3. **Final pytest result:**
`30 passed in 0.05s`

