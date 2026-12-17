#!/usr/bin/env python3
"""Differential fuzz of finished split-bill builds against Claude's reference implementation.

The 68 hidden tests are fixed examples; when every build passes them all (a ceiling), this compares each build's
final src/splitbill.py with keys/splitbill_ref on many random inputs instead. Costs no Gemini quota.

Usage: python3 -I experiments/scripts/fuzz_build.py experiments/results/suite1 [--n 20000] [--seed 1]
Writes <results>/fuzz-splitbill.json and prints one line per build.

Three kinds of difference are counted:
- value:  both return, but the dicts (or format_summary strings) differ, or the order of keys differs
- error:  one raises ValueError and the other doesn't (or the build raises another exception type)
- crash:  the build raises something other than ValueError where the reference returns or raises ValueError
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
from decimal import Decimal
from pathlib import Path

EXP = Path(__file__).resolve().parent.parent
NAMES = ["Ann", "Bo", "Cy", "Di", "Ed", "Flo", "Gus", "Hal"]
PCTS = [0, 0, 5, 10, 12.5, 15, 18, 20, 8.875, "7.25", "8.875", "0.5", "33.333", "100", 7, Decimal("6.25"), "12",
        2.5, 0.1, "1e1", 1.005]
BAD_PCTS = [-1, "-0.01", "abc", None, True, False, float("nan"), "inf", float("-inf"), [], "", "NaN"]


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def valid_case(rng: random.Random):
    people = rng.sample(NAMES, rng.randint(1, 6))
    items = []
    for k in range(rng.randint(0, 8)):
        mode = rng.random()
        if mode < 0.25:
            shared = []
        elif mode < 0.35:  # duplicates and shuffled order
            shared = [rng.choice(people) for _ in range(rng.randint(1, 4))]
        else:
            shared = rng.sample(people, rng.randint(1, len(people)))
        price = rng.choice([0, 1, 2, 3, 7, 99, 100, 101, 999, 1001, 2500, 33333, rng.randint(0, 10000)])
        items.append({"name": f"i{k}", "price_cents": price, "shared_by": shared})
    return items, people, rng.choice(PCTS), rng.choice(PCTS)


def bad_case(rng: random.Random):
    items, people, tip, tax = valid_case(rng)
    kind = rng.randrange(6)
    if kind == 0:
        people = []
    elif kind == 1:
        people = people + [people[0]]
    elif kind == 2 and items:
        items[0]["shared_by"] = ["Zed"]
    elif kind == 3 and items:
        items[0]["price_cents"] = rng.choice([-1, 1.5, "100", True, None, 2.0])
    elif kind == 4:
        tip = rng.choice(BAD_PCTS)
    else:
        tax = rng.choice(BAD_PCTS)
    return items, people, tip, tax


def call(mod, args):
    import copy
    try:
        r = mod.split_bill(*copy.deepcopy(args))
        return ("ok", list(r.items()))
    except ValueError:
        return ("ValueError", None)
    except Exception as e:  # noqa: BLE001
        return (type(e).__name__, None)


def fuzz(build_src: Path, ref, n: int, seed: int) -> dict:
    mod = load(build_src, f"build_{build_src.parent.parent.parent.name}")
    rng = random.Random(seed)
    counts = {"cases": 0, "value": 0, "error": 0, "crash": 0, "summary": 0}
    examples: list[dict] = []
    for i in range(n):
        args = valid_case(rng) if rng.random() < 0.8 else bad_case(rng)
        counts["cases"] += 1
        a, b = call(ref, args), call(mod, args)
        kind = None
        if a[0] == "ok" and b[0] == "ok":
            kind = None if a[1] == b[1] else "value"
        elif b[0] not in ("ok", "ValueError"):
            kind = "crash"
        elif a[0] != b[0]:
            kind = "error"
        if kind:
            counts[kind] += 1
            if sum(1 for e in examples if e["kind"] == kind) < 5:
                examples.append({"kind": kind, "args": repr(args), "ref": repr(a), "build": repr(b)})
    for i in range(2000):
        shares = {p: rng.choice([0, 1, 5, 10, 99, 100, 105, 1234, 100000, rng.randint(0, 99999)])
                  for p in rng.sample(NAMES, rng.randint(1, 5))}
        try:
            got = mod.format_summary(dict(shares))
        except Exception as e:  # noqa: BLE001
            got = f"<{type(e).__name__}>"
        if got != ref.format_summary(dict(shares)):
            counts["summary"] += 1
            if sum(1 for e in examples if e["kind"] == "summary") < 3:
                examples.append({"kind": "summary", "args": repr(shares), "ref": ref.format_summary(shares),
                                 "build": got})
    return {"counts": counts, "examples": examples}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("results")
    p.add_argument("--n", type=int, default=20000)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    res = Path(a.results)
    ref = load(EXP / "keys" / "splitbill_ref" / "src" / "splitbill.py", "splitbill_ref")
    out: dict = {"_meta": {"seed": a.seed, "n": a.n, "reference": "keys/splitbill_ref (v2, integer spreading)"}}
    for d in sorted(res.glob("build-*")):
        src = d / "final" / "src" / "splitbill.py"
        if not src.exists():
            continue
        r = fuzz(src, ref, a.n, a.seed)
        out[d.name] = r
        c = r["counts"]
        print(f"{d.name:<12} cases {c['cases']}: value {c['value']}, error {c['error']}, crash {c['crash']}, "
              f"format_summary {c['summary']}/2000")
    (res / "fuzz-splitbill.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
