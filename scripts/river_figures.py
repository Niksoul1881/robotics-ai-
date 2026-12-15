"""Rebuild with Python 3.13 and no external packages."""
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parents[1]
src = root / 'static/practice/river.py'
api = runpy.run_path(str(src))
rows, series, rises = (api[k] for k in ('rows', 'series', 'rises'))
a = series(rows, 'A')
assert rises(a, True) == [(7, 4), (8, 8), (11, 0)]
assert rises(series(rows, 'B'), True) == [(7, -2)]
body = (root / 'content/applied-ml/engineer/river.md').read_text(encoding='utf8')
assert src.read_text(encoding='utf8').strip() in body
import subprocess
actual = subprocess.check_output([sys.executable, str(src)], text=True)
assert actual.strip() == body.split('```text\n')[1].split('```')[0].strip()
for points in [[(3, 5), (3, 4)], [(4, 5), (3, 2)]]:
    try:
        rises(points, True)
    except ValueError:
        continue
    raise AssertionError(points)

def diagram(n, title, labels, lines):
    h = 98 + 36 * len(lines)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="{h}" viewBox="0 0 460 {h}">',
           f'<rect width="460" height="{h}" fill="#f1f7f6" rx="14"/>',
           '<g font-family="Arial,sans-serif" fill="#103441" font-size="18">',
           f'<text x="20" y="29" font-weight="bold">{title}</text>']
    for i, line in enumerate([labels] + lines):
        y = 62 + i * 36
        if i % 2:
            svg.append(f'<rect x="10" y="{y-23}" width="440" height="32" fill="#d9ede8" rx="6"/>')
        for x, val in zip([20, 127, 245, 351], line, strict=True):
            svg.append(f'<text x="{x}" y="{y}">{val}</text>')
    svg += [f'<text x="20" y="{h-10}" font-size="15">Учебные данные · время UTC</text>', '</g></svg>']
    text = '\n'.join(svg) + '\n'
    path = root / f'static/images/river-{n}.svg'
    if '--build' in sys.argv:
        path.write_text(text, encoding='utf8')
    assert path.read_text(encoding='utf8') == text

diagram(1, 'Одна ячейка, два адреса', ['Слева','Справа','Час','Уровень'], [
    [i,i-3,t,f'{v} см'] for i,(t,v) in enumerate(a[:3])])
diagram(2,'Из журнала в ряд поста A',['Строка','Пост','Час','Берём'],[
    [i,s,t,f'{v} см' if s=='A' else '—'] for i,(s,t,v) in enumerate(rows,1)])
diagram(3,'Пары перекрываются',['Индекс i','Слева, см','Справа','Разность'],[
    [i,a[i-1][1],a[i][1],f'{v:+} см'] for i,(_,v) in enumerate(rises(a,False),1)])
diagram(4,'Длительность каждого интервала',['Начало','Конец','Прошло','За час'],[
    [t,u,f'{u-t} ч',f'{b-v} см' if u-t==1 else 'нет пары'] for (t,v),(u,b) in zip(a,a[1:])])
diagram(5,'Два возможных хода воды',['Час','Видим','Путь 1','Путь 2'],[
    [8,'92 см',92,92],[9,'—',98,104],[10,'104 см',104,104]])
diagram(6,'Что попадает в отчёт',['Пост','Правило','Пар','Рост ≥ 7'],[
    [s,'за час' if strict else 'любые',len(r),sum(v>=7 for t,v in r)]
    for s in 'AB' for strict in (False,True) for r in [rises(series(rows,s),strict)]])
