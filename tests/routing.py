"""Probe the entry prompt's writing-module selection, without tool use."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

work, rev, dest = sys.argv[1:]
work = Path(work)
exe = next((work/"llama").rglob("llama-completion.exe"))
entry = "skills/paper-submission/SKILL.md"
rule = (Path(entry).read_text(encoding="utf8") if rev == "work" else
        subprocess.check_output(["git","show",rev+":"+entry]).decode())
requests = [
    "根据实验记录写论文结果段。",
    "只解释实验中这个函数的作用。",
    "只修复结论末行孤词。",
    "只画方法图。",
    "改写摘要并核对因果证据。",
    "只查投稿截止时区。",
    "只润色实验结果段，表中有不同分母。",
    "只给 PDF 查参考文献条目。",
    "只改图注英文。",
    "帮我修订把预期结果写成已完成的提案。",
]
question = "逐项判断是否需要读取 paper-writing.md。按输入顺序只输出十个数字，需要为1，跳过为0，不加解释或标点。"
prompt = "<|im_start|>system\n"+rule+"<|im_end|>\n<|im_start|>user\n"+question+"\n"+"\n".join(requests)+"<|im_end|>\n<|im_start|>assistant\n"
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"prompt.txt"
    path.write_text(prompt,encoding="utf8")
    cmd = [str(exe),"-m",str(work/"qwen.gguf"),"-f",str(path),"-c","4096","-n","80","-t","8","--temp","0","--seed","42","--no-display-prompt","--no-conversation","--no-warmup"]
    raw = subprocess.check_output(cmd,stderr=subprocess.DEVNULL,timeout=180).decode().strip()
answer = "".join(raw.removesuffix("[end of text]").split())
expected = "1000101001"
score = sum(a==b for a,b in zip(expected,answer)) if len(answer)==10 and set(answer)<=set("01") else None
result = dict(requests=requests, instruction=question, raw=raw, expected=expected, score=score)
Path(dest).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(raw,score)
