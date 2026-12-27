"""Replay v0.5 fixtures offline, optionally from an extracted installation."""
import json
from pathlib import Path
import sys

from evaluate import evaluate, summarize


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def main():
    root = Path(__file__).resolve().parent
    skill = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parent / "skills/paper-submission"
    historical = 'version: "0.5"' in (skill / "SKILL.md").read_text(encoding="utf8")
    for batch, n, m in (("a", 32, 24), ("b", 24, 24), ("c", 16, 16)):
        cases = read(root / "fixtures/v05" / (batch + ".json"))
        result = read(root / "results/v05" / (batch + ".json"))
        assert len({c["id"] for c in cases}) == len(cases) == n + m
        assert sum(c.get("risk") is True for c in cases) == m // 2
        assert sum(c.get("risk") is False for c in cases) == m // 2
        assert sum(c.get("mode") == "writing" for c in cases) == n // 2
        assert sum(c.get("mode") == "specialist" for c in cases) == n // 2
        assert [c["id"] for c in cases] == [row["id"] for row in result["observations"]]
        live = evaluate(skill, cases)
        for version in ("v0.4", "initial", "v0.5"):
            recorded = []
            for row, item in zip(live, result["observations"]):
                actual, detail = item[version]
                if row["task"] == "edit":
                    assert isinstance(actual, bool) and bool(detail) == actual
                else:
                    assert actual in ("specialist", "writing", "undetermined")
                if version == "v0.5" and (historical or row["task"] == "route"):
                    assert row["actual"] == actual and row["detail"] == detail, item
                elif version == "v0.5":
                    assert row["actual"] == row["expected"], (row, item)
                    if actual and row["expected"]:
                        assert set(detail) <= set(row["detail"]), (row, item)
                recorded.append(dict(row, actual=actual, detail=detail))
            assert summarize(recorded) == result["scores"][version], (batch, version)
        scores = summarize(live)
        print(batch, scores)
    grouped = read(root / "results/route-v05.json")
    singles = read(root / "results/single-v05.json")
    bits = "".join(grouped["raw"].removesuffix("[end of text]").split())
    assert grouped["requests"] == [row["request"] for row in singles]
    assert grouped["expected"] == "".join(row["expected"] for row in singles) == "1000101001"
    assert len(bits) == 10 and set(bits) <= set("01")
    assert sum(x == y for x, y in zip(bits, grouped["expected"])) == grouped["score"] == 7
    assert sum(row["raw"].removesuffix("[end of text]").strip() == row["expected"] for row in singles) == 8


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    main()
