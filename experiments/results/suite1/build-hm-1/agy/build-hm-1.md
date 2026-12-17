

---
## Claude -> Gemini (gemini-4-hydrogen-medium, accept-edits, pytest)

[build-hm-1 · build-hm-1]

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

## Gemini reply (status SUCCESS, 42s, conversation b164ae8d-80ab-4535-945a-b411f1ed5c75, tokens in 23491 out 8159 thinking 4132, Gemini quota left weekly 48.02 -> 47.93, 5h 79.67 -> 79.33)

1. Implemented `split_bill` and `format_summary` in [src/splitbill.py](file:///home/deck/agy-experiments/work/build-hm-1/src/splitbill.py) using only the Python standard library (`decimal`). `split_bill` validates `people`, `price_cents`, `shared_by`, and numeric percentages, splits item cents in `people` order, computes pre-tax `ROUND_HALF_UP` bill tax and tip via `Decimal`, and distributes tax and tip separately using integer largest-remainder apportionment. Added 26 new unit tests (27 total) in [tests/test_splitbill.py](file:///home/deck/agy-experiments/work/build-hm-1/tests/test_splitbill.py) covering every rule and error condition in [DESIGN.md](file:///home/deck/agy-experiments/work/build-hm-1/DESIGN.md).

2. Ambiguities in [DESIGN.md](file:///home/deck/agy-experiments/work/build-hm-1/DESIGN.md) and choices made:
   - `"Total: $<sum>"` in `format_summary`: formatted `<sum>` as `$<dollars>.<cents>` (e.g. `Total: $12.10`) to match the per-person currency format.
   - Duplicate names within an item's `shared_by`: deduplicated via set membership against `people` rather than raising an error, since only duplicate names in `people` were specified under `Errors`.
   - Non-finite `Decimal` inputs (`NaN`, `inf`, `-inf`) and `bool` for `tip_percent`/`tax_percent`: rejected with `ValueError` alongside negative and non-numeric values.

3. `27 passed in 0.04s`

