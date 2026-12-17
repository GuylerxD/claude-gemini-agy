#!/usr/bin/env python3
"""Run one GPT round through the Codex CLI (OpenAI) and keep a record of it.

The Codex counterpart of agy_run.py. Stdlib only, Linux and Windows. Run it from the project folder:

    python ~/.claude/codex/codex_run.py <label> --mode plan --prompt notes/codex/prompts/x.md
    python ~/.claude/codex/codex_run.py <label> ... --conversation <id>     # continue the same conversation
    python ~/.claude/codex/codex_run.py <label> ... --mode edit             # let it edit files and run commands

What it does:
- Prefixes the prompt with a label line "[<project> · <label>]" (unless the prompt already starts with "[").
- --mode plan runs Codex in its read-only sandbox; --mode edit in its workspace-write sandbox (it can edit files in
  the project and run commands there, with no network). Approvals are off ("never"), so anything the sandbox
  blocks just fails. It never uses --dangerously-bypass-approvals-and-sandbox.
- Reads the ChatGPT plan's rate limits (5-hour and weekly, % used) that Codex records in its session file.
- Appends prompt + reply to <log-dir>/<label>.md, a row to <log-dir>/usage.csv, and saves the raw JSONL events.
- Prints the conversation id, time, tokens, limits and the reply.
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

SANDBOX = {"plan": "read-only", "edit": "workspace-write"}


def find_codex() -> str:
    candidates = [Path.home() / ".local" / "bin" / "codex"]
    if appdata := os.environ.get("APPDATA"):
        candidates.append(Path(appdata) / "npm" / "codex.cmd")
    for c in candidates:
        if c.is_file():
            return str(c)
    found = shutil.which("codex")
    if found:
        return found
    sys.exit("codex not found (looked in ~/.local/bin, %APPDATA%\\npm and PATH)")


def parse_timeout(raw: str) -> int:
    s = raw.strip().removesuffix("s")
    if not s.isdigit() or int(s) <= 0:
        raise ValueError(f"invalid --timeout {raw!r}; expected positive seconds like '900s' or '900'")
    return int(s)


def session_file(thread_id: str) -> Path | None:
    """Codex keeps each conversation in $CODEX_HOME/sessions/YYYY/MM/DD/rollout-...-<id>.jsonl."""
    if not thread_id:
        return None
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    hits = sorted((home / "sessions").rglob(f"rollout-*{thread_id}.jsonl"), key=lambda p: p.stat().st_mtime)
    return hits[-1] if hits else None


def session_info(thread_id: str) -> tuple[dict[str, float], str, str]:
    """From the session file: the last rate-limit reading ({'5h': % used, 'weekly': % used}), the model and effort."""
    path = session_file(thread_id)
    limits: dict[str, float] = {}
    model = effort = ""
    if not path:
        return limits, model, effort
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"rate_limits"' not in line and '"turn_context"' not in line:
                continue
            ev = json.loads(line)
            payload = ev.get("payload") or {}
            if ev.get("type") == "turn_context":
                model = payload.get("model") or model
                effort = payload.get("effort") or payload.get("reasoning_effort") or effort
            for key in ("primary", "secondary"):
                w = (payload.get("rate_limits") or {}).get(key) or {}
                if "used_percent" not in w:
                    continue
                mins = w.get("window_minutes") or 0
                name = "5h" if mins == 300 else "weekly" if mins == 10080 else f"{mins}m"
                limits[name] = float(w["used_percent"])
    except Exception as exc:
        print(f"warning: could not read the Codex session file ({exc})", file=sys.stderr)
    return limits, model, effort


def fmt(q: dict[str, float], key: str) -> str:
    return f"{q[key]:.1f}" if key in q else "?"


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("label", help="short name for this exchange; also the transcript file name")
    p.add_argument("--mode", required=True, choices=list(SANDBOX), help="plan = read-only, edit = workspace-write")
    p.add_argument("--prompt", required=True, help="prompt file (UTF-8)")
    p.add_argument("--model", default="", help="model id, e.g. gpt-6.3-astra (default: Codex's own default)")
    p.add_argument("--effort", default="", choices=["", "low", "medium", "high", "xhigh", "max", "ultra"],
                   help="reasoning effort (default: the model's own, low for gpt-6.3-astra)")
    p.add_argument("--conversation", default="", help="continue this Codex conversation (thread) id")
    p.add_argument("--image", action="append", default=[], help="attach an image to the prompt (repeatable)")
    p.add_argument("--log-dir", default="notes/codex", help="where transcripts go (default notes/codex)")
    p.add_argument("--timeout", default="900s", help="kill the run after this long (default 900s)")
    p.add_argument("--add-dir", action="append", default=[], help="extra writable folder in edit mode (repeatable)")
    p.add_argument("--no-label", action="store_true", help="don't add the label line")
    a = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.label):
        p.error(f"invalid label {a.label!r}: use only letters, digits, '.', '_' or '-'")
    try:
        timeout_secs = parse_timeout(a.timeout)
    except ValueError as exc:
        p.error(str(exc))
    if a.conversation and not re.fullmatch(r"[A-Za-z0-9-]+", a.conversation):
        p.error(f"invalid --conversation {a.conversation!r}")

    prompt_path = Path(a.prompt)
    if not prompt_path.is_file():
        sys.exit(f"prompt file not found: {a.prompt}")

    codex = find_codex()
    project = Path.cwd().name
    prompt = prompt_path.read_text(encoding="utf-8-sig")
    if not a.no_label and not prompt.lstrip().startswith("["):
        prompt = f"[{project} · {a.label}]\n\n{prompt}"

    log_dir = Path(a.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    last_msg = log_dir / f"{a.label}.last.txt"
    if last_msg.exists():
        last_msg.unlink()

    # `codex exec resume` has no --sandbox flag, so the sandbox goes in as a config key on both paths.
    # approval_policy "never": exec can't ask a human anyway; anything outside the sandbox just fails.
    opts = ["--json", "-o", str(last_msg), "-c", f'sandbox_mode="{SANDBOX[a.mode]}"',
            "-c", 'approval_policy="never"']
    if a.model:
        opts += ["-m", a.model]
    if a.effort:
        opts += ["-c", f'model_reasoning_effort="{a.effort}"']
    for img in a.image:
        opts += ["-i", img]
    if a.conversation:
        args = [codex, "exec", "resume", *opts, a.conversation, "-"]
    else:
        args = [codex, "exec", *opts, "-C", str(Path.cwd())]
        for d in a.add_dir:
            args += ["--add-dir", d]
        args += ["-"]

    t0 = time.time()
    try:
        proc = subprocess.run(args, input=prompt.encode("utf-8"), capture_output=True, timeout=timeout_secs)
    except subprocess.TimeoutExpired:
        sys.exit(f"codex timed out after {timeout_secs}s")
    secs = round(time.time() - t0)

    raw = proc.stdout.decode("utf-8", "replace")
    (log_dir / f"{a.label}.last.jsonl").write_text(raw, encoding="utf-8")
    err = proc.stderr.decode("utf-8", "replace")
    err_path = log_dir / f"{a.label}.err"
    if err.strip():
        err_path.write_text(err, encoding="utf-8")
    elif err_path.exists():
        err_path.unlink()

    thread, usage, errors, commands, files = a.conversation, {}, [], [], []
    reply_parts: list[str] = []
    for line in raw.splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        t = ev.get("type", "")
        if t == "thread.started":
            thread = ev.get("thread_id", thread)
        elif t == "turn.completed":
            usage = ev.get("usage") or usage
        elif t in ("turn.failed", "error"):
            errors.append(json.dumps(ev.get("error") or ev.get("message") or ev))
        elif t == "item.completed":
            item = ev.get("item") or {}
            kind = item.get("type") or item.get("item_type")
            if kind == "agent_message":
                reply_parts.append(item.get("text", ""))
            elif kind == "command_execution":
                commands.append(f"{item.get('command')} -> exit {item.get('exit_code')}")
            elif kind == "file_change":
                files += [f"{c.get('kind')} {c.get('path')}" for c in item.get("changes") or []]
    reply = last_msg.read_text(encoding="utf-8") if last_msg.is_file() else "\n\n".join(reply_parts)
    ok = proc.returncode == 0 and not errors
    status = "SUCCESS" if ok else f"FAILED (exit {proc.returncode})"
    rl, used_model, used_effort = session_info(thread)
    model = a.model or used_model or "default model"
    effort = a.effort or used_effort or "default effort"
    limits = f"5h {fmt(rl, '5h')}%, weekly {fmt(rl, 'weekly')}%"
    tin, tcache, tout = usage.get("input_tokens"), usage.get("cached_input_tokens"), usage.get("output_tokens")
    treason = usage.get("reasoning_output_tokens")

    with open(log_dir / f"{a.label}.md", "a", encoding="utf-8") as f:
        f.write(f"\n\n---\n## Claude -> Codex ({model}, {effort}, "
                f"{a.mode})\n\n{prompt}\n\n")
        f.write(f"## Codex reply (status {status}, {secs}s, conversation {thread}, tokens in {tin} (cached {tcache}) "
                f"out {tout} reasoning {treason}, plan limits used {limits})\n\n{reply}\n")
        if commands:
            f.write("\n_Commands run:_\n" + "".join(f"- `{c}`\n" for c in commands))
        if files:
            f.write("\n_Files changed:_\n" + "".join(f"- {c}\n" for c in files))
        if errors:
            f.write(f"\n_Errors: {'; '.join(errors)}_\n")

    usage_csv = log_dir / "usage.csv"
    new = not usage_csv.exists()
    with open(usage_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "label", "model", "effort", "mode", "secs", "status", "conversation",
                        "tokens_in", "cached_in", "tokens_out", "reasoning", "5h_used_pct", "weekly_used_pct"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), a.label, model, effort, a.mode, secs,
                    status, thread, tin, tcache, tout, treason, fmt(rl, "5h"), fmt(rl, "weekly")])

    print(f"conversation: {thread} | {model} {effort} | status: {status} | {secs}s | tokens in {tin} "
          f"(cached {tcache}) out {tout} reasoning {treason} | ChatGPT plan used: {limits}")
    if commands:
        print(f"commands run: {len(commands)} (see {log_dir / (a.label + '.md')})")
    if files:
        print("files changed: " + ", ".join(files))
    if errors:
        print("ERRORS: " + "; ".join(errors))
    if not ok and not reply.strip() and err.strip():
        print("codex stderr (last lines):\n" + "\n".join(err.strip().splitlines()[-5:]))
    print(reply)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
