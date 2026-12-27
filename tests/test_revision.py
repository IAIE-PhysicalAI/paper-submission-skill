"""End-to-end checks for saved drafts and local edit signals, including installed copies."""
from pathlib import Path
from unittest.mock import patch
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(sys.argv.pop(1)).resolve() if __name__ == "__main__" and len(sys.argv) > 1 else ROOT / "skills/paper-submission"
sys.path.insert(0, str(SKILL / "scripts"))
from check_edit import review
from recheck import inspect_value, recheck
from route import plan


def read(path):
    return path.read_text(encoding="utf-8-sig")


def put(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False) if not isinstance(obj, str) else obj, encoding="utf8")


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name) / "项目"
        shutil.copytree(SKILL / "assets/recheck", self.base)
        self.config, self.old, self.new, self.table, self.prev = [self.base / n for n in
            ("plan.json", "before.md", "saved.md", "table.csv", "previous.json")]
        self.plan = json.loads(read(self.config))

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(SKILL/"scripts/recheck.py"),
                              str(self.config), *args], capture_output=True, timeout=10)

    def flags(self, prev=None):
        return {issue["check"] for issue in recheck(self.config, prev)["issues"]}

    def test_example_read_only(self):
        initial = {p:p.read_bytes() for p in self.base.iterdir()}
        proc = self.cli()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "review")
        self.assertEqual([i["id"] for i in result["issues"]], ["R1"])
        self.assertEqual([(i["line"], i["allowed"], i["status"])
                          for c in result["claims"] for i in c["targets"]],
                         [(1, True, "matched"), (2, False, "mismatch"), (3, False, "matched")])
        self.assertEqual(initial, {p:p.read_bytes() for p in self.base.iterdir()})

    def test_three_rounds(self):
        expected = read(self.new)
        table = read(self.table)
        put(self.new, read(self.old))
        put(self.table, table.replace("16,20", "15,20"))
        r1 = recheck(self.config)
        self.assertEqual(r1["status"], "no_flag")
        put(self.prev, r1)
        put(self.table, table)
        r2a = recheck(self.config, self.prev)
        self.assertEqual(r2a["changed_ids"], ["R1"])
        self.assertEqual(len(r2a["issues"]), 2)
        put(self.new, expected)
        r2 = json.loads(self.cli("--previous",str(self.prev)).stdout)
        self.assertEqual(r2["changed_ids"], ["R1"])
        self.assertEqual([i["check"] for i in r2["issues"]], ["mismatch"])
        put(self.prev, r2)
        unchanged = recheck(self.config,self.prev)
        self.assertEqual(unchanged["changed_ids"], [])
        self.assertEqual(unchanged["issues"], r2["issues"])
        put(self.old, expected)
        self.plan["files"][0]["allow"] = ["结果｜"]
        put(self.config, self.plan)
        put(self.new, expected.replace("15/20", "16/20"))
        r3 = recheck(self.config, self.prev)
        self.assertEqual((r3["status"], r3["changed_ids"]), ("no_flag", ["R1"]))
        self.assertEqual(r3["claims"][1], r1["claims"][1])
        put(self.prev, r3)
        put(self.new, expected)
        self.assertEqual(self.flags(self.prev), {"mismatch"})

    def test_scope_violation_even_when_correct(self):
        put(self.new, read(self.new).replace("15/20", "16/20"))
        self.assertEqual(self.flags(), {"outside_scope"})
        self.plan["files"][0]["allow"] = []
        put(self.config, self.plan)
        self.assertEqual([i["line"] for i in recheck(self.config)["issues"]], [1,2])

    def test_missing_or_duplicate_anchors(self):
        original = read(self.new)
        for text in [original.replace("摘要｜","前言｜"), original + "\n摘要｜80%\n"]:
            put(self.new, text)
            self.assertTrue({"anchor_unresolved", "scope_unresolved"} <= self.flags())
        self.assertIn("layout_changed", self.flags())

    def test_previous_target_or_claim_disappeared(self):
        put(self.prev, recheck(self.config))
        self.plan["claims"][0]["targets"].pop()
        self.plan["claims"].pop()
        put(self.config, self.plan)
        self.assertEqual(self.flags(self.prev), {"untracked","target_removed"})
        self.assertEqual(recheck(self.config,self.prev)["changed_ids"], ["R1","R2"])

    def test_same_number_wrong_batch(self):
        put(self.prev, recheck(self.config))
        put(self.table, read(self.table).replace("outdoor-B", "indoor-A"))
        self.assertIn("evidence_unresolved", self.flags(self.prev))
        self.plan["claims"][1]["batch"] = "indoor-A"
        put(self.config, self.plan)
        self.assertIn("batch_changed", self.flags(self.prev))

    def test_multi_file(self):
        for name in ("reply1.md","reply2.md"):
            put(self.base/name, "答复｜原文声称成功率为 75%。")
        self.plan["files"].append(dict(before="reply1.md", saved="reply2.md", allow=[]))
        self.plan["claims"][0]["targets"].append(["reply2.md", "答复｜"])
        put(self.config,self.plan)
        self.assertEqual([i["file"] for i in recheck(self.config)["issues"]], ["saved.md","reply2.md"])

    def test_invalid_table(self):
        valid=read(self.table)
        for broken in [valid + "\nR1,indoor-A,16,20", valid.replace("16,20","1,0"),
                      valid.replace("16,20","21,20"), valid.replace("16,20","-1,20"),
                      valid.replace("16,20","1.5,20"), valid.replace("trials","total")]:
            put(self.table,broken)
            with self.assertRaises(ValueError):
                recheck(self.config)
        self.assertNotEqual(self.cli().returncode,0)

    def test_path_and_schema(self):
        other=self.base.parent / "hidden.txt"
        put(other,read(self.table))
        for bad in ["../hidden.txt",str(other)]:
            put(self.config,dict(self.plan,source=bad))
            with self.assertRaises(ValueError):
                recheck(self.config)
        put(self.config,dict(self.plan, typo=True))
        with self.assertRaises(ValueError):
            recheck(self.config)
        put(self.config,'{"a":1,"a":2}')
        self.assertIn("Duplicate field",self.cli().stderr.decode())

    def test_distinct_snapshot(self):
        self.plan["files"][0]["before"]="saved.md"
        put(self.config,self.plan)
        with self.assertRaises(ValueError):
            recheck(self.config)

    def test_concurrent_write(self):
        saved = Path.read_bytes
        hits = []
        def changing(path):
            if path.name == self.new.name:
                hits.append(1)
                if len(hits) > 1:
                    return b"author changed it"
            return saved(path)
        with patch.object(Path,"read_bytes",changing), self.assertRaisesRegex(ValueError,"Changed during check"):
            recheck(self.config)

    def test_rate_not_relative_change(self):
        for value in ("成功率提高了80%。", "成功率下降 80%", "相对增幅为80%。", "提升约80%",
                      "The success rate increased by 80%.", "An 80% relative improvement.",
                      "Success rate: 80% higher than baseline.", "a relative gain of 80%"):
            with self.subTest(value=value):
                self.assertEqual(inspect_value(value, 16, 20), "ambiguous")

    def test_wrong_metric_or_bound(self):
        for value in ("失败率为80%。", "失敗率為 80%", "失败 16/20 次。", "失败了 4/20 次",
                      "The failure rate was 80%.", "16/20 trials failed.", "80% error rate.",
                      "成功率小于80%。", "成功率达80%以上。", "成功率不高于80%。",
                      "Up to 80% succeeded.", "80% or less.", "80% or higher."):
            with self.subTest(value=value):
                self.assertEqual(inspect_value(value, 16, 20), "ambiguous")

    def test_preserve_absolute_rate(self):
        for value in ("成功率提高到了 80%。", "成功率提升至80%。", "共成功16/20次（80%）。",
                      "The success rate rose to 80%.", "The rate improved to 80%.",
                      "80% of trials succeeded.", "The improved method achieved 80%."):
            with self.subTest(value=value):
                self.assertEqual(inspect_value(value, 16, 20), "matched")
        self.assertEqual(inspect_value("成功率提高到 75%。", 16, 20), "mismatch")

    def test_metric_in_locator(self):
        for prefix in ("失败率为", "成功率提高了", "Failure rate:", "成功率为"):
            with self.subTest(prefix=prefix):
                put(self.old, prefix+" 80%。")
                put(self.new, prefix+" 80%。")
                self.plan["files"][0]["allow"] = []
                self.plan["claims"] = [dict(id="R1", batch="indoor-A", targets=[["saved.md", prefix]])]
                put(self.config, self.plan)
                result = json.loads(self.cli().stdout)
                self.assertEqual(result["status"], "no_flag" if prefix == "成功率为" else "review")
                if result["issues"]:
                    self.assertEqual(result["issues"][0]["check"], "ambiguous")

    def test_half_up_and_counts(self):
        for value, a,b in [("16/20.",16,20), ("８０％",16,20), ("16 / 20（80%）",16,20),
                           ("12.5%",1,8), ("13%",1,8), ("33.3%",1,3), ("０%",0,3),
                           ("We succeeded in 3/4.",3,4), (r"80\%",16,20)]:
            self.assertEqual(inspect_value(value,a,b),"matched",value)
        for value in ["4/5","16/21","16/20 (81%)","75%","80.01%"]:
            self.assertEqual(inspect_value(value,16,20),"mismatch",value)
        for value in ["80% 或 90%", "75–80%", "16/0", "超过80%", "见图", "仅80个百分点",
                      "1/2/3","not 80%","约 80%±2","15/20 和 16/20","-80%","0.8","10 ms，80%"]:
            self.assertEqual(inspect_value(value,16,20),"ambiguous",value)


class Local(unittest.TestCase):
    def test_actor_and_voice(self):
        for a,b in [("我们估计变化幅度。","他们估计变化幅度。"), ("We recalibrated it.","Lee recalibrated it."),
                    ("We collected data.","They collected data."),("We measured it.","It was measured by Li."),
                    ("Samples were collected.","We collected samples."), ("我们做了实验。","在室内，由李某完成实验。")]:
            self.assertEqual(review(dict(original=a,candidate=b))["status"],"review",b)
        for a,b in [("We detected drift.","Drift was detected."),("我们观察到了变化。","观察到了变化。")]:
            result=review(dict(original=a,candidate=b))
            self.assertEqual(result["status"],"no_flag",b)
            self.assertEqual(result["style_notes"],[{"check":"author"}])
        risk=review(dict(original="我们记录了20次。",candidate="记录了30次。"))
        self.assertEqual(risk["status"],"review")
        self.assertEqual(risk["style_notes"],[{"check":"author"}])

    def test_local_limitation(self):
        for a,b,key in [("我们未测功耗，只测了时延。","我们测了功耗，未测时延。","negation_target"),
                        ("We found no difference. We did not intervene.","We found a difference. We did not intervene.","negation_target"),
                        ("只观察到同步变化。", "观察到同步变化。","restriction"),
                        ("测试集误差为2 mm。","训练集误差为2 mm。","data_split")]:
            self.assertIn(key,[i["check"] for i in review(dict(original=a,candidate=b))["issues"]])
        for a,b in [("我们未测功耗，测了时延。","我们测了时延，未测功耗。"),
                    ("We tested power but not accuracy.","We did not test accuracy but tested power."),
                    ("We measured test accuracy.","We measured accuracy on the test set.")]:
            self.assertEqual(review(dict(original=a,candidate=b))["status"],"no_flag",b)

    def test_readback_route(self):
        for request in ("只核对新旧稿的差异，标出改到范围外的段落。","刚才为什么把‘提高’改成‘较高’？",
                        "Verify the saved revision against the updated table. Don't rewrite results.",
                        "核查已保存稿，有没有漏改的旧值？", "二稿表2变了，复查摘要和图注，别改原文。"):
            self.assertEqual(plan(request),dict(mode="specialist",read=["references/handoff.md"]))
        self.assertEqual(set(plan("根据更新后的表格只改摘要，结果段列待办。")["read"]),
                         {"references/handoff.md","references/paper-writing.md"})
        self.assertEqual(set(plan("把这段实验结果讲给非本领域读者，保留我的语气。")["read"]),
                         {"references/paper-writing.md","references/style.md"})


if __name__ == "__main__":
    unittest.main()
