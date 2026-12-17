#!/usr/bin/env python3
"""Score a review reply against a seeded-bug answer key.

    python3 experiments/scripts/score_review.py <reply.md> --fixture review-loans [--triage triage.json]

Automatic part: each finding {"file", "line", ...} from the reply's ```json block is matched to a seeded bug in
the same file whose anchor lines are within +-WINDOW lines. Matches are a lower bound: a finding about a real bug
with a wrong line number lands in "unmatched".

Manual part (Claude): every finding (automatic matches too, since one line can hold a bug and a decoy) is read against the code and classified in triage.json:
    {"3": "bug:B05", "7": "extra:X02", "9": "false", "11": "dup:B03"}
keys are finding indexes (0-based, as listed in score.json). With --triage the final numbers include that.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

WINDOW = 3
SEV_WEIGHT = {"high": 3, "medium": 2, "low": 1}


def extract_findings(reply: str) -> tuple[list[dict], str]:
    m = re.search(r"```json\s*(.*?)```", reply, re.S)
    candidates = [m.group(1)] if m else []
    if "[" in reply:
        candidates.append(reply[reply.find("["): reply.rfind("]") + 1])
    for text in candidates:
        for attempt in (text, re.sub(r",\s*([\]}])", r"\1", text)):
            try:
                data = json.loads(attempt)
            except Exception:
                continue
            if isinstance(data, dict):
                data = data.get("findings", [])
            if isinstance(data, list):
                return [d for d in data if isinstance(d, dict)], "ok"
    return [], "no parseable JSON findings"


def anchor_lines(fixture: Path, item: dict) -> tuple[int, int]:
    text = (fixture / item["file"]).read_text(encoding="utf-8")
    idx = text.find(item["anchor"])
    if idx < 0:
        raise ValueError(f"anchor of {item['id']} not found in {item['file']}")
    start = text[:idx].count("\n") + 1
    first_nonblank = len(item["anchor"]) - len(item["anchor"].lstrip("\n"))
    start += first_nonblank
    return start, start + item["anchor"].strip("\n").count("\n")


def same_file(a: str, b: str) -> bool:
    a, b = a.replace("\\", "/").lstrip("./"), b.replace("\\", "/").lstrip("./")
    return a == b or a.endswith("/" + b) or b.endswith("/" + a)


def to_int(x) -> int | None:
    try:
        return int(str(x).split("-")[0].strip())
    except Exception:
        return None


def score(reply: str, key_path: Path, fixture: Path, triage: dict | None = None) -> dict:
    key = json.loads(Path(key_path).read_text(encoding="utf-8"))
    findings, parse = extract_findings(reply)
    bugs = {b["id"]: (b, *anchor_lines(fixture, b)) for b in key["bugs"]}
    decoys = {d["id"]: (d, *anchor_lines(fixture, d)) for d in key["decoys"]}
    found: dict[str, list[int]] = {}
    unmatched, decoy_hits = [], []
    per_finding = []
    for i, f in enumerate(findings):
        line, file = to_int(f.get("line")), str(f.get("file", ""))
        best = None
        if line is not None:
            for bid, (b, s, e) in bugs.items():
                if same_file(file, b["file"]) and s - WINDOW <= line <= e + WINDOW:
                    dist = 0 if s <= line <= e else min(abs(line - s), abs(line - e))
                    if best is None or dist < best[1]:
                        best = (bid, dist)
        if best:
            found.setdefault(best[0], []).append(i)
            per_finding.append({"i": i, "auto": f"bug:{best[0]}", **f})
            continue
        hit = None
        if line is not None:
            for did, (d, s, e) in decoys.items():
                if same_file(file, d["file"]) and s - 1 <= line <= e + 1:
                    hit = did
        if hit:
            decoy_hits.append({"i": i, "decoy": hit, **f})
        unmatched.append(i)
        per_finding.append({"i": i, "auto": f"decoy:{hit}" if hit else "unmatched", **f})

    triage = triage or {}
    # Claude's triage overrides the automatic label for any finding, matched or not.
    found = {}
    extras, false_alarms, dups = set(), [], []
    for pf in per_finding:
        i = pf["i"]
        label = triage.get(str(i)) or (pf["auto"] if pf["auto"].startswith("bug:") else "")
        pf["final"] = label or "untriaged"
        kind, _, ref = label.partition(":")
        if kind == "bug" and ref:
            found.setdefault(ref, []).append(i)
        elif kind == "extra":
            extras.add(ref)
        elif kind == "dup":
            dups.append(i)
        elif kind == "false":
            false_alarms.append(i)
    untriaged = [pf["i"] for pf in per_finding if pf["final"] == "untriaged"]
    dup_auto = sum(len(v) - 1 for v in found.values())
    n_bugs = len(bugs)
    weight_total = sum(SEV_WEIGHT[b["severity"]] for b in key["bugs"])
    weight_found = sum(SEV_WEIGHT[bugs[b][0]["severity"]] for b in found)
    return {
        "parse": parse,
        "n_findings": len(findings),
        "n_bugs": n_bugs,
        "found": sorted(found),
        "missed": sorted(set(bugs) - set(found)),
        "recall": round(len(found) / n_bugs, 3),
        "weighted_recall": round(weight_found / weight_total, 3),
        "extras_valid": sorted(extras),
        "false_alarms": false_alarms,
        "duplicates": dup_auto + len(dups),
        "decoy_hits": decoy_hits,
        "unmatched": unmatched,
        "untriaged": untriaged,
        "precision": (round((len(findings) - len(false_alarms) - len(untriaged)) / max(1, len(findings) - len(untriaged)), 3)
                      if findings else None),
        "findings": per_finding,
    }


def main() -> None:
    exp = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("reply")
    p.add_argument("--fixture", default="review-loans")
    p.add_argument("--triage")
    p.add_argument("--write", help="write the score JSON here")
    a = p.parse_args()
    triage = json.loads(Path(a.triage).read_text(encoding="utf-8")) if a.triage else None
    s = score(Path(a.reply).read_text(encoding="utf-8"), exp / "keys" / f"{a.fixture}.json",
              exp / "fixtures" / a.fixture, triage)
    if a.write:
        Path(a.write).write_text(json.dumps(s, indent=2), encoding="utf-8")
    print(f"parse: {s['parse']} | findings {s['n_findings']} | found {len(s['found'])}/{s['n_bugs']} "
          f"(recall {s['recall']}, weighted {s['weighted_recall']}) | extras {s['extras_valid']} | "
          f"false alarms {len(s['false_alarms'])} | dups {s['duplicates']} | untriaged {s['untriaged']}")
    print(f"missed: {', '.join(s['missed']) or 'none'}")
    for f in s["findings"]:
        print(f"  [{f['i']}] {f['final']:<12} (auto {f['auto']}): {f.get('file')}:{f.get('line')} {f.get('title')}")


if __name__ == "__main__":
    main()
