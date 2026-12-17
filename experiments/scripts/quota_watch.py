#!/usr/bin/env python3
"""Poll `agy usage --json` on a schedule and log every bucket, to see how the quota readings drift and reset.

    python3 experiments/scripts/quota_watch.py --every 60 --minutes 30 --out experiments/results/<date>/quota-watch.csv

Run it while idle (no Gemini rounds) to measure drift, or after a round to see how long the reading takes to settle.
It costs no quota (`agy usage` is a local/account query, not a model call).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--every", type=int, default=60, help="seconds between readings")
    p.add_argument("--minutes", type=float, default=30)
    p.add_argument("--out", required=True)
    p.add_argument("--agy-run", default=str(REPO / "scripts" / "agy_run.py"))
    a = p.parse_args()
    spec = importlib.util.spec_from_file_location("agy_run", a.agy_run)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    agy = mod.find_agy()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    end, last, keys = time.time() + a.minutes * 60, None, None
    while time.time() < end:
        q = mod.quota(agy, reads=1)  # raw single reads: this script exists to see the noise
        if keys is None and q:
            keys = sorted(q)
            if not out.exists():
                with open(out, "w", newline="") as f:
                    csv.writer(f).writerow(["time", *keys])
        if q and keys:
            row = [dt.datetime.now().isoformat(timespec="seconds"), *[f"{q.get(k, float('nan')) * 100:.2f}" for k in keys]]
            with open(out, "a", newline="") as f:
                csv.writer(f).writerow(row)
            if row[1:] != last:
                print(" ".join(f"{k}={v}" for k, v in zip(["time", *keys], row)))
                last = row[1:]
        time.sleep(a.every)


if __name__ == "__main__":
    main()
