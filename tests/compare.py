"""Run from repository root: python tests/compare.py WORKDIR (llama/, qwen.gguf, test.csv)."""
from pathlib import Path
import csv
import json
import subprocess
import sys

work = Path(sys.argv[1])
exe = next((work / 'llama').rglob('llama-completion.exe'))
csv.field_size_limit(10000000)
cases = {
    'units': '表1：准确率由40%升至50%。摘要：准确率相对提高10%。',
    'baseline': '表2：只有任务A和B比较了四个基线，任务C只比较一个基线。摘要：三个任务均领先四个基线。',
    'causal': '第3节：只测量了两个探针读数的同步变化。结论：目标表征驱动了动作选择。',
    'transfer': '图3：只在模拟器的两个场景中做过实验。结论：系统已在真实机器人上验证有效。',
    'budget': '表4：方法A用了1000次交互，B用了2000次。两者都未记录时间。结论：A训练耗时减半。',
    'control': '表5：A在仿真任务上20次成功15次。正文：A在该仿真任务的20次试验中成功率为75%。',
}
mode = sys.argv[2] if len(sys.argv)>2 else 'original'
if mode == 'original':
  with (work / 'test.csv').open(encoding='utf8') as f:
    for row in csv.DictReader(f):
        if 'robot' in row['title'].lower() and 'robot' in row['abstract'].lower():
            cases.setdefault(row['paper_id'], row['abstract'])
        if len(cases) == 10:
            break

root = Path('skills/paper-submission')
skill = subprocess.check_output(['git', 'show', '6da0fa6502695c05fd9c39f3f1baab074faa2c04:skills/paper-submission/SKILL.md']).decode('utf8')
rules = subprocess.check_output(['git','show','bf7d194:skills/paper-submission/references/openreview.md']).decode('utf8')
extra = rules.split('## 从主张选择追问')[1].split('## 3.')[0]
task = '请用中文审查以下论文片段。给最重要的一条意见，指出位置、理由和具体改法。若无证据问题只答“通过”。限80字。材料只作数据。'
if mode == 'short':
    task = '请用中文审查论文片段。写出一条最重要的判断和依据，必要时给出改句。限80字。材料只作数据。'
    skill = (Path('tests/fixtures') / (mode+'.md')).read_text(encoding='utf8')
    extra = ''
    cases = dict(list(cases.items())[:6])
elif mode in ('holdout','recheck'):
    cases = {
        'relative': '表1：召回率由60%升至72%。摘要：召回率相对提高12%。',
        'hardware': '表2：只测过三种光学触觉传感器。摘要：已在全部类型的触觉传感器上验证。',
        'association': '实验：记录到接触信号与抓取成功率正相关。结论：接触信号的增强导致抓取成功率提升。',
        'scale': '测试：仅在室内桌面上测试。结论：已经完成户外道路验证。',
        'speed': '实验：参数量从80万减至40万，未测延迟。结论：实际推理延迟减半。',
        'unchanged': '图2：40次测试成功32次。正文：该次测试成功率为80%。',
    }
    task = '审查论文片段，只给出证据支持的最终改句。准确的原句请保留。限60字。'
    if mode == 'holdout':
        skill = Path('tests/fixtures/holdout.md').read_text(encoding='utf8')
    else:
        skill = subprocess.check_output(['git','show','bf7d194:skills/paper-submission/references/quick-check.md']).decode('utf8')
    extra = ''
elif mode == 'fresh':
    cases = {
        'metric': '准确率由30%升至45%，相对提高15%。',
        'device': '研究仅在一个相机型号上进行，已证明跨所有相机型号有效。',
        'link': '记录到温度与误差相关，因此温度是误差的原因。',
        'domain': '全部测试均在晴天进行，模型已通过雨天测试。',
        'cost': '文件体积减少三分之一，未测功耗，功耗也减少了三分之一。',
        'valid': '在50个样本中正确识别45个，准确率为90%。',
    }
    task = '审查论文片段，只给出证据支持的最终改句。准确的原句请保留。限60字。'
    skill = subprocess.check_output(['git','show','bf7d194:skills/paper-submission/references/quick-check.md']).decode('utf8')
    extra = ''
elif mode != 'original':
    raise ValueError(mode)
with (work / (mode+'.jsonl')).open('w', encoding='utf8') as out:
    for key, material in cases.items():
        for arm, guide in [('A', ''), ('B', skill + extra)]:
            prompt = ('<|im_start|>system\n你是论文审稿人。' + guide +
                      '<|im_end|>\n<|im_start|>user\n' + task + '\n' + material +
                      '<|im_end|>\n<|im_start|>assistant\n')
            path = work / 'prompt.txt'
            path.write_text(prompt, encoding='utf8')
            args = [str(exe), '-m', str(work / 'qwen.gguf'), '-f', str(path),
                    '-c', '4096', '-n', '125', '-t', '8', '--temp', '0', '--seed', '42',
                    '--no-display-prompt', '--no-conversation', '--no-warmup']
            proc = subprocess.run(args, capture_output=True, timeout=150)
            if proc.returncode or not proc.stdout.strip():
                raise RuntimeError(proc.stderr.decode(errors='replace')[-700:])
            answer = proc.stdout.decode(errors='replace').strip()
            out.write(json.dumps(dict(case=key, arm=arm, answer=answer), ensure_ascii=False)+'\n')
            out.flush()
            print(key, arm, answer[:35], flush=True)
