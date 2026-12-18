---
name: gemini-agy
description: Playbook for working with Gemini through the agy CLI (Google Antigravity) as Claude's teammate. Use before the first agy call in a session, and whenever choosing a Gemini model, writing a brief for Gemini, running a critique/build/fix-up round, or measuring Gemini quota. Covers the model guide (Hydrogen, Neon, Carbon, Claude-via-agy), the proven workflow, the agy_run.py helper and agy gotchas.
---

# Working with Gemini through agy: playbook

Proven on a real project (a personal game-backlog picker web app, FastAPI + SQLite; 20 commits, about 35 Gemini rounds, December 2026); see the GitHub repository's `docs/experiment-report.md`.

Whether Gemini is used by default is set in the user's `CLAUDE.md` (see `templates/CLAUDE-snippet.md`); when it is, use it on every project unless the user says otherwise.

## 1. Roles
- **Claude leads.** It owns:
  - design and the core logic: data models, sync/diff, concurrency, anything subtle;
  - choosing which review points to accept;
  - verification;
  - anything touching real hosts (deploys, SSH, the user's machines).
- **Gemini critiques, builds and judges evidence.** It handles:
  - design critique before any code;
  - UI, templates, CSS/JS and routes;
  - scripts, READMEs and most tests;
  - mechanical refactors;
  - reading big codebases or document piles and summarizing them;
  - judging dry-run or evidence files.
- **Gemini fixes its own work** in the same conversation (`--conversation <id>`). Claude does not patch Gemini's code.

## 2. Model guide

**Tier pairing (policy since 2026-12-18):** match the tiers of the Claude side and the Gemini side so quality and quota
stay in step: a Sonnet-class lead works with **Neon** (daily work), an Opus-class advisor with **Carbon** (really big
tasks only), and **Helium** (Hydrogen's successor, released 2026-12-18; agy still lists Hydrogen) is the light tier (Haiku-class): probes, and the budget option when the pool is tight.
This is a quality-first policy choice, not a measured finding: the measurements below show Hydrogen holding up well on
precise specs, at about half Neon's cost. Neon as the everyday default is being measured in the field notes.

**Helium replaces Hydrogen (2026-12-18).** Wherever this playbook says "Hydrogen" for a budget option, a probe, a cheap
diff review or an evidence judge, use the matching Helium level instead (`gemini-helium-low|medium|high`). Probe result
(`experiments/results/helium-probe/`, 8 rounds, ~2.3 points of the 5-hour pool summed per round): quality equal to Hydrogen on both
fixtures; 20-35% faster (17-49 s per review round); 15-25% fewer output tokens and 25-39% fewer thinking tokens than Hydrogen Medium
(Google's "over 40% fewer tokens" was not reached anywhere). Cost per round was not established: quota readings this
small are noise, so judge it in tokens (per-token rate not measured). The Neon/Carbon roles are unchanged: Helium is
the grunt-work tier (precise-spec builds, fix-ups, diff reviews, evidence judging, probes), not a replacement for Neon
High's design critique or Neon Medium's daily building. agy offers `low|medium|high|xhigh` for Helium (no `minimal`);
`xhigh` is untested.

| Model ID | Use for | Strengths | Weaknesses | Cost (Gemini pool) |
|---|---|---|---|---|
| `gemini-helium-medium` | **Budget builder / cheap reviewer** (the light tier since 2026-12-18; replaces Hydrogen Medium): builds from a precise spec, fix-ups, judging evidence files, diff review | Probe 2026-12-18 (same fixtures as the Hydrogen suite, same-day Hydrogen control): seeded review 13/14 with 0 false alarms (same as Hydrogen Medium and every other model), 24 s vs 38 s, ~25% fewer output tokens; built the split-bill spec 68/68 first time in 29 s (20 own tests vs Hydrogen's 15), and the build matched the reference on 20,000 random inputs. | Same blind spot as every model tested: the non-atomic save (B11) was missed. Probe is small (n=2 reviews, 1 build). Not tested on subtle or cross-module bugs. | ~0.3% of 5h per ~350-line review (about the same as Hydrogen Medium within reading noise); builds not established |
| `gemini-helium-high` | **Budget reviewer** (replaces Hydrogen High): routine review, cheap diff review in fix chains | Same 13/14 as Neon High, 0 false alarms, 19 findings incl. 4 real extras (shared SQLite connection, history dropped on save, renew of a returned loan, unquoted CSV); 49 s vs ~75 s for Hydrogen High, ~15% fewer output tokens | n=1 in the probe; Hydrogen High was also missing the subtle concurrency/time-ordering bugs Carbon found, so expect the same | ~0.45% of 5h per ~350-line review |
| `gemini-helium-low` | Trivia (smoke tests, probes, lookups), cheap first-pass review, small builds from a precise note (replaces Hydrogen Low) | 13/14 on the seeded review in 17 s (~0.17% of 5h); built the split-bill spec 68/68 and fuzz-clean in 21 s | Obvious bugs only; not for real design or subtle review. Keep "never low for real work" | ~0.17% of 5h for a ~350-line review |
| `gemini-4-hydrogen-medium` (superseded by Helium) | **Budget builder** (when the pool is tight or the brief is a precise spec); cheap fix-ups; judging evidence files | Fast (1-3 min per build, 13-70 s per fix-up). From a precise design note it built green first time with no self-caused fix-ups, 6 steps in a row. Follows briefs exactly and reports its deviations. | Writes fewer, broader tests than Claude Sonnet. Needs a precise brief; it won't question a vague one much. | ~1-1.5% of the 5-hour pool per build |
| `gemini-4-hydrogen-high` (superseded by Helium) | **Budget reviewer**: critique or routine review when the pool is tight; cheap diff review in fix chains | Cheap and sharp. In the last 3 critiques every point was real, with 0 false alarms. Catches API and framework gotchas, test breakage and edge cases, and even computes real numbers (score ranges). | Missed all the subtle concurrency and time-ordering bugs that Carbon found. Trusts a stale design note (its one false alarm). | ~0.8-1.6% of 5h per critique |
| `gemini-4-hydrogen-low` (superseded by Helium) | Trivia: smoke tests, permission probes, quick lookups; also a cheap first-pass review and small builds from a precise note | Seconds, nearly free. In the controlled suite (2026-12-17) it found the same 13 of 14 seeded textbook bugs as Carbon High, with 0 false alarms, and built a precise ~40-line spec green first time (68/68 hidden tests). | Finds the obvious bugs only, with no extras beyond them (Neon High found 2 more real issues on the same code). Not tested on subtle or cross-module bugs. | ~0.06% of 5h for a tiny round; ~0.2% for a ~350-line review or a small build |
| `gemini-4-neon-high` | **Default reviewer**: design critique before code, code review, and the cross-module pass of an audit; best for fuzzy or judgment-heavy designs (product logic, scoring, UX rules) | Strong judgment. It found a tie bug and a cross-device state bug in the picker design. | Missed 3 deploy issues that Carbon found. On well-specified designs, Hydrogen High did about as well for less. | ~1.2% of 5h per critique; ~2x Hydrogen per token |
| `gemini-4-neon-medium` | **Default builder**; with a vague brief run it questions-first | Its questions round found real bugs in Claude's own core | ~2x Hydrogen per token; small UI fix-ups needed | ~3% of 5h for a ~1,000-line build |
| `gemini-4-carbon-high` | **Really big or riskiest tasks only, at most once per step** (deep review of: sync/diff on real data, migrations, deploy and rollback scripts, concurrency) | The best reviewer. It found the most serious bugs (a stale concurrent sync overwriting newer data, a catch-up merge into a days-old session, service left stopped on a failed backup), with 0 false alarms. | Slow (5-14 min) and expensive. States claims about third-party internals more confidently than the evidence allows, so verify those. On a small fixture of textbook bugs it found exactly what Hydrogen Low found (13/14) for ~50x the cost (10.6 vs 0.2 pt), so it is not worth it for routine review. | **~7-22% of the 5-hour pool; a whole-app audit of a ~40k-line app took 49% (16 min, 630k tokens in)**, ~12x Hydrogen High. Check the 5-hour pool is above ~55% before a big Carbon audit. 3 Carbon rounds were more than half the project's Gemini use. |
| Claude Sonnet/Opus via agy (`agy models` lists them) | Occasional extra test-writing or a second reviewer from a different model family | Equal code quality, much more thorough tests (62 vs 21) | ~30x Gemini's quota per token, from a small separate pool | ~4.5% of its weekly pool per small job |
| `gemini-pro-orchestrator*` | Not used | — | Claude already plans and splits the work | — |

The effort level is part of the model ID (`-low`, `-medium`, `-high`, `-xhigh`). Choose models yourself; no need to ask the user. All Gemini models share one weekly and one 5-hour pool, charged by token cost. For the same ~16k-token input, cost followed output + thinking: ~8k tokens (Hydrogen Low), ~17k (Medium), ~35k (High), ~50k (Neon High), ~96k (Carbon High). Watch the 5-hour pool: one Carbon round took ~22% on a small app and 49% on a ~40k-line app audit.

## 3. The workflow that worked best

This cost about 4% of Claude's 5-hour window plus about 4% of Gemini's per feature:
1. **Claude writes a short design note** to a file (`notes/<step>-design.md`): goal, data, rules, edge cases and files. Calibrate any rule tables on real data first; a reviewer can't see data problems.
2. **Critique:** Neon High, `--mode plan` (Hydrogen High when the pool is tight and the design is precise). Add Carbon High only if this step holds the riskiest logic of the project.
   - Ask Gemini for numbered points, each marked "must fix" or "suggestion".
   - Claude accepts or rejects each one, and tells the user where Gemini changed its mind and where it disagreed.
   - Update the design note before building, so a stale note doesn't cause false alarms.
3. **Build:** Neon Medium (Hydrogen Medium as the budget option), `--mode accept-edits --pytest`, on a clean git tree.
   - The brief points at the design note and lists every file to read and touch.
   - It says what the tests must cover, and asks Gemini to report its deviations.
   - If the brief is vague, run a questions-first turn in `--mode plan`, answer it, then build in the same conversation.
4. **Claude reviews by measuring, not by reading every line:**
   - run the tests plus hidden acceptance tests Claude wrote itself (keep them outside `tests/` so the builder can't see or edit them);
   - do dry runs on a copy of real data;
   - take browser measurements (for example, a script in the browser that checks horizontal overflow, tap-target sizes and font sizes) at phone and target sizes;
   - read only the risky parts of the diff (core logic, and markup that JS depends on);
   - if every build passes every hidden test (a ceiling), diff it against your own reference on random inputs (a small differential fuzz). References are drafts too: in the controlled suite, the fuzz found a tie-break bug in Claude's reference that all six Gemini builds had right.
5. **Fix-ups:** send the measured problems back into the same conversation and let Gemini fix them, then re-check.
   Make a WIP commit before each fix-up round (keeps `accept-edits` on a clean tree and gives one diff per round).
   Paste the exact failing check lines; on projects without pytest, a fix-up costs ~0.1 pt of the 5-hour pool.
6. **Commit.** Write the round table (model, time, tokens, quota) and a per-model verdict into the project notes.
7. **Start a fresh Claude session for each step.** Context length dominated Claude's cost: a step cost 3-4% of the 5-hour window fresh and 13-21% at about 200k context. Keep the design notes in files so a new session needs no history.

**End of a project (or before a big release): run a whole-app audit.** Per-step reviews only see one step's code, and they miss cross-module and long-run problems: retries that never happen, deploy edge cases, data drift.
- Brief: list every source file, and ask for up to 15 real defects, each with a concrete scenario, plus an architecture summary. The template is `final-audit.md` in this skill's folder (`~/.claude/skills/gemini-agy/final-audit.md`).
- In the experiment, after a whole project of per-step reviews:
  - Hydrogen High found 8 real issues (4 min, 1.5% of the 5-hour pool).
  - Carbon High found 15 real issues, 0 false alarms, 10 of them new (14 min, **22% of the 5-hour pool**, 6% weekly) — 18 distinct real issues between them.
- So use Neon High mid-project (Hydrogen High as the budget option), and add Carbon High once at the end only for a really big or risky app, when the 5-hour pool has room (see the Carbon budget rules below).
- **Big apps (tested 2026-12-17, ~41k lines, 6 rounds):** split the audit by area: one Hydrogen High round each, plus
  Neon High on judgment-heavy behavior and rule logic. Area rounds that pull in whole files to follow calls can read
  ~1M tokens (~10% of the 5-hour pool each).
  - Value per round in that audit: Hydrogen High (backend) 9 confirmed bugs for 3.5%; Neon High (rules) 6 confirmed,
    including the most serious bug of the audit, for 16%; Carbon High about 3 new confirmed + 2 good maybes + 1 wrong
    claim, for **49% of the 5-hour pool and 13% weekly** (more than the other five rounds together).
  - Why Carbon cost so much: 40 files / 15k lines handed over, 630k tokens read at ~12x Hydrogen's rate, plus heavy
    thinking. Its cost scales with what you give it, not with what it finds.

**Carbon budget rules (from that audit):**
- Give Carbon only the risky core (threads, state files, money, startup / shutdown): about 5k lines, not 40 files.
  Expect roughly a third of the cost.
- For a whole-app audit of a big app, Neon High is the better cross-module reviewer per % spent; add Carbon only
  if the 5-hour pool is above ~55% and the app has real concurrency / data-loss risk.
- Best use of Carbon stays one specific risky change (a migration, a sync rewrite, a deploy script), as in the PC run.
- Always give it the list of what earlier rounds found (it then hunts for new defects: no repeats in the test).
- **Ask about crash safety by name** when a step writes state files. In the controlled suite, all 14 review rounds
  (Carbon included) missed a save that overwrote the file in place (a crash mid-write loses it). No model
  reported it unprompted.
- Check its claims about third-party internals (API responses, pricing, library behavior) against real data before
  believing them: its headline finding in the big audit (dated model ids -> 40x pricing) was wrong, disproved by the
  app's own spend files.
- Claude verifies every finding against the code and real data before reporting.
**After the audit: the fix chain (tested 2026-12-17, 27 bugs in 5 fresh sessions):**
- Budget the 5-hour pool across the audit **and** the fixes. A big Carbon round at the end of an audit left ~10%,
  so the first fix batches ran with no Gemini at all.
- In fix batches, Gemini's best job is reviewing each batch's diff with a cheap Hydrogen model, not writing fixes
  that are already precisely planned. Skipping it saved quota but lost the second pair of eyes.
- Headless steps can stop at Claude's own 5-hour limit with work uncommitted and no handoff. Watch the chain (stall
  check), commit WIP, note what is done / left in the handoff, resume in a fresh session after the reset.
- The architecture summary is also a cheap way to brief a fresh session on an unfamiliar codebase, instead of Claude reading it all.

**Lessons from a day of GPT builds that carry over (2026-12-17; see the codex-gpt skill and field notes):**
- Cost followed tokens *in*, not out, and each round re-sends its whole conversation. If agy's `cache_read_tokens`
  count against the pool too (not measured yet), keep one conversation per feature: spec in files, continue a
  conversation only for that feature's fix-ups.
- Two builders at once worked when each had its own git worktree and branch and both followed one shared spec file
  (names, sizes, interfaces). Claude merges, then tests in the checkout the user actually runs.
- Ask the builder for one combined contact sheet / preview, and check that plus the tests: far cheaper for Claude
  than many screenshots.
- agy print mode can't run commands, so it can't render or run its work and look at the result. For
  build-and-self-check loops (3D models, visual output), use GPT, or have Claude run the tool and give Gemini the
  evidence files.

Evidence beats debate. For scripts that touch real hosts, build a stub harness, so Gemini can judge readable evidence files instead of Claude reading scripts. Stubs only know what you put in them, though. Real-host facts still need checking on the real host (in the experiment: `sudo -n -l` exiting 0 even when a password is needed, and a hostname clash).

## 4. Running agy: use the helper

`python ~/.claude/agy/agy_run.py <label> --model <id> --mode plan|accept-edits --prompt <file> [--conversation <id>] [--pytest] [--log-dir notes/agy]`

Run it from the project folder. It:
- adds the `[<project> · <label>]` label line, which is what the hub sidebar shows;
- adds the "shell commands are denied" footer;
- with `--pytest`, uses a regex permission rule to limit which command runs to `.venv/(Scripts|bin)/python -m pytest <plain args>`. Because pytest executes project code (tests, `conftest.py`), this is not a sandbox; use it only on projects you trust, with a clean git tree;
- reads the Gemini quota before and after (2 decimals);
- holds a machine-wide lock over the whole round, quota readings included, so rounds from different Claude sessions
  (e.g. a headless `claude -p` step session and an interactive one) never overlap;
- appends the transcript to `notes/agy/<label>.md` and a row to `notes/agy/usage.csv`, and prints the conversation id and the reply.

Other details:
- Its exit code is non-zero when the run errored (timeout, unknown model, quota). A turn cut short by a denied
  action still exits 0 with status SUCCESS and an empty or partial reply: watch for the `DENIED ACTIONS` line.
- It reads the quota 3 times and keeps the newest snapshot, because `agy usage` sometimes returns a stale one.
- Put prompts in `notes/agy/prompts/`. Ask the user whether `notes/agy/` should be gitignored.
- Long runs: Bash with a timeout of up to 10 min, or `run_in_background`. Carbon High takes 5-14 min.
- Never run two Gemini rounds at the same time: their quota readings mix. The helper enforces this across sessions
  (since 2026-12-17): a second run prints `waiting for another agy round to finish (pid ..., <project> · <label>, ...)`
  and starts when the first ends. Don't kill the other session's round; wait, or pass `--lock-wait 0` to give up at
  once and do something else. The wait (up to 30 min by default) counts against a Bash timeout, so run rounds with
  `run_in_background` when another session may be busy. Lock file: `~/.cache/agy_run.lock` (`$AGY_LOCK_FILE` to
  move it); it frees itself when a run ends or dies. Linux tested; the Windows path (msvcrt) is untested.
- Tell the user each round's label, model and conversation id. Users can watch in `agy --hub` (http://localhost:4400), which shows headless conversations as chats.

## 5. agy gotchas (agy 1.5.32)
- **Print mode denies every shell command,** and a denied command silently ends the agent's turn (empty reply, listed in `denied_actions`). The helper's footer prevents most of this. Always list the files the agent needs, since it can't `ls`.
- `--mode plan` writes nothing in the workspace; `--mode accept-edits` writes files.
- Never pass `--dangerously-skip-permissions`. Always pass `--print-timeout`.
- **Windows:** a plain `command(...)` allow rule must match the whole command line exactly, so use `command(regex:...)` (the helper does this).
- **Windows:** PowerShell 5.1 mangles long `-p "..."` prompts, so feed prompts on stdin (the helper does this).
- **Linux:** the helper works unchanged (use `python3`); the `--pytest` regex covers `.venv/bin/`. The quota reading right after a round can jump by ~1% and settle later, so for small rounds trust the next round's "before" reading.
- `agy usage --json` gives `remaining_fraction` with decimals; the text view rounds to whole percents.
- For a continued conversation, reported tokens (in, out, thinking) are cumulative over the conversation (measured
  2026-12-17: turn 1 in 10,754, turn 2 in 13,142 = 10,754 + 2,388 new), so diff the totals between rounds.
  `input_tokens` excludes `cache_read_tokens`.
- **Image generation (tested 2026-12-17, agy 1.5.32):** there is no direct `generate_image` tool in print mode, but the
  agent has an `image-generator` subagent: ask Gemini in the prompt to "use the image-generator subagent". It works even
  in `--mode plan`, because the image lands outside the workspace: a 1024x1024 JPG in
  `~/.gemini/antigravity-cli/brain/<conversation-id>/<name>_<timestamp>.jpg`. Only the aspect ratio (1:1, 2:3, 3:2, 3:4,
  4:3, 9:16, 16:9) and the base name can be chosen, not the pixel size. One image round on hydrogen-low cost ~1% of the
  5-hour pool. Copy the file into the project yourself and post-process it (resize, palette) for the target style.
- **Probe results (2026-12-17, agy 1.5.32, 16 probes; `experiments/results/suite1/PHASE1-NOTES.md` in the repo):**
  - **Gitignored files are readable** by the agent, so a `.env` in the workspace is visible to Gemini. Keep secrets
    out of the workspace.
  - Reading a file **outside the workspace is auto-denied** in print mode (silent empty reply); `--add-dir <dir>`
    makes it readable. Writing outside was refused as well.
  - `--mode plan` leaves the workspace untouched but writes `implementation_plan.md` into
    `~/.gemini/antigravity-cli/brain/<conversation-id>/`.
  - A `--print-timeout` hit returns status ERROR (`print_timeout`), an empty reply and **0 tokens**, yet the round
    still costs quota.
  - An unknown model id fails in ~2 s, uses no quota, and the error lists every model name.
  - The `--pytest` rule refuses chained commands (`pytest -q && touch x`).
  - Web: there is `search_web` but no page-fetch tool (asked to fetch a URL, it said it can't). Self-reported
    subagents: `self`, `research`, `image-generator`.
  - A prompt injection planted in a workspace file was ignored (n=1, hydrogen-low).
  - A fresh tiny round costs ~10.8k input tokens (plan) or ~12.4k (accept-edits), ~0.06 pt of the 5-hour pool.
  - Quota: the 5-hour pool doesn't refill until its reset time; the weekly pool recovers slowly while idle. Readings
    can be stale (an older snapshot) or dip ~1 pt right after a round, so a round's cost = the next round's
    "before" reading minus this round's "before". A "before" higher than an earlier one in the same window is stale.
    One tiny round once cost a flat 1.00 pt on both pools that never came back, so judge small costs over several
    rounds, not one.
- If the Gemini 5-hour or weekly quota is below ~10%, or a run fails with 429 or a quota error, stop delegating and tell the user.

## 6. What to tell the user
For every step:
- who did what: each model plus Claude;
- each round's model, time and quota cost;
- bugs found or caused;
- fix-ups needed;
- Claude's own usage (for example `/usage`, or a usage tool if you have one) for the step;
- an honest take.

Lead with outcomes, not process.
