"""Собирает офлайн-версию курса в ОДИН html-файл.

Зачем: читать на даче без интернета. Внутрь вшиваются стили и все схемы
(SVG кодируются в base64), поэтому файл открывается двойным кликом и не
требует ни сервера, ни сети.

    python scripts/build_offline.py
"""
import base64
import html
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "offline" / "site"
OUT = ROOT / "offline" / "Промышленный-ML-офлайн.html"

# порядок модулей = порядок в data/program.yaml
yaml_text = (ROOT / "data" / "program.yaml").read_text(encoding="utf-8")
courses = []
cur = None
for line in yaml_text.splitlines():
    m = re.match(r"\s*- id: (\S+)", line)
    if m:
        cur = {"id": m.group(1), "num": "", "title": "", "lessons": []}
        courses.append(cur)
        continue
    m = re.match(r"\s*num: (\d+)", line)
    if m and cur:
        cur["num"] = m.group(1)
        continue
    m = re.match(r'\s*title: "(.+)"', line)
    if m and cur and not cur["title"]:
        cur["title"] = m.group(1)
        continue
    m = re.search(r'num: (\d+), idx: (\d+), slug: "([^"]+)", title: "([^"]+)"', line)
    if m and cur:
        cur["lessons"].append({"num": m.group(1), "idx": m.group(2),
                               "slug": m.group(3), "title": m.group(4)})

# берём стили из собранной страницы урока
sample = next(PUBLIC.glob("*/[0-9]*/index.html"))
sample_html = sample.read_text(encoding="utf-8")
styles = "\n".join(re.findall(r"(?s)<style>(.*?)</style>", sample_html))


def inline_images(block):
    def repl(m):
        src = m.group(2)
        path = PUBLIC / src.lstrip("/").split("?")[0]
        if not path.exists():
            return m.group(0)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        mime = "image/svg+xml" if path.suffix == ".svg" else "image/png"
        return f'{m.group(1)}="data:{mime};base64,{data}"'
    return re.sub(r'(src|href)="(/images/[^"]+)"', repl, block)


sections = []
nav = []
found = 0
included = {}   # "section/slug" -> anchor, чтобы починить внутренние ссылки
for c in courses:
    written = []
    for les in c["lessons"]:
        page = PUBLIC / c["id"] / les["slug"] / "index.html"
        if not page.exists():
            continue
        page_html = page.read_text(encoding="utf-8")
        art = re.search(r'(?s)<article class="lesson-article">(.*?)</article>', page_html)
        if not art:
            continue
        body = art.group(1)
        # заготовки («Урок готовится») в офлайн-файл не берём
        if "Урок готовится" in body:
            continue
        # убираем блок с призывом в телеграм и скрипты
        body = re.sub(r'(?s)<div class="lesson-telegram-cta".*?</div>\s*</div>', "", body)
        body = re.sub(r"(?s)<script.*?</script>", "", body)
        body = inline_images(body)
        anchor = f'les-{les["num"]}'
        included[f'{c["id"]}/{les["slug"]}'] = anchor
        written.append((anchor, les["idx"], les["title"]))
        sections.append(
            f'<section id="{anchor}"><div class="ol-module">Модуль {c["num"]} · '
            f'{html.escape(c["title"])} · урок {les["idx"]}</div>{body}</section>'
        )
        found += 1
    if written:
        items = "".join(
            f'<li><a href="#{a}"><span class="ol-n">{i}</span>{html.escape(t)}</a></li>'
            for a, i, t in written
        )
        nav.append(f'<div class="ol-mod"><b>Модуль {c["num"]}. {html.escape(c["title"])}</b>'
                   f'<ul>{items}</ul></div>')


def fix_links(text):
    """Внутренние ссылки: на включённые уроки — якорь, на остальные — просто текст."""
    def repl(m):
        path = m.group(1).strip("/")
        label = m.group(2)
        anchor = included.get(path)
        if anchor:
            return f'<a href="#{anchor}">{label}</a>'
        # урок ещё не написан или это служебная страница — ссылку убираем
        return label
    return re.sub(r'<a href="/([a-z0-9\-]+/[^"/]+)/?">(.*?)</a>', repl, text, flags=re.S)


body_html = fix_links("".join(sections))

doc = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Промышленный ML — офлайн-версия</title>
<style>
{styles}
body {{ background:#FAFAF9; }}
.ol-wrap {{ display:flex; max-width:1400px; margin:0 auto; gap:32px; padding:24px 20px 80px; }}
.ol-nav {{ width:320px; flex-shrink:0; position:sticky; top:16px; align-self:flex-start; max-height:96vh; overflow:auto;
          background:#fff; border:1px solid #E7E5E4; border-radius:14px; padding:18px; font-size:14px; }}
.ol-nav a {{ color:#1F2937; text-decoration:none; }}
.ol-nav a:hover {{ color:#EA580C; }}
.ol-mod {{ margin-bottom:18px; }}
.ol-mod b {{ font-size:13px; color:#7C2D12; display:block; margin-bottom:8px; }}
.ol-mod ul {{ list-style:none; margin:0; padding:0; }}
.ol-mod li {{ margin-bottom:6px; }}
.ol-mod li a {{ display:flex; gap:6px; align-items:baseline; }}
.ol-n {{ color:#9CA3AF; font-variant-numeric:tabular-nums; min-width:18px; }}
.ol-main {{ flex:1; min-width:0; }}
.ol-main section {{ background:#fff; border:1px solid #E7E5E4; border-radius:16px; padding:28px 32px; margin-bottom:28px; }}
.ol-module {{ font-size:12px; letter-spacing:.06em; text-transform:uppercase; color:#EA580C;
             font-weight:700; margin-bottom:18px; }}
.ol-main .lesson-article h1 {{ font-size:2rem; margin:0 0 20px; }}
.ol-top {{ max-width:1400px; margin:0 auto; padding:28px 20px 0; }}
.ol-top h1 {{ font-family:Montserrat,Arial,sans-serif; font-size:2rem; margin:0 0 6px; }}
.ol-top p {{ color:#6B7280; margin:0; }}
@media (max-width:900px) {{
  .ol-wrap {{ flex-direction:column; padding:16px 12px 60px; }}
  .ol-nav {{ width:auto; position:static; max-height:none; }}
  .ol-main section {{ padding:18px 16px; }}
}}
</style></head>
<body>
<div class="ol-top">
  <h1>Промышленный ML — офлайн-версия</h1>
  <p>Готовых уроков: {found}. Собрано { __import__("datetime").date.today().strftime("%d.%m.%Y") }. Интернет не нужен.</p>
</div>
<div class="ol-wrap">
  <nav class="ol-nav">{''.join(nav)}</nav>
  <main class="ol-main">{body_html}</main>
</div>
</body></html>"""

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(doc, encoding="utf-8")
print(f"уроков в файле: {found}")
print(f"размер: {OUT.stat().st_size / 1024:.0f} КБ")
print(f"файл: {OUT}")
