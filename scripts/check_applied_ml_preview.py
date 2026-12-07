"""Verify the rendered ML course at a root or a GitHub Pages subpath."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.images = set()
        self.links = set()
        self.toggles = 0
        self.solutions = 0
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "a" and attrs.get("href"):
            self.links.add(attrs["href"])
        if tag == "img" and attrs.get("src"):
            self.images.add(attrs["src"])
        if tag == "button" and "solution-toggle" in classes:
            self.toggles += attrs.get("aria-expanded") == "false"
        if tag == "div" and "solution-content" in classes:
            self.solutions += "hidden" in attrs


def local_path(url, prefix):
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc:
        if not prefix or not parsed.path.startswith(prefix + "/"):
            return None
    path = unquote(parsed.path)
    if path.startswith(prefix + "/") and prefix:
        path = path[len(prefix):]
    return path


def check(output, prefix):
    section = output / "applied-ml"
    expected = sorted(p.stem for p in (ROOT/"content"/"applied-ml").glob("week-*-lesson-*.md"))
    if not expected:
        raise ValueError("No course source lessons")
    index_path = section/"index.html"
    if 'class="lesson-content applied-ml-toc"' not in index_path.read_text(encoding="utf-8"):
        raise ValueError("Missing rendered ML table of contents")
    index = Page(index_path)
    links = {local_path(link, prefix) for link in index.links}
    for slug in expected:
        if f"/applied-ml/{slug}/" not in links:
            raise ValueError(f"{slug}: missing from course index")
        page = Page(section/slug/"index.html")
        if page.toggles != 20 or page.solutions != 20:
            raise ValueError(f"{slug}: unexpected rendered solution count")
        images = {local_path(src, prefix) for src in page.images}
        figures = sorted(path for path in images if path and path.startswith("/images/applied-ml-"))
        if len(figures) != 6:
            raise ValueError(f"{slug}: expected six rendered course figures, got {len(figures)}")
        for path in figures:
            if not (output/path.lstrip("/")).is_file():
                raise ValueError(f"{slug}: missing built image {path}")
    print(f"ML preview: {len(expected)} linked lessons, "
          f"{6*len(expected)} figures, {20*len(expected)} collapsed solutions")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--prefix", default="")
    args = cli.parse_args()
    check(args.output,args.prefix.rstrip("/"))
