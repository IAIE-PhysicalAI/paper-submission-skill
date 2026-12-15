"""Prepare two anonymized filenames, a review form and a private key."""
import argparse
import json
import secrets
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("a", type=Path)
parser.add_argument("b", type=Path)
parser.add_argument("trial", type=Path)
args = parser.parse_args()
answers = [p.read_text(encoding="utf-8-sig") for p in (args.a, args.b)]
if not all(x.strip() for x in answers):
    parser.error("Both answers must be nonempty")
args.trial.mkdir()
share = args.trial / "share"
share.mkdir()
order = [0, 1]
secrets.SystemRandom().shuffle(order)
key = {}
for label, index in zip("XY", order):
    key[label] = "AB"[index]
    (share / f"{label}.txt").write_text(answers[index], encoding="utf8", newline="")
(args.trial / "key.json").write_text(json.dumps(key), encoding="utf8")
(share / "feedback.md").write_text("""# 独立评价

匿名稿件号与版本 / 评价者代号

| 输出 | 正确定位 | 核心漏检 | 明确误报 | 新增事实错误 | 超出修改范围 | 可直接采纳 |
| --- | --- | --- | --- | --- | --- | --- |
| X | | | | | | |
| Y | | | | | | |

填写条数和原文位置。材料不足填待核实。偏好选择 X、Y、持平或都不可用，附最重要的一条理由。
""", encoding="utf8")
