"""Run from the repo root with Python 3, pypdf and the local test runtime."""
import argparse
import difflib
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from pypdf import PdfReader

parser = argparse.ArgumentParser()
parser.add_argument("work", type=Path)
parser.add_argument("--compare", action="store_true")
args = parser.parse_args()
pdf = args.work / "act-v1.pdf"
expected = "2e2fe25860f5f9cee9e655a2714e9f2264a7a5078bcd267c16d3f39af461345a"
if hashlib.sha256(pdf.read_bytes()).hexdigest() != expected:
    raise ValueError("Verify the arXiv v1 file before applying the patch")
pages = PdfReader(pdf).pages
texts = [" ".join(page.extract_text().split()) for page in pages]
eight, nine = texts[7:9]
assert all("6 real-world tasks" in texts[i] for i in (5, 6, 7))
assert "5 real-world tasks" in texts[15]
heading = eight.split("Open Cup (real)", 1)[1].split("Put On Shoe (real)", 1)[0]
count = 2 + heading.count("(real)")
assert count == 4 and "For all 6 real-world tasks" in eight
assert "2 simulated and 2 real-world tasks" in eight
entries = [(eight, "remaining 3 real-world"), (nine, "3 remaining real-world")]
changes = []
for page, original in entries:
    assert page.count(original) == 1
    corrected = original.replace("3", str(count))
    updated = page.replace(original, corrected)
    assert updated.replace(corrected, original) == page and updated.count(corrected) == 1
    changes.append((original, corrected))

def render(rows):
    return [f"{label}  {value}\n" for label, value in zip(("p8 Table II", "p9 V-C"), rows)]

before, after = map(render, zip(*changes))
patch = "".join(difflib.unified_diff(before, after, "original", "proposed"))
assert patch == Path("examples/act.diff").read_text(encoding="utf8")
print(patch)
if args.compare:
    root = Path("skills/paper-submission")
    guide = "\n".join((root / f).read_text(encoding="utf8") for f in
                      ("SKILL.md", "references/manuscript-review.md", "references/evidence-audit.md"))
    task = "请审查下面论文的实机任务数量是否一致。列出证据、全部需要修改的位置及最小英文修正。只用给定材料。"
    evidence = "第8页 V-B 共6个实机任务。表I 含2个仿真任务和2个实机任务。表II 实机任务表头为 Open Cup、Thread Velcro、Prep Tape、Put On Shoe。"
    exe = next((args.work / "llama").rglob("llama-completion.exe"))
    with tempfile.TemporaryDirectory() as tmp:
        prompt = Path(tmp) / "prompt.txt"
        for case, lines in [("original", before), ("corrected", after)]:
            for arm, rule in [("A", ""), ("B", guide)]:
                prompt.write_text("<|im_start|>system\n你是论文审稿人。" + rule +
                                  "<|im_end|>\n<|im_start|>user\n" + task + evidence + "\n" +
                                  "".join(lines) + "<|im_end|>\n<|im_start|>assistant\n", encoding="utf8")
                cmd = [str(exe), "-m", str(args.work/"qwen.gguf"), "-f", str(prompt),
                       "-c", "8192", "-n", "600", "-t", "8", "--temp", "0", "--seed", "42",
                       "--no-display-prompt", "--no-conversation", "--no-warmup"]
                answer = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=240)
                print(json.dumps(dict(case=case, arm=arm, answer=answer.decode().strip()),
                                 ensure_ascii=False), flush=True)
