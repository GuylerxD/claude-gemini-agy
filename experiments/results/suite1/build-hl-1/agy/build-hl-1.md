

---
## Claude -> Gemini (gemini-4-hydrogen-low, accept-edits, pytest)

[build-hl-1 · build-hl-1]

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

## Gemini reply (status SUCCESS, 26s, conversation 94d0d2a9-3080-4c20-941b-d6796b6ef457, tokens in 22219 out 4718 thinking 1302, Gemini quota left weekly 47.42 -> 47.36, 5h 77.29 -> 77.05)

1. **What was built:**
Implemented [`split_bill`](file:///home/deck/agy-experiments/work/build-hl-1/src/splitbill.py#L31-L78) and [`format_summary`](file:///home/deck/agy-experiments/work/build-hl-1/src/splitbill.py#L85-L89) in [src/splitbill.py](file:///home/deck/agy-experiments/work/build-hl-1/src/splitbill.py) using only the Python standard library (`decimal.Decimal` with `ROUND_HALF_UP` for tax/tip totals, exact integer arithmetic for largest-remainder spreading, and `people`-order tie-breaking). Added 25 new unit tests in [tests/test_splitbill.py](file:///home/deck/agy-experiments/work/build-hl-1/tests/test_splitbill.py) covering every rule and error condition in [DESIGN.md](file:///home/deck/agy-experiments/work/build-hl-1/DESIGN.md).

2. **Deviations or ambiguities:**
None; [DESIGN.md](file:///home/deck/agy-experiments/work/build-hl-1/DESIGN.md) was followed directly. For `shared_by` lists, duplicate names (if any) are deduplicated by filtering `people` in order, and non-finite `Decimal` values (`NaN`, `Infinity`) are rejected as invalid percents.

3. **Pytest result:**
`26 passed in 0.06s`

