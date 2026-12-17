# Experiment: Claude Code leads, Gemini (via agy) critiques and builds

December 2026. One person on a Claude Pro plan and a Google AI Pro plan wanted to know whether running both together beats Claude alone. Does it save Claude usage, improve quality, or both?

- **Setup:** Claude Code (Claude Opus 5.5) as the lead, and Google's Antigravity CLI (`agy` 1.5.32) for headless Gemini runs. Everything was on Windows 11.
- **Project:** a personal game-backlog picker web app for a Steam backlog:
  - Python, FastAPI, SQLite, Jinja2 and vanilla JS;
  - background enrichment from the Steam store, SteamSpy and HowLongToBeat;
  - a mood/time/device picker, a play log and a "Play next" queue;
  - deployed to a small single-board computer (1 GB RAM) as a systemd service with backup and rollback.
- **Size:** 20 commits, 153 tests, about 35 Gemini rounds over one long day, across several chained Claude Code sessions.

Model names are agy's codenames at the time: **Hydrogen** is Flash-class (fast, cheap); **Neon** and **Carbon** are heavier, Pro-class. The effort level is part of the model ID (`gemini-4-hydrogen-medium`).

## Who did what
- **Claude:**
  - all design notes;
  - the core logic: sync/diff, enrichment and rate limiting, title matching, mood classification, scoring and play-log sessions;
  - hidden acceptance tests;
  - calibration on real data;
  - browser measurements;
  - deploys and real-host checks;
  - deciding which review points to accept.
- **Gemini:**
  - a design critique before nearly every step;
  - most of the UI, templates, JS, CSS and routes;
  - deploy scripts and the README;
  - most of the tests;
  - judging dry-run evidence files;
  - a final whole-app audit.

## Allowance used (whole project)

| Pool | Used |
|---|---|
| Claude Pro, weekly | 17 percentage points |
| Claude Pro, 5-hour | about 1.2 windows |
| Gemini (agy), weekly | ~16% (plus ~6% more for the final Carbon audit) |
| agy's separate Claude allowance | ~5% weekly (one comparison job) |

Of the Gemini use, 3 Carbon High rounds were more than half; ~25 Hydrogen rounds and 6 Neon rounds shared the rest.

## Results by model

| Model | Job | Result |
|---|---|---|
| Hydrogen Medium | Builder | From a precise design note: green first time in 1-3 min, with no self-caused fix-ups for 6 steps in a row. Fix-ups (from new input) took 13-70 s and were right first time. Weakness: fewer, broader tests. |
| Hydrogen High | Design critic, reviewer | ~1% of the 5-hour pool per critique. Late critiques were all real points with 0 false alarms. Missed subtle concurrency and time-ordering bugs. |
| Neon High / Medium | Critic, builder | Strong judgment on fuzzy product logic. Its questions round found bugs in Claude's own core. ~2x Hydrogen per token. On precise briefs, Hydrogen did as well. |
| Carbon High | Deep reviewer | Found the most serious bugs: a stale concurrent sync overwriting newer data, a session misdated by days, a deploy rollback leaving the service down. 0 false alarms. Slow (5-14 min) and ~12-15x Hydrogen's cost; one round can use 14-22% of the 5-hour pool. |
| Claude Sonnet via agy | One head-to-head with Hydrogen | Equal code, much better tests (62 vs 21), but ~30x the quota per token. |

## Quality
- **Per-step reviews:** Gemini's design reviews and questions caught about 55 real issues, most before code existed. Several would have silently corrupted data:
  - matching "Half-Life 2: Episode One" to "Half-Life 2";
  - a tie bug that would only ever suggest the same 20 games;
  - sessions filed under the wrong day;
  - a stale sync overwriting newer data.
  - Many were in Claude's own designs. Only 1 false alarm, and it came from a stale design note.
- **Final whole-app audit:** run after all of that. Hydrogen High found 8 real issues (4 min, 1.5% of the 5-hour pool), and Carbon High found 15 (14 min, 22%), with 18 distinct real issues between them. Per-step reviews miss cross-module and long-run problems: retries that never happen, deploy edge cases, data drift.
- **Neither model nor Claude** caught two environment facts that only the real host showed: `sudo -n -l <cmd>` exits 0 even when a password is needed, and a hostname clash on the LAN.

## Did it save Claude usage?
**In this run, the mature workflow used far less Claude quota per step than the early steps** (there was no Claude-only baseline; the comparison is between early and mature steps of the same project). Claude's cost followed **session context length** more than who wrote the code:
- a step in a fresh session cost 3-4% of the 5-hour window;
- a step at ~200k tokens of context cost 13-21%, even when small.

The workflow that worked, at about 4% of Claude's 5-hour window plus 4% of Gemini's per feature:
1. Claude writes a precise design note.
2. Hydrogen High critiques it, and Claude accepts or rejects each point.
3. Hydrogen Medium builds it and runs pytest itself (allowed through a regex permission rule).
4. Claude verifies by measuring instead of reading every line: hidden tests, dry runs on a copy of real data, browser measurements.
5. Gemini fixes its own work in the same conversation.
6. A fresh Claude session for the next step.

Early steps lost the savings to Claude reading every generated line, Gemini being unable to run tests, and one ever-growing conversation.

## What worked
- Critique before code, every step.
- Questions first when the brief is vague.
- Gemini fixing its own work in the same agy conversation.
- Letting Gemini run pytest, and only pytest.
- Stub harnesses that turn scripts into evidence files Gemini can judge.
- Browser measurements instead of reading CSS.
- Hidden grading tests.
- A label line on every prompt, so runs are easy to follow in `agy --hub`.

## Limits and gotchas
- **Headless agy denies every shell command** except explicitly allowed ones, and a denied command silently ends the agent's turn. Always say so in the brief, and list the files to read.
- **On Windows,** a plain `command(...)` permission rule must match the full command line, so use `command(regex:...)`. PowerShell 5.1 mangles long `-p` prompts, so feed prompts on stdin.
- **Stubs only know what you put in them.** Real-host facts need real-host checks.
- **Carbon's price:** budget it. Its cost scales with how much code you hand it: on a ~40k-line app a whole-app Carbon audit took 49% of the 5-hour pool, not 22% (see docs/field-notes.md, 2026-12-17).
- **Long Claude sessions are expensive.**
