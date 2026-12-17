# claude-gemini-agy

A [Claude Code](https://claude.com/claude-code) skill and helper script for working with **Gemini through Google's Antigravity CLI (`agy`)**. Claude leads, and Gemini critiques designs, builds code and audits.

It comes out of a one-day experiment building a real web app with both. The short version:
- Gemini's reviews caught ~55 real bugs (plus 18 distinct real issues in a final audit), many of them in Claude's own designs.
- Gemini's builds were fast and cheap.
- Claude's cost was driven mostly by session length, so a fresh session per step mattered more than delegation.

The full write-up is in [`docs/experiment-report.md`](docs/experiment-report.md).

A later controlled suite (`experiments/`, 39 rounds, answer keys and hidden tests) found that textbook bugs and
precise specs are solved by every model, the cheapest included: Hydrogen Low matched Carbon High on seeded bugs for
~1/50 of the quota, and all six builds passed 68/68 hidden tests first time. Results:
[`experiments/results/suite1/REPORT.md`](experiments/results/suite1/REPORT.md), narrative in the field notes.

## What's here

| Path | What it is |
|---|---|
| `skills/gemini-agy/SKILL.md` | The playbook Claude loads before using Gemini: model guide, workflow, helper usage, agy gotchas |
| `skills/gemini-agy/final-audit.md` | A prompt template for a whole-app audit (installed with the skill) |
| `scripts/agy_run.py` | A stdlib-only Python helper that runs one agy round and keeps a record of it — Windows and Linux |
| `scripts/claude_usage.py` | Sums a Claude Code session's token use from its transcript, to set Claude's cost next to Gemini's |
| `templates/CLAUDE-snippet.md` | A section for your `~/.claude/CLAUDE.md` that makes Gemini the default |
| `docs/experiment-report.md` | What we did, what each model was good at, and what it cost |
| `docs/field-notes.md` | A running log of later tests on Linux: rounds, quota readings, how the pairing went |
| `experiments/` | Controlled experiments with known answers: seeded-bug review fixture, build fixture with hidden acceptance tests, agy behaviour probes, a matrix runner and scorer. See [`experiments/README.md`](experiments/README.md) |

## What `agy_run.py` does
- Adds a `[<project> · <label>]` line to the prompt, so runs are easy to find in `agy --hub`.
- Adds a footer telling the agent that shell commands are denied. In headless agy, a denied command silently ends the turn.
- With `--pytest`, uses a regex permission rule to limit which command runs to `.venv/(Scripts|bin)/python -m pytest <plain args>`. Because pytest executes project code (tests, `conftest.py`), this is not a sandbox; use it only on projects you trust, with a clean git tree.
- Reads the Gemini quota (weekly and 5-hour, to 2 decimals) before and after the round. It reads 3 times and keeps the
  newest snapshot, because `agy usage` sometimes returns a stale one.
- Appends the prompt and reply to `notes/agy/<label>.md` and a row to `notes/agy/usage.csv`.
- Prints the conversation id, time, tokens, quota change and the reply.

```text
python ~/.claude/agy/agy_run.py <label> --model gemini-4-hydrogen-medium --mode plan --prompt notes/agy/prompts/x.md
python ~/.claude/agy/agy_run.py <label> ... --conversation <id>            # continue the same conversation
python ~/.claude/agy/agy_run.py <label> ... --mode accept-edits --pytest   # edit files and run tests
```

## How it works
1. **Get `agy`:** install Google's Antigravity CLI (`agy`), sign in with a Google account that has a Gemini plan, and verify `agy usage --json` and `agy models` work.
2. **Skill discovery:** Claude Code finds `~/.claude/skills/gemini-agy/` automatically by its description (or you can invoke `/gemini-agy` directly).
3. **Who runs what:** Claude writes the prompt files and runs `agy_run.py` itself—you don't need to invoke `agy_run.py` manually.
4. **Project notes:** `notes/agy/` is created inside each project you work on (`notes/agy/prompts/` is where Claude puts prompt files). Add `notes/` to that project's `.gitignore` if you don't want transcripts committed.
5. **`--pytest` requirement:** `--pytest` expects a `.venv` in the project root.

## Install
1. Install and sign in to `agy` (Google Antigravity CLI) with a Google account that has a Gemini plan. On Linux, `curl -fsSL https://antigravity.google/cli/install.sh -o agy-install.sh`, read it, then `bash agy-install.sh`: it installs to `~/.local/bin/agy` without root (and adds a PATH line to `~/.bashrc`/`~/.bash_profile`). Sign in with `agy login`. Check that `agy usage --json` and `agy models` work.
2. Copy the skill (which includes `final-audit.md`) and the helper into your Claude Code folder:
   - `skills/gemini-agy/` to `~/.claude/skills/gemini-agy/`
   - `scripts/agy_run.py` to `~/.claude/agy/agy_run.py`
3. Optionally, add `templates/CLAUDE-snippet.md` to `~/.claude/CLAUDE.md`, so Claude uses Gemini by default.
4. Python 3.9+ is needed for the helper; it uses the standard library only.

## Caveats
- **Version:** tested with agy 1.5.32 on Windows 11 and on Linux (SteamOS on a Steam Deck). On Linux the helper works unchanged with `python3`: a print-mode round doesn't hang, the `--pytest` rule allows `.venv/bin/python -m pytest -q` and denies a chained `... ; ls`, and `agy --hub` serves on port 4400.
- **Quota readings:** on Linux, the reading taken right after a round sometimes jumped by ~1% and settled later, and `agy usage` sometimes returns an older snapshot; for small rounds, trust the next round's "before" reading, and treat a "before" that is higher than an earlier one as stale.
- **Model names:** agy's model codenames, effort levels and quota rules may change. Check `agy models` and `agy --help`.
- **Numbers:** the quota figures come from one person's plans on one project. Treat them as rough guides.
- **Never** run agy with `--dangerously-skip-permissions`.
- **Not affiliated with Anthropic or Google.**

## License
MIT
