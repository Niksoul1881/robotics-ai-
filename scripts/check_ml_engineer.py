"""Structural checks for ML Engineer v2. Test code and review explanations separately."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "content/applied-ml/engineer"


def prose(text):
    text = re.sub(r"(?ms)^(\x60{3}|~~~).*?^\1[^\n]*", " ", text)
    text = re.sub(r"(?ms)^#{1,6} [^\n]*|<[^>]+>|\{\{.*?\}\}|\x60[^\x60]*\x60|\$\$.*?\$\$|\$[^$\n]*\$|https?://\S+", " ", text)
    return len(re.findall(r"[А-Яа-яЁё]+(?:[-‑][А-Яа-яЁё]+)*", text))


def check(text):
    head, sep, body = text.removeprefix("---\n").partition("\n---\n")
    kind = re.search(r"^kind_ml: (core|intro|lab|exam|project)$", head, re.M)
    if not sep or not kind:
        return ["Укажи kind_ml в YAML"]
    errors = []
    if not body.strip() or re.search(r"TODO|FIXME|\[ПРОВЕРИТЬ\]|Lorem ipsum", body, re.I):
        errors.append("пустая глава или заглушка")
    if kind[1] in ("lab", "exam", "project"):
        return errors + [s for s in ("## Задание", "## Как проверить", "## Защита") if s not in body]
    lo, hi, minimum = (4500, 7500, 2500) if kind[1] == "core" else (2500, 4500, 1500)
    theory, boundary, rest = body.partition("## Практика")
    practice, cards, tail = rest.partition("## Карточки")
    count, depth = prose(body), prose(theory)
    if not lo <= count <= hi or depth < minimum:
        errors.append(f"русских слов {count} ({lo}–{hi}), до практики {depth} (минимум {minimum})")
    if not boundary or not cards:
        errors.append("порядок разделов Практика → Карточки")
    for section in ("## Коротко", "## Ты научишься", "## Если не работает", "## Защита", "## Источники"):
        if section not in body:
            errors.append(section)
    if theory.count("Остановись и ответь") < 3:
        errors.append("меньше трёх остановок")
    if "\x60\x60\x60python" not in theory:
        errors.append("нет Python")
    paths = set()
    for tag in re.findall(r'<img\b[^>]*>', theory):
        src = re.search(r'src="(/images/[^"]+)"', tag)
        if not src or not re.search(r'alt="[^"]+"', tag) or not (ROOT / "static" / src[1][1:]).is_file():
            errors.append("проверь путь и alt рисунка")
        else:
            paths.add(src[1])
    if not 5 <= len(paths) <= 8:
        errors.append(f"разных рисунков {len(paths)}")
    blocks = re.split(r"(?m)^### (\d+)\. ", practice)
    if blocks[1::2] != list(map(str, range(1, 21))):
        errors.append("нужны 20 задач по порядку")
    if not 3 <= sum("Обязательно" in b.splitlines()[0] for b in blocks[2::2] if b.strip()) <= 5:
        errors.append("отметь 3–5 обязательных задач")
    for n, task in zip(blocks[1::2], blocks[2::2]):
        question, _, answer = task.partition("<details>")
        if prose(question) < 5 or answer.count("</details>") != 1 or prose(answer.partition("</summary>")[2].partition("</details>")[0]) < 8:
            errors.append(f"неполная задача {n}")
    if not 8 <= len(re.findall(r"(?m)^- \*\*[^\n]+?\*\*\s+\S", tail.split("\n## ")[0])) <= 12:
        errors.append("нужно 8–12 карточек с ответами")
    if body.count("<details>") != body.count("</details>"):
        errors.append("раскрывающиеся блоки не закрыты")
    return errors


if __name__ == "__main__":
    files = [Path(arg) for arg in sys.argv[1:]] or sorted(f for f in COURSE.rglob("*.md") if f.name != "_index.md")
    bad = 0
    for f in files:
        errors = check(f.read_text(encoding="utf-8-sig"))
        if errors:
            print(f.name, *errors, sep=" | ")
            bad += 1
    print(f"ML Engineer: {len(files)} материалов, с замечаниями {bad}")
    sys.exit(bool(bad))
