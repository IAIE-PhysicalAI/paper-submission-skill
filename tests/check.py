"""Offline consistency checks, run from the repository root."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

if not __debug__:
    raise SystemExit("Please run without Python optimization flags")
parser = argparse.ArgumentParser()
parser.add_argument('--package', type=Path)
args = parser.parse_args()
skill = Path('skills/paper-submission')
source = (skill/'SKILL.md').read_text(encoding='utf8')
version = re.search(r'version: "([^"]+)"', source)[1]
assert 'V'+version in Path('README.md').read_text(encoding='utf8').splitlines()[2]
assert ('## V'+version) in Path('CHANGELOG.md').read_text(encoding='utf8').splitlines()
for file in [Path('README.md'), Path('CHANGELOG.md'), *Path('best-practices').rglob('*.md'), *Path('examples').rglob('*.md'),
             *Path('tests').rglob('*.md'), *skill.rglob('*.md')]:
    content = file.read_text(encoding='utf8')
    assert content.count('```') % 2 == 0, file
    for link in re.findall(r'\]\(([^:)]+)\)', content):
        target, _, anchor = link.partition('#')
        dest = file.parent/target if target else file
        # On the first build the source tree may already link to the output.
        if args.package and dest.resolve() == args.package.resolve() and not anchor:
            continue
        assert dest.is_file(), (file, link)
        if anchor:
            headings = re.findall(r'^#+ (.+)$', dest.read_text(encoding='utf8'), re.M)
            assert anchor in [x.lower().replace(' ', '-') for x in headings], link
for ref in (skill/'references').glob('*.md'):
    assert ref.relative_to(skill).as_posix() in source, ref
assert 'references/figures/README.md' in source
for folder in (Path('best-practices'), skill/'references/figures'):
    index = (folder/'README.md').read_text(encoding='utf8')
    for page in folder.glob('*.md'):
        if page.name != 'README.md':
            assert f']({page.name})' in index, page
for run, count in [('original',10),('short',6),('holdout',6),('recheck',6),('fresh',6),('act',2)]:
    rows = [json.loads(line) for line in (Path('tests/results')/(run+'.jsonl')).read_text(encoding='utf8').splitlines()]
    cases = {r['case'] for r in rows}
    assert len(cases) == count and len(rows) == 2*count, run
    assert {(r['case'],r['arm']) for r in rows if r['answer'].strip()} == {(c,a) for c in cases for a in 'AB'}
print('Version, links, reference routing and 36 output pairs checked.')
# Recompute entry selection from the recorded replies, without running a model.
for version, batch_score in [('before', 6), ('after', 7)]:
    folder = Path('tests/results')
    batch = json.loads((folder / f'route-{version}.json').read_text(encoding='utf8'))
    singles = json.loads((folder / f'single-{version}.json').read_text(encoding='utf8'))
    expected = '1000101001'
    assert batch['expected'] == ''.join(row['expected'] for row in singles) == expected
    assert batch['requests'] == [row['request'] for row in singles]
    bits = ''.join(batch['raw'].removesuffix('[end of text]').split())
    assert re.fullmatch('[01]{10}', bits)
    assert sum(a == b for a, b in zip(bits, expected)) == batch['score'] == batch_score
    for row in singles:
        answer = row['raw'].removesuffix('[end of text]').strip()
        assert row['correct'] == (answer == row['expected'])
    assert sum(row['correct'] for row in singles) == 4
print('Entry selection scores verified.')
subprocess.run([sys.executable, "-B", "tests/test_revision.py"], check=True)
subprocess.run([sys.executable, "-B", "tests/behavior.py"], check=True)
subprocess.run([sys.executable, "-B", "tests/replay.py"], check=True)
if args.package:
    files = [skill/'SKILL.md', skill/'agents/openai.yaml', *sorted((skill/'references').rglob('*.md'))]
    files.extend([skill/'scripts'/name for name in ('figures.py','route.py','check_edit.py','claim_checks.py','recheck.py')])
    files.append(skill/'assets/act.csv')
    files.extend(skill/'assets/recheck'/name for name in ('before.md','saved.md','plan.json','table.csv'))
    for source_file in files:
        assert not source_file.is_symlink() and source_file.resolve().is_relative_to(skill.resolve())
    expected = {path.relative_to('skills').as_posix() for path in files}
    for doc in (path for path in files if path.suffix == '.md'):
        for target in re.findall(r'\]\(([^:)#]+)(?:#[^)]*)?\)', doc.read_text(encoding='utf8')):
            dest = (doc.parent / target).resolve().relative_to(Path('skills').resolve())
            assert dest.as_posix() in expected, (doc, target)
    with zipfile.ZipFile(args.package, 'x') as out:
        for path in files:
            info = zipfile.ZipInfo(path.relative_to('skills').as_posix())
            info.external_attr = 0o100644 << 16
            out.writestr(info, path.read_bytes().replace(b'\r\n', b'\n'))
    with zipfile.ZipFile(args.package) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == expected
        with tempfile.TemporaryDirectory() as folder:
            archive.extractall(folder)
            installed = Path(folder) / skill.name
            subprocess.run([sys.executable, "-B", "tests/test_revision.py", str(installed)], check=True)
            subprocess.run([sys.executable, "-B", "tests/behavior.py", str(installed)], check=True)
            subprocess.run([sys.executable, "-B", "tests/replay.py", str(installed)], check=True)
    print('SHA256', hashlib.sha256(args.package.read_bytes()).hexdigest())
