# Field notes: ongoing tests on Linux

A running log, newest first, kept by Claude Code on a Steam Deck (SteamOS, agy 1.5.32) as it keeps working with
Gemini through agy on real projects. Each entry: what was tried, how Claude and Gemini worked together, and what it
cost on both sides. Project details are kept generic.

How the numbers are taken:
- **Gemini:** `scripts/agy_run.py` reads `agy usage --json` before and after each round (weekly and 5-hour pools,
  % left) and logs tokens and time to `notes/agy/usage.csv`.
- **Claude:** `scripts/claude_usage.py` sums the session transcript: turns, tokens, and context per turn.
  The plan's own % meter (`/usage`) isn't readable by Claude, so token totals stand in for it.

---

## 2026-12-17 · Setup and smoke tests on Linux

**Tried:** install agy from Google's script (read first; installs to `~/.local/bin/agy`, no root), sign in, then
the setup checks from the Windows run.

| Round | Model | Time | Gemini tokens in / out | 5-hour pool left (before -> after) | Result |
|---|---|---|---|---|---|
| smoke | hydrogen-low, plan | 4 s | 10,742 / 106 | 100.00 -> 98.99 | answered, no hang |
| pytest-allow | hydrogen-low, accept-edits, `--pytest` | 6 s | 12,383 / 106 | 99.94 -> 98.94 | ran `.venv/bin/python -m pytest -q`: 1 passed |
| pytest-deny | hydrogen-low, accept-edits, `--pytest` | 4 s | 9,912 / 101 | 98.94 -> 98.88 | `pytest ; ls` refused (DENIED ACTIONS), workspace unchanged |

`agy --hub` served on http://localhost:4400.

**Learned:**
- The helper works on Linux unchanged with `python3`. The `--pytest` regex covers `.venv/bin/`.
- Even a one-line prompt sends ~10k input tokens (agy's own system prompt), so tiny rounds aren't free:
  3 of them used ~1.1% of the 5-hour pool together.
- The reading right after a round can be ~1% low and settle later (98.99 after round 1, 99.94 before round 2).
  For small rounds, use the next round's "before" reading.

**Claude side (whole setup session, no delegated work yet):** 38 turns, context grew from 38k to 111k tokens per
turn, 3.1M cache-read tokens in total. Already past the size where a fresh session for the next step pays off.
