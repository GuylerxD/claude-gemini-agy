# Phase 2: seeded-bug review matrix (2026-12-17)

Fixture `fixtures/review-loans` (~355 lines, 14 seeded bugs, 5 decoys, 7 known extras), same prompt for every model
(`prompts/review.md`), `--mode plan`, agy 1.5.32, Linux. 14 of the planned 15 runs (rev-ch-2 skipped, see below).
Claude triaged every finding of every run against the code (`<run>/triage.json`; rescored into `score-triaged.json`).

## Results (after triage)

Cost = this round's "before" reading minus the next round's "before" (5h / weekly points). Tokens: in / out / thinking.

| Run | Model | Time | Tokens | 5h cost | Weekly | Findings | Seeded found | Extras | False alarms | Decoys hit |
|---|---|---|---|---|---|---|---|---|---|---|
| rev-hl-1 | hydrogen-low | 23 s | 16.3k / 4.9k / 3.1k | 0.21 | 0.05 | 15 | 13/14 | X07 | 0 | 0 |
| rev-hl-2 | hydrogen-low | 22 s | 16.2k / 4.7k / 2.7k | 0.20 | 0.05 | 15 | 13/14 | X07 | 0 | 0 |
| rev-hl-3 | hydrogen-low | 20 s | 16.3k / 4.0k / 2.3k | 0.18 | 0.04 | 14 | 13/14 | X07 | 0 | 0 |
| rev-hm-1 | hydrogen-medium | 39 s | 16.5k / 8.7k / 6.6k | 0.30 | 0.08 | 15 | 13/14 | X07 | 0 | 0 |
| rev-hm-2 | hydrogen-medium | 44 s | 16.3k / 10.0k / 7.9k | 0.34 | 0.09 | 15 | 13/14 | X07 | 0 | 0 |
| rev-hm-3 | hydrogen-medium | 46 s | 16.4k / 11.0k / 8.9k | 0.36 | 0.09 | 15 | 13/14 | X07 | 0 | 0 |
| rev-hh-1 | hydrogen-high | 77 s | 16.7k / 18.8k / 16.6k | 0.10* | ~0.1* | 16 (1 dup) | 13/14 | X07 | 0 | 0 |
| rev-hh-2 | hydrogen-high | 63 s | 16.5k / 14.4k / 12.2k | 0.44 | 0.11 | 16 (1 dup) | 13/14 | X07 | 0 | 0 |
| rev-hh-3 | hydrogen-high | 86 s | 16.4k / 19.7k / 17.2k | 0.58 | 0.14 | 17 (1 dup) | 13/14 | X06, X07 | 0 | 0 |
| rev-nm-1 | neon-medium | 83 s | 15.9k / 12.0k / 9.9k | 0.77 | 0.19 | 15 | 13/14 | X07 | 0 | 0 |
| rev-nh-1 | neon-high | 182 s | 16.0k / 26.0k / 23.2k | 1.36 | 0.59 | 16 | 13/14 | X06, X07 | 0 | 0 |
| rev-nh-2 | neon-high | 180 s | 15.9k / 27.7k / 25.0k | 1.55 | 0.39 | 17 | 13/14 | X01, X06, X07 | 0 | 0 |
| rev-nh-3 | neon-high | 164 s | 16.1k / 24.2k / 21.1k | 1.38 | 0.35 | 17 | 13/14 | X01, X06, X07 | 0 | 0 |
| rev-ch-1 | carbon-high | 476 s | 16.3k / 49.4k / 46.7k | 10.55 | 2.64 | 15 | 13/14 | X07 | 0 | 0 |

\* rev-hh-1's next "before" reading looks stale (weekly went *up* 0.23); its real cost is probably ~0.4 like hh-2.

Totals: 14 rounds, 5h 97.99 -> 79.67 (18.3 pt, of which Carbon 10.6), weekly 52.60 -> 48.02 (4.6 pt).
Gemini wall time ~28 min (Carbon ~8 min of it).

## What it shows

- **Ceiling effect: the fixture doesn't separate the models.** Every one of the 14 runs found the same 13 seeded bugs
  and missed the same one (B11), with 0 false alarms and 0 decoy hits. Hydrogen Low did as well as Carbon High for
  ~1/50 of the cost (0.2 vs 10.6 pt of the 5-hour pool). The only differences are in the extras: Neon High
  found the most (X06 CSV quoting in 3/3 runs, X01 renew-after-return in 2/3); Hydrogen High found X06 once; the rest
  only found X07.
- **B11 (state file overwritten in place, not atomic) was missed by all 14**, Carbon included. No model treats
  "a crash mid-write loses the file" as a defect unless asked. All of them reported the nearby load()/save()
  defects (X07: loan-id counter not advanced on load; history not saved) instead, and those land within B11's
  ±3-line window, so the auto-scorer credited B11 four times wrongly (triage corrected that).
- **X07 was found by all 14** (it's a real data-loss bug: ids collide after a restart): the key's "extras" are as
  visible as the seeded bugs.
- **Decoys never fooled anyone.** Most replies named the decoys in their "suspected but fine" paragraph, with the
  right reason (MD5 non-security, whitelisted ORDER BY column, wait loop with a give-up path, chained KeyError).
- **Cost scales with thinking, not with input.** Input is the same ~16k for everyone; output+thinking goes
  ~8k (low) -> ~17k (medium) -> ~35k (high) -> ~50k (neon-high) -> ~96k (carbon-high). Per token, Neon High costs ~2x
  Hydrogen High, and Carbon ~4x Neon High (10.6 pt for ~96k vs 1.4 pt for ~50k).
- Speed: Hydrogen Low 20 s, Medium 40 s, High 75 s, Neon Medium 80 s, Neon High 3 min, Carbon 8 min.
- Format discipline was perfect: 14/14 replies had a parseable JSON block with file + line; no empty replies, no
  denied actions.

## Harness notes (for summarize.py / a fixture v2)

- **Scorer anchors:** B07's anchor is the use site (`seen.add(member)`, service.py:104), but every model reported it at
  the cause (`Member.__eq__` without `__hash__`, models.py:29), so the auto-match missed B07 in 13/14 runs. Suggest an
  optional second anchor per bug.
- B11's ±3 window covers `def load` (store.py:104), which caught unrelated load() findings. Suggest a smaller window
  for that bug, or anchors that don't sit next to other functions.
- **Fixture v2 idea:** to separate the models, the bugs need to be harder: cross-file invariants, a spec rule that
  needs two clauses combined, a concurrency issue that isn't a textbook "lock per call", a durability bug like B11.
  Most of the current seeded bugs are textbook patterns that even the smallest model knows.
- **rev-ch-2 was skipped on purpose** (the 5h pool at 79.7% passed the 55% gate): 14/14 identical results meant a second
  Carbon run would spend ~10 pt of the 5h pool and ~2.6 pt of the weekly for no new information, and the weekly pool
  (48% with 6 days left) is the one that's short. To run it later:
  `python3 experiments/scripts/run_matrix.py experiments/matrices/phase2-review.json --results experiments/results/suite1 --only rev-ch-2 --min-5h 55`

## New extras seen

None beyond the key's X01-X07. No finding needed a new "extra" id, and none was false.
