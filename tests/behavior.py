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
            result = review(dict(original=raw[key], candidate=candidate))
            self.assertIn(tag, {item["check"] for item in result["issues"]})
            if key != "control":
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
        self.assertEqual(json.loads(result.stdout)["issues"], [{"check":"author"}])
        for invalid in ("", "[]", "{}", '{"original":"x","candidate":""}'):
            self.assertNotEqual(cli("check_edit.py", invalid).returncode, 0)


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
