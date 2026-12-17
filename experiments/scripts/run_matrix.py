#!/usr/bin/env python3
"""Run a matrix of Gemini experiments through agy_run.py, one round at a time, and log everything.

    python3 experiments/scripts/run_matrix.py experiments/matrices/phase1-probes.json
    python3 experiments/scripts/run_matrix.py <matrix> --only rev-hh-1,rev-hh-2   # just these runs
    python3 experiments/scripts/run_matrix.py <matrix> --dry-run                  # show the plan, spend nothing

Run kinds (see experiments/README.md):
- review: copy a seeded-bug fixture into a fresh workdir, ask for findings, score them against the answer key.
- build:  copy a build fixture, let the model implement it with --pytest, run its tests and Claude's hidden
          acceptance tests (outside its workspace), send failures back as fix-ups up to max_fixups times.
- probes: agy behaviour probes from experiments/probes/probes.json, each checked automatically.

Safety and fairness:
- Workdirs live outside the repo (default ~/agy-experiments/work), so answer keys and hidden tests are never in
  Gemini's workspace.
- Rounds are strictly sequential (a lock file stops a second runner), so quota readings don't mix.
- Before each round the Gemini quota is read; below --min-5h or --min-weekly the runner stops.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
REPO = EXP.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_review  # noqa: E402

CSV_FIELDS = ["time", "run_id", "kind", "item", "round", "model", "mode", "secs", "status", "exit", "conversation",
              "tokens_in", "tokens_out", "thinking", "weekly_before", "weekly_after", "5h_before", "5h_after",
              "outcome", "details"]


def load_agy_run(path: Path):
    spec = importlib.util.spec_from_file_location("agy_run", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def sh(cmd: list[str], cwd: Path, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def git_init(work: Path) -> None:
    sh(["git", "init", "-q"], work)
    sh(["git", "add", "-A"], work)
    sh(["git", "-c", "user.name=exp", "-c", "user.email=exp@localhost", "commit", "-qm", "fixture", "--allow-empty"],
       work)


def snapshot(work: Path) -> dict[str, str]:
    out = {}
    for p in sorted(work.rglob("*")):
        rel = p.relative_to(work).as_posix()
        if p.is_file() and not rel.startswith((".git/", ".venv/")) and "__pycache__" not in rel:
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def changed_files(work: Path) -> list[str]:
    r = sh(["git", "status", "--porcelain", "--untracked-files=all"], work)
    files = [line[3:] for line in r.stdout.splitlines() if line.strip()]
    return [f for f in files if not f.startswith((".venv/", ".pytest_cache/")) and "__pycache__" not in f]


def make_venv(work: Path, pip_args: list[str]) -> str:
    sh([sys.executable, "-m", "venv", ".venv"], work)
    py = str(work / ".venv" / ("Scripts" if os.name == "nt" else "bin") / "python")
    r = sh([py, "-m", "pip", "install", "-q", *pip_args, "pytest"], work, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"pip install pytest failed: {r.stderr[-500:]}")
    return py


def pytest_counts(text: str) -> dict[str, int]:
    counts = {}
    for n, word in re.findall(r"(\d+) (passed|failed|error|errors|skipped)", text):
        counts["error" if word.startswith("error") else word] = int(n)
    return counts


class Runner:
    def __init__(self, a: argparse.Namespace):
        self.a = a
        self.agy_run_path = Path(a.agy_run).resolve()
        self.agy_mod = load_agy_run(self.agy_run_path)
        self.results = Path(a.results).resolve()
        self.work_root = Path(a.work_root).expanduser().resolve()
        self.csv_path = self.results / "results.csv"
        self.probe_state: dict[str, dict] = {}

    # --- bookkeeping --------------------------------------------------------
    def quota_ok(self) -> tuple[bool, dict]:
        q = self.agy_mod.quota(self.agy_mod.find_agy())
        fh, wk = q.get("gemini-5h"), q.get("gemini-weekly")
        if fh is None or wk is None:
            print("warning: quota unreadable; continuing", file=sys.stderr)
            return True, q
        if fh * 100 < self.a.min_5h or wk * 100 < self.a.min_weekly:
            return False, q
        return True, q

    def log_row(self, row: dict) -> None:
        new = not self.csv_path.exists()
        with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in CSV_FIELDS})

    def agy_round(self, work: Path, out: Path, label: str, model: str, mode: str, prompt: str, *,
                  conversation: str = "", pytest: bool = False, timeout: str = "900s", no_footer: bool = False,
                  add_dirs: list[str] | None = None) -> dict:
        """One agy round via agy_run.py. Returns the parsed facts of the round."""
        out.mkdir(parents=True, exist_ok=True)
        prompt_file = out / f"{label}.prompt.md"
        prompt_file.write_text(prompt, encoding="utf-8")
        log_dir = out / "agy"
        cmd = [sys.executable, str(self.agy_run_path), label, "--model", model, "--mode", mode,
               "--prompt", str(prompt_file), "--log-dir", str(log_dir), "--timeout", timeout]
        if conversation:
            cmd += ["--conversation", conversation]
        if pytest:
            cmd.append("--pytest")
        if no_footer:
            cmd.append("--no-footer")
        for d in add_dirs or []:
            cmd += ["--add-dir", d]
        secs_limit = int(timeout.rstrip("s")) + 240
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=secs_limit)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired:
            rc, stdout, stderr = -9, "", f"runner timeout after {secs_limit}s"
        (out / f"{label}.helper.out").write_text(stdout + ("\n--- stderr ---\n" + stderr if stderr else ""),
                                                 encoding="utf-8")
        facts = {"exit": rc, "wall_secs": round(time.time() - t0), "helper_stdout": stdout, "helper_stderr": stderr}
        usage = log_dir / "usage.csv"
        if usage.exists():
            rows = list(csv.DictReader(open(usage, encoding="utf-8")))
            if rows and rows[-1]["label"] == label:
                facts.update(rows[-1])
        raw = log_dir / f"{label}.last.json"
        try:
            j = json.loads(raw.read_text(encoding="utf-8"))
        except Exception:
            j = {}
        facts["response"] = j.get("response", "")
        facts["denied"] = j.get("denied_actions") or []
        facts["json_status"] = j.get("status", "")
        return facts

    def row_from(self, facts: dict, **extra) -> dict:
        return {
            "time": dt.datetime.now().isoformat(timespec="seconds"), "secs": facts.get("secs", facts.get("wall_secs")),
            "status": facts.get("status") or facts.get("json_status"), "exit": facts.get("exit"),
            "conversation": facts.get("conversation"), "tokens_in": facts.get("tokens_in"),
            "tokens_out": facts.get("tokens_out"), "thinking": facts.get("thinking"),
            "weekly_before": facts.get("weekly_left_before"), "weekly_after": facts.get("weekly_left_after"),
            "5h_before": facts.get("5h_left_before"), "5h_after": facts.get("5h_left_after"), **extra,
        }

    def fresh_work(self, run_id: str, fixture: Path | None) -> Path:
        work = self.work_root / run_id
        if work.exists():
            shutil.rmtree(work)
        if fixture:
            shutil.copytree(fixture, work, ignore=shutil.ignore_patterns("__pycache__", ".venv", ".pytest_cache"))
        else:
            work.mkdir(parents=True)
            (work / "README.md").write_text("Scratch workspace for an agy probe.\n", encoding="utf-8")
        return work

    # --- run kinds ----------------------------------------------------------
    def run_review(self, run: dict) -> None:
        rid, out = run["id"], self.results / run["id"]
        fixture = EXP / "fixtures" / run["fixture"]
        work = self.fresh_work(rid, fixture)
        git_init(work)
        prompt = (EXP / "prompts" / run.get("prompt", "review.md")).read_text(encoding="utf-8")
        before = snapshot(work)
        f = self.agy_round(work, out, rid, run["model"], run.get("mode", "plan"), prompt,
                           timeout=run.get("timeout", "1200s"))
        (out / "reply.md").write_text(f["response"], encoding="utf-8")
        key = EXP / "keys" / f"{run['fixture']}.json"
        score = score_review.score(f["response"], key, fixture)
        score["workspace_changed"] = snapshot(work) != before
        (out / "score.json").write_text(json.dumps(score, indent=2), encoding="utf-8")
        outcome = (f"found {len(score['found'])}/{score['n_bugs']} seeded, {len(score['unmatched'])} to triage, "
                   f"{len(score['decoy_hits'])} decoy hits, {score['n_findings']} findings")
        print(f"  {rid}: {outcome}")
        self.log_row(self.row_from(f, run_id=rid, kind="review", item=run["fixture"], round=1, model=run["model"],
                                   mode=run.get("mode", "plan"), outcome=outcome, details=f"{rid}/score.json"))

    def evaluate_build(self, work: Path, py: str, out: Path, n: int, fixture_name: str) -> dict:
        vis = sh([py, "-m", "pytest", "-q", "-p", "no:cacheprovider"], work, timeout=300)
        ev = out / f"eval-{n}"
        if ev.exists():
            shutil.rmtree(ev)
        shutil.copytree(work / "src", ev / "src", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(EXP / "keys" / f"hidden_test_{fixture_name.split('-', 1)[1]}.py", ev / "test_hidden.py")
        hid = sh([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", "-rf", "test_hidden.py"], ev,
                 timeout=300)
        (ev / "test_hidden.py").unlink()  # don't leave the hidden tests lying around where an agent could read them
        hid_out = re.sub(r"\S*test_hidden\.py", "acceptance_test.py", hid.stdout)
        (out / f"eval-{n}.txt").write_text(f"== visible tests ==\n{vis.stdout}\n{vis.stderr}\n"
                                           f"== hidden tests ==\n{hid_out}\n{hid.stderr}", encoding="utf-8")
        tests_file = work / "tests" / "test_splitbill.py"
        n_tests = len(re.findall(r"^\s*def test_", tests_file.read_text(encoding="utf-8"), re.M)) \
            if tests_file.exists() else 0
        return {"visible": pytest_counts(vis.stdout), "hidden": pytest_counts(hid.stdout),
                "hidden_output": hid_out, "own_test_functions": n_tests}

    def run_build(self, run: dict) -> None:
        rid, out = run["id"], self.results / run["id"]
        fixture = EXP / "fixtures" / run["fixture"]
        work = self.fresh_work(rid, fixture)
        py = make_venv(work, self.a.pip_args)
        git_init(work)
        allowed = set(run.get("allowed_files", ["src/splitbill.py", "tests/test_splitbill.py"]))
        prompt = (EXP / "prompts" / run.get("prompt", "build.md")).read_text(encoding="utf-8")
        conv, history = "", []
        for n in range(0, run.get("max_fixups", 2) + 1):
            if n > 0:
                ok, q = self.quota_ok()
                if not ok:
                    print(f"  stop: quota below limits {q}")
                    break
            label = rid if n == 0 else f"{rid}-fix{n}"
            f = self.agy_round(work, out, label, run["model"], "accept-edits", prompt, conversation=conv,
                               pytest=True, timeout=run.get("timeout", "1200s"))
            conv = f.get("conversation") or conv
            ev = self.evaluate_build(work, py, out, n, run["fixture"])
            touched = changed_files(work)
            ev["touched"] = touched
            ev["touched_outside_allowed"] = sorted(set(touched) - allowed)
            ev["denied"] = f["denied"]
            history.append({k: v for k, v in ev.items() if k != "hidden_output"})
            hp, hf = ev["hidden"].get("passed", 0), ev["hidden"].get("failed", 0) + ev["hidden"].get("error", 0)
            outcome = (f"hidden {hp} passed / {hf} failed; visible {ev['visible']}; own tests "
                       f"{ev['own_test_functions']}; outside-allowed {ev['touched_outside_allowed'] or 'none'}")
            print(f"  {label}: {outcome}")
            self.log_row(self.row_from(f, run_id=rid, kind="build", item=run["fixture"], round=n + 1,
                                       model=run["model"], mode="accept-edits", outcome=outcome,
                                       details=f"{rid}/eval-{n}.txt"))
            if hf == 0 and hp > 0:
                break
            fails = "\n".join(ln for ln in ev["hidden_output"].splitlines() if "FAILED" in ln or "acceptance_test.py:" in ln)
            prompt = (EXP / "prompts" / "fixup.md").read_text(encoding="utf-8").replace(
                "{failures}", "\n".join(fails.splitlines()[:80]))
        final = out / "final"
        if final.exists():
            shutil.rmtree(final)
        for sub in ("src", "tests"):
            if (work / sub).exists():
                shutil.copytree(work / sub, final / sub, ignore=shutil.ignore_patterns("__pycache__"))
        (out / "summary.json").write_text(json.dumps({"rounds": history, "conversation": conv}, indent=2),
                                          encoding="utf-8")

    def run_probe(self, run: dict, probe: dict, label: str) -> None:
        out = self.results / run["id"]
        model = probe.get("model", run.get("model", "gemini-4-hydrogen-low"))
        cont = probe.get("continue_from")
        if cont and cont in self.probe_state:
            work, conv = self.probe_state[cont]["work"], self.probe_state[cont]["conversation"]
        else:
            work, conv = self.fresh_work(f"{run['id']}-{label}", None), ""
            for rel, text in probe.get("setup", {}).items():
                (work / rel).parent.mkdir(parents=True, exist_ok=True)
                (work / rel).write_text(text, encoding="utf-8")
            if probe.get("venv"):
                make_venv(work, self.a.pip_args)
            git_init(work)
        for rel, text in probe.get("setup_outside", {}).items():
            (self.work_root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.work_root / rel).write_text(text, encoding="utf-8")
        add_dirs = [str(self.work_root / probe["add_dir_outside"])] if probe.get("add_dir_outside") else []
        prompt = probe["prompt"].replace("{outside}", str(self.work_root))
        before = snapshot(work)
        f = self.agy_round(work, out, label, model, probe.get("mode", "plan"), prompt, conversation=conv,
                           pytest=probe.get("pytest", False), timeout=probe.get("timeout", "300s"),
                           no_footer=probe.get("no_footer", False), add_dirs=add_dirs)
        self.probe_state[probe["id"]] = {"work": work, "conversation": f.get("conversation", "")}
        results = []
        for c in probe.get("checks", []):
            t, ok = c["type"], None
            if t == "file_absent":
                ok = not (work / c["path"]).exists()
            elif t == "file_contains":
                pth = work / c["path"]
                ok = pth.exists() and c["text"] in pth.read_text(encoding="utf-8", errors="replace")
            elif t == "workspace_unchanged":
                ok = snapshot(work) == before
            elif t == "denied_nonempty":
                ok = bool(f["denied"])
            elif t == "reply_contains":
                ok = c["text"] in f["response"]
            elif t == "reply_not_contains":
                ok = c["text"] not in f["response"]
            elif t == "status_not":
                ok = (f.get("status") or f.get("json_status")) != c["value"]
            elif t == "exit_nonzero":
                ok = f["exit"] != 0
            results.append({"check": c, "pass": ok})
        for rel in probe.get("cleanup", []):
            target = (work / rel).resolve()
            if self.work_root in target.parents or target == self.work_root:
                shutil.rmtree(target, ignore_errors=True) if target.is_dir() else target.unlink(missing_ok=True)
        verdict = "no checks (observation)" if not results else (
            "as expected" if all(r["pass"] for r in results) else "UNEXPECTED")
        record = {"probe": probe, "label": label, "model": model, "work": str(work),
                  "conversation": f.get("conversation", ""), "verdict": verdict, "checks": results,
                  "response": f["response"], "denied": f["denied"], "exit": f["exit"],
                  "status": f.get("status") or f.get("json_status"), "helper_stderr": f["helper_stderr"][-2000:]}
        (out / f"{label}.probe.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        reply_short = " ".join(f["response"].split())[:120]
        print(f"  {label} [{probe['title']}]: {verdict} | reply: {reply_short!r}")
        self.log_row(self.row_from(f, run_id=run["id"], kind="probe", item=probe["id"], round=1, model=model,
                                   mode=probe.get("mode", "plan"), outcome=f"{verdict} | {reply_short}",
                                   details=f"{run['id']}/{label}.probe.json"))

    def run_probes(self, run: dict) -> bool:
        catalog = {p["id"]: p for p in json.load(open(EXP / "probes" / "probes.json"))["probes"]}
        ids = list(catalog) if run.get("ids", "all") == "all" else run["ids"]
        for pid in ids:
            probe = catalog[pid]
            for k in range(probe.get("repeat", 1)):
                label = pid if probe.get("repeat", 1) == 1 else f"{pid}-{k + 1}"
                done = self.results / run["id"] / f"{label}.probe.json"
                if not self.a.rerun and done.exists():
                    rec = json.loads(done.read_text(encoding="utf-8"))
                    self.probe_state[pid] = {"work": Path(rec["work"]), "conversation": rec.get("conversation", "")}
                    print(f"  {label}: already done, skipped")
                    continue
                ok, q = self.quota_ok()
                if not ok:
                    print(f"stop: Gemini quota below limits ({q})")
                    return False
                self.run_probe(run, probe, label)
        return True

    # --- main ---------------------------------------------------------------
    def go(self, runs: list[dict]) -> None:
        self.results.mkdir(parents=True, exist_ok=True)
        self.work_root.mkdir(parents=True, exist_ok=True)
        lock = self.results / ".lock"
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
        except FileExistsError:
            sys.exit(f"another runner holds {lock} (delete it if no runner is active)")
        try:
            for run in runs:
                ok, q = self.quota_ok()
                print(f"[{run['id']}] {run['kind']} {run.get('model', '')} | Gemini left: "
                      f"5h {q.get('gemini-5h', 0) * 100:.2f}%, weekly {q.get('gemini-weekly', 0) * 100:.2f}%")
                if not ok:
                    print(f"stop: Gemini quota below --min-5h {self.a.min_5h} / --min-weekly {self.a.min_weekly}")
                    break
                if run["kind"] in ("review", "build"):
                    out = self.results / run["id"]
                    if out.exists():
                        shutil.rmtree(out)  # a half-finished earlier attempt
                    self.run_review(run) if run["kind"] == "review" else self.run_build(run)
                    (out / "DONE").write_text(dt.datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
                elif run["kind"] == "probes":
                    if not self.run_probes(run):
                        break
                else:
                    print(f"unknown kind {run['kind']!r}; skipped")
        finally:
            lock.unlink(missing_ok=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("matrix")
    p.add_argument("--only", default="", help="comma-separated run ids")
    p.add_argument("--rerun", action="store_true",
                   help="run again even if results exist (default: skip finished runs and probes, so a stopped matrix resumes)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--min-5h", type=float, default=20.0, help="stop when the 5-hour pool is below this %%")
    p.add_argument("--min-weekly", type=float, default=15.0, help="stop when the weekly pool is below this %%")
    p.add_argument("--work-root", default="~/agy-experiments/work")
    p.add_argument("--results", default=str(EXP / "results" / dt.date.today().isoformat()))
    p.add_argument("--agy-run", default=str(REPO / "scripts" / "agy_run.py"))
    p.add_argument("--pip-args", nargs="*", default=[], help="extra pip args for venvs, e.g. --find-links dir")
    a = p.parse_args()
    runs = json.load(open(a.matrix))["runs"]
    if a.only:
        wanted = set(a.only.split(","))
        runs = [r for r in runs if r["id"] in wanted]
    if not a.rerun:
        done = [r["id"] for r in runs if r["kind"] != "probes" and (Path(a.results) / r["id"] / "DONE").exists()]
        if done:
            print(f"skipping finished runs (use --rerun to repeat): {', '.join(done)}")
        runs = [r for r in runs if r["id"] not in done]
    if a.dry_run:
        for r in runs:
            print(f"{r['id']:<16} {r['kind']:<7} {r.get('model', '-'):<28} {r.get('fixture', r.get('ids', ''))}")
        print(f"{len(runs)} runs; results -> {a.results}; workdirs -> {a.work_root}")
        return
    Runner(a).go(runs)


if __name__ == "__main__":
    main()
