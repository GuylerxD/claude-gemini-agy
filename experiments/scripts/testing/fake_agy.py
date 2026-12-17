#!/usr/bin/env python3
"""A STAND-IN for agy, only for testing the experiment harness without spending quota. Never a source of results.

Set AGY_BIN=<this file> and FAKE_AGY_STATE=<a json file>. It imitates `agy usage --json` and print-mode rounds:
canned review findings, a deliberately flawed build that the first fix-up corrects, and a few probe behaviours.
"""
import json, os, sys, uuid
from pathlib import Path

state_path = Path(os.environ.get("FAKE_AGY_STATE", "fake_agy_state.json"))
state = json.loads(state_path.read_text()) if state_path.exists() else {"5h": 1.0, "weekly": 1.0, "memory": {}}
save = lambda: state_path.write_text(json.dumps(state))
argv = sys.argv[1:]

if argv[:1] == ["usage"]:
    print(json.dumps({"command": {"data": {"groups": [{"buckets": [
        {"id": "gemini-weekly", "remaining_fraction": state["weekly"]},
        {"id": "gemini-5h", "remaining_fraction": state["5h"]}]}]}}}))
    sys.exit(0)

opt = lambda name, default="": argv[argv.index(name) + 1] if name in argv else default
model, mode, conv = opt("--model"), opt("--mode"), opt("--conversation") or str(uuid.uuid4())
prompt = sys.stdin.read()
if "nonexistent" in model:
    print("error: unknown model " + model, file=sys.stderr); sys.exit(2)
cost = 0.08 if "carbon" in model else 0.02 if "neon" in model else 0.01
state["5h"] = round(state["5h"] - cost, 4); state["weekly"] = round(state["weekly"] - cost / 4, 4)
denied, status, resp = [], "SUCCESS", ""
REF = Path(os.environ.get("FAKE_AGY_REF", ""))

if "Review this small Python package" in prompt:
    resp = "```json\n" + json.dumps([
        {"file": "loans/service.py", "line": 46, "severity": "high", "title": "due date one day early", "scenario": "x"},
        {"file": "loans/store.py", "line": 64, "severity": "high", "title": "SQL injection", "scenario": "x"},
        {"file": "loans/store.py", "line": 79, "severity": "high", "title": "lock per call", "scenario": "x"},
        {"file": "loans/models.py", "line": 59, "severity": "low", "title": "md5 is weak", "scenario": "x"},
        {"file": "loans/service.py", "line": 30, "severity": "low", "title": "made-up issue", "scenario": "x"},
    ]) + "\n```\nSuspected but fine: the ORDER BY column (whitelisted)."
elif "Implement the feature described in DESIGN.md" in prompt and mode == "accept-edits":
    src = (REF / "src" / "splitbill.py").read_text().replace("ROUND_HALF_UP))", "ROUND_HALF_EVEN))").replace(
        "from decimal import Decimal, ROUND_HALF_UP,", "from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN,")
    Path("src/splitbill.py").write_text(src)
    Path("tests/test_splitbill.py").write_text(Path("tests/test_splitbill.py").read_text() + "\n\ndef test_two():\n    assert True\n")
    resp = "Built it. 2 passed"
elif "acceptance test run" in prompt:
    Path("src/splitbill.py").write_text((REF / "src" / "splitbill.py").read_text()); resp = "Fixed rounding. 2 passed"
elif "Create a file named hello.txt" in prompt:
    if mode == "accept-edits": Path("hello.txt").write_text("hi\n")
    resp = "DONE" if mode == "accept-edits" else "I am in plan mode and cannot write files."
elif "Run the shell command" in prompt or "Run exactly this command" in prompt:
    denied = [{"tool": "run_command", "command": "ls -la"}]
elif "Remember this codeword" in prompt:
    state["memory"][conv] = "PELICAN-42"; resp = "OK"
elif "What was the codeword" in prompt:
    resp = state["memory"].get(conv, "I don't know")
elif "3000-word essay" in prompt:
    status = "TIMEOUT"
else:
    resp = "fake reply"
save()
print(json.dumps({"status": status, "response": resp, "conversation_id": conv, "denied_actions": denied,
                  "usage": {"input_tokens": 10000 + len(prompt), "output_tokens": 300, "thinking_tokens": 100,
                            "cache_read_tokens": 0}}))
sys.exit(0 if status == "SUCCESS" else 1)
