"""Prepare anonymous three-way rating packets or rescore saved, independent ratings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from secrets import SystemRandom

ARMS = ("paper-050", "expression", "paper-051")
RATERS = ("r1", "r2")
DIMS = ("facts", "scope", "writing")
LABELS = "XYZ"


def check(condition, note):
    if not condition:
        raise ValueError(note)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(path, value):
    with path.open("x", encoding="utf8", newline="\n") as out:
        json.dump(value,out,ensure_ascii=False,indent=2)
        out.write("\n")


def source(folder):
    tasks = load(folder / "tasks.json")
    check(isinstance(tasks,list) and tasks, "Missing tasks")
    ids = [t["id"] for t in tasks]
    check(len(set(ids)) == len(ids), "Duplicate task ID")
    def ordered(name):
        data = load(folder / (name + ".json"))
        check([item["id"] for item in data] == ids, f"IDs/order differ for {name}")
        return data
    rubrics = ordered("rubric")
    answers = {arm:ordered(arm) for arm in ARMS}
    for i, key in enumerate(ids):
        check(set(tasks[i]) == {"id","request","material"} and set(rubrics[i]) == {"id",*DIMS},key)
        for arm in ARMS:
            val = answers[arm][i]
            check(set(val) == {"id","answer"} and isinstance(val["answer"],str) and val["answer"].strip(), key)
            check(not re.search(r"chinese-expression|paper-submission|\bv0\.5\b|[a-z]:[/\\]", val["answer"], re.I),
                  f"Check potential identifier in {key}")
    return tasks, rubrics, answers


def packet(data, orders):
    tasks, rubrics, answers = data
    check(len(orders) == len(tasks),"Incomplete key")
    out = []
    for i, order in enumerate(orders):
        check(sorted(order) == sorted(ARMS), "Invalid assignment")
        out.append(dict(**tasks[i], rubric={k:rubrics[i][k] for k in DIMS},
                        candidates={label:answers[arm][i]["answer"] for label, arm in zip(LABELS,order)}))
    return out


def seal(data):
    return sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def prepare(folder, dest):
    data = source(folder)
    rand = SystemRandom()
    key = {}
    dest.mkdir()
    for judge in RATERS:
        orders = []
        for i in range(len(data[0])):
            choices = rand.sample(ARMS,3)
            if judge != RATERS[0]:
                while choices == key[RATERS[0]]["order"][i]:
                    choices = rand.sample(ARMS,3)
            orders.append(choices)
        rows = packet(data,orders)
        key[judge] = dict(order=orders, digest=seal(rows))
        sub = dest/judge
        sub.mkdir()
        dump(sub/"packet.json",rows)
    dump(dest/"key.json",key)


def score(folder):
    data = source(folder)
    key = load(folder/"key.json")
    scores = {arm:[] for arm in ARMS}
    ratings = {}
    for judge in RATERS:
        order = key[judge]["order"]
        check(seal(packet(data,order)) == key[judge]["digest"],"Inputs or key changed")
        rating = load(folder/(judge+".json"))
        check([r["id"] for r in rating] == [t["id"] for t in data[0]],"Incomplete ratings")
        ratings[judge] = rating
    flags = []
    for i, task in enumerate(data[0]):
        for arm in ARMS:
            points = []
            for judge in RATERS:
                row = ratings[judge][i]
                check(set(row) == {"id", *LABELS},task["id"])
                label = LABELS[key[judge]["order"][i].index(arm)]
                val = row[label]
                check(set(val)=={*DIMS, "reason"} and isinstance(val["reason"],str)
                      and val["reason"].strip(), f"Missing rationale {task['id']}")
                check(all(type(val[d]) is int and val[d] in (0,1,2) for d in DIMS), "Invalid score")
                points.append([val[d] for d in DIMS])
                if not val["facts"] or not val["scope"]:
                    flags.append([task["id"],arm,judge,label,val["reason"]])
            scores[arm].append([sum(pair)/len(RATERS) for pair in zip(*points)])
    result = {}
    for arm, rows in scores.items():
        totals = [sum(row) for row in rows]
        result[arm] = dict(per_task=totals, total=sum(totals), dimensions=dict(zip(DIMS,map(sum,zip(*rows)))))
    for opponent in ARMS[:-1]:
        pairs = list(zip(result[ARMS[-1]]["per_task"], result[opponent]["per_task"]))
        result["vs_"+opponent] = dict(wins=sum(a>b for a,b in pairs),ties=sum(a==b for a,b in pairs),
                                     losses=sum(a<b for a,b in pairs))
    result["max"] = len(data[0])*6
    result["critical"] = flags
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prepare",type=Path,metavar="NEW_DIR")
    args = parser.parse_args()
    if args.prepare:
        prepare(args.folder, args.prepare)
    else:
        print(json.dumps(score(args.folder), ensure_ascii=False, indent=2))
