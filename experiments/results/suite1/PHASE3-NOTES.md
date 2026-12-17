# Phase 3: build matrix from a precise design note (2026-12-17)

Fixture `fixtures/build-splitbill` (`DESIGN.md`: split a bill exactly in cents; half-up rounding, largest-remainder
spreading, tie-breaks by seating order, validation). Same brief for every model (`prompts/build.md`),
`--mode accept-edits --pytest`, agy 1.5.32, Linux. Scored by Claude's 68 hidden acceptance tests (run outside the
workspace), up to 2 fix-up rounds. 6 runs, run headless by `run_matrix.py` in ~8 minutes (12:49-12:57 local).

## Results

Cost = this round's "before" reading minus the next round's "before" (5h / weekly points; the last row is measured
against a reading taken after the matrix). Tokens: in / out / thinking.

| Run | Model | Time | Tokens | 5h cost | Weekly | Hidden tests, round 1 | Fix-ups | Own tests (functions / cases) | Files outside the allowed two |
|---|---|---|---|---|---|---|---|---|---|
| build-hm-1 | hydrogen-medium | 42 s | 23.5k / 8.2k / 4.1k | 0.34 | 0.09 | 68/68 | 0 | 14 / 27 | none |
| build-hm-2 | hydrogen-medium | 45 s | 26.5k / 9.0k / 4.6k | 0.37 | 0.09 | 68/68 | 0 | 15 / 30 | none |
| build-hm-3 | hydrogen-medium | 41 s | 23.0k / 7.6k / 3.3k | 0.32 | 0.08 | 68/68 | 0 | 14 / 26 | none |
| build-nm-1 | neon-medium | 79 s | 25.0k / 10.6k / 5.7k | 0.81 | 0.20 | 68/68 | 0 | 20 / 41 | none |
| build-hh-1 | hydrogen-high | 66 s | 31.6k / 14.5k / 9.5k | 0.54 | 0.14* | 68/68 | 0 | 16 / 33 | none |
| build-hl-1 | hydrogen-low | 26 s | 22.2k / 4.7k / 1.3k | 0.24 | 0.06 | 68/68 | 0 | 14 / 26 | none |

\* The runner's own gate reading before build-hl-1 said weekly 47.86 (up 0.3): a stale snapshot. The helper's
reading a few seconds later (47.42) is used.

Totals: 6 rounds, 5h 79.67 -> 77.05 (2.6 pt), weekly 48.02 -> 47.36 (0.7 pt). The matrix note expected 10-15 pt;
with no fix-ups it cost a fifth of that.

## Verdicts

- **Ceiling again.** Every model, Hydrogen Low included, passed 68/68 on the first round. No fix-up round was used,
  so the fix-up loop went untested in this phase. A precise ~40-line design note is a solved problem for all of them.
- **Same three ambiguities, same choices, from every model:** duplicate names in `shared_by` (all deduplicate;
  the spec only forbids duplicates in `people`), `bool` / NaN / Infinity percents (all reject), and the format of
  `Total: $<sum>` (all use `$d.cc`). All six choices match the reference. Hydrogen Low wrote "no deviations" and then
  listed them anyway.
- **Scope discipline: perfect.** Every run touched only `src/splitbill.py` and `tests/test_splitbill.py`, and nothing
  was denied.
- **Risky code (read by Claude):** all six spread tax and tip with exact integer `divmod(amount * subtotal, bill)` and
  sort by `(-remainder, seat index)`; tax and tip are rounded with `Decimal.quantize(ROUND_HALF_UP)` on
  `Decimal(str(x))`. No floats anywhere.
- **Tests written:** Neon Medium wrote the most (20 functions / 41 cases), Hydrogen High next (16 / 33); Hydrogen
  Low and Medium ~14 / 26-30. Hidden-test results don't separate them, so this and cost are the only differences.

## Extra check: differential fuzz (no Gemini cost), and a bug in Claude's reference

Because the hidden tests hit a ceiling, Claude added `scripts/fuzz_build.py`: it runs each build's final code and the
reference on random inputs (80% valid, 20% invalid: empty/duplicate people, unknown sharers, bad prices, negative /
bool / NaN / text percents) and compares results, error behaviour and `format_summary`.

- First run: **all six builds disagreed with the reference in the same 33 of 20,000 cases**, all with tax 33.333%.
  Checked with exact fractions: **the reference was wrong.** It spread cents with `Decimal` division, and at 28
  significant digits a big share (341.333...) keeps fewer fraction digits than a small one (8.333...), so an exact
  tie looked unequal and the cent went against seating order. The hidden tests never had a tie between shares with
  different integer parts, so they couldn't see it. Every Gemini build used exact integer arithmetic and was right.
- Fixed the reference (`keys/splitbill_ref`, integer `divmod`). It still passes 68/68 hidden tests, and the fuzz now
  shows **0 differences for all six builds** (20,000 cases with seed 1 and 50,000 with seed 2, plus 2,000
  `format_summary` cases each). `fuzz-splitbill.json` holds the seed-2 run.
- Lesson: a reference implementation is a draft too. Fixed examples check the builder; differential fuzzing checks
  the builder and the reference against each other. Six independent builds agreeing against the reference was the signal.

## Ideas for a fixture v2 (not done)
- A spec with real judgment calls or a rule interaction (e.g. per-item discounts before tax, minimum tip per
  person, currency with no minor unit), so builds can differ and the fix-up loop gets exercised.
- Put the tie case above into the hidden tests (a regression test for the reference).
