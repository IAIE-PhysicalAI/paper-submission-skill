"""Offline behavior tests. Pass an unpacked paper-submission directory to test an installation."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else ROOT / "skills/paper-submission"
sys.path.insert(0, str(SKILL / "scripts"))
from check_edit import review, rates
from route import plan


def cli(name, text):
    return subprocess.run([sys.executable, "-B", str(SKILL / "scripts" / name)],
                          input=text.encode("utf-8"), capture_output=True, timeout=15)


def checks(src, dst):
    return {item["check"] for item in review(dict(original=src, candidate=dst))["issues"]}


class Reading(unittest.TestCase):
    def test_legacy_tasks(self):
        rows = json.loads((ROOT / "tests/results/single-after.json").read_text(encoding="utf8"))
        for row in rows:
            with self.subTest(request=row["request"]):
                result = plan(row["request"])
                self.assertEqual(result["mode"], "writing" if row["expected"] == "1" else "specialist")
                for name in result["read"]:
                    self.assertTrue((SKILL / name).is_file())

    def test_mixed(self):
        result = plan("先画方法图，再润色摘要并核对因果证据。")
        self.assertEqual(set(result["read"]), {
            "references/figures/README.md", "references/paper-writing.md",
            "references/mechanistic-evidence.md"})

    def test_english(self):
        self.assertEqual(plan("Only polish the results paragraph.")["mode"], "writing")
        self.assertEqual(plan("Check citations in the paper, do not rewrite the introduction.")["read"],
                         ["references/evidence-audit.md"])

    def test_negative(self):
        self.assertEqual(plan("不要重写论文，只改图注。")["read"], [])
        self.assertEqual(plan("只查截止时间，不改摘要。")["read"], ["references/submission-checklist.md"])

    def test_not_authorized_by_location(self):
        self.assertEqual(plan("只调整摘要末行孤词")["read"], ["references/manuscript-review.md"])
        self.assertEqual(plan("这份材料怎么样？")["mode"], "undetermined")

    def test_cli(self):
        self.assertEqual(json.loads(cli("route.py", "请改写论文引言").stdout)["mode"], "writing")
        self.assertNotEqual(cli("route.py", " ").returncode, 0)


class Edits(unittest.TestCase):
    def test_report_legacy_failures(self):
        base = ROOT / "tests/results/paired"
        raw = json.loads((base / "inputs.json").read_text(encoding="utf8"))["cases"]
        for key, tag in {"act":"scope", "probe":"causal", "control":"author"}.items():
            candidate = (base / f"{key}-paper.txt").read_text(encoding="utf8").removesuffix("[end of text]")
            # The original task explicitly protected the author's voice.
            result = review(dict(original=raw[key], candidate=candidate, protected=["我们"] if key=="control" else []))
            if key == "control":
                self.assertIn("protected", {item["check"] for item in result["issues"]})
                self.assertIn(tag, {item["check"] for item in result["style_notes"]})
            else:
                self.assertIn(tag, {item["check"] for item in result["issues"]})
                self.assertEqual(result["review_excerpt"] + result["verify_omission"], raw[key])
                self.assertNotIn(tag, checks(raw[key], result["review_excerpt"]))

    def test_supported_statements(self):
        for sentence in ("我们对全部场景采用相同基线。", "随机分配处理后，干预导致了变化。",
                         "We did not intervene. These observations cannot establish that X drives Y.",
                         "我们没有做干预。不能断定 A 决定了 B。", "We estimated 4.2 mm.",
                         "Smith et al. calibrated the IMU. We repeated this step."):
            with self.subTest(sentence=sentence):
                self.assertEqual(review(dict(original=sentence, candidate=sentence))["status"], "no_flag")

    def test_prior_work_is_not_ours(self):
        self.assertEqual({"attribution", "author"}, checks("Jones et al. reported drift.", "We reported drift."))
        self.assertIn("attribution", checks("李等报告了结果。", "报告了结果。"))
        self.assertIn("attribution", checks(r"We cite \cite{X}.", "We cite X."))

    def test_protected(self):
        result = review(dict(original="我们使用力矩。", candidate="我们使用扭矩。", protected=["力矩"]))
        self.assertEqual(result["issues"][0]["check"], "protected")
        self.assertNotIn("review_excerpt", review(dict(original="未做干预。A 导致 B。",
                          candidate="未做干预。", protected=["A"])))

    def test_numeric_changes(self):
        self.assertIn("values", checks("25 ms", "25 s"))
        self.assertIn("values", checks("15/30", "15/20"))
        self.assertIn("values", checks("5% 和 5%", "5%"))
        self.assertIn("values", checks("1.2e-3", "1.2e-2"))
        self.assertIn("values", checks("10%", "10 个百分点"))
        self.assertNotIn("values", checks("４ / ５", "4/5"))

    def test_scope_and_causality(self):
        self.assertIn("scope", checks("Tested in two cities.", "Works in every city."))
        self.assertIn("causal", checks("A and B correlate.", "A drives B."))
        self.assertIn("intervention", checks("未进行干预。", "进行了干预。"))
        self.assertIn("planned", checks("We plan to test.", "We tested."))
        self.assertIn("limitation", checks("We did not observe drift.", "We observed drift."))

    def test_estimands(self):
        self.assertEqual(rates([[4,5], [1,2]]), dict(successes=5, trials=7, pooled="5/7", equal_weight="13/20"))
        self.assertEqual(rates([[0,4], [4,4]])["pooled"], "1/2")
        for invalid in ([], [[1,0]], [[2,1]], [[True,2]], [[1.2,2]], [[-1,4]], [[1,2,3]]):
            with self.assertRaises(ValueError):
                rates(invalid)

    def test_cli(self):
        raw = json.dumps(dict(original="我们观察到变化。", candidate="观察到变化。"), ensure_ascii=False)
        result = cli("check_edit.py", raw)
        payload = json.loads(result.stdout)
        self.assertEqual((payload["status"], payload["issues"]), ("no_flag", []))
        self.assertEqual(payload["style_notes"], [{"check":"author"}])
        for invalid in ("", "[]", "{}", '{"original":"x","candidate":""}'):
            self.assertNotEqual(cli("check_edit.py", invalid).returncode, 0)


class BindingAndChange(unittest.TestCase):
    def test_act_associations(self):
        import csv
        import itertools
        with (SKILL / "assets/act.csv").open(encoding="utf-8-sig") as f:
            pairs = [[r["task"], r["success_percent"] + "%"] for r in csv.DictReader(f)]
        self.assertEqual(len(pairs), 4)
        def render(items):
            return "; ".join(f"{label}: {value}" for label, value in items)
        src = render(pairs)
        # Reorder entire rows, then keep labels fixed and permute only values.
        for permutation in itertools.permutations(pairs):
            faithful = render(permutation)
            candidates = [[label, row[1]] for (label, _), row in zip(pairs, permutation)]
            swapped = render(candidates)
            result = review(dict(original=src, candidate=faithful, bindings=pairs))
            self.assertEqual(result["status"], "no_flag", result)
            bad = review(dict(original=src, candidate=swapped, bindings=pairs))
            expected = {name for (name, v), (_, obs) in zip(pairs, candidates) if v != obs}
            flagged = {i["label"] for i in bad["issues"] if i["check"] == "binding"}
            self.assertEqual(flagged, expected)

    def test_binding_validation(self):
        for rows in (None, [1], [["A", 3]], [["A", "50%"], ["A", "60%"]],
                     [["B", ""]], [["C", "5/0"]], [["A", "words"]]):
            with self.assertRaises(ValueError):
                review(dict(original="A: 50%", candidate="A: 50%", bindings=rows))
        for txt in ("Absent", "AA: 50%", "A: 20%, A: 50%", "A: 50% or 30%"):
            result = review(dict(original=txt, candidate=txt, bindings=[["A", "50%"]]))
            self.assertIn("binding_unresolved", {i["check"] for i in result["issues"]})

    def test_bindings_cli_and_prior_error(self):
        wrong = "Model [1] was 10 ms. Model [2] was 30 ms."
        data = dict(original=wrong, candidate=wrong, bindings=[["Model [1]", "30 ms"], ["Model [2]", "10 ms"]])
        output = cli("check_edit.py", json.dumps(data))
        self.assertEqual(output.returncode, 0, output.stderr)
        self.assertEqual([i["check"] for i in json.loads(output.stdout)["issues"]], ["binding", "binding"])

    def test_relative(self):
        for x, y, ok in [("40", "50", "25"), ("90", "60", "33.3"), ("1.5", "2", "33.33")]:
            src = f"从{x}%到{y}%"
            self.assertEqual(checks(src, src + f"，相对变化{ok}%"), set())
            self.assertIn("relative_change", checks(src, src + "，相对变化1%"))
        x = "从0到12，相对增加20%。"
        self.assertIn("relative_undefined", checks(x, x))
        text = "The rate rose from 10% to 12%."
        self.assertNotIn("relative_change", checks(text, "A relative increase of 20%."))
        self.assertIn("relative_change", checks(text, "A relative increase of 2%."))
        self.assertIn("change_direction", checks(text, "A decrease of 2 percentage points."))
        self.assertNotIn("relative_change", checks("甲 20%，乙 30%。", "相对提升2%。"))

    def test_objects(self):
        self.assertIn("association", checks("A 20%，B 50%。", "A 50%，B 20%。"))
        self.assertFalse(checks("A 20%，B 50%。", "B 50%，A 20%。"))
        self.assertIn("association", checks("A and B scored 4 and 8, respectively.",
                                             "A and B scored 8 and 4, respectively."))
        self.assertIn("reversed_endpoints", checks("从20秒到40秒", "从40秒到20秒"))
        self.assertIn("direction", checks("A 高于 B。", "B 高于 A。"))
        self.assertFalse(checks("A 高于 B。", "B 低于 A。"))
        self.assertIn("values", checks("响应时间为20 ms", "响应时间为20 ns"))

    def test_authorship_and_certainty(self):
        self.assertIn("actor", checks("We trained it. Lee et al. evaluated it.",
                                      "We evaluated it. Lee et al. trained it."))
        self.assertFalse(checks("We trained it. Lee et al. evaluated it.",
                                "Lee et al. evaluated it. We trained it."))
        self.assertIn("certainty", checks("Control may improve.", "Control improves."))
        self.assertIn("source", checks("刘明认为动作可预测。", "本文认为动作可预测。"))
        self.assertIn("significance", checks("准确率上升。", "准确率显著上升。"))

    def test_route_scope(self):
        for q in ("只审查论文的格式，不用润色。", "只改图题的语法，不改正文。",
                  "Only check the citations, do not revise the abstract."):
            self.assertEqual(plan(q)["mode"], "specialist", q)
        for q in ("Review the manuscript for causal claims.", "帮我修改方法段中关于代码的描述。",
                  "请润色摘要和图注。", "帮我规划开题报告提纲。"):
            self.assertEqual(plan(q)["mode"], "writing", q)



    def test_reversed_roles_and_limits(self):
        for source, candidate, expected in [
            ("The decoder generates paths. The encoder filters them.",
             "The encoder generates paths. The decoder filters them.", "actor"),
            ("我们负责训练。张等人负责测试。", "张等人负责训练。我们负责测试。", "actor"),
            ("At least 4 ms.", "At most 4 ms.", "bound"),
            ("不少于三次。", "不超过三次。", "bound"),
            ("Model A has higher accuracy than Model B.", "Model B has higher accuracy than Model A.", "direction"),
            ("负载达到 5 N。", "负载达到 5 W。", "values"),
        ]:
            with self.subTest(candidate=candidate):
                self.assertIn(expected, checks(source, candidate))
        self.assertFalse(checks("至少三次。", "不少于三次。"))
        self.assertFalse(checks("Model A has higher accuracy than Model B.",
                                "Model B has lower accuracy than Model A."))

    def test_transparent_shortcuts(self):
        for original, candidate in [
            ("从40%升至60%。", "从40%升至60%，提升20个百分点。"),
            ("甲组有15人，乙组有15人。", "甲组和乙组各有15人。"),
            ("We found 10 ms for A and 20 ms for B.", "We found 20 ms for B and 10 ms for A."),
        ]:
            self.assertFalse(checks(original, candidate), (original, candidate))
        self.assertIn("values", checks("甲组有15人，乙组有15人。", "甲组有15人。"))
        self.assertIn("percentage_points", checks("从40%升至60%。", "从40%升至60%，提升50个百分点。"))


class Release(unittest.TestCase):
    def test_regression(self):
        cases = json.loads((ROOT / "tests/fixtures/v04.json").read_text(encoding="utf8"))
        self.assertEqual(len({case["id"] for case in cases}), 24)
        flags = {"vase":"scope", "amber":"causal", "dune":"percentage_points",
                 "olive":"scope", "flint":"causal", "chalk":"causal"}
        for item in cases:
            with self.subTest(case=item["id"]):
                choice = plan(item["request"])
                self.assertEqual(choice["mode"], "writing" if item["writing"] else "specialist")
                for path in choice["read"]:
                    self.assertTrue((SKILL / path).is_file())
                if "source" in item:
                    found = checks(item["source"], item["source"])
                    if item["id"] in flags:
                        self.assertIn(flags[item["id"]], found)
                    else:
                        self.assertFalse(found)

    def test_model_record(self):
        folder = ROOT / "tests/results"
        batch = json.loads((folder / "route-v04.json").read_text(encoding="utf8"))
        singles = json.loads((folder / "single-v04.json").read_text(encoding="utf8"))
        self.assertEqual([r["request"] for r in singles], batch["requests"])
        self.assertEqual(batch["expected"], "1000101001")
        self.assertEqual(batch["expected"], "".join(r["expected"] for r in singles))
        bits = "".join(batch["raw"].removesuffix("[end of text]").split())
        self.assertEqual(len(bits), 10)
        self.assertEqual(sum(a == b for a, b in zip(bits, batch["expected"])), 7)
        self.assertEqual(sum(r["raw"].removesuffix("[end of text]").strip() == r["expected"]
                             for r in singles), 8)


if __name__ == "__main__":
    unittest.main()
