"""Recompute a frozen paper-submission comparison, using only local UTF-8 fixtures."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys


def evaluate(skill, cases):
    sys.path.insert(0, str(skill.resolve() / "scripts"))
    from route import plan
    from check_edit import review
    rows = []
    for case in cases:
        if "request" in case:
            response = plan(case["request"])
            task, expected = "route", case["mode"]
            actual = response["mode"]
            detail = response["read"]
        else:
            response = review({key: case[key] for key in ("original", "candidate")})
            task, expected = "edit", case["risk"]
            actual = response["status"] == "review"
            detail = [i["check"] for i in response["issues"]]
        rows.append(dict(id=case["id"], task=task, expected=expected, actual=actual, detail=detail))
    return rows


def summarize(rows):
    totals = Counter()
    for r in rows:
        if r["task"] == "route":
            totals["route_correct"] += r["expected"] == r["actual"]
            totals["undetermined"] += r["actual"] == "undetermined"
        else:
            key = ("t" if r["actual"] == r["expected"] else "f") + ("p" if r["actual"] else "n")
            totals[key] += 1
    return {k: totals[k] for k in ("route_correct", "undetermined", "tp", "fp", "fn", "tn")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("skill", type=Path)
    parser.add_argument("cases", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8-sig"))
    if len({x["id"] for x in cases}) != len(cases):
        parser.error("Duplicate IDs")
    rows = evaluate(args.skill, cases)
    scores = summarize(rows)
    print(scores)
    with args.output.open("x", encoding="utf8", newline="\n") as out:
        json.dump(dict(summary=scores, rows=rows), out, ensure_ascii=False, indent=2)
        out.write("\n")
