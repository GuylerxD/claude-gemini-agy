---
name: codex-gpt
description: Playbook for working with OpenAI's GPT models (Astra, Sol, Terra, Luna) through the Codex CLI as Claude's teammate, on a ChatGPT plan. Use before the first codex call in a session, and whenever choosing a GPT model or effort, writing a brief for Codex, running a review/build/fix-up round, sending it a screenshot, or measuring the ChatGPT plan's limits. Covers roles next to Gemini, the model guide, the codex_run.py helper and Codex gotchas.
---

# Working with GPT through Codex: playbook

The Codex counterpart of the `gemini-agy` skill: same idea, same helper shape, a different model family. Read the
`gemini-agy` skill too if both are installed; its workflow (design note, critique, build, measure, fix-up, commit)
applies here unchanged. Tested on Linux (SteamOS on a Steam Deck) with Codex CLI 0.178.0 and a ChatGPT Plus plan,
December 2026: setup tests plus a full day of real work (a small 3D game built mostly by GPT, and a web-app
review); see the repository's `docs/field-notes.md`.

## 1. Roles
- **Claude leads**, as with Gemini: design, core logic, which review points to accept, verification, real hosts.
- **GPT is a second model family, not a replacement for Gemini.** Use it where a different family pays off:
  - **second-opinion review** of a design or a risky diff that Gemini already reviewed: different blind spots;
  - **UI and visual work**: page layout, CSS, usability passes, and anything judged from a screenshot
    (`--image`). People who use both report Astra is strongest here;
  - **checking Claude's or Gemini's work** ("audit each other's homework");
  - **builds from a short, precise brief** (tested: 15 build rounds on a game, one fix-up needed). It works
    well where the builder must run a tool and look at the result itself (Blender renders, test runs), which agy
    print mode can't do;
  - quick builds when Gemini's pool is low.
- **GPT fixes its own work** in the same conversation (`--conversation <id>`). Claude does not patch its code.
- If only one of the two is installed, it takes all the teammate jobs.

## 2. Model guide

The ChatGPT plan's models (from `~/.codex/models_cache.json`; the list changes, so re-read it):

| Model ID | Use for | Notes |
|---|---|---|
| `gpt-6.3-astra` | **Default for everything here**: review, UI builds, screenshot judging | Codex's default. Its own default effort is `low`. Fast: 4-13 s for small rounds. |
| `gpt-6.2-sol` | Cheaper everyday coding when the plan's 5-hour window is tight | "Fast, go-to model for coding" per its own description; not measured yet |
| `gpt-6.1-terra` | Visual understanding, computer-use style tasks | Not measured yet |
| `gpt-6-luna`, `gpt-reserve` | Trivia, probes | Fast and cheap; not measured yet |

Effort is a separate flag (`--effort low|medium|high|xhigh|max|ultra`), not part of the model ID as in agy:
- `low` (default): probes, small fix-ups.
- `medium`: builds from a precise brief.
- `high`: design critique and code review.
- `xhigh` and up: only for one risky change, and only with plenty of 5-hour window left.

**Limits:** on ChatGPT Plus, Codex has a 5-hour window and a weekly window, shown as **% used** (agy shows % left).
- **Input tokens are what drain it, cached or not:** about 6 points of the 5-hour window per million tokens in
  (measured over 17 rounds: 14.5M in, 98% cached, 81k out, 6% → 93%). Output barely matters.
- Review rounds that read a few files cost ~1 point. A build round in edit mode costs 2-20 points, depending on how
  long its conversation already is.
- A day of steady building (two agents) used the 5-hour window in about 2 hours, and 14-18% of the week.

**Cost rules:**
- **Start a fresh conversation for each feature**, with the spec and shared names in files the brief points to.
  Continue a conversation only for that feature's fix-ups. Each tool call re-sends the whole conversation, so a
  conversation kept going all day made its 7th build read 3.7M tokens (~20 points) against 0.6M for its first.
- Give it only the files it needs, and ask for one combined preview or contact sheet, not many images.
- Two agents at once (each in its own git worktree and branch, sharing one spec file) worked well, but they share
  one plan: it's faster, not more capacity.

## 3. Running Codex: use the helper

`python ~/.claude/codex/codex_run.py <label> --mode plan|edit --prompt <file> [--model <id>] [--effort <level>] [--conversation <id>] [--image <png>] [--log-dir notes/codex]`

Run it from the project folder. It:
- adds the `[<project> · <label>]` label line;
- runs `codex exec` with `--mode plan` = read-only sandbox, `--mode edit` = workspace-write sandbox;
- sets approvals to `never`, so a blocked action fails instead of hanging on a question nobody can answer;
- skips exec-policy rules and the user's `config.toml` (`--ignore-rules --ignore-user-config`), so no "allow" rule
  or MCP server can act outside the sandbox;
- reads this round's tokens, model, effort and the plan's limits (5-hour and weekly, % used) from Codex's session
  file; on a continued conversation only the new part counts;
- appends the transcript, the commands Codex ran and the files it changed to `notes/codex/<label>.md`, a row to
  `notes/codex/usage.csv`, and prints the conversation id, model, effort, tokens, limits and the reply.

Other details:
- Its exit code is non-zero when the run didn't succeed: success needs a completed turn. Retry errors that
  recover don't count as failures; they're logged as warnings.
- A file change Codex tried but couldn't make is listed separately ("file changes that failed").
- On a timeout it stops Codex and everything Codex started.
- Put prompts in `notes/codex/prompts/`. Ask the user whether `notes/` should be gitignored.
- Don't run two Codex rounds at the same time unless the user OKs it (then give each its own git worktree), and
  never a Codex and an agy round at once if you're reading either's limits: readings get muddled.
- The helper enforces one Codex round at a time per machine, across Claude sessions (since 2026-12-17): a second
  run prints `waiting for another Codex round to finish (pid ..., <project> · <label>, ...)` and starts when the
  first ends (`--lock-wait`, default 1800 s; `0` = give up at once). Don't kill the other session's round. The wait
  counts against a Bash timeout, so run rounds with `run_in_background` when another session may be busy. For
  parallel rounds the user OKd (each in its own worktree), pass `--no-lock`. Lock file `~/.cache/codex_run.lock`
  (`$CODEX_LOCK_FILE`), separate from agy's, so a Codex round never blocks an agy round. It frees itself when a
  run ends or dies. Linux tested; the Windows path (msvcrt) is untested.
- After merging an agent's branch, test in the checkout the user runs, not only in the agent's worktree (an engine
  re-import that only the worktree had done once hid a broken level).
- Tell the user each round's label, model, effort and conversation id.

## 4. Codex gotchas (Codex CLI 0.178.0, Linux)
- **Unlike agy print mode, Codex can run shell commands**, inside its sandbox. In `plan` it can read and run
  read-only commands (`ls`, `cat`, tests that write nothing); in `edit` it can write inside the project and run
  tests, with no network. So no "shell commands are denied" footer is needed, and it can list files itself.
- **Use `--mode edit` only on a clean git tree**, and review the diff: it edits with `sed`, `printf` and its own
  patch tool, and the helper lists every command it ran.
- **Never** pass `--dangerously-bypass-approvals-and-sandbox`, and don't use `--approve-for-me`.
- `codex exec` refuses to run outside a git repository; that's on purpose, so start one first.
- `codex exec resume` has no `--sandbox`, `-C` or `--add-dir` flags of its own. The helper passes the sandbox as
  `-c sandbox_mode=...` and puts `-C` / `--add-dir` before `resume`; tested: a resumed `plan` round still can't
  write, and a resumed round works in the folder the helper runs from.
- Codex's own token numbers for a continued conversation are cumulative; the helper subtracts the earlier rounds.
- **Linux install needs two files**, both from the same release: `codex` and `codex-code-mode-host`, side by side
  in `~/.local/bin`. Without the second, every file read fails and the model just says it couldn't see the file.
- Images: `--image <file>` attaches a screenshot; tested with a PNG in `plan` mode, and with 14 screenshots in one
  web-app review that found real layout and code bugs.
- **Sandboxed apps (Flatpak) fail inside Codex's sandbox** ("Unable to allocate instance id" from Flatpak
  Blender). Open only what they need, e.g. `--add-dir /run/user/1000/.flatpak --add-dir
  ~/.var/app/org.blender.Blender`, and pass absolute paths (Flatpak has its own `/tmp`). Don't turn the sandbox off.
- Harmless on resumed rounds: `failed to record rollout items: thread ... not found`, and "Untrusted project-local
  configuration is disabled" (the helper skips project config on purpose).
- Asked which model it is, the model says "GPT-6"; the helper logs the real ID from the session file.
- If the 5-hour or weekly window is above ~90% used, or a run fails with 429 or a usage-limit error, stop
  delegating to GPT and tell the user.

## 5. What to tell the user
For every step: who did what (Claude, Gemini, GPT), each round's model, effort, time and limit change, bugs found
or caused, fix-ups needed, and an honest take on whether the GPT round was worth its share of the plan.
Lead with outcomes, not process.
