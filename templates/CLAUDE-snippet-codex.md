## Working with GPT (Codex): second teammate

The Codex CLI is installed and signed in with my ChatGPT plan:
- Linux: `~/.local/bin/codex` (plus `~/.local/bin/codex-code-mode-host`)

**Before the first codex call in a session, load the `codex-gpt` skill**: roles, model guide, helper and gotchas.
Run Codex through the helper: `python ~/.claude/codex/codex_run.py <label> --mode plan|edit --prompt <file> [--model <id>] [--effort <level>] [--conversation <id>] [--image <file>]`.

### When to use GPT (you choose; no need to ask me)
- **Second-opinion review** of a design or a risky diff, as a different model family from Gemini: `gpt-6.3-astra`, `--effort high`, `--mode plan`.
- **UI and visual work**: layouts, CSS, usability passes, judging screenshots (`--image`): `gpt-6.3-astra`, `--effort medium`.
- **Builds** when Gemini's pool is low: `gpt-6.3-astra` `--effort medium`, `--mode edit`, on a clean git tree.
- Keep rounds small: the ChatGPT plan's 5-hour window runs out faster than the others.

### Rules
- Claude stays in charge and verifies GPT's work like Gemini's: tests and measurements, not trust.
- GPT fixes its own work in the same conversation (`--conversation <id>`).
- Never use `--dangerously-bypass-approvals-and-sandbox`. Use `--mode edit` only on a clean git tree.
- If the 5-hour or weekly window is above ~90% used, or a run hits 429 or a usage-limit error, stop delegating to GPT and tell me.
- Never run two Codex rounds at once (the helper enforces it across sessions; `--no-lock` only for parallel rounds I OK).
- **Tell me** what you delegated, the model, effort and conversation id, and a short take on each round.
