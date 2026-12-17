---
name: codex-gpt
description: Playbook for working with OpenAI's GPT models (Astra, Sol, Terra, Luna) through the Codex CLI as Claude's teammate, on a ChatGPT plan. Use before the first codex call in a session, and whenever choosing a GPT model or effort, writing a brief for Codex, running a review/build/fix-up round, sending it a screenshot, or measuring the ChatGPT plan's limits. Covers roles next to Gemini, the model guide, the codex_run.py helper and Codex gotchas.
---

# Working with GPT through Codex: playbook

The Codex counterpart of the `gemini-agy` skill: same idea, same helper shape, a different model family. Read the
`gemini-agy` skill too if both are installed; its workflow (design note, critique, build, measure, fix-up, commit)
applies here unchanged. Tested on Linux (SteamOS on a Steam Deck) with Codex CLI 0.178.0 and a ChatGPT Plus plan,
December 2026. It's young: few rounds so far, so treat the cost numbers as first readings.

## 1. Roles
- **Claude leads**, as with Gemini: design, core logic, which review points to accept, verification, real hosts.
- **GPT is a second model family, not a replacement for Gemini.** Use it where a different family pays off:
  - **second-opinion review** of a design or a risky diff that Gemini already reviewed: different blind spots;
  - **UI and visual work**: page layout, CSS, usability passes, and anything judged from a screenshot
    (`--image`). People who use both report Astra is strongest here;
  - **checking Claude's or Gemini's work** ("audit each other's homework");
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
Five tiny rounds (4-13 s each) used about 1% of the 5-hour window. People who use both say Plus runs out much
faster than Claude Pro under real work, so keep rounds small and focused, and give GPT only the files it needs.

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
- Never run two Codex rounds at the same time, and never a Codex and an agy round at once if you're reading
  either's limits: readings get muddled.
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
- Images: `--image <file>` attaches a screenshot; tested with a PNG in `plan` mode.
- Asked which model it is, the model says "GPT-6"; the helper logs the real ID from the session file.
- If the 5-hour or weekly window is above ~90% used, or a run fails with 429 or a usage-limit error, stop
  delegating to GPT and tell the user.

## 5. What to tell the user
For every step: who did what (Claude, Gemini, GPT), each round's model, effort, time and limit change, bugs found
or caused, fix-ups needed, and an honest take on whether the GPT round was worth its share of the plan.
Lead with outcomes, not process.
