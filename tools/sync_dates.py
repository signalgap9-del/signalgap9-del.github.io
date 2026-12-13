#!/usr/bin/env python3
"""Single-source-of-truth date propagation for the site.

Sources of truth:
  - writing article publication dates: frontmatter `pubDate` in src/content/writing/<slug>.md
  - project date labels: data/project-dates.json

Targets rewritten deterministically (never hand-edit these date tokens):
  - writing/index.html          pub-card badges:  <span class="meta">DEC 2026 · ...</span>
  - writing/<slug>.html         article byline:   <p class="article-meta">... · DEC 2026 · ...</p>
                                (the Astro build writes these too; this script keeps the
                                committed HTML correct even when a rebuild has not run)
  - projects/<slug>.html        project meta:     <p class="meta">Yunseop Im · Jun 2026 · ...</p>

Usage:
  python tools/sync_dates.py           rewrite files in place, report changes
  python tools/sync_dates.py --check   exit 1 if any file differs from its derived state

The script is byte-preserving: files are read and written as raw bytes and only the
targeted date tokens change.
"""
from pathlib import Path
import json
import re
import sys

# output can contain typographic characters (·, –); never crash on non-UTF-8 consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIR = ROOT / "src" / "content" / "writing"
REGISTRY_FILE = ROOT / "data" / "project-dates.json"

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
MONTH_RE = "|".join(MONTHS)

# A leading badge token is only rewritten when it already looks like a date,
# so hand-curated non-date content is never destroyed.
DATE_TOKEN_RE = re.compile(rf"^(?:\d{{4}}|\d{{4}}-\d{{2}}-\d{{2}}|(?:{MONTH_RE}) \d{{4}})$")
ARTICLE_DATE_RE = re.compile(rf"\b\d{{4}}-\d{{2}}-\d{{2}}\b|\b(?:{MONTH_RE}) \d{{4}}\b")
CARD_RE = re.compile(
    r'(<a class="pub" href="/writing/([a-z0-9-]+)\.html"\s*>\s*<span class="meta">)(.*?)(</span>)',
    re.DOTALL,
)
ARTICLE_META_RE = re.compile(r'(<p class="article-meta">)(.*?)(</p>)', re.DOTALL)
PROJECT_META_RE = re.compile(r'(<p class="meta">Yunseop Im · )([^·<]+?)( · )')


def read_raw(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def write_raw(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def parse_frontmatter_scalars(text: str) -> dict:
    """Extract top-level scalar keys from simple YAML frontmatter.

    Only scalar values (`key: value`) are needed here; nested lists are ignored.
    """
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    scalars = {}
    for line in text[3:end].splitlines():
        if line.startswith((" ", "-")) or ":" not in line:
            continue
        key, _, value = line.partition(":")
        value = value.strip().strip('"').strip("'")
        scalars[key.strip()] = value
    return scalars


def month_year(iso_date: str) -> str:
    """'2026-12-04' -> 'DEC 2026' (month-year badge format)."""
    year, month, _day = iso_date[:10].split("-")
    return f"{MONTHS[int(month) - 1]} {year}"


def load_articles(content_dir: Path = CONTENT_DIR) -> dict:
    """Return {slug: {"pubdate": 'YYYY-MM-DD', "draft": bool, "badge": 'MON YYYY'}}."""
    articles = {}
    for md in sorted(content_dir.glob("*.md")):
        scalars = parse_frontmatter_scalars(md.read_text(encoding="utf-8"))
        pubdate = scalars.get("pubDate", "")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", pubdate):
            continue
        articles[md.stem] = {
            "pubdate": pubdate,
            "draft": scalars.get("draft", "false").lower() == "true",
            "badge": month_year(pubdate),
        }
    return articles


def load_project_registry(registry_file: Path = REGISTRY_FILE) -> dict:
    data = json.loads(registry_file.read_text(encoding="utf-8"))
    return {slug: entry["label"] for slug, entry in data.items() if not slug.startswith("$")}


def rewrite_writing_index(text: str, articles: dict, warnings: list) -> str:
    def replace(match):
        prefix, slug, badge, suffix = match.groups()
        article = articles.get(slug)
        if article is None:
            warnings.append(f"writing/index.html: card links /writing/{slug}.html but no frontmatter source exists")
            return match.group(0)
        if article["draft"]:
            warnings.append(f"writing/index.html: card links draft article {slug}")
            return match.group(0)
        canonical = article["badge"]
        if "·" in badge:
            lead = badge.split("·", 1)[0].strip()
            if not DATE_TOKEN_RE.match(lead):
                warnings.append(f"writing/index.html: {slug} badge lead token `{lead}` is not a date; left unchanged")
                return match.group(0)
            new_badge = canonical + " " + badge[badge.index("·"):]
        else:
            new_badge = canonical
        return prefix + new_badge + suffix

    return CARD_RE.sub(replace, text)


def rewrite_article_page(text: str, badge: str) -> str:
    def replace_meta(match):
        open_tag, body, close_tag = match.groups()
        token = ARTICLE_DATE_RE.search(body)
        if token is None:
            return match.group(0)
        new_body = body[: token.start()] + badge + body[token.end():]
        # only the first (publication) date token is rewritten
        return open_tag + new_body + close_tag

    return ARTICLE_META_RE.sub(replace_meta, text)


def rewrite_project_page(text: str, label: str) -> str:
    return PROJECT_META_RE.sub(lambda m: m.group(1) + label + m.group(3), text, count=1)


def sync(check_only: bool = False) -> int:
    articles = load_articles()
    registry = load_project_registry()
    warnings = []

    pending = {}  # path -> rewritten text

    # 1. writing/index.html pub-card badges
    index_path = ROOT / "writing" / "index.html"
    original = read_raw(index_path)
    rewritten = rewrite_writing_index(original, articles, warnings)
    if rewritten != original:
        pending[index_path] = rewritten

    # 2. committed writing/<slug>.html article-meta bylines
    for slug, article in sorted(articles.items()):
        if article["draft"]:
            continue
        page = ROOT / "writing" / f"{slug}.html"
        if not page.exists():
            warnings.append(f"writing/{slug}.html: no committed page for non-draft article (run npm run publish:writing)")
            continue
        original_page = read_raw(page)
        rewritten_page = rewrite_article_page(original_page, article["badge"])
        if rewritten_page != original_page:
            pending[page] = rewritten_page

    # 3. projects/<slug>.html meta date tokens
    for page in sorted((ROOT / "projects").glob("*.html")):
        if page.name == "index.html":
            continue
        slug = page.stem
        if slug not in registry:
            warnings.append(f"projects/{slug}.html: no entry in data/project-dates.json; left unchanged")
            continue
        original_project = read_raw(page)
        rewritten_project = rewrite_project_page(original_project, registry[slug])
        if rewritten_project != original_project:
            pending[page] = rewritten_project

    indexed = {m.group(2) for m in CARD_RE.finditer(read_raw(index_path))}
    for slug, article in sorted(articles.items()):
        if not article["draft"] and slug not in indexed:
            warnings.append(f"writing/index.html: published article {slug} has no card in the index (deliberate or missing)")

    for warning in warnings:
        print(f"warning: {warning}")

    if check_only:
        for path in sorted(pending):
            print(f"would rewrite {path.relative_to(ROOT).as_posix()}")
        if pending:
            print(f"sync_dates --check: {len(pending)} file(s) out of date")
            return 1
        print("sync_dates --check: all date badges in sync")
        return 0

    for path, text in sorted(pending.items()):
        write_raw(path, text)
        print(f"rewrote {path.relative_to(ROOT).as_posix()}")
    print(f"sync_dates: {len(pending)} file(s) rewritten, {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(sync(check_only="--check" in sys.argv[1:]))
