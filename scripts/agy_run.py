#!/usr/bin/env python3
"""Run one Gemini round through agy (Google Antigravity CLI) and keep a record of it.

Works on Windows and Linux (tested with agy 1.5.32), stdlib only. Run it from the project folder:

    python ~/.claude/agy/agy_run.py <label> --model gemini-4-hydrogen-medium --mode plan --prompt notes/agy/prompts/x.md
    python ~/.claude/agy/agy_run.py <label> ... --conversation <id>      # continue the same conversation
    python ~/.claude/agy/agy_run.py <label> ... --mode accept-edits --pytest   # let it edit files and run pytest

What it does:
- Prefixes the prompt with a label line "[<project> · <label>]" (unless the prompt already starts with "["),
  so the conversation is easy to find in `agy --hub` (http://localhost:4400).
- Appends a footer telling the agent that shell commands are denied (except pytest with --pytest),
  because a denied command silently ends the agent's turn.
- With --pytest, uses a regex permission rule to limit which command runs to "<venv python> -m pytest <plain args>".
  Because pytest executes project code (tests, conftest.py), this is not a sandbox; use it only on projects you trust,
  with a clean git tree.
- Reads the Gemini quota (weekly / 5-hour, with decimals) before and after the round.
- Appends prompt + reply to <log-dir>/<label>.md, a row to <log-dir>/usage.csv, and saves the raw JSON.
- Prints the conversation id, time, tokens, quota change and the reply.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

PYTEST_RULE = (
    r"command(regex:^(\.[/\\])?\.venv[/\\](Scripts|bin)[/\\]python(3)?(\.exe)? -m pytest( [-A-Za-z0-9_./:=\\]+)*$)"
)
FOOTER = (
    "\n\n---\nRules for this run: shell commands are denied{extra}. A denied command ends your turn with no "
    "output, so do not try any. Read files by their path; the files you need are named above."
)


def find_agy() -> str:
    if override := os.environ.get("AGY_BIN"):  # e.g. a stand-in for testing the experiment harness
        return override
    candidates = []
    if local := os.environ.get("LOCALAPPDATA"):
        candidates.append(Path(local) / "agy" / "bin" / "agy.exe")
    candidates.append(Path.home() / ".local" / "bin" / "agy")
    for c in candidates:
        if c.is_file():
            return str(c)
    found = shutil.which("agy")
    if found:
        return found
    sys.exit("agy not found (looked in %LOCALAPPDATA%\\agy\\bin, ~/.local/bin and PATH)")


def quota(agy: str, reads: int = 3) -> dict[str, float]:
    """Remaining fraction per bucket id, e.g. {'gemini-weekly': 0.85, 'gemini-5h': 0.93, '3p-weekly': ...}.

    `agy usage` now and then returns a stale, older snapshot of all buckets (about 1 read in 8 on agy 1.5.32).
    So read `reads` times and keep the newest snapshot: the one with the latest Gemini 5h reset_time and, within
    the same window, the least 5h quota left (the 5h pool never refills before its reset). Buckets are not mixed
    across reads, because the weekly pool does recover slowly and its stale value can be lower or higher."""
    snaps: list[tuple[tuple[str, float], dict[str, float]]] = []
    for _ in range(max(1, reads)):
        try:
            proc = subprocess.run([agy, "usage", "--json"], capture_output=True, timeout=60)
            if proc.returncode != 0:
                raise RuntimeError(f"exit {proc.returncode}")
            data = json.loads(proc.stdout.decode("utf-8", "replace"))
            buckets = [b for g in data["command"]["data"]["groups"] for b in g["buckets"]]
            snap = {b["id"]: float(b["remaining_fraction"]) for b in buckets}
            five = next((b for b in buckets if b["id"] == "gemini-5h"), {})
            key = (str(five.get("reset_time") or "9999"), -float(five.get("remaining_fraction", 0)))  # none = untouched full pool
            snaps.append((key, snap))
        except Exception as exc:
            print(f"warning: could not read agy quota ({exc})", file=sys.stderr)
    return max(snaps, key=lambda s: s[0])[1] if snaps else {}


def parse_timeout(raw: str) -> int:
    s = raw.strip().removesuffix("s")
    if not s.isdigit() or int(s) <= 0:
        raise ValueError(f"invalid --timeout {raw!r}; expected positive seconds like '900s' or '900'")
    return int(s)


def pct(q: dict[str, float], key: str) -> str:
    return f"{q[key] * 100:.2f}" if key in q else "?"


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("label", help="short name for this exchange; also the transcript file name")
    p.add_argument("--model", required=True, help="e.g. gemini-4-hydrogen-medium, gemini-4-carbon-high")
    p.add_argument("--mode", required=True, choices=["plan", "accept-edits"])
    p.add_argument("--prompt", required=True, help="prompt file (UTF-8)")
    p.add_argument("--conversation", default="", help="continue this agy conversation id")
    p.add_argument("--pytest", action="store_true", help="allow the venv's pytest, nothing else")
    p.add_argument("--log-dir", default="notes/agy", help="where transcripts go (default notes/agy)")
    p.add_argument("--timeout", default="900s", help="agy --print-timeout (default 900s)")
    p.add_argument("--add-dir", action="append", default=[], help="extra folder for agy (repeatable)")
    p.add_argument("--no-label", action="store_true", help="don't add the label line")
    p.add_argument("--no-footer", action="store_true", help="don't add the shell-commands footer")
    a = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.label):
        p.error(f"invalid label {a.label!r}: use only letters, digits, '.', '_' or '-'")
    try:
        timeout_secs = parse_timeout(a.timeout)
    except ValueError as exc:
        p.error(str(exc))

    prompt_path = Path(a.prompt)
    if not prompt_path.is_file():
        sys.exit(f"prompt file not found: {a.prompt}")

    agy = find_agy()
    project = Path.cwd().name
    prompt = prompt_path.read_text(encoding="utf-8-sig")
    if not a.no_label and not prompt.lstrip().startswith("["):
        prompt = f"[{project} · {a.label}]\n\n{prompt}"
    if not a.no_footer:
        prompt += FOOTER.format(extra=" except the project's pytest (`.venv` python -m pytest ...)" if a.pytest else "")

    args = [agy, "--model", a.model, "--mode", a.mode, "--output-format", "json", "--print-timeout", f"{timeout_secs}s"]
    if a.conversation:
        args += ["--conversation", a.conversation]
    for d in a.add_dir:
        args += ["--add-dir", d]
    if a.pytest:
        args += ["--settings", json.dumps({"permissions": {"allow": [PYTEST_RULE]}})]

    log_dir = Path(a.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    q0 = quota(agy)
    t0 = time.time()
    try:
        proc = subprocess.run(
            args,
            input=prompt.encode("utf-8"),
            capture_output=True,
            timeout=timeout_secs + 60,
        )
    except subprocess.TimeoutExpired:
        sys.exit(f"agy timed out after {timeout_secs + 60}s")
    secs = round(time.time() - t0)
    q1 = quota(agy)

    raw = proc.stdout.decode("utf-8", "replace")
    (log_dir / f"{a.label}.last.json").write_text(raw, encoding="utf-8")
    err = proc.stderr.decode("utf-8", "replace")
    err_path = log_dir / f"{a.label}.err"
    if err.strip():
        err_path.write_text(err, encoding="utf-8")
    elif err_path.exists():
        err_path.unlink()
    try:
        j = json.loads(raw)
    except Exception:
        j = {"status": f"NO JSON (exit {proc.returncode})", "response": err or raw}

    u = j.get("usage", {}) or {}
    conv = j.get("conversation_id", "")
    denied = j.get("denied_actions") or []
    wk = f"{pct(q0, 'gemini-weekly')} -> {pct(q1, 'gemini-weekly')}"
    fh = f"{pct(q0, 'gemini-5h')} -> {pct(q1, 'gemini-5h')}"

    with open(log_dir / f"{a.label}.md", "a", encoding="utf-8") as f:
        f.write(f"\n\n---\n## Claude -> Gemini ({a.model}, {a.mode}{', pytest' if a.pytest else ''})\n\n{prompt}\n\n")
        f.write(
            f"## Gemini reply (status {j.get('status')}, {secs}s, conversation {conv}, tokens in "
            f"{u.get('input_tokens')} out {u.get('output_tokens')} thinking {u.get('thinking_tokens')}, "
            f"Gemini quota left weekly {wk}, 5h {fh})\n\n{j.get('response', '')}\n"
        )
        if denied:
            f.write(f"\n_Denied actions: {json.dumps(denied)}_\n")

    usage_csv = log_dir / "usage.csv"
    new = not usage_csv.exists()
    with open(usage_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "label", "model", "mode", "pytest", "secs", "status", "conversation",
                        "tokens_in", "tokens_out", "thinking", "cache_read",
                        "weekly_left_before", "weekly_left_after", "5h_left_before", "5h_left_after"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), a.label, a.model, a.mode, int(a.pytest), secs,
                    j.get("status"), conv, u.get("input_tokens"), u.get("output_tokens"), u.get("thinking_tokens"),
                    u.get("cache_read_tokens"), pct(q0, "gemini-weekly"), pct(q1, "gemini-weekly"),
                    pct(q0, "gemini-5h"), pct(q1, "gemini-5h")])

    print(f"conversation: {conv} | status: {j.get('status')} | {secs}s | tokens in {u.get('input_tokens')} "
          f"out {u.get('output_tokens')} thinking {u.get('thinking_tokens')} | Gemini left weekly {wk}, 5h {fh}")
    if denied:
        print(f"DENIED ACTIONS (the turn may have ended early): {json.dumps(denied)}")
    print(j.get("response", ""))
    sys.exit(0 if proc.returncode == 0 and j.get("status") == "SUCCESS" else 1)


if __name__ == "__main__":
    main()
