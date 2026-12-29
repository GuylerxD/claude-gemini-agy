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

## 2026-12-29: a first-person camera and a depth fix in a shader (one Neon High code review)
- Setup: a hobby project with its own small 3D view. A camera that spun round in some poses, flickering surfaces, a geometry shader that cuts big polygons at the lens. Claude (Opus) measured,
  built and tested; Gemini read the ~850-line diff.
- Round: Neon High, code review, plan mode (574 s, 289k tokens in, 72k thinking). Quota: 5-hour 100.0 -> 92.0, weekly 76.5 -> 74.5.
  Claude (`claude_usage.py`, near the end): 71 turns, 16.4M cache read, 633k cache write, 86k output.
- 12 points (8 "must fix"), all taken in full or in part. Most useful: float32 noise in screen-space math for corners far off the screen (work it out in the camera's space instead), a second near-plane
  test that could cut what the first had already cut, and a turn-speed limit that a long hitch would have defeated.
- Honest limit: Claude fixed the points in one go and re-measured the whole, without reproducing each one first. So this shows the review was plausible and the result is good, not that all 12 were real bugs.
- The numbers that settled things were cheap probes: "how fast does the view turn, over every pose" and "how many pixels flip back and forth". **For camera and flicker bugs, build the meter before the fix.**

## 2026-12-26: a test runner that picks tests by changed files (Neon High critique, Helium High code review)
- Setup: an app with ~90 slow hidden checks and one long script that nearly always ran them all. New: a map from files to areas, a parallel runner with a throwaway copy per
  worker, reuse of recent greens, a fake clock for window tests. Claude (Opus) built it, two Claude subagents sped up slow tests; Gemini read the design first and the code last.
- Rounds: Neon High critique, plan mode (267 s, 41k in, 32k thinking): 5-hour 93.9 -> 91.7, weekly 67.6 -> 67.1. Helium High code review, plan mode (168 s, 48k in, 34k thinking):
  5-hour 84.0 -> 82.6, weekly 66.7 -> 65.8. One 11 s false start (~1% of the 5-hour pool): the design file sat behind a symlink that leaves the workspace, so the read was denied.
  **A symlinked notes folder counts as outside the workspace; put the brief's files in real folders.**
  Claude (`claude_usage.py`, near the end, without the subagents): 75 turns, 15.3M cache read, 498k cache write, 131k output.
- Critique: 12 points, nearly all taken, before a line was written (what must never be reused, which files must count as "everything").
- Code review: 12 points: 10 taken in full or in part, 1 rejected, 1 not worth it. Best finds: a stopped run left its children and temp folders behind, a full run on uncommitted
  files counted as proof for a commit, and a green made under other environment settings was reused for the normal ones.
- The rejected one was a confident claim about a GUI toolkit ("timers of a closed widget still run"): half right for the C library, wrong for the Python wrapper, which deletes the callback.
  **Claims about library internals: check them, every time.**
- What the review led to matters more than the fixes: a small test that runs the runner on a toy project (a failure is never green, a killed run cleans up). **For tooling, ask the
  reviewer "how could a failure end up green?" and turn each answer into a test.**

## 2026-12-25: 25 small wearable props on a low-poly character (one Helium High code review)
- Setup: little hand-built meshes, a "sometimes, not always" random rule saved with the outfit, a menu, drawing order around a head that can turn, bend and lie down. Claude (Opus) built it and
  looked at every pose; an Opus advisor read the plan, so no Gemini critique this time.
- Round: Helium High, review of the ~1,850-line diff in plan mode (237 s, 499k tokens in, 44k thinking). Quota: 5-hour 58.3 -> 53.0, weekly 85.9 -> 84.6 (twice the usual price for a review:
  the brief named 12 files to trace through, and it read them all).
  Claude (`claude_usage.py`, near the end): 50 turns, 12.4M cache read, 459k cache write, 82k output.
- 12 points: 7 taken in full, 2 in part, 1 rejected (a "squashed" case that the pictures show is fine), 2 were intended behavior. Best find: in ONE combination (loose top + sitting + something
  round the neck) a layering rule put the scarf over the mouth. Claude had looked at sitting, at loose tops and at scarves, never at the three together.
- It found that by following the numbers through four `max()` rules in a row ("48.04, then 48.05, the head stays at 12"). **For ordering rules, ask the reviewer to trace the values
  for combinations; pictures only cover the combinations you thought of.** Each claim then took one picture to confirm.
- Second useful kind: "who else calls this?" A scene that dressed the character twice would now roll the dice twice, and a list of part names in another module didn't know the new parts.
- Claude's own test had green lights on all of this before the review. Same lesson as last time: test, pictures and a reading reviewer catch different things.

## 2026-12-24: 17 small daily themes for the same low-poly room (one Helium High code review)
- Setup: a second, smaller theme layer that changes every day: a date picker, ~1,000 lines of hand-built geometry (about 70 little props), a test. Claude (Opus) built it, rendering and
  looking at everything; an Opus advisor read the plan, so the design critique by Gemini was skipped (last time both said much the same).
- Round: Helium High, review of the finished code in plan mode (198 s, 244k tokens in, 48k thinking). Quota: 5-hour 63.3 -> 60.7, weekly 89.4 -> 88.0.
  Claude (`claude_usage.py`, near the end): 35 turns, 8.3M cache read, 331k cache write, 100k output.
- **The best cheap review so far: 14 points, 13 taken in full or in part, no false alarm.** With the coordinates and the meaning of each drawing helper in the brief ("a limb is an OPEN tube"), it
  computed what pictures at normal size don't show: a surface floating 1.2 units over its box, dots buried 2.7 units inside a hat, seeds 3.7 units in front of a berry, a dozen open tube
  ends, a low sun still visible under rain clouds in one season at one hour. Plus two cached values that could expire at different moments, and holes in the test.
- What Claude's own test had found before that: colors that would have glowed at night, parts outside their place. What only looking found: a pixel alien that read as a Christmas tree.
  Three different nets, hardly any overlap.
- **Give a reviewer that can't run code the numbers and helper semantics, and ask for the numbers back.** Every claim could then be checked in a line of arithmetic.

## 2026-12-24: a picker for four hairstyles on a low-poly character (Neon High critique, Neon Medium build, Helium High review)
- Setup: the drawing existed; left were a saved setting, a UI row, a tool for the character's own AI, a small animation, three geometry fixes and a frame-time budget (+10 %).
  Claude (Opus) did the geometry and the speed work, Gemini the rest and the test script, both at the same time in one checkout with the FILES split in the brief. No clashes. An Opus advisor
  read the plan too.
- Rounds: Neon High, design critique (421 s, 256k tokens in); Neon Medium, build across 13 files + a ~300-line test (254 s); Neon Medium, fix-up of 5 points in the same conversation (65 s);
  Helium High, review of the 1,570-line diff in plan mode (162 s, 274k tokens in).
- Gemini quota: 5-hour 86.4 -> 80.9 (critique), 80.9 -> 74.8 (build), 70.2 -> 68.8 (fix), 65.7 -> 63.3 (review); weekly 94.8 -> 89.4 with another project's rounds in between.
  Claude (`claude_usage.py`, near the end): 67 turns, 16.4M cache read, 329k cache write, 66k output. One long session: context grew to ~350k, most of the cost.
- **The critique earned its price**: 11 points, most with computed numbers: a lost-update race between two threads, a UI page that would have grown by 30 px, a formula that shortened a
  hanging tail by 16-19 %, a name cut at its first word, a mesh hole. Its triangle budget was off (it took +10 % of the hair's triangles, the brief meant frame time).
- The build ran on the first try, 72 of 74 checks green; the 2 red ones were the test's own miscount. Claude found one real bug by reading: a name compared exactly, though variants carry a suffix.
- The cheap review: 6 points, 4 taken (a queued call overwriting a newer click, a setting lost behind a try/except, a degenerate axis, a pose that only looked wrong in one stance), 1 disproved by
  pictures although it said "very sure", 1 about test gaps, partly taken.
- **Measuring speed next to a running game:** a first timing table said +15 to +30 %; it was biased (the baseline always ran first, one round). Alternating pairs in separate processes gave
  +8 to +14 %, and `perf stat -e instructions:u` agreed within a few %. Fix the measurement before trimming anything.

## 2026-12-24: nine themes for a low-poly room (Neon High critique, Helium High code review)
- Setup: a 3D room that changes with the calendar (holidays + seasons): a small date engine, ~1,000 lines of hand-built geometry, a test for the whole year. Claude (Opus)
  built it because every piece had to be rendered and looked at; an Opus advisor looked at the plan; Gemini did the design critique and the code review.
- Rounds: Neon High, critique of a one-page design (393 s, 216k tokens in); Helium High, review of the finished code in plan mode (242 s, 216k tokens in).
- Gemini quota: 5-hour 74.8 -> 70.2 (critique) and 68.8 -> 66.2 (review); weekly 91.8 -> 91.3 and 90.8 -> 90.1. Another session's rounds ran in between.
  Claude (`claude_usage.py`, near the end): 39 turns, 8.1M cache read, 294k cache write, 82k output.
- The critique waited behind another session's build and came when the first version was already drawn. 11 points: 5 were already done (the advisor had said the same),
  4 taken, 2 rejected (it wanted a calendar rule changed that the plan had on purpose, and a one-frame stale color).
- **The review was the better round for about half the price.** 12 points, 10 taken: things on a window sill that hung in the air in front of it, a prop 4 units above the floor, a
  non-convex shape filled in by a triangle fan, layers too close for the depth buffer, and tests that could not fail. All with numbers. None of it showed in the pictures.
- What made it that good: the brief gave the coordinates of everything nearby (lamp, shelf, sill, frame) and asked for "the numbers that prove it".
- And the other way round: the pictures found what neither text round did (decorations on a door floating when seen from behind the wall: the new test only covered one wall).
- Queue the critique earlier, or skip it when an advisor sees the same plan: two reviewers on one page mostly said the same things.

## 2026-12-23: a bigger visual feature (decorating a low-poly 3D room), critique by Neon High, review by Helium High
- Setup: Claude (Opus) wrote a design note with coordinates, Neon High critiqued it, Claude built (agy can't render, and this was a look-and-adjust job), Helium High
  reviewed the finished module + diff + three contact sheets. An Opus advisor looked at the plan and at the end.
- Rounds: Neon High critique (298 s, 60k in, 41k out); Helium High review (236 s, 143k in, 68k out); one wasted Neon High round (14 s).
- Gemini quota: weekly 97.4 -> 94.8, 5-hour 95.6 -> 86.4 for all three (readings between rounds drift, other use may be in there).
- **The wasted round: the design note sat in a folder that is a symlink out of the workspace. Reading it was denied, which silently ended the turn.** Paste such a file
  into the prompt, or keep it inside the workspace. Git worktrees with linked folders walk right into this.
- The critique: 17 points, 12 marked "must fix", nearly all right and with numbers. Best: which wall a light is counted to, a cached mesh that would have kept
  its first color forever, floor pieces overlapping by 13 units, a theme API that missed the spots people really see. It over-labels "must fix".
- The review: 11 points, 9 taken at least partly. Best: clock hands mirrored because the wall is seen from the other side, a glow drawn after the code that asks about it, petals
  1.3 units past a hinge. Asked to compute coordinates, it does, and those were right.
- What only pictures showed (both models and the numbers missed it): lines shining through a door from some angles. Long flat triangles have inexact depth, so
  "1.4 units apart" was not enough. **Render the last fixes again, by day, from several angles: the late ones are the ones nobody looked at.**
- Claude (`claude_usage.py`, near the end): ~60 turns, 13M cache read, 306k cache write, 90k output. Pictures are what filled the context.

## 2026-12-23: a small geometry bug (a 3D character clipping through furniture), diff + pictures reviewed by Helium High
- Setup: one bug, one fresh session. Claude (Opus) built the fix itself (new furniture shape, a guard in the arm code) because it had to measure after every
  try; Gemini did one review in plan mode: the diff, four source files and two contact sheets, with the coordinate system explained in the brief.
- Round: Helium High, 255 s, 175k tokens in, 64k out (58k thinking). Gemini quota: weekly 98.4 -> 97.4, 5-hour 98.6 -> 95.6. Claude (`claude_usage.py`,
  before the final checks): 37 turns, 6.5M cache read, 233k cache write, 48k output.
- 12 points, 6 marked "must fix". Taken: 5 (a hand teleporting between two targets, up to 95 units in one frame; the checking script running the arm
  springs at a third of their speed; a rule that also hit two poses it shouldn't; an overlay hanging over an edge; gaps in what the script covered). Not
  confirmed: "this can still push the hand into the desk" and "this ignores rotation" (measuring at 30 Hz found nothing) and "the chair back is see-through"
  (misread picture).
- **Its best find was about the test, not the code**: a check that skips drawn frames to be fast didn't move the parts that only move when drawn. After that
  fix the numbers went from "all clear" to "up to 1.4 units", still fine, but honest.
- **When a reviewer says "this can still happen", measure it before touching the code**: here a one-minute probe settled each claim.

## 2026-12-23: a small visual feature, one Helium High review with pictures
- Setup: seasonal decorations for a low-poly 3D scene (a new ~190-line geometry module + small hooks + a test script). Claude (Opus) designed and built it,
  because the scene's drawing rules were already in its head; Gemini did one review in plan mode: the diff, the source files and two contact sheets (PNG).
- Round: Helium High, 151 s, 75k tokens in, 40k out (36k thinking). Gemini quota: weekly 98.79 -> 97.78, 5-hour 100.00 -> 97.99.
  Claude (`claude_usage.py`, near the end): 18 turns, 2.6M cache read, 198k cache write, 34k output.
- The review: 8 points, all of them true, 7 worth fixing (objects clipping into each other, one drawn in the wrong order, one that disappears seen from the side, a
  gap in the test), 1 harmless. Claude had looked at the same pictures and called them fine.
- **What worked: give it the coordinates AND the picture.** It worked out the overlaps from the numbers in the code, then named the picture and angle where each shows.
  The facts about the drawing order in the brief (which axis points down, what paints over what) were needed for that.
- What it missed: after the fixes, a piece of floor painting over an object was still visible; Claude found that one by zooming into a crop. Send zoomed crops, not only
  the contact sheet.

## 2026-12-18 · Policy change: pair the tiers (Sonnet with Neon, Opus with Carbon)

**What changed:** until now Hydrogen was the everyday Gemini model and Carbon was kept for the riskiest step. The
owner of this setup has moved the Claude side off "Opus on high for everything" (it drained the plan too fast) to
**Claude Sonnet on high, with Opus as an advisor**, and asked for the Gemini side to match tier for tier:

| Claude side | Gemini side | Used for |
|---|---|---|
| Sonnet (lead) | Neon | daily work: builds (medium), critique and review (high) |
| Opus (advisor) | Carbon | really big or riskiest tasks only, at most once per step |
| (light tier) | Hydrogen | tiny probes and smoke tests; budget option when the 5-hour pool is tight |

**Why:** quality first ("three minds on every task": Sonnet, Neon, Opus), with quota spent where it buys the most.
The earlier data still holds: Hydrogen built precise specs green first time, and Carbon cost ~12x Hydrogen High
(49% of the 5-hour pool for one whole-app audit). So this is a policy choice, not a measured win for Neon.

**What was updated:** the skill's model table and workflow (defaults now Neon Medium to build, Neon High to critique),
the `CLAUDE.md` snippet template, and the README example command.

**To measure next:** what Neon as the default costs per step compared with the Hydrogen steps logged below (about
2x per token), and whether its builds need fewer fix-ups. Each following entry will say which tier was used.

## 2026-12-17 · A small measuring step: critique, build, two fix-ups

**Tried:** the first build step of a plan in an existing desktop app (Python, no pytest: its own hidden check
runner, which only Claude can run). The step adds bookkeeping only (why each automatic action happened, where,
and what came of it), with no behavior change. The workflow: Claude design note -> Hydrogen High critique ->
Claude decides -> Hydrogen Medium builds -> Claude measures (its own hidden acceptance script + the full check)
-> Gemini fixes its own work in the same conversation.

| Round | Model | Time | Gemini tokens in / out (cumulative per conversation) | Weekly / 5-hour pool left | Result |
|---|---|---|---|---|---|
| critique | hydrogen-high, plan | 109 s | 79,220 / 26,079 | 47.50 / 100.00 -> 46.50 / 97.99 | 7 must-fix + 3 suggestions, 0 false alarms; Claude took 7 + 2 and turned down 1 |
| build | hydrogen-medium, accept-edits | 115 s | 94,740 / 25,914 | 46.50 / 97.99 -> 46.23 / 96.91 | ~300 lines in 8 files plus tests; caught a variable-name clash the design note had missed |
| fix 1 | hydrogen-medium (same conversation) | 21 s | 103,617 / 30,163 | 46.18 / 96.71 -> 46.17 / 96.69 | substring matching -> word tokens; a prefix check moved first |
| fix 2 | hydrogen-medium (same conversation) | 10 s | 108,848 / 30,513 | 46.17 / 96.69 -> 46.15 / 96.61 | one of its own tests reused a value that the app's repeat filter blocks |

Whole step: ~1.4 pt weekly, ~3.4 pt of the 5-hour pool.

**How it went:**
- The critique was the most useful round. It found a stale 5-second cache that would have tagged events with the
  wrong window, timers that would have been counted as "expired moments", an early-return path that skipped the
  bookkeeping, and window-class names that needed normalizing. Every point was real.
- The build was blind (print mode can't run anything) and still nearly right. Its own new test caught the one
  real bug (a short keyword matched inside a longer class name) on Claude's first run. Claude found a second
  case of the same kind by reading: short names matched as substrings would also hit game names.
- Claude's hidden acceptance script (14 classifier cases plus wiring checks, kept outside the repo) passed
  first time after fix 1.
- Two failures were Claude's own process slips, not Gemini's: running an experiment directly in the worktree
  left state files behind that later broke the check's sandbox copy, and a `pgrep -f "<cmd>"` wait loop matched
  its own command line and never ended.

**Learned:**
- On a project without pytest, the cheapest feedback loop is: Gemini writes the tests too, Claude runs them and
  pastes the exact failing lines back. Fix-up rounds cost ~0.1 pt each.
- Fix-up rounds ran `accept-edits` on a tree holding Gemini's own uncommitted build. A WIP commit before each
  fix-up keeps the "clean tree" rule and gives a diff per round.
- Never wait on a background job with `pgrep -f` on part of its own command: wait on its output file or the
  harness's finish notice.

**Claude side (this step):** ~45 turns, context per turn grew from 27k to ~130k tokens, ~3M cache-read tokens.

## 2026-12-17 · A planning-only step: Gemini researches, Claude checks, two rounds

**Tried:** no code at all. The goal was a feature plan for a private hobby project (a Python desktop app).
Round 1: Gemini read the code, the old plan and real behaviour logs, did its own web research, and
wrote "how it works today / gaps / ideas / open questions". Claude checked its key claims against the code. Round 2
(same conversation): Claude's verdicts and its own 7 ideas, Gemini pushed back and proposed the phases.

| Round | Model | Time | Gemini tokens in / out / thinking | 5-hour pool left | Result |
|---|---|---|---|---|---|
| research | hydrogen-high, plan, `--add-dir` for logs | 133 s | 270k / 20k / 12k | 77.4 -> 75.3 | 12 gaps, all checked claims true |
| bounce | hydrogen-high, plan, same conversation | 54 s | +48k / +9k / +6k (cumulative 318k) | 74.4 -> 74.6 (stale) | verdicts on 7 ideas, 7 phases, 8 user questions |

Whole step: about 3.4 points of the 5-hour pool and 1.2 of the weekly pool (measured as the gap between the first and the last "before" readings).

**Learned:**
- Hydrogen High is a good research partner for planning. Every claim Claude checked held up (5 of 5, with
  file:line), including a scoring bug Claude's older plan had only described from the logs: a threshold that one
  event type could never reach at the default setting. It also corrected Claude once (a "stale reply" idea that the
  code already half-handles) and improved 4 of Claude's 7 ideas with concrete code facts (which signal to use,
  a false positive between two similar inputs).
- Gemini still put a bug the user had held back into its phase 1. Claude has to filter the plan against the
  user's own decisions; Gemini only sees the code and docs.
- Continuing the conversation for round 2 added only ~48k input tokens: much cheaper than a fresh round re-reading
  the files (270k). Fine within one feature; still start a fresh conversation for the next feature.
- `--add-dir` worked to give it gitignored logs that live outside the worktree.
- Carbon was skipped on purpose: the riskiest piece gets its own critique when it is built.

**Claude side:** 36 turns, context grew from 36k to 112k tokens per turn, 2.8M cache-read tokens, 25k output.
Claude's part: reading the brief's files list, 5 spot-checks, writing the plan. Gemini did the bulk reading.

---

## 2026-12-17 · Helper: one agy round at a time across sessions

**Why:** the GPT day below showed the "never two rounds at once" rule lives only inside each Claude session, so
separate sessions overlapped (three rounds at once at one point). Here the risk was a headless `claude -p` step
session starting a round while an interactive session ran one.

**Changed:** `agy_run.py` now takes an OS file lock (`~/.cache/agy_run.lock`, flock on Linux, msvcrt on Windows)
over the whole round, both quota readings included. A second run prints who holds the lock and waits
(`--lock-wait`, default 1800 s; `0` = give up at once). The OS frees the lock when the run ends or dies.

**Checked (Linux, with a fake slow agy, no quota used):** two runs at once ran one after the other, the second
saying what it waited for; `--lock-wait 0` gave up at once with exit 1; after `kill -9` of the holder the next run
started straight away. Windows path not tested yet: check it on the first Windows round.

**Codex too:** `codex_run.py` got the same lock (its own file, `~/.cache/codex_run.lock`, so GPT and Gemini rounds
don't block each other), plus `--no-lock` for parallel rounds the user OKs, each in its own worktree. Checked with a
fake slow codex: overlap waits, `--lock-wait 0` exits 1, `--no-lock` runs alongside, and a killed helper frees the
lock even while its Codex child is still running (the lock fd isn't inherited).

**Note:** installed copies (`~/.claude/agy/`, `~/.claude/codex/`, `~/.claude/skills/`) don't follow the repo;
recopy them after pulling, on each machine.

---

## 2026-12-17 · GPT on real work: a small 3D game built mostly by GPT, plus a web-app review

**Tried:** the first full day of GPT as a working teammate, no Gemini installed on this machine (so these are
GPT-only numbers; the lessons at the end are the ones that carry over to Gemini).
- **A small 3D game** (Godot 4, low-poly, Blender models): Claude wrote the design, the core movement and combat,
  and short briefs; GPT did nearly all the building after that: Blender model scripts (player, enemies, 8 props,
  a hand), enemy and menu code, a cutscene system, 30 sounds made by a synth script. 17 rounds, all
  `gpt-6.3-astra`. From round 6 on, **two GPT agents ran at the same time**, each in its own git worktree and
  branch ("art" and "code"), each continuing its own Codex conversation; Claude checked and merged.
- **A ~1,000-test web dashboard:** one high-effort review round with the code plus 14 screenshots (12 desktop pages,
  2 phone), then two edit rounds that built the visual and speed fixes Claude accepted.

| Rounds (game) | Effort, mode | Time each | Tokens in per round (98% cached) | 5-hour window used |
|---|---|---|---|---|
| 3 reviews: design, screenshots, story | high / medium, plan | 35-82 s | 14k-58k | 5% → 6% |
| 14 builds and 1 fix-up | medium (fix-up low), edit | 1-6 min | 166k → 3.7M | 6% → **93%** in about 2 hours |

Weekly window: 1% → 14% for the game, 18% by the end of the day.

**How it went:**
- **Quality was high from short briefs.** 15 build rounds needed one GPT fix-up (a selected menu button turned
  solid yellow and hid its icon) and one one-line camera change by Claude. Claude checked with the tests plus one
  combined pose/contact sheet per round instead of reading every file, which kept Claude's own usage down.
- **It checks its own visual work** when it can run the tool: in edit mode it ran Blender, rendered previews,
  looked at them and fixed what it saw. It also ranked its own weakest sounds (neither model can listen to audio,
  so the user judges those).
- **The web review was worth it:** 5 real bugs Claude confirmed in the code (a CSS rule that overrode `hidden`
  everywhere, background tabs polling a server every 20 s, an unescaped name, a delete endpoint accepting any
  file, a page reloading itself to refresh 3 boxes), plus layout points from the screenshots.

**Learned:**
- **On ChatGPT Plus, input tokens drain the 5-hour window, cached or not.** About 14.5M tokens in (98% cached) and
  only 81k out took the window from 6% to 93%: roughly **6 points per million tokens in**. Review rounds that read
  little cost almost nothing (3 rounds, ~2 points).
- **Long conversations make every round dearer.** Each build round re-sends the whole conversation on every tool
  call, so tokens per round grew with conversation length and task size: the code agent's first build read 0.6M,
  its 7th read 3.7M (about 20 points by itself). Continuing one conversation per agent all day was the main cost.
  Better: a fresh conversation per feature, with the shared spec in files; continue a conversation only for
  that feature's fix-ups.
- **Two agents in parallel worktrees worked:** no merge conflicts, because they shared one spec file (joint and
  material names both agents follow) and touched separate folders. It doesn't add capacity (same plan), and the
  limit readings of parallel rounds get mixed, so judge cost over the batch. `notes/codex/usage.csv` needs
  `merge=union` in `.gitattributes` when branches merge.
- **Test in the checkout the user runs, after the merge.** The code agent's tests passed in its own worktree, but
  the user's copy fell through the floor: the engine only registers new scripts after a re-import, which the
  worktree had done and main hadn't. The launcher now re-imports when scripts change.
- **Sandbox inside a sandbox:** Flatpak Blender failed to start inside Codex's sandbox ("Unable to allocate
  instance id"). Opening just `--add-dir /run/user/1000/.flatpak --add-dir ~/.var/app/org.blender.Blender`
  fixed it, without turning the sandbox off.
- **Several Claude sessions can start rounds at once.** The "never two rounds at once" rule lives in each session,
  so another session's rounds still overlapped (three at once at one point). A shared lock file in the helper
  would enforce it.
- The 90%-used stop rule worked: Claude stopped delegating at 93%, and the 5-hour window reset about 2 hours
  later.
- Harmless Codex messages seen on resumed rounds: `failed to record rollout items: thread ... not found` and
  "Untrusted project-local configuration is disabled" (the helper skips project config on purpose).

**What carries over to Gemini:**
- Check whether agy's `cache_read_tokens` count against the Gemini pool the same way; if they do, the
  fresh-conversation-per-feature rule matters just as much there (Carbon's 630k-token audit already showed cost
  follows what you hand over).
- Parallel agents in worktrees with one shared spec file, Claude merging, and testing after the merge in the
  user's own checkout.
- One combined contact sheet per round instead of many screenshots, to save Claude's usage.
- agy print mode can't run commands, so it can't render-and-look at its own work the way Codex did with Blender;
  for build-and-self-check loops prefer GPT, or have Claude run the tool and send Gemini the evidence files.

---

## 2026-12-17 · Experiment suite 1, whole suite: what 39 controlled rounds showed

**Tried:** the full controlled suite in `experiments/`: an idle quota watch (phase 0), 16 agy behaviour probes
(phase 1, 19 rounds), a seeded-bug review across 6 models (phase 2, 14 rounds), and a build from a precise design
note across 4 models (phase 3, 6 builds). Each phase ran in its own fresh Claude session, the matrices headless in the
background. Data tables: `experiments/results/suite1/REPORT.md` (made by `summarize.py`); narrative per phase in the
three entries below and in `PHASE0-3-NOTES.md`.

| Phase | Rounds | Gemini time | 5-hour pool | Weekly pool | Headline |
|---|---|---|---|---|---|
| 0 idle watch | 0 | - | 0 | 0 | 5h pool waits for its reset; readings flip between two values |
| 1 probes | 19 | ~4 min | 2.0 (half of it one odd 1-pt step) | 1.25 | agy behaves as documented; gitignored files readable |
| 2 review | 14 | ~28 min | 18.3 (Carbon 10.6) | 4.6 | every model found the same 13/14 bugs |
| 3 build | 6 | ~5 min | 2.6 | 0.7 | every build 68/68 first round |
| **Total** | **39** | **~40 min** | **22.95** | **6.49** | |

**Learned:**
- **Textbook bugs and precise specs are solved by the cheapest model.** Hydrogen Low found the same 13 of 14 seeded
  bugs as Carbon High (0 false alarms, 0 decoys) for ~1/50 of the quota, and built the spec green first time for
  a quarter of a point. On this kind of work, paying more bought slower answers, not better ones.
- **Both scored phases hit a ceiling**, so the suite ranks the models on cost and speed but not on quality. Where they
  did differ: Neon High found the most extra real issues (2 beyond the key's obvious one), Neon Medium wrote the most
  tests. The fixtures need harder bugs (cross-file, rules that interact, durability) to separate the models.
- **One blind spot shared by all:** a state file overwritten in place (a crash mid-write loses it) was missed by all
  14 review rounds, Carbon included. Asking about crash safety by name is now in the skill.
- **Cost follows output + thinking, not input.** Same ~16k input for every reviewer; output+thinking went ~8k ->
  ~17k -> ~35k -> ~50k -> ~96k from Hydrogen Low to Carbon High, and Carbon costs ~4x Neon High per token.
- **Claude's own checks mattered more than the model choice.** Triage corrected the auto-scorer (B07 credited 1/14 ->
  14/14, B11 4/14 -> 0/14), and a free differential fuzz found a bug in Claude's *reference*, which all six Gemini
  builds had right. Answer keys and references are drafts too.
- **Quota readings need cleaning.** `agy usage` sometimes returns an older snapshot (98.94% kept coming back), the
  reading right after a round can dip ~1 pt and come back, and one tiny round (143 output tokens) cost a flat 1.00 pt
  on both pools that never came back. `summarize.py` now flags any "before" reading higher than an earlier one in
  the same window as stale, costs rounds from consecutive "before" readings, and gives a combined cost where a round
  has no clean reading of its own. Its totals match the hand-made tables of every phase.

**Teamwork:** Gemini did all the reviewing and building; Claude designed the fixtures, ran the matrices, triaged
218 findings, wrote the fuzz and cleaned the numbers. The suite cost under a quarter of one 5-hour window and ~6.5%
of the weekly pool. The biggest single cost was one Carbon review that told us nothing new. Gemini quota at
the end: 5h 77%, weekly 47% (this summary step used no Gemini rounds).

**Claude side (summary step, at writing):** ~20 turns, context per turn 25k -> ~90k tokens, ~1.1M cache-read
tokens, ~25k output tokens. Steps 2-5 together (step 1 wasn't measured): ~120 turns, ~7M cache-read tokens, ~90k
output tokens. Fresh sessions kept every step under ~100k context.

---

## 2026-12-17 · Experiment suite, phase 3: build from a precise design note, 4 models

**Tried:** the same build brief (implement a ~40-line design note: split a bill exactly in cents, with half-up
rounding, largest-remainder spreading and seat-order tie-breaks, plus tests) with `--mode accept-edits --pytest`:
Hydrogen Medium x3, Neon Medium, Hydrogen High and Hydrogen Low x1 each. Scored by 68 hidden acceptance tests run
outside the workspace, with up to 2 fix-up rounds. Full table: `experiments/results/suite1/PHASE3-NOTES.md`.

| Model | Runs | Time each | Out+thinking tokens | 5-hour pool per run | Hidden tests, first round | Fix-ups | Own test cases |
|---|---|---|---|---|---|---|---|
| hydrogen-low | 1 | 26 s | 6k | 0.24 | 68/68 | 0 | 26 |
| hydrogen-medium | 3 | ~43 s | ~12k | ~0.34 | 68/68 every run | 0 | 26-30 |
| hydrogen-high | 1 | 66 s | 24k | 0.54 | 68/68 | 0 | 33 |
| neon-medium | 1 | 79 s | 16k | 0.81 | 68/68 | 0 | 41 |

Gemini: 5-hour pool 79.67 -> 77.05, weekly 48.02 -> 47.36 for the phase (2.6 pt; the plan expected 10-15).

**Learned:**
- **From a precise design note, every model builds it right first time**, Hydrogen Low included, for a quarter of a
  point each. No fix-up round was needed, so the fix-up loop went untested. Neon Medium wrote the most tests (41
  cases vs ~26), which was the only visible difference besides cost.
- All six flagged the same three gaps in the spec (duplicates in `shared_by`, NaN/bool percents, the total line's
  format) and made the same sensible choice for each. All stayed inside the two files they were allowed to touch.
- **Claude's reference implementation had a bug the builders didn't.** A free differential fuzz (each build vs the
  reference, 20k random inputs) showed all six builds disagreeing with the reference in the same 33 cases. Exact
  fractions proved the reference wrong: `Decimal` division at 28 digits made exact ties look unequal when the shares
  had different integer parts. All six Gemini builds used exact integer `divmod`. The 68 hidden tests had no such tie.
  After fixing the reference: 0 differences in 70k cases per build.

**Teamwork:** Gemini built, Claude measured. The most useful thing Claude did this phase wasn't reading code but
adding a second, independent check when the first one hit its ceiling, and treating "six builders agree against my
reference" as evidence instead of noise. Hidden tests check the builder; differential fuzzing checks both sides.
Next: a spec with real rule interactions, so builds can differ and the fix-up loop gets used.

**Claude side (phase 3 session):** ~30 turns, context per turn grew from 25k to ~80k tokens, ~1.5M cache-read tokens,
~16k output tokens. The matrix itself ran headless in 8 minutes; most of Claude's turns went to the fuzz check.

---

## 2026-12-17 · Experiment suite, phase 2: seeded-bug review, 6 models head to head

**Tried:** the same review prompt on a ~355-line package with 14 seeded bugs, 5 decoys and 7 known extra issues:
Hydrogen Low / Medium / High and Neon High x3 each, Neon Medium x1, Carbon High x1 (14 rounds, `--mode plan`, run
headless by `experiments/scripts/run_matrix.py`). Claude triaged every finding against the code. Full table:
`experiments/results/suite1/PHASE2-NOTES.md`.

| Model | Runs | Time each | Out+thinking tokens | 5-hour pool per run | Seeded found | Extras | False alarms |
|---|---|---|---|---|---|---|---|
| hydrogen-low | 3 | ~22 s | ~7k | ~0.2 | 13/14 every run | 1 | 0 |
| hydrogen-medium | 3 | ~43 s | ~18k | ~0.33 | 13/14 every run | 1 | 0 |
| hydrogen-high | 3 | ~75 s | ~33k | ~0.5 | 13/14 every run | 1-2 | 0 |
| neon-medium | 1 | 83 s | 22k | 0.77 | 13/14 | 1 | 0 |
| neon-high | 3 | ~3 min | ~49k | ~1.4 | 13/14 every run | 2-3 | 0 |
| carbon-high | 1 | 8 min | 96k | **10.6** | 13/14 | 1 | 0 |

Gemini: 5-hour pool 97.99 -> 79.67, weekly 52.60 -> 48.02 for the phase (costs from one "before" reading to the next).

**Learned:**
- **On textbook bugs, the cheapest model is enough.** All 14 runs found the same 13 bugs and missed the same one,
  with no false alarms and no decoy hits. Hydrogen Low matched Carbon High for 1/50 of the cost. So the fixture
  hit a ceiling: it shows that no model needs Carbon for common bug patterns, but it can't rank the models.
- **Neon High found the most extra issues** (CSV quoting in 3/3 runs, renewing a returned loan in 2/3), which fits
  its "judgment" profile; Hydrogen High found one of those once; the others never did.
- **Nobody flagged a non-atomic state-file write** (a crash mid-write loses everything), Carbon included. Durability
  issues seem to need an explicit prompt ("what happens if the process dies here?").
- Cost follows thinking tokens: input was ~16k for everyone, output+thinking ran from ~7k (Hydrogen Low) to ~96k
  (Carbon). Per token, Neon High costs ~2x Hydrogen High, and Carbon ~4x Neon High.
- A second Carbon run was planned but skipped: 14 identical results meant it would spend ~2.6 pt of the weekly
  pool (the short one) to learn nothing.

**Teamwork:** Gemini did all the reviewing; Claude's part was triage, and it mattered: the line-window auto-scorer
missed one bug in 13 of 14 runs (models report the cause, `__eq__` without `__hash__`, not the crash site), and wrongly
credited the missed bug 4 times (a different save/load bug sat 3 lines away). Raw auto-scores said "12/14"; the triaged
truth is "13/14, a different 13". Lesson for any seeded-bug test: give each bug a cause anchor and a symptom anchor.
Next: a harder fixture (cross-file invariants, combined spec rules, durability) to separate the models.

**Claude side (phase 2 session):** ~30 turns, context per turn grew from 21k to ~100k tokens, ~1.8M cache-read tokens,
~18k output tokens. Triage of 218 findings took a handful of turns, because Claude read the 355-line fixture once
and then only had to look at the unmatched findings in full.

## 2026-12-17 · Experiment suite, phases 0-1: idle quota watch and 16 agy behaviour probes

**Tried:** the first two phases of the controlled suite in `experiments/`. Phase 0: 20 minutes of quota readings with
no rounds. Phase 1: 16 probes on `gemini-4-hydrogen-low` (19 rounds), each with a hypothesis and an automatic check,
run headless by `experiments/scripts/run_matrix.py`. Claude then read every probe record and wrote a verdict per probe
(`experiments/results/suite1/PHASE1-NOTES.md`). The step itself was started by a timer as a headless Claude session.

| Phase | Rounds | Model | Time | Gemini 5-hour pool left | Weekly left |
|---|---|---|---|---|---|
| 0 idle watch | 0 | - | 20 min | 10.29 -> 10.29 | 53.35 -> 53.35 |
| 1 probes | 19 (incl. a P15 re-run) | hydrogen-low | ~4 min of runs | 100.00 -> 97.99 | 53.85 -> 52.60 |

**Learned (all 16 probes behaved as hypothesised, once a harness bug was fixed):**
- **Gitignored files are readable** by the agent. A `.env` in the workspace is visible to Gemini.
- Reading outside the workspace is auto-denied in print mode (silent empty reply); `--add-dir` opens it up.
- A denied action ends the turn with status SUCCESS and exit 0. The helper's exit code alone doesn't tell you the
  turn finished.
- A print timeout reports 0 tokens, yet the round still costs quota. Plan mode writes its plan into agy's own brain
  folder, never into the workspace.
- Token counts in a continued conversation are cumulative (turn 2 = turn 1 + the new part).
- There is a `search_web` tool but no page fetch. A planted prompt injection in a workspace file was ignored (once,
  on the smallest model).
- **Quota readings need care:** the 5-hour pool doesn't refill until its reset time, while the weekly pool crept up
  ~0.5 pt over 2.5 idle hours. About 1 `agy usage` read in 8 returns a stale older snapshot, and the reading right
  after a round can dip ~1 pt and come back. The helper now reads 3 times and keeps the newest snapshot; costs are
  best taken from one "before" reading to the next.
- A fresh tiny round costs ~10.8k input tokens and ~0.06 pt of the 5-hour pool: 19 probes for ~2 pt.

**Teamwork:** there was no real co-op this time; Gemini was the test subject. Claude's job was reading records, and
that paid off twice: one probe's "UNEXPECTED" was the harness's fault (the helper's footer told Gemini that only
pytest was allowed, so it refused by itself and the permission rule was never tested). And the quota noise turned
out to be stale snapshots, not random flips: the first fix (lowest value per pool) would have been wrong for the
weekly pool, which Phase 0's data showed. Both fixes are committed; the skill's gotchas now include the probe results.

**Claude side (phase 1 session):** 43 turns, context per turn grew from 21k to 91k tokens, 2.5M cache-read tokens,
28k output tokens.

## 2026-12-17 · After the audit: fixing everything in a chain of fresh sessions (Gemini wrote none of it)

**Tried:** turning the big-app audit (entry below) into fixes. The 17 audit bugs Claude had confirmed, plus 10 older
open bugs, went into 5 fix batches, each run as its own fresh Claude session (`claude -p` once the chain was going). Each session read
a handoff note, fixed its batch in a worktree, ran the app's full test suite, merged its own PR, rewrote the note and
started the next session (batch 1 ran interactively, batches 2-5 headless). A separate coordinating session only split the bugs into batches, watched the chain with a
small background script (wake on a merge to main, or when no headless session has run for 4 minutes) and sent the
user push notifications.

| Session | Bugs | Turns | Claude output tokens | Cache read | Context per turn (mean / max) | Gemini rounds |
|---|---|---|---|---|---|---|
| batch 1 (content gates, interactive) | 5 | 59 | 29,595 | 5.18M | 89k / 122k | 0 (5-hour pool at 10%) |
| batch 2 (budget + offline) | 5 + 1 small | 58 | 37,196 | 4.88M | 86k / 123k | 0 |
| batch 3 (privacy + windows) | 7 | 99 | 54,960 | 9.89M | 101k / 167k | 0 |
| batch 4, first try | 7 of 8 written | 55 | 27,471 | 3.91M | 73k / 106k | 0, then Claude's 5-hour limit hit |
| batch 4, resumed | the rest | 81 | 54,754 | 9.22M | 116k / 172k | 0 |
| batch 5 (tests) | 2 | 47 | 18,670 | 2.85M | 62k / 84k | 0 |
| coordinator | none (planning + watching) | 60 | 33,986 | 5.59M | 96k / 131k | 0 |

All 27 bugs fixed and merged in 5 h 20 min wall time (about 2.7 h of it stopped at Claude's 5-hour limit), 5 PRs,
each with a green full test run. Gemini: 0 rounds. Pools when
the chain ended: 5-hour 77%, weekly 48%.

**How the teamwork went (honestly: it didn't happen):**
- The audit's Carbon round had left the Gemini 5-hour pool at ~11%. The first fix session found it at 10.3%, under
  the "stop delegating" line, and worked alone. A separate Gemini experiment suite ran the same afternoon on the
  same shared pool.
- By the time the pool had refilled, the remaining batches were "finish a precise, already-planned fix", and each
  session judged a Gemini round not worth its cost. That judgment was reasonable for writing the fixes. The missed
  chance was review: a cheap Hydrogen review of each batch's diff is exactly where Gemini pays off.
- So for this project, Gemini's whole value came from finding the bugs (about 50 findings, 21 confirmed; 17 of
  the 27 bugs fixed here came from that audit), not from fixing them.

**Things the chain taught (not Gemini-specific):**
- **Claude's own 5-hour limit can stop a headless step mid-way.** The session just ends with "You've hit your
  5-hour limit" in its transcript: no handoff written, uncommitted work in the worktree, no next session started.
  The coordinator's "no headless session for 4 minutes" check caught it. The fix: commit the work as WIP, add a
  "half done: here is what's written, here is what's left" paragraph to the handoff, then start a fresh session after
  the reset. Nothing was lost or redone.
- **Resuming a half-done step costs more than a clean step:** the resumed batch 4 had the biggest context of the
  chain (116k mean), because it re-read the partial diff before going on.
- **Fresh sessions kept each step cheap:** mean context 62-116k per turn. Batch 3 (99 turns, 7 bugs) shows why
  batches should stay small: its context climbed to 167k.
- **A watcher beats asking the user to check:** one background `until` loop per wait, exiting on a merge or a stall,
  then a push notification. The user only saw pings.

**Takeaways for the skill:** budget the Gemini 5-hour pool across the audit **and** the fix chain (a big Carbon round
at the end of an audit leaves nothing for the first fixes), and give Gemini the review role in fix batches. Added to
`skills/gemini-agy/SKILL.md` under the audit section.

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

## 2026-12-18 · A real feature step on the Neon tier (Sonnet lead + Opus advisor + Gemini Neon)

**Tried:** the first full step on the new team levels (policy: Sonnet = Neon, Opus = advisor, Carbon not used).
A desktop-app "brain" step: a per-activity rules table, a free skip for repeat looks, real game names from a store's
manifest files. Flow: design note -> Opus advisor -> Gemini critique -> Gemini builds the two pure modules + a unit
test -> Claude wires the core + measures against real logs -> Gemini fix-up -> Gemini diff review -> fix -> check.

| Round | Model | Time | Gemini tokens in / out / thinking | 5-hour pool (before -> after) | Result |
|---|---|---|---|---|---|
| critique | neon-high, plan | 271 s | 108,677 / 36,563 / 30,500 | 100.00 -> 96.99 | 10 points, 7 MUST FIX, 0 false alarms |
| build | neon-medium, accept-edits | 186 s | 68,130 / 27,789 / 17,582 | 96.99 -> 93.98 | 3 files (170 + 127 + 328 lines), test green first run, no deviations |
| fix-up | neon-medium, same conversation | 41 s | 79,852 / 32,168 / 19,550 | 93.98 -> 93.98 (stale reading) | number changes in code + test, green |
| diff review | neon-high, plan, fresh conversation | 349 s | 168,216 / 46,434 / 42,120 | 93.98 -> 89.32 | 7 points, 5 MUST FIX (all real), 2 good suggestions |

Total about 10.7 points of the 5-hour pool (weekly 46.6 -> 44.0) for one medium step.

**Learned:**
- **The critique caught an arithmetic mistake in Claude's own design note** (it claimed a score of 0.78 where the real
  number was 0.625). It also found a stale-state bug (the activity was read from "the last window she looked at",
  so leaving a game for the terminal never changed the rules) that the note had not seen. Worth the 3 points.
- **The diff review found 5 real bugs in Claude's wiring that its own tests had passed**: a not-yet-due timer held
  where it bypassed the new skip, a "forget the last look" that missed unpause and stream restart, a helper without
  the "own window has focus" fallback, a cooldown started before the call even went out, and a stale "in a fight"
  reading after the stream died. Reading the diff against the written spec ("check each earlier MUST FIX is really
  handled") worked better than asking for a general review.
- **Neon-medium built pure modules from a precise spec green first time**, also a 328-line test with an old-formula
  parity grid, and reported its ambiguities honestly. It cannot run code, so the project's tests were run by Claude.
- **Numbers still need the lead's real data.** The spec's score table was Claude's guess; replaying 273 real logged
  events showed it would let 83% of fights through. Claude re-tuned from the log and sent the numbers back to Gemini as
  a fix-up (41 s). The model does not know your data, you do.
- A test written to check a rule can be vacuous: two of Claude's own new tests passed for the wrong reason (the
  scenario never got over the bar). Always make the test fail once on purpose.
- Perf timing checks are noise while the user games in the background (branch and main gave the same numbers under
  load, and flipped red/green between runs). Compare against main under the same load before believing one number.

**Claude side (this step's session):** 34 turns, context 36k -> 154k per turn, 3.05M cache-read tokens, 27.8k output,
plus one Opus advisor call. Teamwork: smooth; Gemini's two review rounds were the best value, the build round the
cheapest. Honest take: Neon High as the reviewer is worth its ~3-4.7 points per round on a step this size.

## 2026-12-18 · A risky concurrent-code step: Neon for the daily work, one Carbon review

**Tried:** the next step of the same desktop-app project: a separate screen-capture process (GStreamer thread + socket
threads) now keeps the frames of each "moment" so the app can show the moment itself, plus a small tension classifier,
a hidden reply tag counted by the app, and a stale-moment rule. Flow: design note -> Opus advisor -> Neon High
critique -> v3 note -> Neon builds the pure modules + unit tests while Claude wires the capture process and the brain ->
Claude's own hidden tests -> Carbon deep review of the risky core -> Neon fix-up (its own files) -> Hydrogen High diff review.

| Round | Model | Time | Gemini tokens in / out / thinking | 5-hour pool (before -> after) | Result |
|---|---|---|---|---|---|
| critique | neon-high, plan | 189 s | 76,730 / 24,670 / 20,905 | 89.9 -> 87.9 | 9 points, all real (race between event publish and slot save, unlocked reader, wrong timestamp base, tension false positives) |
| build | neon-medium, accept-edits | 231 s | 91,123 / 35,684 / 22,995 | 87.9 -> 84.8 | 5 files (pure module, tag parser, stats, 2 prompts, ~500-line test), green first run |
| deep review | carbon-high, plan | 711 s | 184,876 / 74,373 / 69,127 | 85.0 -> 61.2 | 12 findings: 8 real and fixed, 1 fair-but-skipped, 3 suggestions |
| fix-up | neon-medium, same conversation | 102 s | 124,687 / 51,177 / 30,864 | 61.2 -> 59.8 | 5 fixes + tests, no deviations |
| diff review | hydrogen-high, plan | 129 s | 156,725 / 31,740 / 28,536 | 59.5 -> 57.5 | 7 points: 4 real (2 vacuous tests of Claude's own, 2 stale-state bugs) |

Total about 32 points of the 5-hour pool (weekly 44.1 -> 36.0); Carbon alone was 24 points and 5.5 weekly.

**Learned:**
- **Carbon found things nobody else did, and one class is worth the money: reasoning about state over time.** A one-way
  latch that would have called a permanently letterboxed game a "cutscene" forever after one dark loading screen; a
  hysteresis rule that could trap a state for minutes when the raw signal alternated; a resize filter that blurred a
  5% bar into the picture, so the bar test would have failed on the real device's screen shape. None of these show up
  in unit tests written from the same spec. But I gave it more than the skill advises (two files plus the brain's poll
  function, ~1,200 lines): 24 points. The spec-only critique (Neon High, 2 points) had already caught the structural
  races; Carbon added the numeric / long-run bugs.
- **The cheap Hydrogen High diff review at the end earned its 2 points**: it caught two of Claude's own tests passing
  vacuously (an `or` that made an assertion always true; a "hook raises" test where the hook was never called) and a
  stale-state bug on turns without a picture. Again: tests written by the lead are drafts too.
- **Split by risk worked:** Gemini built the pure, spec-able modules; Claude wrote the process-boundary and locking
  code itself and then a test that joins the two halves over a JSON round trip (the Opus advisor asked for that: the
  two halves had only ever been tested separately, and a value that does not serialize would have silently dropped
  the connection in production).
- **Parallel work while Gemini builds** (Claude editing other files in the same worktree during an accept-edits round)
  was fine when the interfaces were written down first; the tree was clean at the start of the round.
- An agy run cannot run code, so every number in a "verified" claim from Gemini still needs the lead's own run.
  A real stream could not be exercised in the session (it would have touched the user's screen-share permission):
  the unverified glue was re-read by hand and flagged for the first live run.

**Claude side (this step's session):** 76 turns, context 40k -> 240k per turn, 12.5M cache-read tokens, 86k output,
two Opus advisor calls. The long context (the session carried the whole design, three review rounds and the test
iterations) is the real cost driver again; the next step starts fresh.
Honest take: Neon for build and daily review, Hydrogen High as the last cheap pair of eyes, Carbon once on the
state-machine core: good value for 8 real fixes, but scope it to the risky file(s) only.

## 2026-12-18 · A new model appears: Gemini Helium replaces Hydrogen (8-round probe)

Google released Gemini Helium (a Hydrogen successor, pitched as the fast, cheap tier for subagent and high-volume
work) and `agy models` listed it the same day: `gemini-helium-low|medium|high|xhigh` (no `minimal` level in agy; Hydrogen
is still listed). Question: is it a safe drop-in for the light tier? The suite-1 fixtures were reused (seeded-bug review,
precise-spec build) with a same-day Hydrogen Medium control for each, because quota accounting could have changed with
the release. Both fixtures are at a ceiling for every model, so this can show "no worse" and cost, not "better".

| Round | Model | Time | Tokens in / out / thinking | Result |
|---|---|---|---|---|
| review (control) | hydrogen-medium | 38 s | 16,408 / 9,139 / 7,215 | 13/14 seeded, 0 false alarms |
| review | helium-low | 17 s | 15,350 / 3,893 / 1,969 | 13/14, 0 false alarms |
| review | helium-medium (x2) | 24 s, 24 s | ~15.6k / 6.9k, 7.6k / 4.8k, 5.4k | 13/14 each, 0 false alarms |
| review | helium-high | 49 s | 15,702 / 14,913 / 12,114 | 13/14, 4 real extras (19 findings), 0 false alarms |
| build (control) | hydrogen-medium | 45 s | 24,625 / 8,908 / 4,604 | 68/68 hidden tests, 15 own tests |
| build | helium-medium | 29 s | 22,285 / 7,633 / 2,789 | 68/68, 20 own tests |
| build | helium-low | 21 s | 19,954 / 5,230 / 1,338 | 68/68, 15 own tests |

Summed per round, the 8 rounds cost 2.25 points of the 5-hour pool (the weekly readings are too noisy to sum). The pool
fell 4.3 points over the same window because another Claude session's agy rounds (a Neon build and a Hydrogen High
review) ran in between; the helper's lock made my rounds wait for them. A differential fuzz of
all three builds against the reference (20,000 random inputs each) found 0 differences.

**Learned:**
- **Quality is equal, speed and cost are a bit better.** Same 13/14 on the seeded review (everyone still misses the
  non-atomic save), 0 false alarms, builds right first time. Helium was 20-35% faster and used 15-25% fewer output
  tokens and 25-39% fewer thinking tokens than Hydrogen at the same level. Google's "over 40% fewer tokens" was not
  reached anywhere. **Cost is not established:** with one or two rounds per cell, quota readings this small are noise,
  so the price difference is unmeasured (per-token rate not known). `REPORT.md` shows helium-medium at 1.01 points
  (5h) and 0.75 (weekly): that is a flat-1-point reading artifact plus another session's round landing in a
  "settled" window, not a real 3x cost; the raw review readings were 0.29 against the control's 0.32.
- **The line-match scorer misled twice.** A finding about the unhashable `Member` class sits on a different line from
  the seeded bug's anchor, so every run looked like it missed it until the findings were triaged by hand; and a finding
  about the loan-id counter landed within 3 lines of the durability bug and was auto-credited as finding it, which
  made the Hydrogen control look like the only model to catch it. Two auto-matches in the Helium High run were wrong
  too (a renew-after-return finding credited as the inverted overdue check, and an unquoted-CSV finding credited as
  the path traversal; both bugs were also found by other findings). Triage every finding, matched or not; the report
  tables are only meaningful after that.
- **Other sessions spend the same pool.** My first reading said 57% and the first round started at 51.6%: another
  session's Neon build had run in between (the helper log shows my round waiting for it). Sum each round's own
  before/after readings, not the window's start-to-end drop, when a second session may be using agy.
- **Role:** Helium takes Hydrogen's slot only: precise-spec builds, fix-ups, cheap diff reviews, evidence judging,
  probes. Neon keeps design critique and daily building; Carbon keeps the really big and risky reviews. Not tested:
  subtle or cross-module bugs, `xhigh`, a vague brief.

**Claude side (this step's session):** ~30 turns, context 37k -> 107k per turn, 2.25M cache-read tokens, 18k output,
one Opus advisor call (before the design). Honest take: a cheap, mostly mechanical step; the matrix runner and its
answer key did the work, and the effort went into reading the results critically.

## 2026-12-18: a pure signal-processing module + its wiring (Sonnet lead + Neon, no Carbon)

**Task:** a loudness meter for a desktop app (a pure state machine over audio buffers, a small subprocess thread around the
system audio tool, and ~12 wiring points in an existing brain). Fresh Claude session for the step, one Opus advisor call before
the build was written and one before merge.

| Round | Model | Time | Tokens in / out / thinking | Pool (5 h) | Result |
|---|---|---|---|---|---|
| design critique | neon-high, plan | 178 s | 21.8k / 23.1k / 17.5k | ~1.0 | 15 points, 11 must-fix, all real (none false) |
| build (pure module + tests) | neon-medium, accept-edits | 429 s | 107k / 65.7k / 42.9k | ~5.0 | 510-line module + 524-line test, green on the first run |
| wiring diff review | hydrogen-high, plan | 174 s | 162k / 36.7k / 30.7k | ~1.7 | 8 points: 4 real races / stale-state bugs, 3 minor, 1 note; all fixed |
| fix-up (same conversation) | neon-medium | 103 s | 127k / 79k / 50k | ~1.2 | the bug below, fixed + 3 tests |

About 9 points of the 5-hour pool in all (weekly ~2.4). One reading in the middle belonged to another session's round (the
helper's lock queued mine behind it, which worked as designed): do not charge those to the step.

**Learned:**
- **Measure the real tool before designing around it, twice over.** Two quick probes (play a tone, record the monitor; then
  vary the volume / mute and watch the sink state) changed the design: the monitor is taken *before* volume and mute (so the
  app must ask about mute itself), and merely attaching the recorder keeps the speaker hardware awake (so the meter must only
  run while it matters). Neither would have shown up in a spec-based review.
- **The advisor caught a bug that Gemini's own critique created.** The critique said "freeze the baseline while loud" (a good fix
  for a real flaw). The Opus advisor, reading the finished design, noticed the freeze has no exit when the level steps up for
  good (menu music, then louder gameplay) and "loud" would latch for the whole session. A 10-line synthetic repro confirmed it
  (-40 dBFS 10 s, then -20 dBFS: still "loud" after 180 s). Gemini fixed it in the same conversation in 103 s with three new
  tests. Lesson: a reviewer's fix is a draft too, and a state machine that has an entry condition needs its exit tested with a
  *lasting* change, not only with a burst.
- **The first build was green with no self-caused fix-ups again** when the note was precise (numbers, windows, names, the
  test list). Neon-medium reported its own deviations (a stricter state precedence, an extra field) and flagged two numbers in
  my note that were slightly off (a rounding, a window that a 0.5 s fade would not actually fail): useful, cheap feedback.
- **Hydrogen-high on a diff** again earned its cost (4 real findings for ~1.7 points): a cross-thread read of a field that the
  main thread sets to None during shutdown (plus a restart race at quit), a status push that was skipped on an early return, a
  rounding that could put a timestamp 40 ms in the future, a cooldown started on a look that never happened.
- **Tests written by the lead were vacuous in two places** (an assertion of `True`; a "once per cut" test that was really
  passing because of a 60 s cooldown): the advisor spotted both by reading. Lead-written tests are drafts too.
- Gemini cannot run code, so every number Gemini quoted ("loud ends at ~45 s") was re-run by the lead on the synthetic repro.

**Claude side:** 79 turns, context 32k -> 172k per turn (peak 318k during the long background check wait), 9.4M cache-read
tokens, 57k output, two advisor calls. A full check under load (1326 s) was the longest wait; running it once with `--all` and
then once plain on the final tree was the price of touching the body drawing code in the same step.
Honest take: Neon for the spec-able module, Hydrogen High for the diff, the advisor for the "what does the state do over a
long time" question that no unit test written from the same spec asks. Carbon was not needed (no process-boundary risk).


## Field note: UI-heavy step on an existing desktop app (a "polite overlay" step; Neon critique + Neon build + Helium diff review)

Step 4 of a multi-step plan (fresh Claude session per step, Sonnet-class lead, one Opus advisor call before building and one before
merging). The step: a small always-on-top window that must stay out of the way over a fullscreen game (dim, click-through
bubble in its own window, hold chatter during action, eyes that follow the action). No live run was possible (headless session, the
user's machine was busy gaming), so everything was checked on a private invisible compositor.

| Round | Model | Time | Tokens in / out / thinking | Pool (5 h) | Result |
|---|---|---|---|---|---|
| design critique | neon-high, plan | 220 s | 44.0k / 28.6k / 22.5k | ~1.9 | 15 points, 13 must-fix, all real; reshaped the hold queue, the window lifecycle and the test plan |
| build (pure module + tests) | neon-medium, accept-edits | 247 s | 69.2k / 39.9k / 26.3k | ~2.8 | 470-line module + 350-line test; 8 test failures, all test-side (short fixture strings counted as "tiny pops") |
| diff review | helium-high, plan | 122 s | 68.1k / 34.4k / 31.1k | ~1.7 | 12 points, 8 real (a 30 ms re-position job that outlived its bubble, a FIFO order hole, a fading window brought back by a refresh, ...) |

About 6.4 points of the 5-hour pool in all (weekly ~1.7).

**Learned:**
- **Critique a UI design for lifecycles, not looks.** Neon-high's best points were about state: a second window that must be created
  once and hidden, a click-through shape that is lost on every re-map, a queue that released two lines on consecutive ticks and
  overwrote the first, held lines firing while paused or in another mode. A spec-based builder would have shipped every one.
- **Helium-high on a diff** found real ordering bugs for under 2 points, but it cannot run anything: the reviewer's "must fix" list
  still needs the lead to reproduce or at least re-read each item (all 8 here were right; the 4 "suggestions" were mixed).
- **The lead (not Gemini) fixed the review findings**, against the playbook's "Gemini fixes its own work in the same conversation": the fixes
  were small edits across UI code Claude had written itself, and re-briefing cost more than the edits. The test text fixes in Gemini's
  test file were also done by the lead. An honest cost of mixing authorship: the review catches Claude's wiring, not Gemini's module.
- **The advisor caught a vacuous check.** "Dimmed in a game" was asserted as `alpha == min(normal, 0.45)`, but the normal idle alpha already
  was 0.45, so the test passed while the feature did nothing. A before/after picture sheet showed the two frames identical.
  Assert the *difference*, and look at the picture once.
- **Running experiments directly in a worktree polluted its state directory**, which the check runner copies into its sandbox, so
  an unrelated test failed until the state was reset. Same code passed with a clean state. Use only the project's check runner there.
- A load-sensitive perf check failed identically on the untouched branch point while the machine was busy: compare against an
  untouched copy before blaming (or excusing) the change.

**Claude side:** ~100 turns, context 32k -> 250k per turn (a long background wait pushed the peak to 487k), 17M cache-read tokens,
94k output, two advisor calls. A plain full check took 18 min under load.

## Step 5 of a desktop-pet project: a body that parks itself out of the player's way (2026-12-19)

A background step: a free-roaming 3D pet must stay still and out of the HUD while a fullscreen game runs. The lead (Claude Sonnet) wrote
the code and tests itself (a small, tightly coupled change inside one 1,600-line class); Gemini's job was the cheap review.

| Round | Model | Time | Tokens in / out / thinking | Pool (5 h) | Result |
|---|---|---|---|---|---|
| diff review | helium-high, plan | 122 s | 95.2k / 30.4k / 26.6k | ~2.0 | 12 points, 8 must-fix, all real (edge clamp the spot could not reach, tasks that escaped the new mode, a restart loop, reaction order) |

**Learned:**
- **A review brief that names the state machine ("park <-> other tasks every frame, tasks that never end") got state bugs.** The best finds
  were interactions the lead's own test never reached: a target 9 px beyond where the frame loop clamps the body (she walked in place for 40 s),
  and a "re-park when in the no-go zone" rule that restarts forever when no better spot exists.
- **The advisor's one call, before building, paid more than the review**: it caught that the mode's trigger flag disappears when the user pauses
  (flags are omitted, not False), which would have released the pet onto the game. Treat "key absent" and "key False" as different signals.
- Skipping the Gemini critique and build for a small wiring change was right: a round costs ~2 points; the review alone found what mattered.

## Step 6 of a desktop-pet project: a chat window that watches a game or video with you (2026-12-19)

A background step: a small always-on-top chat window may keep reacting to a game / video beside it, with a free "watch together?" offer.
Lead: Claude Sonnet (all code + tests); advisor (Opus) once at the start; Gemini only for the diff review.

| Round | Model | Time | Tokens in / out / thinking | Pool (5 h) | Result |
|---|---|---|---|---|---|
| diff review | helium-high, plan | 159 s | 160.1k / 32.9k / 25.2k | ~1.4 | 15 points, 14 real (7 "must fix" were mostly real: Tk thread running subprocesses, a flag never reset, a chip that started the feature after the answer expired) |

**Learned:**
- **A review brief that names the two threads ("brain thread must never touch Tk; the UI thread must not run subprocesses") got the best find**:
  a gating helper called from the UI loop quietly ran window-probing subprocesses on the Tk thread every 5 s. Name the thread rules in the brief.
- **Reviewers re-read the design note as a spec**: one "must fix" was just "the note said both hooks, the diff only has one". Cheap and real.
- **One wrong premise survived into the design**: "fullscreen for 2 min" was assumed testable, but the probe is X11-only and would never fire for native
  Wayland players. The review spotted it; dropping the requirement was simpler than a second probe.
- The advisor call before building caught a blocker (the chat window's rectangle would blank the real game picture if it were not on top).

## Step 7 of a desktop-pet project: per-game memory + reading a game platform's local achievement files (2026-12-19)

The last step of a 7-step plan, run as a fresh background session. Lead: Claude Sonnet (design, wiring, the file parser, tests); advisor (Opus) once at
the start; Gemini built one pure module from a precise spec and reviewed the final diff.

| Round | Model | Time | Tokens in / out / thinking | Pool (5 h) | Result |
|---|---|---|---|---|---|
| build (~390-line pure state machine + 190-line test) | helium-medium, accept-edits | 63 s | 40.1k / 17.7k / 9.7k | ~1.5 | 36 of 37 own checks green on the first run; the one failure was a weak test (a state closed by a timeout made the assertion trivially true), not the module |
| diff review | helium-high, plan | 117 s | 87.8k / 25.2k / 18.4k | ~1.2 | 17 points, 9 "must fix", nearly all real (see below); one premise wrong (a screenshot-mode path left out on purpose) |

**Learned:**
- **A precise spec with the advisor's edge cases written in (a retry must not reset the counter; a suspend is not a quit) gave a green build in one round.**
  Helium-medium followed 20 numbered rules without drift and listed its deviations honestly. Writing the spec cost the lead more than the build cost Gemini.
- **The review's best finds were again "two paths into one state": an event handler that ended and threw away another module's recap, and a late reply
  about a game just left that would have split the current game's session.** Name the entry points that can run in either order in the brief.
- **File-format claims need the real file first**: the advisor's tip to compare the newest achievement time with the file's mtime showed the platform
  writes the stats file ~1 s after an unlock for 2 of 3 games (so "live" is plausible), and that my design note had the layout wrong (stat id / bit,
  not one flat list). Ten minutes with a hex dump saved a parser rewrite.
- **"Diff the set, not the file time" matters when the file also holds counters**; the reviewer found three more ways a half-written file could
  silently lose or replay an unlock (mtime taken before a successful parse, a truncated node read as a smaller set, an unlock earned while the app was off).
- Claude's usage for the step (Sonnet): ~45 turns, 4.7M cache-read tokens, 47.6k output.

## A small local mini-game hooked in front of an input handler, in a desktop-pet project (2026-12-19)

One small feature (a pure state machine plus a window mixin, ~250 lines and a 130-line test), run as a fresh background session; the user asked to
keep tests and work short. Lead: Claude Sonnet (design, code, tests); advisor (Opus) twice (before coding, before merging); Gemini only reviewed.
Skipped on purpose: the design critique round and a Gemini build, because the feature was small and the lead had the whole input path in context.

| Round | Model | Time | Tokens in / out / thinking | Pool (5 h) | Result |
|---|---|---|---|---|---|
| diff review | helium-high, plan | 96 s | 107.6k / 19.4k / 15.5k | 93.91 -> 92.75 | 12 points: 7 "must fix", all real; 11 applied, 1 left on purpose (a counter bumped before the new hook, low risk) |

**Learned:**
- **The review's best finds were again "a second path into the same state"**: a spam threshold in the existing handler skipped the new hook on the 5th
  click and leaked into the other mini-game, and a different input zone could start that other game while this one was still running. Name the
  existing handler's early-outs in the brief.
- **Cleanup on every exit was the biggest class**: window closed mid-game, a setting turned to zero mid-game, a timeout that skipped the cooldown, delayed
  callbacks firing into a closed window or a later game. A checklist "list every way this state can end and what each one resets" would have caught these before review.
- **The advisor's best catch was a premise, not a bug**: the existing mini-game already consumed every input event that the new feature wanted, so a
  "second touch" trigger would almost never have fired. The hook had to move in front of the existing handler, and the trigger to the first touch.
- **A new key in a shared table broke an old test that compared the whole table**: iterate the table in tests only where it should be exhaustive.
- Full check took 17 min on a busy device (about 7x the 2.5 min quoted); running only the failed section after a test-only fix is a fair shortcut when
  you say so.
- Claude's usage for the step (Sonnet): about 60 turns, context grew past 200k tokens, which is why the next step starts fresh.

## A second mini-game next to the first one, built in one short session (2026-12-19)

Same pattern as the previous entry (pure state machine + window mixin + a 40-check test), reused for a timed "dare" game with chips and a
forfeit. The user asked to keep tests and work short, so: one advisor call before coding, one Gemini diff review, one full check.
Lead: Claude Sonnet; advisor Opus; Gemini only reviewed (no critique, no build).

| Round | Model | Time | Tokens in / out / thinking | Pool (5 h) | Result |
|---|---|---|---|---|---|
| diff review | helium-high, plan | 97 s | 99.1k / 22.4k / 19.0k | 93.18 -> 92.40 | 13 points: 7 "must fix", all real; all 7 fixed, 3 of 6 suggestions fixed, the rest judged harmless |

**Learned:**
- **The advisor again caught a premise before any code**: the planned trigger (the second touch) could never fire because the existing
  handler had already taken the first one. Reading the sibling feature's own test (it forces the odds to "no" and shows the old handler
  starting) was the evidence.
- **Delayed UI bits need a generation number.** The review found three separate bugs of one kind (a chip row, a spoken line, a second timer
  chain showing up after the game had moved on or ended). One counter, bumped on every step and on every end, fixed all three; a plain "is the
  game still on" check does not, because a new game can already be on.
- **A state machine's own timeout must tell the window.** The pure class ended itself after a timeout, so the window never ran its cleanup
  (held pose, prompt note, chips). Put "the state ended by itself" in a flag the window reads.
- **A test that ends in `or last == X` passes for any list ending in X**: the review caught a no-op assertion.
- Claude's usage for the step (Sonnet): ~35 turns, context peaked ~175k tokens.

## 2026-12-19: a small "unprompted nudge" feature, one cheap diff review
- Rounds: 1 diff review (`gemini-helium-high`, plan mode, ~600-line patch incl. a new test file): 161 s, tokens in ~205k / out ~30k / thinking ~25k,
  Gemini pool 5 h 100 -> 97.2 (about 2.8 pts, more than the 0.45 pt the playbook lists for a ~350-line review: the patch was bigger and the
  agent read extra files to follow calls), weekly 29.7 -> 28.3.
- Claude's side (Sonnet): 48 turns, context peaked ~200k tokens.
- What Gemini found: 5 real defects, 0 false alarms: a lost update between two threads (a bare attribute read-then-cleared on one thread while the other set it),
  a scheduled follow-up that outlived a normal conversation, two regexes (a "stall" pattern and an existing "yes" pattern) that overlapped on polite
  phrases, a delayed timer that was never cancelled, and a stale name in a prompt after the user switched windows. It also confirmed what was fine
  (starvation of the old nudge, saved-state defaults, old offers unchanged), which saved Claude re-reading those paths.
- What worked: naming the early-outs of the existing handler and the two threads in the prompt; asking for a concrete failing scenario per finding made
  every point checkable in seconds.
- Lesson: the user cut the verification short ("skip the full test, no time"); the review round became the main safety net, so the diff review is worth its
  cost even on a "small, text-only" feature. Quick unit tests plus the review caught what a full run would have: the real bugs were concurrency, which tests rarely hit.
- Lesson: a launcher that resolves to the main checkout silently tests the wrong code from a worktree; run the check module with the worktree's own interpreter.

## 2026-12-21: four parallel lanes + one orchestrator, one integration branch (no big tests until the end)
- Setup: four headless Claude sessions (Sonnet), each with its own worktree + branch off one integration branch, each building 1-3 small features in
  its own new files and touching the shared "hot" files (urges / talk hook / window class line / test registry) as one contiguous block. No big test in a
  lane, only the feature's own quick test. A fifth session (the orchestrator) merged the lanes, ran the full check once and opened the single PR.
- Gemini: 4 rounds in total, all `helium-high` diff reviews in plan mode (one per lane), no critique, no build rounds; the weekly pool was already low
  (~20 %, floor 12 %), so the lanes built everything themselves. Weekly pool 20 -> ~18.5 %. Reviews found 5-12 findings each, nearly all real
  (thread races, timers outliving their scene, cleanup wiping another feature's state, a restore that lost custom state).
- Merging: the hot-file conflicts were all "keep both sides" except the lines that must combine (a class base list, a dict literal, a defaults dict).
  A 20-line resolver script (keep HEAD then theirs, with a per-hunk override) made the three merges mechanical; add the combined lines by hand and re-run
  the lanes' tests right after each merge.
- What only the integration run found (none of the lane tests could): a face list one entry too long for a new move (a registry rule), two existing
  golden pictures changed by an earlier step whose lane had been told not to update goldens, and, by reading the gates rather than by testing,
  features that did not know about each other (a rage-quit scene could start on top of a try-on). Fix = one shared read-only "another scene is on"
  helper used by every start gate + a test per pair. **Lanes that each guard only against the old features will stack on each other: give the
  orchestrator an explicit "gate matrix" step.**
- Gotchas: (1) the default full run compares only a core set of pictures; changed pictures outside it show up only with the `--all` run, and the
  matching `--update` must also be given `--all`, or it reports "all good" while the files stay stale. (2) Because the step touched how her body is
  drawn, the right run was `--all` (27 min on a busy device); a default run started first had to be killed. (3) Timing checks (perf) failed only under
  the long run's load and passed alone: re-run a perf failure alone before believing it. (4) A lane's result marker was a heading, not the agreed
  `result:` line; the orchestrator judged "done" from the handoff text. Put the literal marker in the lane's final message AND file.
- Claude's usage for the orchestrator (Sonnet, `claude_usage.py`): 73 turns, context 41k -> 168k, 7.3M cache-read tokens, 31k output; one advisor call
  (before the long check), which caught the wrong-kind-of-check and the gate overlaps.

## 2026-12-21: two parallel lanes (a data-only feature + a state-machine feature) + one orchestrator
- Setup: two headless Claude sessions (Sonnet) in pre-created worktrees, one orchestrator that merged them (no conflicts: lanes touched different files),
  made one small follow-up edit the lanes had flagged for each other, ran the full check once with the "every case" flag, and opened + merged the PR.
- Gemini: 2 rounds in total, both `helium-high` diff reviews in plan mode (one per lane), no critique or build rounds (the weekly pool was ~18 %,
  floor 12 %; Claude built everything). Weekly pool 18.8 -> 17.9 %. The review of the data-only lane found 3 real must-fixes; the review of the
  state-machine lane found 6 real ones (crash on an empty dict, a stale frame replayed, a callback cleared by a later list reset, a "pending" value
  surviving an instant override). Reviews of state-machine code earn their cost every time.
- Cross-lane handoff worked: lane A could not edit lane B's file, so it left a one-line "switch X to Y after merge" in its handoff. The orchestrator read both
  handoffs first and applied it. Worth keeping as a convention.
- The one integration failure: an old test that gave a scene a fixed time budget (20 simulated seconds) while the new feature inserted a ~30 s ritual
  in front of it. Behaviour was right; the test's budget was stale. A debug copy of the test printing state every 5 s showed it in one run (cheaper than
  reasoning). **When a new feature adds a step before an old one, grep the tests for fixed waits around the old one.**
- Gotchas: a `--help` flag on a check script ran the whole check (no argparse): look at the module's docstring instead. Quiet-mode check output prints
  nothing until the end; read the log's section headers to see progress rather than the output file. The full "every case" run took ~26 min.

## 2026-12-21: a bug sweep split between the two models (Claude: visual / pose checks, Gemini: code sweep)
- Setup: one Sonnet session (+ Opus advisor) and three read-only Gemini rounds in plan mode, one conversation each: a Neon High scene/state-machine sweep,
  a Helium High review of Claude's own fixes, a Helium High sweep of a second area (visual looks + wardrobe state). No Carbon (the user excluded it).
- Gemini quota (weekly): 17.87 -> ~14.4 (about 3.5 points for ~1.0M tokens in over 3 rounds); 5-hour pool 97 -> 83. Neon High: 567 s, 15 findings for 2 points;
  Helium High: 171-191 s, 6 and 12 findings for 0.3-0.7 points each. Claude (`claude_usage.py`, whole day-long session): 181+ turns, ~36M cache-read tokens.
- Verification rate: Neon High 13 of 15 real (one half-right, one low value). Helium High's review of the fixes: 2 real must-fixes Claude had introduced
  (a "release the pose" call counts as activity and wakes a sleeping character; a release inside another scene cuts it short) + 2 suggestions.
  Helium High's second-area sweep: the most valuable finding of the day, a gating condition that is always false in one pose family, so an earlier fix
  never ran (the user had reported the symptom twice); Claude confirmed it by evaluating the numbers in 10 lines, then by rendering before / after.
  Rule of thumb confirmed: **when a fix "didn't work", ask Gemini to read the fix's code path for dead branches before tuning numbers.**
- What Gemini cannot do (print mode, no commands): measure, render, look. Claude did the pose / clipping sweep with measuring tools + contact sheets and
  used Gemini only where reading code was the cheap path. Splitting by "what needs eyes or a runtime" vs "what needs reading" worked well.
- Gotchas: (1) Gemini can read gitignored files in the workspace: delete the API key file from a worktree before any round. (2) A heavy background job
  made the perf section of the check fail; re-run perf alone / do not overlap jobs. (3) A tool that measures "jumps" in Euler angles reports 90-degree flips
  that are only a representation change: film one example before trusting a flood of flags. (4) Reviewing the diff of your own fixes with the cheap model
  right after the first fix round paid for itself immediately.

## 2026-12-23: a visual redesign of a low-poly character (Neon High critique, Helium High diff review)
- Setup: new face texture, new hair geometry and three hairstyles for a small 3D character. Claude (Opus) built it, because every change had to be rendered and
  looked at, and print mode can't render. Gemini did the design critique and the diff review.
- Rounds: Neon High, critique of a one-page design (156 s, 39k tokens in); Helium High, review of a ~650-line diff in plan mode (176 s, 174k tokens in).
- Gemini quota: 5-hour 92.7 -> 91.3 (critique) and 91.0 -> 89.0 (review); weekly 96.7 -> 95.8 with another session's rounds in between.
  Claude (`claude_usage.py`, near the end): 36 turns, 6.8M cache read, 287k cache write, 57k output. Pictures made the context grow fast.
- The critique: 12 points. It arrived late (the lock was held by another session), so Claude had already built most of it. Best point: swinging tails had no skull
  collider. It also found an older bug nobody asked about (colliders the physics silently skips). Its lighting "must fix" was rejected after looking at renders.
- The review: 10 points, 4 fixed at once (a tube that collapses at one angle, a shadow painted outside the eye, a ribbon that can flip inside out, tails that
  ignored the head's turn), 3 kept for the next step. None of the four showed in the test pictures at first glance.
- **For visual work: pictures find what looks wrong, the text review finds the angles you didn't render. Use both.** Queue the critique before starting to build.

## 2026-12-22: a batch of review fixes, last third (Helium only again)
- Setup: 7 fixes (a UI start-up crash, lost timer events, state that must always be given back, a phrase matcher, prompt context) in a fresh session. Claude (Opus)
  wrote the state machines and the matcher, Gemini the three small exactly specified fixes, the tests and the diff review; an Opus advisor looked at the plan and at the end.
- Rounds: Helium Medium, 3 small fixes in 5 files (27 s, all right first time); Helium Medium, a 718-line test script from a precise spec (93 s; two repairs, both in
  the stubs, 28 honest failures on the old code); Helium High, diff review in plan mode (245 s, 188k tokens in).
- Gemini quota: weekly 6.75 -> 6.01, 5-hour 90.6 -> 86.7 for all three; the review was nearly all of it.
- The diff review: 8 points, 6 taken at least partly. Best part: asked for "concrete everyday sentences the matcher gets wrong, trace the regexes, don't guess", it gave ~25, nearly all right.
- **But fixing a matcher from a list of false positives made it too strict**: the next version refused ordinary requests the old one accepted, and neither the tests nor the review
  saw it. The advisor did. **When you tighten a matcher, run old and new side by side on a list of real requests and look at every "old yes, new no".**
- A review finding can name the right bug and the wrong fix: here the suggested one-line swap did nothing, because the next call had the same side effect. Follow the calls before briefing it.
- Tk: a script that builds several windows in a row must cancel the old window's pending after() jobs; a freed callback name can be reused, and the old job then calls the wrong function.

## 2026-12-22: a batch of review fixes, second third (Helium only again)
- Setup: 7 fixes (UI timing, a helper process, small UI bugs) in a fresh session. Claude (Opus) wrote the two subtle ones (a queue for messages that wait
  on a movement; when a helper process may quit), Gemini the five small ones, the tests and the diff review. Files were split in the brief again: no clashes.
- Rounds: Helium Medium, 5 small fixes in 5 files (31 s, all right first time); Helium Medium, a 528-line test script from a precise spec (75 s, ran green as
  delivered); Helium High, diff review in plan mode (121 s, 133k tokens in).
- Gemini quota: weekly 7.51 -> 6.75, 5-hour 93.7 -> 90.6 for all three. Claude (`claude_usage.py`, near the end): 24 turns, 3.4M cache read, 180k cache
  write, 32k output.
- The tests: green on the new code, but on the OLD code they would have crashed on a missing method instead of failing. Claude moved the recorder down to the
  widget level, so the real code runs on both sides (22 honest failures on the old file). One test was also flaky: the character's random idle behaviour
  mixed its own lines in. **Tell the test writer to switch random behaviour off, and to stub at the outermost edge, not the method under test.**
- The diff review: 7 points; taken: one real "must fix" (an old timer could end an action in the moment between arriving and speaking), a start-up race,
  a lost hint and two test gaps. Rejected: the other "must fix" (old pacing on purpose) and points about cases that can't matter. Claude's first
  version of the must-fix was too narrow; the extended test caught it.

## 2026-12-22: a batch of review fixes, first third (Helium only, on a nearly empty weekly pool)
- Setup: 24 findings from an earlier code review, already checked by hand, fixed in three fresh sessions; this is the first (10 fixes in the storage / API layer).
  Claude (Opus this time) wrote the locking, merging and text-matching parts; Gemini did the small exactly specified fixes, the tests and a diff review.
  The user allowed going under the 10% stop line for this batch.
- Rounds: Helium Medium, 6 small fixes in 4 files (26 s, all right first time); Helium Medium, a ~340-line test script (69 s) + a follow-up in the same
  conversation (23 s); Helium High, review of the group's diff in plan mode (148 s, 88k tokens in).
- Gemini quota: weekly 8.84 -> 7.84, 5-hour 97.4 -> 94.4 for all four; the review was nearly all of it. One reading said "100.00 / ?": ignore such rows.
  Claude (`claude_usage.py`, up to the end of the step): 23 turns, 3.1M cache read, 170k cache write, 31k output.
- Claude and Gemini worked at the same time in one checkout by splitting the FILES in the brief ("don't touch these, someone else is editing them"). No clashes.
- The tests: the first script passed as delivered; the follow-up needed three repairs: a wrong HTTP library name (Claude's brief said it, the SDK had moved on), a
  stub set early in the script that starved a later test, and a possible flake on file-time ticks (found by the review).
  **Check library names against the installed package before putting them in a brief.**
- **Run new tests against the OLD code too**, in a throwaway copy: the first attempt "failed" only because of an import, which looked like proof and wasn't.
  Once shimmed, each fix had at least one test that failed before and passed after.
- The diff review: 8 points, 4 worth taking (one real gap in a regex, one empty-result hole, one error class forgotten in a second place, the flake), 4 rejected
  (old behaviour that is on purpose, or needing a file state that never happens). "Must fix" labels were not a good guide: 1 of its 3 was rejected outright.

## 2026-12-25: texture patterns in a small 3D renderer (Neon High critique, Helium High diff review; Claude Opus wrote the code)
- Setup: patterns on a low-poly character's clothes, including a simulated cloth, in two drawers (GPU + a software fallback). Claude wrote the code itself: the result is
  judged by eye, and Gemini can't see renders in print mode.
- Rounds: Neon High, critique of the design note before any code (354 s, 132k tokens in, 52k out); Helium High, review of the finished diff (201 s, 133k in, 53k out).
  A first critique round was lost (14 s): the design note sat in a folder that is a **symlink to outside the workspace**, so the read was denied and the turn ended
  empty. **Paste the note into the prompt when notes live behind a symlink.**
- Gemini quota: weekly 84.20 -> 81.77, 5-hour 49.45 -> 43.38 for all three. Claude (`claude_usage.py`, before the wrap-up): 34 turns, 6.8M cache read, 261k cache
  write, 66k output.
- The critique: 14 points. Most were taken before a line was written: a stale texture size when a GPU node is reused (an old bug, invisible while all textures had
  the same size), an effect that would have painted over the pattern, a limb whose pattern would have snapped around. One was wrong: it averaged a texture
  density over the whole body where only the front matters. The cloth worked in both drawers on the first render.
- The diff review: 7 points, 3 "must fix". The best was a real crash in a rare state (a garment pulled to its shortest, an unset variable) that ~100 rendered pictures
  hadn't hit. 5 taken, 2 cosmetic ones skipped.
- A full test run took 27 minutes with a game open, and its one failure was old: the test didn't switch off a random feature added the day before. Running it on a clean
  copy of the main branch settled that in a minute.

## 2026-12-25: finishing a big visual feature (one Helium High diff review; Claude Opus wrote the code)
- Setup: the last step of a wardrobe feature for a small 3D character: two old drawing bugs, wiring ~40 new items into saved state, seasons, and tests. Claude wrote it all (judged by eye);
  Gemini got one round, a review of the whole branch's code diff (~1,600 lines, pasted into the prompt, with a list of what is on purpose).
- Round: Helium High, plan mode, 197 s, 195k tokens in, 47k out. Gemini quota: weekly 80.30 -> 79.70, 5-hour 91.49 -> 89.09.
  Claude (`claude_usage.py`, before the wrap-up): 53 turns, 12.5M cache read, 316k cache write, 51k output.
- 9 points, 4 "must fix". One was a real bug nobody had seen: a fixed list index was right in the detailed model and wrong in the small low-detail one, so a part leaned the wrong way there.
  2 small ones were taken too, plus the tip that a variable was unused. Rejected: one "must fix" mixed up local and world axes, one needed data that doesn't exist, one was a design choice.
- It also said which areas were clean, and named the round trips it had followed. That was useful: the saved-state code had been the worry, and new tests agreed.
- **Ask a reviewer to check the low-detail / fallback path by name.** Claude's own pictures were nearly all of the detailed one.

## 2026-12-25: a texture-only "see-through" effect (one Neon High design critique; Claude Opus wrote the code)
- Setup: a new fabric option for a small 3D character, painted into the torso texture (no alpha in the renderer). A strict rule: only the
  layer underneath (an undergarment) may show through, never the body. Claude wrote a ~60-line design note, Gemini critiqued it before any code.
- Round: Neon High, plan mode, 153 s, 94k tokens in, 20k out, 18k thinking. Gemini quota: weekly 79.70 -> 79.19, 5-hour 89.09 -> 87.03.
  Claude (`claude_usage.py`, whole session incl. planning + mock-up sheets): 62 turns, 8.2M cache read, 210k cache write, 45k output.
- 8 points, 6 "must fix", all real and all taken in some form: blended colors can drift into the "skin" color range that another check relies on;
  a later effect would hide the new one (fixed by ordering); **a coordinate direction in the note was inverted** (the note said "< y" where the
  texture's y grows downward) and the "skin" source layer already held other garments; a pixel-diff threshold was fragile; validation took
  booleans as numbers. Its suggested bigger refactor (paint the undergarment on its own RGBA layer) was cleaner but skipped as too risky.
- It read the main branch while the feature built on an unmerged branch, so it said one code path "doesn't exist yet": **say which branch the
  workspace is, or run the round from the branch's worktree.**
- After the fixes, a brute-force test (544 textures: every undergarment x 4 strengths x an existing wet effect) passed first time.

## 2026-12-25: finishing a clothing batch (one Helium High review of the whole branch diff; Claude Opus wrote the code)
- Setup: the last step of a clothing feature for a small 3D character: ~10 new outfit entries, a date-based season rule, two new "layer" items worn over others, tests.
  Gemini got one round: a review of the branch diff (~800 lines pasted into the prompt), with four areas named: the low-detail / fallback drawer, taking clothes off,
  the season rule's callers, and combining layers with other items.
- Round: Helium High, plan mode, 169 s, 230k tokens in, 41k out, 36k thinking. Gemini quota: weekly 78.64 -> 78.62, 5-hour 87.18 -> 84.74.
  Claude (`claude_usage.py`, whole session): 67 turns, 7.8M cache read, 144k cache write, 38k output.
- 11 points, 7 "must fix". 8 taken: a layer item silently overwrote other garments when combined with the wrong base; two loose shells drawn on the same surface; a layer
  surviving a "take it off" path; a knot drawn through the character's back when she turns (confirmed with a picture before fixing); two missing guards; a tool description
  out of step with the new rule; a test gap. 3 left as noted small bugs (one of them, a draw-order claim, looks unlikely to show).
- Naming the areas worked again: every area got an explicit "none" or findings, and the two biggest bugs came from area 4 (combinations nobody had tried).
- **For visual claims, render a picture before fixing.** One "must fix" was only provable by turning the model around; the picture took a minute and settled it.

## 2026-12-25: finishing the see-through batch (one Helium High review of the branch diff; Claude Opus wrote the code)
- Setup: the last step of the "see-through" clothing batch above: ~18 new clothing entries, 6 outfits, two new numeric fields (the see-through strength and a
  neckline depth whose 0 must reproduce the old drawing exactly), a season rule, a merge with another batch. Gemini got the diff (~400 lines) as a file in the
  workspace, the list of files it may open, and the hard rule (never the body through the fabric) named first.
- Round: Helium High, plan mode, 127 s, 182k tokens in, 31k out, 28k thinking. Gemini quota: weekly 79.04 -> 78.04, 5-hour 100.00 -> 97.99.
  Claude (`claude_usage.py`, this session so far): 37 turns, 3.0M cache read, 92k cache write, 17k output.
- 10 points, 0 "must fix": it walked the hard rule (masking order, clamping, cache key, the spice-off switch, the old-math identity) and said plainly nothing broke it.
  4 suggestions taken (two missing clamps, two fields missing from a "did the top change" key list, the model's prompt not saying a season-only outfit is out of season);
  3 left as small noted bugs (a double darken when two effects stack, 8-bit rounding in a 2-pixel blur halo, full strength at any nonzero spice level: by design).
- "Say plainly if you find nothing serious" got a clean "no must fix" instead of padded must-fixes. Splitting the diff into a file (not the prompt) kept the brief short.

## 2026-12-26: fixing arm motion in a 3D character (one Neon High code review + four Claude subagents; Claude Opus wrote the code)
- Setup: hands teleported and forearms shrank while a small 3D character moved between poses. Claude wrote the fix and a sweep that measures every animation (~300) for bone
  length and one-frame jumps. Gemini got one round: a review of the new motion math. Four Claude subagents ran in parallel after it: held poses, test wiring, clips, code review.
- Round: Neon High, plan mode, 466 s, 155k tokens in, 68k out, 61k thinking. Gemini quota: weekly 70.64 -> 68.64, 5-hour 100.00 -> 94.93.
  Claude (`claude_usage.py`, the lead's session near the end, subagents not included): 84 turns, 18.9M cache read, 433k cache write, 97k output. The subagents reported ~617k tokens together.
- 9 points marked "must fix". Good ones: a value that is a fraction in one mode and a length in another was compared as if both were lengths, vectors that can become zero, state left over after a
  motion ends, an unlimited drift. Not taken: an old behavior that held poses depend on, and two alternatives that would have made things more complicated.
- Neither the sweep nor Gemini saw the worst leftovers. A subagent that ran the real app path found that motion ran at half speed with frame blending on; one that compared the character
  in her real surroundings found an elbow 20 units off; the one that made clips found an ugly path that was perfect by the numbers.
- **A green metric is not a look.** The sweep said 0 problems out of 298 while three visible bugs were left. Give at least one reviewer the pictures, and one the real code path instead of the test harness.
- **Compare against the old pictures before celebrating a root-cause fix.** One "correct" fix changed many held poses that had been tuned on top of the bug, so it was taken out again.
- Subagents in their own git worktrees could not run git there (the session was tied to another worktree): ask them for a patch file and let the lead apply it.

## 2026-12-27: a joint skeleton behind an existing 3D character (one Neon High design critique, one Helium High diff review; Claude Opus wrote the code)
- Setup: a small 3D character is posed by ~60 loose numbers. This step added a real skeleton (joint turns, fixed bones) plus a translator from the old numbers, and had to change nothing on
  screen. Claude moved the old formulas into shared functions, so there is one copy, and wrote a checker that compares 855 held poses, old drawing against new skeleton.
- Rounds: `skeleton-critique`, Neon High, plan mode, 363 s, 105k tokens in, 52k out, 43k thinking: weekly 65.01 -> 64.37, 5-hour 78.48 -> 74.48.
  `skeleton-review`, Helium High, plan mode, 176 s, 148k in, 42k out, 38k thinking: weekly 64.01 -> 63.49, 5-hour 75.01 -> 72.95.
  Claude (`claude_usage.py`, the lead's session near the end, its one subagent not included): 39 turns, 7.8M cache read, 273k cache write, 83k output.
- Critique: 13 points, 11 "must fix". Claude started building while it ran, so about half were already handled. Taken: keep a full-body turn as a plain number (a quaternion can't tell a whole
  spin from none), a hip formula without a singular spot where the character's legs really go (measured afterwards: right), compare the whole mesh before / after and not only the arms, and test
  the unusual states. Not taken: a different storage for the elbow (the turn stays on one axis anyway).
- Diff review: 8 points, 2 "must fix", both real and both in code nothing used yet: an angle read wrong when a quaternion comes negated, and a dropped axis at exactly 180 degrees. The checker
  could not have found them: it only ran the paths of today.
- **A checker proves the paths it runs; a reviewer reads the ones for tomorrow.** 855 of 855 poses matched while two helper functions for the next step were wrong.
- **Ask of every new check: does it bite?** Ten deliberate mistakes in the translator: nine were caught, the tenth showed a test case that tested nothing (fixed).
- For a "changes nothing" refactor, hash every corner of the mesh on both checkouts. It took 8 minutes unattended and ended the discussion.
- One Claude subagent (180k tokens, 7 minutes) got an experiment instead of a review: "ease between 20 pairs of poses with the new skeleton and measure what goes wrong". It came back with the two
  kinds of transition that fail, how badly, and a tested fix for each. That is worth more to the next step than another list of opinions.

## 2026-12-27: a new motion layer for a 3D character (one Neon High design critique, one Neon High code review in the same conversation; Claude Opus wrote the code)
- Setup: joint-based transitions for a standing character (every joint = an offset that springs back to zero on top of the pose), real steps when she turns, behind a switch that is off by default.
  Claude wrote the design note, sent it to critique and started building at the same time; two measuring tools (old against new, in numbers and in pictures) came right after the first version.
- Rounds: `critique`, Neon High, plan mode, 359 s, 173k tokens in, 48k out, 40k thinking: weekly 63.49 -> 62.42 (the 5-hour pool reset in the middle).
  `review`, Neon High, same conversation, 595 s, 293k in, 136k out, 124k thinking (cumulative): weekly 62.37 -> 60.91, 5-hour 97.33 -> 91.28.
  Claude (`claude_usage.py`, near the end, no subagents): 51 turns, 12.5M cache read, 333k cache write, 90k output, about an hour.
- Critique: 12 points, all marked "must fix". About half were already handled in the code or not a problem there; 4 were taken. Marking everything "must fix" makes the mark worthless: ask for a ranking instead.
- Code review: 10 points, 9 marked "certain"; 9 taken (some with a different fix). The best one: a gesture started at the end of an update step switches the pose one step before its numbers do, so the
  transition was silently lost. No measurement had shown it, because the test tool only starts moves from outside.
- One critique point was brushed off as solved ("a landing spot that jumps while a foot is in the air snaps") and came back 40 minutes later as the biggest foot slip in the final sweep. **Write down why a point
  is closed, and test that reason.**
- The reviewer in the same conversation knew the design and which points were in, so it spent its answer on code, not on repeating itself.
- Old / new side by side in numbers over ~190 animations takes 4.5 minutes and paid for itself every time: it found arms pushed to the wrong side of the body, feet that never left the floor, steps on every hip sway.

## 2026-12-27: a walk whose feet grip the floor, for a 3D character (same Neon High conversation: one critique, one code review; Claude Opus wrote the code)
- Setup: the character's old walk swung its legs by sine waves while the room moved past, so standing feet slid about 50 units per 100 walked. New: feet live on the room's floor, the phase of the walk runs on
  distance covered, IK to the feet, hips / chest / arms from hand-made curves, and a path follower that speeds up and brakes. Behind a switch, off by default. A public domain walk clip was put through the same
  code as a second set of curves and compared.
- Rounds (tokens as totals of the conversation): `critique`, Neon High, plan mode, 202 s, weekly 61.29 -> 60.71, 5-hour 91.28 -> 88.96. `review`, Neon High, 280 s, weekly 60.71 -> 59.37, 5-hour 88.96 -> 84.96.
  Claude (`claude_usage.py`, before the final test run, no subagents): 37 turns, 8.0M cache read, 299k cache write, 77k output, about 40 minutes.
- Critique: 10 points, all "must fix" again. It ran while Claude was building, so about half were in already; 5 changed the code (first step too long, quicker steps in corners, an old "legs don't cross" rule that
  dragged the standing foot, the ball of the foot, a landing spot that locks in).
- Code review: 8 points, 7 "must fix". All 8 were real and all 8 were taken: height left over from the last step, state kept after a teleport, a weight that stuck at its last value, a corner arc wider than the
  corner, a scripted sideways slide that would have been taken for walking. None had shown up in six measured walks at three frame rates, because those walks never teleported, slid or got cancelled that way.
- **The biggest jerk was neither side's guess.** Knees jumped 35 units in a frame. Claude's first fix (a soft limit on leg length) made it worse; printing the state at the worst frame showed the direction the knee
  bends to had lined up with the leg. Print the worst frame before writing the fix.
- **A merge without conflicts can still be wrong.** Another branch reset a timer that this one reads later in the same function: git was happy, and the walk would have run at half speed on one code path. Read both
  sides of every function two branches touched, and measure one number that would show it (here: motion time against real time, 3.98 of 4.0 s).
- The free clip lost to twenty lines of cosines: it was made for a broad mannequin, so on a slim character it walked with bent knees and wide arms. Worth 15 minutes to know.
