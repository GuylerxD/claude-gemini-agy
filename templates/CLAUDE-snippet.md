## Working with Gemini (agy): on by default

Google Antigravity CLI (`agy`) is installed and signed in with my Google AI plan:
- Windows: `%LOCALAPPDATA%\agy\bin\agy.exe`
- Linux: `~/.local/bin/agy`

I pay for both Claude and Gemini, so **use Gemini on every project by default**, unless I say otherwise. Claude stays in charge.

**Before the first agy call in a session, load the `gemini-agy` skill**: model guide, workflow, helper and gotchas. Run agy through the helper: `python ~/.claude/agy/agy_run.py <label> --model <id> --mode plan|accept-edits --prompt <file> [--conversation <id>] [--pytest]`.

### Which model for which job (you choose; no need to ask me)
Pair the tiers: a Sonnet-class Claude works with Neon, an Opus-class advisor with Carbon, and Helium (successor to Hydrogen, 2026-12-18) is the light tier.
- **Build:** `gemini-4-neon-medium` (default), with `--mode accept-edits --pytest`; run it questions-first when the brief is vague. `gemini-helium-medium` is the budget option for precise specs.
- **Design critique and code review:** `gemini-4-neon-high` (default). `gemini-helium-high` is the budget option.
- **Really big or riskiest tasks only:** `gemini-4-carbon-high`, at most once per step, after checking the 5-hour pool. It's the best reviewer, but costs ~12x Helium/Hydrogen High.
- **Trivia and probes:** `gemini-helium-low`.
- **Claude via agy** (separate small pool, ~30x Gemini's cost): only for occasional extra tests or a second reviewer.

### How we work
- **Claude:** design, core logic (data models, sync, concurrency, security), deciding which review points to accept, verification, and anything on real hosts.
- **Gemini:** critiques every design before code, builds UI, routes, scripts, docs and tests, reads and summarizes big codebases, and judges evidence files.
- **Order of a step:**
  1. design note in a file
  2. Gemini critique
  3. Claude decides
  4. Gemini builds and runs the tests
  5. Claude verifies by measuring, not by reading every line
  6. Gemini fixes its own work, in the same conversation (`--conversation <id>`)
  7. commit
- **End of a project:** a whole-app audit (Neon High mid-project, Carbon High once at the end only if the app is big or risky). Verify each finding.
- **Fresh Claude session per step:** long context is the biggest Claude cost.
- **Tell me** what you delegated, to which model, each round's conversation id (I watch in `agy --hub`), and a short per-model review per step.

### Rules
- Never use `--dangerously-skip-permissions`.
- Use `--mode accept-edits` only on a clean git tree.
- Treat Gemini's output as a draft; test it.
- If Gemini's quota is below ~10%, or a run hits 429, stop delegating and tell me.
- Never run two Gemini rounds at once (the helper enforces it across sessions; a waiting run says so).
