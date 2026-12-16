[<project> · final audit · whole app]

You are reviewing a finished app as a fresh pair of eyes. <One or two sentences: what the app does, who uses it, where and how it runs (hardware, workers, background threads, network exposure, login or not).>

Stack: <languages, frameworks, database, background jobs>.

Read these files (all paths relative to the project root):
- <every source file, by path; skip large generated or style-only files>
- <deploy scripts and service files, if any>
- <README / plan files, for what the app is meant to do>

Your task: find **real defects that would show up in actual use**: wrong results, lost or corrupted data, crashes, races between request handlers and background work, broken flows on the target devices, deploy or rollback failures, security problems for this app's exposure.

Do NOT report:
- style;
- naming;
- "consider adding" ideas;
- features the plan lists as later;
- anything you can't tie to a concrete scenario.

Reply in exactly this format:

## Findings
Up to 15, most severe first. For each:
- **N. Title** — severity (high / medium / low), confidence (high / medium / low)
- Where: file:line (or function)
- Scenario: the concrete input or sequence that triggers it, and what goes wrong
- Fix: one or two sentences

## Architecture summary
At most 12 bullets that would let a new developer understand how the app fits together: modules, data flow, threads, where the state lives.

## What looks solid
At most 5 bullets.
