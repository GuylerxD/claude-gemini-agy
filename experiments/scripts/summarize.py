#!/usr/bin/env python3
"""Build experiments/results/<date>/REPORT.md (data tables) from a results folder.

    python3 experiments/scripts/summarize.py experiments/results/2026-12-18

Cost per round is given two ways (percentage points of the 5-hour pool, and of the weekly pool):
- raw:     before - after, read right around the round (the "after" reading can dip ~1 point and come back);
- settled: this round's "before" - the next round's "before" (no other Gemini use may happen in between).
`agy usage` sometimes returns an older snapshot. Within one 5-hour window the 5h pool never recovers, so a
"before" reading higher than an earlier one (5h, or weekly within a short gap) is flagged as stale and not used;
a round whose next reading is stale gets no settled cost. A big jump up is a pool reset; a long gap between rounds
(possible other Gemini use) also breaks the chain. Flagged readings are listed at the end of REPORT.md.
Rows whose outcome starts with SUPERSEDED (a probe re-run after a harness fix) are labelled as such.
Re-run after triaging review findings (triage.json in a review run's folder) to refresh precision.
"""
from __future__ import annotations

import csv
import json
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_review  # noqa: E402

EXP = Path(__file__).resolve().parents[1]


def f(x) -> float | None:
    try:
        return float(x)
    except Exception:
        return None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 2) if xs else None


def sd(xs):
    xs = [x for x in xs if x is not None]
    return round(st.stdev(xs), 2) if len(xs) > 1 else None


def fmt(x, suffix=""):
    return "-" if x is None else f"{x}{suffix}"


def fmt_raw(r, pool="5h"):
    """Raw cost, or the bridged estimate marked with a dagger."""
    if r.get(f"raw_{pool}") is None and r.get(f"bridged_{pool}") is not None:
        return f"{r[f'bridged_{pool}']}†"
    return fmt(r.get(f"raw_{pool}"))


NOISE = 0.1          # readings flip by ~0.05 (5h) / ~0.13 (weekly) between snapshots: rises below this are noise
RESET_JUMP = 20.0    # a 5h "before" this much above the floor means the pool was reset in between
GAP_MINUTES = 30     # a longer gap between rounds breaks the settled chain (other Gemini use, weekly recovery)


def _when(r):
    try:
        return datetime.fromisoformat(r["time"])
    except Exception:
        return None


def superseded(r) -> bool:
    return r.get("outcome", "").upper().startswith("SUPERSEDED")


def annotate_costs(rows: list[dict]) -> list[str]:
    """Add raw / settled 5h and weekly costs to each row; return human-readable notes on flagged readings."""
    notes: list[str] = []
    floor5 = floorw = None
    for i, r in enumerate(rows):
        r["label"] = f"{r['run_id']}/{r['item']}#{i + 1}" if r["kind"] == "probe" else f"{r['run_id']} r{r['round']}"
        b5, bw = f(r["5h_before"]), f(r["weekly_before"])
        prev_t, t = (_when(rows[i - 1]) if i else None), _when(r)
        r["chain_break"] = i == 0 or (prev_t and t and (t - prev_t).total_seconds() > GAP_MINUTES * 60)
        if b5 is not None and floor5 is not None and b5 > floor5 + RESET_JUMP:
            r["chain_break"] = True
            notes.append(f"{r['label']}: 5h pool reset before this round ({floor5} -> {b5}).")
        if r["chain_break"]:
            floor5 = floorw = None
        stale = []
        if b5 is not None and floor5 is not None and b5 > floor5 + NOISE:
            stale.append(f"5h {b5} > earlier {floor5}")
        if bw is not None and floorw is not None and bw > floorw + NOISE:
            stale.append(f"weekly {bw} > earlier {floorw}")
        r["stale_before"] = bool(stale)
        if stale:
            notes.append(f"{r['label']}: \"before\" reading looks stale ({'; '.join(stale)}); not used.")
        else:
            floor5 = b5 if floor5 is None or (b5 is not None and b5 < floor5) else floor5
            floorw = bw if floorw is None or (bw is not None and bw < floorw) else floorw
    for i, r in enumerate(rows):
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        prv = rows[i - 1] if i and not r["chain_break"] else None
        for pool in ("5h", "weekly"):
            b, a = f(r[f"{pool}_before"]), f(r[f"{pool}_after"])
            raw = round(b - a, 2) if b is not None and a is not None and not r["stale_before"] else None
            spent_tokens = (f(r["tokens_in"]) or 0) + (f(r["tokens_out"]) or 0) > 0
            if raw is not None and (raw < 0 or (raw == 0 and spent_tokens)):  # stale "after" or dipped "before"
                if pool == "5h":
                    notes.append(f"{r['label']}: raw 5h cost {raw} (\"after\" reading stale or \"before\" dipped); not used.")
                raw = None
            r[f"raw_{pool}"] = raw
            # stale "before": bridge from the previous round's "after", if that round's own raw cost looked sane
            bridged = None
            if r["stale_before"] and prv is not None and prv.get(f"raw_{pool}") and a is not None:
                pa = f(prv[f"{pool}_after"])
                if pa is not None and pa - a > 0:
                    bridged = round(pa - a, 2)
            r[f"bridged_{pool}"] = bridged
            settled = None
            if nxt is None:
                pass                                   # last round: only raw
            elif r["stale_before"] or nxt["stale_before"]:
                pass                                   # flagged in the notes already
            elif not nxt["chain_break"]:
                nb = f(nxt[f"{pool}_before"])
                if b is not None and nb is not None and b - nb >= 0:
                    settled = round(b - nb, 2)
            r[f"settled_{pool}"] = settled
            best = [x for x in (settled, raw, bridged) if x is not None]
            r[f"cost_{pool}"] = best[0] if best else None   # best available estimate
        r["raw"], r["settled"] = r["raw_5h"], r["settled_5h"]
        if r["bridged_5h"] is not None:
            notes.append(f"{r['label']}: 5h cost {r['bridged_5h']} bridged from the previous round's \"after\" reading.")
    # rounds left without any 5h estimate: give their combined cost between the clean readings around them
    i = 0
    while i < len(rows):
        if rows[i]["cost_5h"] is not None:
            i += 1
            continue
        j = i
        while j + 1 < len(rows) and rows[j + 1]["cost_5h"] is None and not rows[j + 1]["chain_break"]:
            j += 1
        start = next((k for k in range(i, -1, -1) if not rows[k]["stale_before"]), None)
        end = next((k for k in range(j + 1, len(rows)) if not rows[k]["stale_before"]), None)
        names = ", ".join(rows[k]["label"] for k in range(i, j + 1))
        if start is not None and end is not None and not any(rows[k]["chain_break"] for k in range(start + 1, end + 1)):
            span = round(f(rows[start]["5h_before"]) - f(rows[end]["5h_before"]), 2)
            covered = ", ".join(rows[k]["label"] for k in range(start, end))
            what = "together cost" if covered == names else f"with {covered} the span cost"
            notes.append(f"{names}: no usable 5h reading; {what} {span} "
                         f"({rows[start]['5h_before']} -> {rows[end]['5h_before']}).")
        else:
            notes.append(f"{names}: no usable 5h reading.")
        i = j + 1
    return notes


def pool_totals(rows: list[dict], pool: str) -> float:
    """Points used. Per unbroken chain: first clean "before" minus last clean "before", plus the best cost
    estimate of the rows from that last clean one to the end of the chain (their "after" readings may be off)."""
    chains, cur = [], []
    for r in rows:
        if r["chain_break"] and cur:
            chains.append(cur)
            cur = []
        cur.append(r)
    if cur:
        chains.append(cur)
    total = 0.0
    for ch in chains:
        clean = [i for i, r in enumerate(ch) if not r["stale_before"] and f(r[f"{pool}_before"]) is not None]
        if not clean:
            continue
        first, last = clean[0], clean[-1]
        total += f(ch[first][f"{pool}_before"]) - f(ch[last][f"{pool}_before"])
        total += sum(r[f"cost_{pool}"] or 0 for r in ch[last:])
    return round(total, 2)


def main() -> None:
    res = Path(sys.argv[1]).resolve()
    rows = list(csv.DictReader(open(res / "results.csv", encoding="utf-8")))
    notes = annotate_costs(rows)
    out = [f"# Experiment results: {res.name}", "",
           "Generated by `experiments/scripts/summarize.py`. Costs are percentage points of the Gemini 5-hour pool "
           "(and of the weekly pool in the Weekly columns: best estimate, settled > raw > bridged). "
           "`†` = bridged from the previous round's after reading (this round's before was stale).",
           ""]

    # --- reviews ---------------------------------------------------------------
    reviews = [r for r in rows if r["kind"] == "review"]
    if reviews:
        out += ["## Review head-to-head (seeded-bug fixture)", "",
                "| Run | Model | Secs | Tokens in / out | 5h raw / settled | Weekly | Findings | Seeded found | Weighted recall "
                "| Extras | False alarms | Untriaged |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        per_model = defaultdict(list)
        for r in reviews:
            d = res / r["run_id"]
            triage = json.loads((d / "triage.json").read_text()) if (d / "triage.json").exists() else None
            reply = (d / "reply.md").read_text(encoding="utf-8") if (d / "reply.md").exists() else ""
            s = score_review.score(reply, EXP / "keys" / f"{r['item']}.json", EXP / "fixtures" / r["item"], triage)
            # score.json keeps the automatic (line-match) score; the triaged one goes next to it
            (d / ("score-triaged.json" if triage else "score.json")).write_text(json.dumps(s, indent=2),
                                                                                 encoding="utf-8")
            per_model[r["model"]].append((r, s))
            out.append(f"| {r['run_id']} | {r['model']} | {r['secs']} | {r['tokens_in']} / {r['tokens_out']} | "
                       f"{fmt_raw(r)} / {fmt(r['settled'])} | {fmt(r['cost_weekly'])} | {s['n_findings']} | {len(s['found'])}/{s['n_bugs']} | "
                       f"{s['weighted_recall']} | {len(s['extras_valid'])} | {len(s['false_alarms'])} | "
                       f"{len(s['untriaged'])} |")
        out += ["", "Per model (mean, with standard deviation where there are 2+ runs):", "",
                "| Model | Runs | Seeded found | Weighted recall | False alarms | Secs | 5h cost (settled, else raw) "
                "| Weekly cost | Seeded bugs per 5h point |", "|---|---|---|---|---|---|---|---|---|"]
        for model, items in per_model.items():
            found = [len(s["found"]) for _, s in items]
            cost = [r["cost_5h"] for r, _ in items]
            per_pt = [fd / c for fd, c in zip(found, cost) if c]
            out.append(f"| {model} | {len(items)} | {mean(found)} ± {fmt(sd(found))} | "
                       f"{mean([s['weighted_recall'] for _, s in items])} | "
                       f"{mean([len(s['false_alarms']) for _, s in items])} | {mean([f(r['secs']) for r, _ in items])} | "
                       f"{mean(cost)} | {mean([r['cost_weekly'] for r, _ in items])} | {mean(per_pt)} |")
        hits = defaultdict(int)
        for items in per_model.values():
            for _, s in items:
                for b in s["found"]:
                    hits[b] += 1
        key = json.loads((EXP / "keys" / f"{reviews[0]['item']}.json").read_text())
        out += ["", "Which seeded bugs were found, by how many runs:", "", "| Bug | Category | Severity | Found by |",
                "|---|---|---|---|"]
        for b in key["bugs"]:
            out.append(f"| {b['id']} | {b['category']} | {b['severity']} | {hits[b['id']]}/{len(reviews)} |")
        out.append("")

    # --- builds -------------------------------------------------------------------
    builds = [r for r in rows if r["kind"] == "build"]
    if builds:
        out += ["## Build + fix-up loop", "",
                "| Run | Round | Model | Secs | Tokens in / out | 5h raw / settled | Weekly | Outcome |",
                "|---|---|---|---|---|---|---|---|"]
        prev: dict[str, dict] = {}
        for r in builds:
            tin, tout = r["tokens_in"], r["tokens_out"]
            if r["run_id"] in prev and f(tin) is not None and f(prev[r["run_id"]]["tokens_in"]) is not None:
                # a continued conversation reports cumulative tokens: show this round's share
                p0 = prev[r["run_id"]]
                tin = f"{int(f(tin) - f(p0['tokens_in']))} (cum {tin})"
                tout = f"{int(f(tout) - f(p0['tokens_out']))} (cum {tout})"
            prev[r["run_id"]] = r
            out.append(f"| {r['run_id']} | {r['round']} | {r['model']} | {r['secs']} | {tin} / "
                       f"{tout} | {fmt_raw(r)} / {fmt(r['settled'])} | {fmt(r['cost_weekly'])} | "
                       f"{r['outcome'].replace('|', '/')} |")
        out.append("")

    # --- probes -------------------------------------------------------------------
    probes = [r for r in rows if r["kind"] == "probe"]
    if probes:
        out += ["## agy behaviour probes", "", "| Probe | Model | Secs | Tokens in | 5h raw / settled | Status | Verdict / reply |",
                "|---|---|---|---|---|---|---|"]
        for r in probes:
            outcome = r["outcome"].replace("|", "/")
            item, status = r["item"], r["status"]
            if superseded(r):
                item, status = f"~~{item}~~ (superseded)", f"{status}, SUPERSEDED"
            out.append(f"| {item} | {r['model']} | {r['secs']} | {r['tokens_in']} | {fmt_raw(r)} / "
                       f"{fmt(r['settled'])} | {status} | {outcome} |")
        out.append("")

    fuzz = res / "fuzz-splitbill.json"
    if fuzz.exists():
        fz = json.loads(fuzz.read_text())
        meta = fz.pop("_meta", {})
        out += ["## Differential fuzz vs the reference (`fuzz_build.py`)", "",
                f"Seed {meta.get('seed', '-')}, {meta.get('n', '-')} cases per build, reference: "
                f"{meta.get('reference', '-')}.", "", "| Build | Cases | Value diffs | Error diffs | Crashes | Summary diffs |",
                "|---|---|---|---|---|---|"]
        for run, v in sorted(fz.items()):
            c = v.get("counts", {})
            out.append(f"| {run} | {c.get('cases', '-')} | {c.get('value', '-')} | {c.get('error', '-')} | "
                       f"{c.get('crash', '-')} | {c.get('summary', '-')} |")
        out.append("")

    n_sup = sum(superseded(r) for r in rows)
    out.append(f"Rounds: {len(rows)}" + (f" ({n_sup} superseded, still counted in the cost)" if n_sup else "") +
               f". Pools used in total (approx.): 5h {pool_totals(rows, '5h')} points, weekly "
               f"{pool_totals(rows, 'weekly')} points.")
    if notes:
        out += ["", "## Flagged quota readings", "",
                f"Stale = higher than an earlier reading in the same window (by more than {NOISE}); such readings "
                "are not used, and costs next to them fall back to raw or stay empty.", ""]
        out += [f"- {n}" for n in notes]
    (res / "REPORT.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {res / 'REPORT.md'}")


if __name__ == "__main__":
    main()
