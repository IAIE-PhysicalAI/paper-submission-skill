"""python tests/corpus.py WORKDIR with test.csv and PeerRead/data."""
import collections
import csv
import json
import re
import sys
from pathlib import Path

base = Path(sys.argv[1])
csv.field_size_limit(10000000)
topics = {
    'ablation': r'\bablat\w*',
    'baseline': r'\bbaselines?\b',
    'cost': r'\b(computational cost|training time|wall.clock|compute budget|runtime)\b',
    'variance': r'\b(random seeds?|standard deviations?|confidence intervals?|error bars?)\b',
    'generalization': r'\b(generali[sz]\w*|out.of.distribution)\b',
    'reproducibility': r'\b(reproduc\w+|replicab\w+)\b',
}
counts = collections.defaultdict(collections.Counter)
papers = collections.defaultdict(set)
seen = set()
robot = {}
def add(group, paper, text):
    papers[group].add(paper)
    counts[group]['reviews'] += 1
    for name, pattern in topics.items():
        counts[group][name] += bool(re.search(pattern, text, re.I))

for path in sorted((base/'PeerRead/data').glob('*/*/reviews/*.json')):
    group = path.parents[2].name
    if group not in ('acl_2017', 'conll_2016', 'iclr_2017'):
        continue
    data = json.loads(path.read_text(encoding='utf8'))
    for review in data.get('reviews') or []:
        text = ' '.join((review.get('comments') or '').split())
        if not text or not review.get('RECOMMENDATION') or review.get('IS_META_REVIEW') or review.get('is_meta_review'):
            continue
        key = group, path.stem, text
        if key not in seen:
            seen.add(key)
            add(group, path.stem, text)

with (base/'test.csv').open(encoding='utf8') as f:
    for r in csv.DictReader(f):
        group = 'iclr_' + r['year']
        key = group, r['review_id']
        if key in seen or not r['initial_review'].strip():
            continue
        seen.add(key)
        paper = r['paper_id']
        groups = [group]
        if re.search(r'\b(robot\w*|visuomotor|tactile|embodied|locomotion|grasping)\b', r['title']+' '+r['abstract'], re.I):
            groups.append('robot_subset')
            robot[paper] = r['year'], paper, r['title'].replace('\n',' ')
        for name in groups:
            add(name, paper, r['initial_review'])
            counts[name]['estimated'] += int(r['initial_review_is_estimated'])
            counts[name]['reply'] += bool(r['rebuttal'].strip())
if len(counts) != 6:
    raise ValueError('Check input files and versions')
with (base/'robot.tsv').open('w',encoding='utf8') as out:
    for year, paper, title in sorted(robot.values()):
        print(year, paper, title, sep='\t',file=out)
print('| 样本 | 稿件 | 评审 | 消融 | 基线 | 成本 | 波动 | 泛化 | 复现 | 估算初评 | 有回复文本 |')
print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
for group, c in sorted(counts.items()):
    print('|',group,'|',len(papers[group]),'|',c['reviews'],'|',*[str(c[k])+' |' for k in topics],
          c.get('estimated','—'),'|',c.get('reply','—'),'|')
