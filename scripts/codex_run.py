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
  blocks just fails. User and project exec-policy rules and the user's config.toml (MCP servers included) are not
  loaded, so nothing can run outside the sandbox. It never uses --dangerously-bypass-approvals-and-sandbox.
- Reads this round's tokens, model, effort and the ChatGPT plan's rate limits (5-hour and weekly, % used) from
  Codex's session file; for a continued conversation only the new part counts.
- Runs one Codex round at a time on this machine, across all Claude sessions: if another round is running, it
  waits for it (--lock-wait, default 1800 s; 0 = give up at once). --no-lock skips this, only for parallel rounds
  the user OKd, each in its own git worktree. The lock is an OS file lock (~/.cache/codex_run.lock, or
  $CODEX_LOCK_FILE), separate from agy_run.py's, freed by the OS when a run ends or dies.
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
import signal
import subprocess
import sys
import time
from pathlib import Path

SANDBOX = {"plan": "read-only", "edit": "workspace-write"}
TOKEN_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")


class RoundLock:
    """Only one Codex round at a time on this machine, across every Claude session (they don't see each other).

    An OS file lock (flock on Linux, msvcrt on Windows) on byte 0 of the lock file: the OS frees it when the holding
    process ends, even after a crash or kill, so there is never a stale lock to clean up. The holder writes who it
    is (pid, project, label, model, start time) after byte 0, so a waiting run can say what it is waiting for."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.fd: int | None = None

    @staticmethod
    def _try_lock(fd: int) -> bool:
        try:
            if os.name == "nt":
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def holder(self) -> str:
        try:
            with open(self.path, "rb") as f:
                f.seek(1)
                return f.read(500).decode("utf-8", "replace").strip() or "a run that hasn't said who it is yet"
        except OSError:
            return "unknown run"

    def acquire(self, wait_secs: int, who: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        deadline = time.monotonic() + wait_secs
        told = False
        while not self._try_lock(fd):
            if time.monotonic() >= deadline:
                os.close(fd)
                sys.exit(f"another Codex round is still running ({self.holder()}); gave up after {wait_secs}s. "
                         f"Run again later, or raise --lock-wait.")
            if not told:
                print(f"waiting for another Codex round to finish ({self.holder()}), up to {wait_secs}s ...",
                      file=sys.stderr, flush=True)
                told = True
            time.sleep(2)
        data = b"\n" + who.encode("utf-8")
        os.lseek(fd, 0, os.SEEK_SET)
        os.write(fd, data)
        os.ftruncate(fd, len(data))
        self.fd = fd

    def release(self) -> None:
        if self.fd is None:
            return
        try:
            os.ftruncate(self.fd, 1)  # forget who held it; the next holder writes itself in
        except OSError:
            pass
        os.close(self.fd)  # closing the file frees the OS lock
        self.fd = None


def lock_path() -> Path:
    return Path(os.environ.get("CODEX_LOCK_FILE") or Path.home() / ".cache" / "codex_run.lock")


def find_codex() -> str:
    if override := os.environ.get("CODEX_BIN"):  # e.g. a stand-in for testing
        return override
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


def session_lines(path: Path | None) -> list[str]:
    if not path:
        return []
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def total_tokens(lines: list[str]) -> dict[str, int]:
    """The conversation's running token totals as of the last token_count event in these lines."""
    totals: dict[str, int] = {}
    for line in lines:
        if '"token_count"' not in line:
            continue
        try:
            info = (json.loads(line).get("payload") or {}).get("info") or {}
        except Exception:
            continue
        tu = info.get("total_token_usage") or {}
        if tu:
            totals = {k: int(tu.get(k) or 0) for k in TOKEN_KEYS}
    return totals


def round_info(lines: list[str]) -> tuple[dict[str, float], str, str]:
    """From this round's session lines only: rate limits ({'5h': % used, 'weekly': % used}), model and effort."""
    limits: dict[str, float] = {}
    model = effort = ""
    for line in lines:
        if '"rate_limits"' not in line and '"turn_context"' not in line:
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        payload = ev.get("payload") or {}
        if ev.get("type") == "turn_context":
            model = payload.get("model") or ""
            effort = payload.get("effort") or payload.get("reasoning_effort") or ""
        for key in ("primary", "secondary"):
            w = (payload.get("rate_limits") or {}).get(key) or {}
            if "used_percent" not in w:
                continue
            mins = w.get("window_minutes") or 0
            name = "5h" if mins == 300 else "weekly" if mins == 10080 else f"{mins}m"
            limits[name] = float(w["used_percent"])
    return limits, model, effort


def fmt(q: dict[str, float], key: str) -> str:
    return f"{q[key]:.1f}" if key in q else "?"


def kill_tree(proc: subprocess.Popen) -> None:
    """Stop codex and everything it started (on Windows, codex.cmd -> node -> codex)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=30)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        proc.kill()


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
    p.add_argument("--lock-wait", type=int, default=1800,
                   help="seconds to wait if another Codex round is running (default 1800; 0 = give up at once)")
    p.add_argument("--no-lock", action="store_true",
                   help="don't wait for other Codex rounds: only for parallel rounds the user OKd, each in its own worktree")
    a = p.parse_args()
    if a.lock_wait < 0:
        p.error("--lock-wait must be 0 or more seconds")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.label):
        p.error(f"invalid label {a.label!r}: use only letters, digits, '.', '_' or '-'")
    try:
        timeout_secs = parse_timeout(a.timeout)
    except ValueError as exc:
        p.error(str(exc))
    if a.conversation and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", a.conversation):
        p.error(f"invalid --conversation {a.conversation!r}: expected an id like 01a282b5-4796-...")
    if a.add_dir and a.mode != "edit":
        p.error("--add-dir only makes sense with --mode edit")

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

    # Workspace options go before `resume` (its own help doesn't list them), so a resumed round works in this
    # project with these folders, not wherever the conversation started.
    ws = ["-C", str(Path.cwd())]
    for d in a.add_dir:
        ws += ["--add-dir", d]
    # `codex exec resume` has no --sandbox flag, so the sandbox goes in as a config key on both paths.
    # approval_policy "never": exec can't ask a human anyway; anything outside the sandbox just fails.
    # --ignore-rules / --ignore-user-config: no exec-policy "allow" rule or MCP server can act outside the sandbox.
    opts = ["--json", "-o", str(last_msg), "--ignore-rules", "--ignore-user-config",
            "-c", f'sandbox_mode="{SANDBOX[a.mode]}"', "-c", 'approval_policy="never"']
    if a.model:
        opts += ["-m", a.model]
    if a.effort:
        opts += ["-c", f'model_reasoning_effort="{a.effort}"']
    for img in a.image:
        opts += ["-i", img]
    if a.conversation:
        args = [codex, "exec", *ws, "resume", *opts, a.conversation, "-"]
    else:
        args = [codex, "exec", *ws, *opts, "-"]

    lock = RoundLock(lock_path())
    if not a.no_lock:
        lock.acquire(a.lock_wait, f"pid {os.getpid()}, {project} · {a.label}, {a.model or 'default model'}, "
                                  f"started {dt.datetime.now().isoformat(timespec='seconds')}")
    try:
        before = session_lines(session_file(a.conversation))
        t0 = time.time()
        popen_kw: dict = {"start_new_session": True} if os.name != "nt" else {
            "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}  # type: ignore[attr-defined]
        proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **popen_kw)
        try:
            out_b, err_b = proc.communicate(input=prompt.encode("utf-8"), timeout=timeout_secs)
        except subprocess.TimeoutExpired:
            kill_tree(proc)
            try:
                proc.communicate(timeout=30)
            except Exception:
                pass
            sys.exit(f"codex timed out after {timeout_secs}s (stopped it and its child processes)")
        secs = round(time.time() - t0)
    finally:
        lock.release()

    raw = out_b.decode("utf-8", "replace")
    (log_dir / f"{a.label}.last.jsonl").write_text(raw, encoding="utf-8")
    err = err_b.decode("utf-8", "replace")
    err_path = log_dir / f"{a.label}.err"
    if err.strip():
        err_path.write_text(err, encoding="utf-8")
    elif err_path.exists():
        err_path.unlink()

    thread, usage, completed = a.conversation, {}, False
    failures: list[str] = []  # turn.failed: the round really failed
    warnings: list[str] = []  # error events: may be retries that later recovered
    commands: list[str] = []
    files: list[str] = []
    failed_files: list[str] = []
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
            completed = True
            usage = ev.get("usage") or usage
        elif t == "turn.failed":
            failures.append(json.dumps(ev.get("error") or ev))
        elif t == "error":
            warnings.append(str(ev.get("message") or json.dumps(ev)))
        elif t == "item.completed":
            item = ev.get("item") or {}
            kind = item.get("type") or item.get("item_type")
            if kind == "agent_message":
                reply_parts.append(item.get("text", ""))
            elif kind == "command_execution":
                commands.append(f"{item.get('command')} -> exit {item.get('exit_code')}")
            elif kind == "file_change":
                changes = [f"{c.get('kind')} {c.get('path')}" for c in item.get("changes") or []]
                (files if item.get("status", "completed") == "completed" else failed_files).extend(changes)
            elif kind == "error":
                warnings.append(str(item.get("message")))
    reply = last_msg.read_text(encoding="utf-8") if last_msg.is_file() else "\n\n".join(reply_parts)
    ok = proc.returncode == 0 and completed and not failures
    status = "SUCCESS" if ok else f"FAILED (exit {proc.returncode}{'' if completed else ', no completed turn'})"

    after = session_lines(session_file(thread))
    # A resumed session file only grows; if it didn't start with the old lines, count it all as new.
    new_lines = after[len(before):] if after[:len(before)] == before else after
    rl, used_model, used_effort = round_info(new_lines)
    t_after, t_before = total_tokens(after), total_tokens(before)
    if t_after:
        tok = {k: t_after.get(k, 0) - t_before.get(k, 0) for k in TOKEN_KEYS}
    else:  # no session file: fall back to the event stream (cumulative on a continued conversation)
        tok = {k: usage.get(k) for k in TOKEN_KEYS}
    model = a.model or used_model or "default model"
    effort = a.effort or used_effort or "default effort"
    limits = f"5h {fmt(rl, '5h')}%, weekly {fmt(rl, 'weekly')}%"
    tin, tcache, tout, treason = (tok[k] for k in TOKEN_KEYS)

    with open(log_dir / f"{a.label}.md", "a", encoding="utf-8") as f:
        f.write(f"\n\n---\n## Claude -> Codex ({model}, {effort}, {a.mode})\n\n{prompt}\n\n")
        f.write(f"## Codex reply (status {status}, {secs}s, conversation {thread}, this round's tokens in {tin} "
                f"(cached {tcache}) out {tout} reasoning {treason}, plan limits used {limits})\n\n{reply}\n")
        if commands:
            f.write("\n_Commands run:_\n" + "".join(f"- `{c}`\n" for c in commands))
        if files:
            f.write("\n_Files changed:_\n" + "".join(f"- {c}\n" for c in files))
        if failed_files:
            f.write("\n_File changes that failed:_\n" + "".join(f"- {c}\n" for c in failed_files))
        if failures:
            f.write(f"\n_Turn failed: {'; '.join(failures)}_\n")
        if warnings:
            f.write(f"\n_Warnings: {'; '.join(warnings)}_\n")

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
    if failed_files:
        print("FILE CHANGES THAT FAILED: " + ", ".join(failed_files))
    if failures:
        print("TURN FAILED: " + "; ".join(failures))
    if warnings and not ok:
        print("warnings: " + "; ".join(warnings))
    if not ok and not reply.strip() and err.strip():
        print("codex stderr (last lines):\n" + "\n".join(err.strip().splitlines()[-5:]))
    print(reply)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
