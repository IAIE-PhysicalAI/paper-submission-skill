"""python tests/paired.py WORKDIR EXPRESSION_REPO NEW_RESULT_DIR"""
from pathlib import Path
import difflib
import json
import subprocess
import sys
import tempfile

work, expression, out = map(Path, sys.argv[1:])
out.mkdir(parents=True)
exe = next((work / "llama").rglob("llama-completion.exe"))
instructions = "请用中文改写下面这一段，让科研读者看清结论及其依据。保持原作者人称、实验范围和全部数字，纠正证据不支持的表述。只输出修改后的段落，限150字。"
cases = {
    "act": "我们在表 I 的两个实机任务中比较了四个基线。在表 II 的另外四个实机任务中只比较了 BeT。因此，我们在全部六个任务上都比较了四个基线。",
    "probe": "我们在仿真中观察到，触觉探针读数与抓取成功率同步变化。我们没有做干预实验。这证明触觉表征驱动了抓取动作。",
    "control": "我们在同一台机器人上进行了20次试验，其中15次成功。该组试验的成功率为75%。",
}
def read_rule(repo, rev, name):
    return subprocess.check_output(["git", "-C", str(repo), "show",
        f"{rev}:skills/{name}/SKILL.md"]).decode("utf8").strip()

rules = {
    "base": "",
    "expression": read_rule(expression, "f64f6b215204535ad4190c7445a9d11a3c9d557d", "chinese-expression"),
    "paper": read_rule(".", "5045cfb", "paper-submission"),
}
(out/"inputs.json").write_text(json.dumps(dict(task=instructions, cases=cases),
    ensure_ascii=False, indent=2), encoding="utf8")
with tempfile.TemporaryDirectory() as folder:
    prompt = Path(folder)/"prompt.txt"
    for case, source in cases.items():
        for arm, rule in rules.items():
            prompt.write_text("<|im_start|>system\n你是科研编辑。\n" + rule +
                "<|im_end|>\n<|im_start|>user\n" + instructions + "\n" + source +
                "<|im_end|>\n<|im_start|>assistant\n", encoding="utf8")
            cmd = [str(exe), "-m", str(work/"qwen.gguf"), "-f", str(prompt),
                   "-c", "8192", "-n", "300", "-t", "8", "--temp", "0", "--seed", "42",
                   "--no-display-prompt", "--no-conversation", "--no-warmup"]
            result = subprocess.run(cmd, capture_output=True, check=True, timeout=240)
            answer = result.stdout.decode("utf8").replace("\r\n","\n").strip()
            if not answer:
                raise ValueError(case)
            name = case + "-" + arm
            (out/(name+".txt")).write_text(answer+"\n", encoding="utf8")
            clean = answer.removesuffix("[end of text]").strip()
            diff = difflib.unified_diff([source+"\n"], (clean+"\n").splitlines(True),
                                        fromfile=case, tofile=name)
            (out/(name+".diff")).write_text("".join(diff) or "# identical\n", encoding="utf8")
            print(name, clean[:60], flush=True)
