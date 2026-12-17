# Field notes: ongoing tests on Linux

A running log, newest first, kept by Claude Code on a Steam Deck (SteamOS, agy 1.5.32, Codex CLI 0.178.0) as it
keeps working with Gemini through agy (and GPT through Codex) on real projects. Each entry: what was tried, how the
models worked together, and what it cost on both sides. Project details are kept generic.

How the numbers are taken:
- **Gemini:** `scripts/agy_run.py` reads `agy usage --json` before and after each round (weekly and 5-hour pools,
  % left) and logs tokens and time to `notes/agy/usage.csv`.
- **GPT (Codex):** `scripts/codex_run.py` reads the ChatGPT plan's limits (5-hour and weekly windows, % used) from
  Codex's session file after each round and logs tokens and time to `notes/codex/usage.csv`.
- **Claude:** `scripts/claude_usage.py` sums the session transcript: turns, tokens, and context per turn.
  The plan's own % meter (`/usage`) isn't readable by Claude, so token totals stand in for it.

---

## 2026-12-17 · Adding GPT through Codex (setup tests)

**Tried:** adding OpenAI's GPT models as a second teammate next to Gemini, through the Codex CLI on a ChatGPT Plus
plan. Installed Codex CLI 0.178.0 on the Deck from the official release (no Node there), wrote `codex_run.py` to
match `agy_run.py`, and ran six tiny rounds in a scratch git repo with a one-line bug.

| Round | Model, effort, mode | Time | Tokens in (cached) / out | 5-hour window used after | Result |
|---|---|---|---|---|---|
| probe 1 | astra 6.3, low, plan | 11 s | 36,811 (33,943) / 83 | 0% | couldn't read the file: `codex-code-mode-host` missing |
| probe 2 | astra 6.3, low, plan | 8 s | 23,819 (21,853) / 64 | 0% | found the bug |
| resume: try to write | astra 6.3, low, plan | 8 s | 47,935 (45,794) / 134 (cumulative) | 0% | refused: read-only, nothing written |
| fix + test | astra 6.3, medium, edit | 13 s | 37,143 (34,041) / 160 | 1% | fixed the bug, wrote a test, ran it: pass |
| "reply ok" | astra 6.3, default, plan | 4 s | 11,854 (9,472) / 5 | 1% | ok |
| screenshot | astra 6.3, high, plan | 5 s | 12,864 (9,472) / 37 | 1% | described a dashboard mockup correctly |

**Learned:**
- On Linux, the release binary alone isn't enough: `codex-code-mode-host` from the same release must sit next to
  it, or every file read fails and the model just says it couldn't see the file.
- Codex isn't like agy print mode: it runs shell commands inside its own sandbox, so it can `ls`, read files and
  run tests by itself. The helper doesn't need agy's "shell commands are denied" footer.
- `codex exec resume` has no `--sandbox` flag; passing `-c sandbox_mode=...` works, and a resumed read-only round
  still couldn't write.
- With approvals left on, `codex exec` warns that it will reject any approval request; the helper sets
  `approval_policy="never"` so blocked actions fail cleanly.
- The limits arrive as whole percents of the 5-hour and weekly windows. Six tiny rounds moved the 5-hour window
  from 0% to 1% used: too coarse to price one small round, so the numbers will mean more on real work.
- Asked its model, it says "GPT-6"; the session file has the real ID (`gpt-6.3-astra`), which the helper logs.

**First real round: GPT reviews the helper.** Astra 6.3, high effort, plan mode, asked for at most 8 real defects
in `codex_run.py`: 147 s, 637k tokens in (600k cached; it re-read files several times), 3.5k out, **4% of the
5-hour window and 1% of the weekly**. All 8 points were worth fixing: Claude confirmed 4 by testing (an id like
`--help` slipping through as a flag, cumulative tokens on resume, resume dropping `-C`, rule-based escape from the
sandbox), and fixed and re-tested all 8 except the Windows timeout and the retry-error path, which couldn't be
forced here. Take: a sharp, cheap-in-time reviewer, but on Plus a high-effort review of a whole file is a real
share of the 5-hour window, so give it only the files it needs.

**Not tested yet:** a real project step, Windows, the other models (Sol, Terra, Luna), efforts above high, and how
fast real work drains Plus.

## 2026-12-17 · Can agy make pictures? (image probe)

**Tried:** asked whether agy can generate images, to use Gemini as an art helper (game textures, posters) and not
only as a coder. Two tiny rounds in a scratch folder, `--mode plan`.

| Round | Model | Time | Gemini tokens in / out | 5-hour pool left (before -> after) | Result |
|---|---|---|---|---|---|
| probe 1 | hydrogen-low, plan | 6 s | 10,863 / 672 | 11.43 -> 11.36 | no direct image tool; lists an `image-generator` subagent |
| probe 2 (same conversation) | hydrogen-low, plan | 38 s | 18,531 / 1,247 (cumulative) | 11.36 -> 10.29 | subagent made a 1024x1024 JPG |

**Learned:**
- Print mode has no `generate_image` tool of its own, but the `image-generator` subagent works when the prompt asks
  for it by name. It ran in plan mode because the file goes to agy's per-conversation brain folder, not the workspace.
- You choose an aspect ratio and a base name; the size is fixed (1024x1024 for 1:1) and the format is JPG. Getting a
  specific look (here: chunky low-res retro) needs a post-processing script after: downscale, palette, dither.
- The picture matched the prompt well (subject, colors, "low-poly retro" styling), so it's useful for art drafts.
- An image round costs about 1% of the 5-hour pool on hydrogen-low: cheap enough for small asset batches.
- The user agreed to go a little under the usual ~10% stop line for this test only.

**Claude side (whole session, brainstorm + notes + probe):** 13 turns, context per turn 42k -> 76k tokens,
765k cache-read tokens, 10k output tokens.

## 2026-12-17 · Whole-app audit of a big app (~41k lines), all models

**Tried:** the first whole-app audit of a private hobby project (a single-user Python desktop app with a
GUI, 3D rendering, an LLM-driven background thread and local state files; ~41k lines). Too big for one round, so: a cheap probe,
three Hydrogen High rounds by area, Neon High on the judgment-heavy behavior and rule logic, then one Carbon High
cross-module pass that was told what rounds 1-4 had already found. All `--mode plan` (read-only). Claude checked every
finding against the code, measured the big ones with hidden headless probes, and checked money claims against the
app's real spend files.

| Round | Model | Area | Time | Gemini tokens in / out | 5-hour pool left (before -> after) | Findings |
|---|---|---|---|---|---|---|
| probe | hydrogen-low | can it read the repo | 7 s | 20,791 / 659 | 98.88 -> 98.76 | 3 answers, all right |
| A | hydrogen-high | backend (35 files, 8.5k lines) | 5.1 min | 318,878 / 66,927 | 98.76 -> 95.24 | 15: 9 confirmed, 6 plausible |
| B | hydrogen-high | windows + world (41 files, 14k lines) | 7.6 min | 1,073,742 / 95,093 | 95.76 -> 85.76 | 11: 2 confirmed, 8 plausible, 1 duplicate |
| C | hydrogen-high | rendering (51 files, 14k lines) | 6.8 min | 943,355 / 70,545 | 85.76 -> 76.79 | 6: 1 confirmed (measured), 5 plausible |
| D | neon-high | behavior + rules (42 files, 10k lines) | 11.9 min | 852,595 / 83,534 | 76.79 -> 60.85 | 12: 6 confirmed (1 measured), 6 plausible / duplicate |
| E | carbon-high | cross-module (40 files, 15k lines) | 16.1 min | 631,212 / 79,289 | 60.85 -> 11.43 | 15: ~3 confirmed + several new plausible, **1 rejected** |

Weekly pool: 75.0 -> 53.4 for the whole audit. About 50 distinct findings, 21 confirmed, 1 false.

**How the teamwork went:**
- Hydrogen High: best value. Round A found 9 real bugs for 3.5% of the 5-hour pool. Rounds B / C pulled whole
  files in to follow calls (~1M input tokens each), so they cost ~10% each and found less.
- Neon High earned its price on judgment work. It found the most serious confirmed bug of the audit (a gate the app's
  own rules depend on could be bypassed from plain text input: measured with a hidden probe) and two rule-integrity
  gaps the code-focused rounds missed.
- Carbon High found new cross-module issues the others missed (a key binding that closes the main window instead of
  a menu, power-loss-unsafe state writes, events lost when waking from sleep offline). But its headline finding, "every
  cheap call is priced 40x and counted as the expensive tier because the API returns dated model ids", was **wrong**:
  the app's real spend file matched the token stats to the cent. Same weakness as the PC run: confident claims about
  third-party internals. And it cost **49% of the 5-hour pool**, 2x the earlier ~22% estimate.
- Giving Carbon the list of known findings worked: no repeats, only new or deeper issues.
- Claude's checking was the expensive part on Claude's side: reading the code behind ~50 findings plus 3 probes.

**Takeaway on Carbon's cost:** Carbon used more of the 5-hour pool (49%) than the other five rounds together (~38%), for
about as many confirmed bugs as the cheapest Hydrogen round. Its cost scales with what it is handed (40 files, 630k
tokens at ~12x Hydrogen's rate), not with what it finds. Next time on a big app: give Carbon only the risky core
(threads, state files, money, startup; ~5k lines, roughly a third of the cost), or let Neon High do the cross-module
pass, and keep Carbon for one specific risky change. These rules are now in the skill (`skills/gemini-agy/SKILL.md`,
"Carbon budget rules").
- A helper bug turned up: `--timeout 300` (no unit) passed the helper's own check but agy rejects it. Fixed: the
  helper now always passes seconds with an `s`.

**Claude side (this session, audit only):** 63 turns, context per turn grew from 91k to 224k tokens, 9.7M cache-read
tokens, 41k output tokens. A big audit fills one session; the fixes go into fresh sessions (one batch each).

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
