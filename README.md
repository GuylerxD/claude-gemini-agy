# claude-gemini-agy

A [Claude Code](https://claude.com/claude-code) skill and helper script for working with **Gemini through Google's Antigravity CLI (`agy`)**. Claude leads, and Gemini critiques designs, builds code and audits.

It also has a matching skill and helper for **OpenAI's GPT models through the Codex CLI**, on a ChatGPT plan (see [GPT through Codex](#gpt-through-codex)). Use either one, or both as two reviewers from different model families.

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
| `skills/codex-gpt/SKILL.md` | The playbook Claude loads before using GPT through Codex: roles next to Gemini, model guide, helper usage, Codex gotchas |
| `scripts/codex_run.py` | The Codex counterpart of `agy_run.py`: runs one `codex exec` round in Codex's sandbox and keeps the same kind of record |
| `templates/CLAUDE-snippet-codex.md` | A section for `~/.claude/CLAUDE.md` that adds GPT as a second teammate |
| `docs/experiment-report.md` | What we did, what each model was good at, and what it cost |
| `docs/field-notes.md` | A running log of later tests on Linux: rounds, quota readings, how the pairing went |
| `experiments/` | Controlled experiments with known answers: seeded-bug review fixture, build fixture with hidden acceptance tests, agy behaviour probes, a matrix runner and scorer. See [`experiments/README.md`](experiments/README.md) |

## What `agy_run.py` does
- Adds a `[<project> · <label>]` line to the prompt, so runs are easy to find in `agy --hub`.
- Adds a footer telling the agent that shell commands are denied. In headless agy, a denied command silently ends the turn.
- With `--pytest`, uses a regex permission rule to limit which command runs to `.venv/(Scripts|bin)/python -m pytest <plain args>`. Because pytest executes project code (tests, `conftest.py`), this is not a sandbox; use it only on projects you trust, with a clean git tree.
- Reads the Gemini quota (weekly and 5-hour, to 2 decimals) before and after the round. It reads 3 times and keeps the
  newest snapshot, because `agy usage` sometimes returns a stale one.
- Runs **one round at a time per machine**, across every Claude session (sessions can't see each other's rounds).
  If another round is running, it prints who holds it and waits (`--lock-wait`, default 1800 s; `0` = give up at
  once). It's an OS file lock on `~/.cache/agy_run.lock` (or `$AGY_LOCK_FILE`), so a crashed or killed run never
  leaves a stuck lock.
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
5. **Updating:** the installed copies don't follow the repo. After a `git pull`, copy `skills/gemini-agy/` and
   `scripts/agy_run.py` again (same targets as step 2) on every machine you use.

## GPT through Codex

`scripts/codex_run.py` does for Codex what `agy_run.py` does for agy:
- Adds the `[<project> · <label>]` label line.
- `--mode plan` runs Codex in its read-only sandbox; `--mode edit` in its workspace-write sandbox (edits inside the project and runs commands there, no network). Approvals are set to `never`, so anything the sandbox blocks fails instead of hanging. Exec-policy rules and the user's `config.toml` (MCP servers included) aren't loaded, so nothing runs outside the sandbox. It never bypasses the sandbox.
- Reads this round's tokens (per round, also on a continued conversation), model, effort and the ChatGPT plan's limits (5-hour and weekly, **% used**) from Codex's session file.
- On a timeout, stops Codex and everything it started.
- Runs **one Codex round at a time per machine**, across Claude sessions, like `agy_run.py` (its own lock,
  `~/.cache/codex_run.lock`). `--no-lock` is for parallel rounds you OK, each in its own git worktree.
- Appends the prompt, reply, the commands Codex ran and the files it changed to `notes/codex/<label>.md`, and a row to `notes/codex/usage.csv`.
- Prints the conversation id, model, effort, tokens, limits and the reply.

```text
python ~/.claude/codex/codex_run.py <label> --mode plan --effort high --prompt notes/codex/prompts/x.md
python ~/.claude/codex/codex_run.py <label> ... --conversation <id>                 # continue the same conversation
python ~/.claude/codex/codex_run.py <label> --mode edit --effort medium --prompt ... # edit files and run tests
python ~/.claude/codex/codex_run.py <label> --mode plan --image shot.png --prompt ... # judge a screenshot
```

Install:
1. Get the Codex CLI and sign in with a ChatGPT account that has a paid plan (Plus or higher). On Linux without Node (SteamOS, for example), take two files from the latest [openai/codex release](https://github.com/openai/codex/releases): `codex-x86_64-unknown-linux-musl.tar.gz` and `codex-code-mode-host-x86_64-unknown-linux-musl.tar.gz`. Check each against its sha256 on the release page, unpack them, and install them as `~/.local/bin/codex` and `~/.local/bin/codex-code-mode-host` (no root needed). Both are required: without the second, Codex can't read files. With Node, `npm install -g @openai/codex` works instead.
2. Run `codex login`, sign in in the browser, then check that `codex login status` says "Logged in using ChatGPT".
3. Copy the skill and the helper:
   - `skills/codex-gpt/` to `~/.claude/skills/codex-gpt/`
   - `scripts/codex_run.py` to `~/.claude/codex/codex_run.py`
4. Optionally, add `templates/CLAUDE-snippet-codex.md` to `~/.claude/CLAUDE.md`.
5. **Updating:** as with agy, recopy `skills/codex-gpt/` and `scripts/codex_run.py` after each `git pull`.

Codex runs only inside a git repository (`codex exec` refuses otherwise), and `--mode edit` should only be used on a clean git tree.

## Caveats
- **Version:** tested with agy 1.5.32 on Windows 11 and on Linux (SteamOS on a Steam Deck). On Linux the helper works unchanged with `python3`: a print-mode round doesn't hang, the `--pytest` rule allows `.venv/bin/python -m pytest -q` and denies a chained `... ; ls`, and `agy --hub` serves on port 4400.
- **Quota readings:** on Linux, the reading taken right after a round sometimes jumped by ~1% and settled later, and `agy usage` sometimes returns an older snapshot; for small rounds, trust the next round's "before" reading, and treat a "before" that is higher than an earlier one as stale.
- **Model names:** agy's model codenames, effort levels and quota rules may change. Check `agy models` and `agy --help`.
- **Numbers:** the quota figures come from one person's plans on one project. Treat them as rough guides.
- **Never** run agy with `--dangerously-skip-permissions`, or Codex with `--dangerously-bypass-approvals-and-sandbox`.
- **Codex:** tested with Codex CLI 0.178.0 on Linux (SteamOS on a Steam Deck) with ChatGPT Plus: plan and edit rounds, a resumed conversation that stays read-only, and a screenshot round. Not yet tested on Windows. Model names come from `~/.codex/models_cache.json` and will change.
- **Not affiliated with Anthropic, Google or OpenAI.**

## License
MIT
