"""Generate and validate the public syllabus from the approved planning tables."""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
plan = (root / 'ML-ENGINEER-PLAN.md').read_text(encoding='utf-8-sig')
stages, weeks, programming = [], [], []
for line in plan.splitlines():
    if not re.match(r'^\| \d', line):
        continue
    cols = [s.strip() for s in line.strip('|').split('|')]
    if len(cols) == 3:
        n, work, exam = cols
        weeks.append(dict(number=int(n), work=work, exam=exam))
        continue
    if cols[0].isdigit():
        n, topic, lab, check, math = cols
        assert all((topic, lab, check, math))
        programming.append(dict(number=int(n), topic=topic, lab=lab, check=check, math=math))
        continue
    label, period, hours, topics, result = cols
    n, title = label.split('. ', 1)
    year, start, end = map(int, re.findall(r'\d+', period))
    assert int(hours) == (end - start + 1) * 10
    topics = re.sub(r'\. ML \d+–\d+$', '', topics).replace('Math ', 'Математика, уроки ')
    stages.append(dict(number=int(n), title=title, year=year, weeks=f'{start}–{end}',
                       hours=int(hours), topics=topics, result=result))
assert [s['number'] for s in stages] == list(range(1, 12))
assert [w['number'] for w in weeks] == [1, 2, 3, 4]
assert [w['number'] for w in programming] == list(range(5, 15))
assert len(programming) * 10 == stages[1]['hours']
assert sorted(map(int, re.findall(r'\b\d{3}\b', ' '.join(w['math'] for w in programming)))) == [251,252,253,254,255,261]
for year in range(1, 4):
    covered = []
    for s in stages:
        if s['year'] == year:
            first, last = map(int, s['weeks'].split('–'))
            covered.extend(range(first, last + 1))
    assert covered == list(range(1, 45))
target = root / 'data/ml_route.json'
data = dict(stages=stages, weeks=weeks, programming=programming)
if '--check' in sys.argv:
    if data != json.loads(target.read_text(encoding='utf8')):
        sys.exit('Run python scripts/ml_route.py to refresh data/ml_route.json')
else:
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print('11 stages, 132 weeks, 1320 hours')
