#!/usr/bin/env python3
"""Sum the token use of one Claude Code session from its transcript (stdlib only).

Claude Code keeps a transcript per session in ~/.claude/projects/<folder>/<session-id>.jsonl, and each
assistant turn there carries a "usage" record. This adds them up, so a step's Claude cost can be compared
with its Gemini cost (agy_run.py's usage.csv).

    python3 claude_usage.py                  # newest transcript under ~/.claude/projects
    python3 claude_usage.py <file.jsonl>     # a given session
    python3 claude_usage.py --since 2026-12-17T10:00   # only turns from that time on (local time)

Context per turn = input + cache write + cache read tokens: the whole conversation re-sent that turn.
A long session pays its full context on every turn, which is why a fresh session per step is cheaper.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path


def newest_transcript() -> Path:
    files = sorted(Path.home().joinpath(".claude", "projects").glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime)
    if not files:
        sys.exit("no transcripts found under ~/.claude/projects")
    return files[-1]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("transcript", nargs="?", help="session .jsonl (default: the newest one)")
    p.add_argument("--since", help="only count turns at or after this local time, e.g. 2026-12-17T10:00")
    a = p.parse_args()
    path = Path(a.transcript) if a.transcript else newest_transcript()
    since = dt.datetime.fromisoformat(a.since).astimezone() if a.since else None

    turns: dict[str, dict] = {}  # message id -> usage (one turn can span several lines)
    models: set[str] = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except Exception:
            continue
        msg = rec.get("message") if isinstance(rec, dict) else None
        if not isinstance(msg, dict) or msg.get("role") != "assistant" or not msg.get("usage"):
            continue
        if since and rec.get("timestamp"):
            when = dt.datetime.fromisoformat(rec["timestamp"].replace("Z", "+00:00"))
            if when < since:
                continue
        turns[msg.get("id") or str(len(turns))] = msg["usage"]
        if msg.get("model"):
            models.add(msg["model"])

    if not turns:
        sys.exit(f"no assistant turns with usage in {path}")
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    tot = {k: sum(int(u.get(k) or 0) for u in turns.values()) for k in keys}
    ctx = [sum(int(u.get(k) or 0) for k in keys[:3]) for u in turns.values()]
    print(f"session: {path.name}  model(s): {', '.join(sorted(models)) or '?'}")
    print(f"turns: {len(turns)} | input {tot['input_tokens']:,} | cache write {tot['cache_creation_input_tokens']:,} "
          f"| cache read {tot['cache_read_input_tokens']:,} | output {tot['output_tokens']:,}")
    print(f"context per turn: first {ctx[0]:,}, last {ctx[-1]:,}, max {max(ctx):,}, mean {sum(ctx) // len(ctx):,}")


if __name__ == "__main__":
    main()
