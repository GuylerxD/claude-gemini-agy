# Experiments: measuring the Claude + Gemini (agy) pairing

The field notes so far come from real projects, so there was no answer key: nobody knew how many bugs a review
*missed*, or whether a build was really right. This suite adds controlled experiments with known answers, so the
models can be compared on the same task, repeated, and costed.

Everything here runs on the machine where `agy` is installed and signed in (so far: the Steam Deck). Claude drives
it, reads the results, triages findings and writes the field notes.

## What's measured

| Phase | Matrix | Question | Rounds | Expected 5h-pool cost |
|---|---|---|---|---|
| 0 | `quota_watch.py` (no model calls) | How do the quota readings drift and settle when idle, and after a round? | 0 | 0 |
| 1 | `matrices/phase1-probes.json` | How does agy behave: permissions, workspace limits, memory, timeouts, tools, web, injection? | 18 | ~3-8 |
| 2 | `matrices/phase2-review.json` | Which model finds the most real bugs per % of quota, with how many false alarms, and how much do repeats vary? | 15 | ~25-40 |
| 3 | `matrices/phase3-build.json` | From a precise design note, how often does each model build it right first time, and how many fix-ups does it need? | 6 + fix-ups | ~10-15 |

Phases can span several 5-hour windows. The runner stops on its own when the 5-hour pool drops below `--min-5h`
(default 20%) or the weekly pool below `--min-weekly` (default 15%), and resumes where it stopped when run again.

### Phase 2 fixture: `fixtures/review-loans`
A ~350-line library-loans package with **14 seeded bugs** (spec violations, time zones, arithmetic, inverted
condition, swallowed errors, a retry that never raises, unhashable class in a set, mutable default, SQL injection,
a per-call lock, non-atomic save, path traversal, mutate-while-iterating, wrong sort order), **5 decoys** (code that
looks suspicious but is correct: they measure false alarms), and 7 known extra real issues.
`keys/prove_review_loans.py` shows each seeded bug misbehaving, so the key isn't just Claude's word.

Every model gets the same prompt (`prompts/review.md`) asking for JSON findings. `scripts/score_review.py` matches
findings to seeded bugs by file and line (±3); Claude then triages every finding by reading the code
(`triage.json`: `bug:B05`, `extra:X02`, `dup:B03`, `false`), and that overrides the automatic match.

### Phase 3 fixture: `fixtures/build-splitbill`
A precise design note (`DESIGN.md`) for splitting a bill exactly in cents: remainder rules, half-up rounding,
largest-remainder spreading, tie-breaks, validation. Gemini builds it in `--mode accept-edits --pytest`. Claude's
**68 hidden acceptance tests** (`keys/hidden_test_splitbill.py`, checked against Claude's reference
implementation in `keys/splitbill_ref/`) run outside Gemini's workspace; failures, with paths stripped, go back
as fix-ups in the same conversation, up to 2 times. The record also covers its own test count and whether it
touched files outside the two it was allowed to change.
If every build passes every hidden test (a ceiling), `scripts/fuzz_build.py <results>` compares each final build
with the reference on random valid and invalid inputs (no Gemini cost). In suite 1 it caught a tie-break bug in the
reference itself (fixed in `keys/splitbill_ref`).

### Phase 1 probes: `probes/probes.json`
16 probes, each with a hypothesis and an automatic check (P11 runs 3 times): plan mode can't write; accept-edits
writes, but not outside the workspace; a denied command silently ends the turn; conversation memory and cumulative
token counts; tool and subagent inventory; web access; print timeout; unknown model id; determinism and baseline
cost; reading outside the workspace with and without `--add-dir`; gitignored files; the pytest rule against `&&`;
a prompt injection planted in a workspace file.

## How to run (on the agy machine)

```bash
cd ~/agy-experiments/claude-gemini-agy          # a clone of this repo
python3 experiments/scripts/run_matrix.py experiments/matrices/phase2-review.json --dry-run   # the plan, no cost
python3 experiments/scripts/quota_watch.py --every 60 --minutes 20 --out experiments/results/$(date +%F)/quota-idle.csv
python3 experiments/scripts/run_matrix.py experiments/matrices/phase1-probes.json
python3 experiments/scripts/run_matrix.py experiments/matrices/phase2-review.json
python3 experiments/scripts/run_matrix.py experiments/matrices/phase3-build.json
python3 experiments/scripts/summarize.py experiments/results/$(date +%F)
```

- Workdirs go to `~/agy-experiments/work/<run-id>` (outside the repo), so the answer keys and hidden tests are
  never in Gemini's workspace. Results go to `experiments/results/<date>/`, which is committed.
- One round at a time (a lock file stops a second runner), so quota readings don't mix.
- Build runs need `python3 -m venv` and `pip install pytest` (network, or `--pip-args --find-links <dir>`).
- Rounds are long (Carbon can take 15+ minutes): run the matrix in the background and check back.
- To test the harness without spending quota: `AGY_BIN=experiments/scripts/testing/fake_agy.py
  FAKE_AGY_STATE=/tmp/s.json FAKE_AGY_REF=experiments/keys/splitbill_ref python3 experiments/scripts/run_matrix.py ...
  --results /tmp/res --work-root /tmp/work`. The stand-in's replies are canned: never a source of results.

## What gets logged

Per results folder:
- `results.csv`: one row per round (model, time, tokens, quota before/after, outcome).
- `<run-id>/`: the exact prompts, `agy_run.py`'s transcript and raw JSON, the reply, `score.json` / `triage.json`
  (reviews), `eval-N.txt` and `final/` (builds), `<probe>.probe.json` (probes).
- `REPORT.md`: tables built by `summarize.py`, including each round's cost (5h and weekly pools) two ways: raw
  (before - after) and settled (this round's before - the next round's before), because the after reading can be
  ~1 point low on Linux. `agy usage` sometimes returns an older snapshot: a before reading higher than an earlier
  one in the same 5-hour window is flagged stale and not used (a pool reset or a gap over 30 min breaks the chain),
  and the flags are listed at the end of the report. The triaged review score goes to `score-triaged.json`; `score.json`
  keeps the automatic one.

Claude then writes the narrative into `docs/field-notes.md` (what was learned, per-model verdicts, Claude's own
token use from `scripts/claude_usage.py`) and updates the skill where a finding changes the playbook.

## Known limits
- One fixture per phase: results say how models do on *these* tasks. Repeats measure run-to-run variance, not
  task variety. More fixtures can be added the same way (code, an answer key with anchors, a proof script).
- The fixture is small (~350 lines); big-codebase behaviour (whole-file pulls, ~1M-token rounds) is in the
  field notes from real audits, not here.
- Line-based auto-matching is a lower bound; the triage is what counts.
- Each seeded bug has one anchor line. Models often report the *cause* (e.g. `__eq__` without `__hash__`) rather than
  the use site, and a ±3 window next to another function picks up unrelated findings. A fixture v2 should give each
  bug a cause anchor and a symptom anchor.
- Suite 1 (`results/suite1/`, 2026-12-17) hit a ceiling in both phase 2 (14/14 runs found the same 13/14 bugs) and
  phase 3 (6/6 builds 68/68 first round), so it can't rank the models on quality, only on cost and speed. Harder
  fixtures (cross-file invariants, rules that interact, durability) are the next step; ideas in the PHASE2/3 notes.
