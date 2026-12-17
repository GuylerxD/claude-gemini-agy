# Phase 0: idle quota readings (2026-12-17, agy 1.5.32, Linux)

`quota_watch.py --every 60 --minutes 20`: 20 readings, no Gemini or Claude-via-agy rounds during the window.
Start: Gemini 5h pool 10.29%, weekly 53.35%.

- **The 5-hour pool does not recover while idle.** Over 20 minutes it stayed at 10.29%. It doesn't refill as a
  rolling window. It waits for the fixed `reset_time` that `agy usage` reports (here about 3 hours later).
- **Readings flip between two values.** About every fourth reading showed 10.34 / 53.22 instead of 10.29 / 53.35:
  the 5h value went up and the weekly value went down at the same moment, then both came back. It looks like two
  backend copies of the counters answering in turn. Noise floor: about 0.05 points on the 5h pool and about 0.13 on
  weekly. Differences smaller than that between two readings mean nothing.
- The Claude-via-agy pool (3p) didn't move at all (100% / 95.09%).
- For the suite: per-round costs under ~0.1 point of the 5h pool can't be told apart from noise with one reading.
  Use the "settled" column (this round's before minus the next round's before) and compare means over repeats.
