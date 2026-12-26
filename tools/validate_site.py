#!/usr/bin/env python3
from pathlib import Path
import json
import re
import sys
from urllib.parse import unquote, urlsplit

# error messages contain typographic characters (·, —); never crash on non-UTF-8 consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIRS = ["writing", "projects", "research", "artifacts", "experience"]
TEXT_FILES = sorted(
    list(ROOT.glob("*.html"))
    + [p for directory in CONTENT_DIRS for p in (ROOT / directory).glob("*.html")]
    + [ROOT / "README.md", ROOT / "llms.txt"]
)

FORBIDDEN = [
    (re.compile(r"\bainx\b", re.I), "employer name must never appear in public artifacts"),
    # ingkle rule retired 2026-12-21: user joined ingkle as AI Engineer.
    (re.compile(r"Applied AI\s*(?:&amp;|&)\s*Full-Stack", re.I), "compound slash-style title is banned"),
    (re.compile(r"semiconductor equipment makers?", re.I), "do not tie semiconductor equipment customers to the employer"),
    (re.compile(r"automotive OEM", re.I), "do not tie automotive OEM customers to the employer"),
    (re.compile(r"cutting-edge|revolutionary|best-in-class", re.I), "unverifiable superlative"),
]

errors = []

for path in TEXT_FILES:
    if not path.exists():
        continue
    rel = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8")
    for pattern, reason in FORBIDDEN:
        # User directive 2026-12-27: resume-print.html is the job-application PDF
        # template (a private-style document recruiters carry), not public web copy —
        # the real employer name is required there. Blog posts and public pages
        # remain covered by the employer-name rule.
        if rel == "resume-print.html" and "employer name" in reason:
            continue
        match = pattern.search(text)
        if match:
            line = text[: match.start()].count("\n") + 1
            errors.append(f"{rel}:{line}: forbidden text `{match.group(0)}` — {reason}")

for path in sorted(ROOT.glob("*.html")) + [p for directory in CONTENT_DIRS for p in sorted((ROOT / directory).glob("*.html"))]:
    if path.name.startswith("google"):
        continue
    rel = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8")
    if not re.search(r"<title>[^<]+</title>", text):
        errors.append(f"{rel}: missing <title>")
    if not re.search(r'<meta\s+name="description"\s+content="[^"]+"', text):
        errors.append(f"{rel}: missing meta description")
    h1s = re.findall(r"<h1[\s>]", text)
    if len(h1s) != 1:
        errors.append(f"{rel}: expected exactly one <h1>, found {len(h1s)}")

    for href in re.findall(r'href=["\']([^"\']+)["\']', text):
        if href.startswith(("#", "mailto:", "tel:", "javascript:", "http://", "https://", "//")):
            continue
        target_path = unquote(urlsplit(href).path)
        if not target_path:
            continue
        if target_path.startswith("/"):
            target = ROOT / target_path.lstrip("/")
        else:
            target = path.parent / target_path
        if target_path.endswith("/") or target.is_dir():
            candidate = target / "index.html"
        else:
            candidate = target
        try:
            resolved = candidate.resolve()
            resolved.relative_to(ROOT.resolve())
        except (OSError, ValueError):
            errors.append(f"{rel}: internal href escapes site root `{href}`")
            continue
        if not resolved.exists():
            errors.append(f"{rel}: broken internal href `{href}`")

for path in sorted((ROOT / "writing").glob("*.html")):
    if path.name in {"index.html", "roadmap.html"}:
        continue
    rel = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8")
    lower = text.lower()
    if 'class="abstract"' not in lower and "class='abstract'" not in lower:
        errors.append(f"{rel}: missing publication abstract block")
    headings = " ".join(re.sub(r"<[^>]+>", " ", h).lower() for h in re.findall(r"<h[23][^>]*>.*?</h[23]>", text, re.S))
    if not re.search(r"limitation|limits|trade-off|caveat", headings):
        errors.append(f"{rel}: missing explicit limitations section")
    if not re.search(r"references|sources|evidence map|citations", headings):
        errors.append(f"{rel}: missing references/sources section")

# --- publication date badge consistency -------------------------------------
# Single source of truth: frontmatter pubDate in src/content/writing/<slug>.md
# for articles, data/project-dates.json for project date labels.
# Visible publication date badges must use month-year format ("DEC 2026" in
# writing badges, "Jun 2026" in project metas) and match the source exactly.
# Machine-readable ISO dates in meta tags / JSON-LD are not badges and are
# out of scope for these checks.

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import sync_dates
except ImportError:  # pragma: no cover - defensive; sync_dates ships in the same directory
    sync_dates = None

if sync_dates is not None:
    articles = sync_dates.load_articles()
    MONTH_YEAR_RE = re.compile(r"^(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) \d{4}$")

    # 1. writing/index.html pub cards: badge lead token must equal frontmatter month-year
    index_path = ROOT / "writing" / "index.html"
    if index_path.exists():
        rel = index_path.relative_to(ROOT).as_posix()
        text = index_path.read_bytes().decode("utf-8")
        cards = list(sync_dates.CARD_RE.finditer(text))
        total_pub_links = len(re.findall(r'<a class="pub" href="/writing/', text))
        if len(cards) != total_pub_links:
            errors.append(f"{rel}: {total_pub_links} pub cards present but only {len(cards)} parseable; card markup must be `<a class=\"pub\" href=\"/writing/<slug>.html\">` followed by `<span class=\"meta\">`")
        for card in cards:
            slug = card.group(2)
            badge = card.group(3)
            lead = badge.split("·", 1)[0].strip()
            article = articles.get(slug)
            if article is None:
                errors.append(f"{rel}: card for /writing/{slug}.html has no frontmatter source in src/content/writing/")
                continue
            expected = article["badge"]
            if lead != expected:
                errors.append(f"{rel}: {slug} badge `{lead}` does not match frontmatter pubDate `{expected}` — run python tools/sync_dates.py")
            elif not MONTH_YEAR_RE.match(lead):
                errors.append(f"{rel}: {slug} badge `{lead}` is not month-year format (e.g. DEC 2026)")

    # 2. writing/<slug>.html bylines: first date token must equal frontmatter month-year
    for path in sorted((ROOT / "writing").glob("*.html")):
        if path.name in {"index.html", "roadmap.html"}:
            continue
        rel = path.relative_to(ROOT).as_posix()
        slug = path.stem
        article = articles.get(slug)
        if article is None:
            errors.append(f"{rel}: no frontmatter source src/content/writing/{slug}.md for committed page")
            continue
        text = path.read_bytes().decode("utf-8")
        meta = sync_dates.ARTICLE_META_RE.search(text)
        if meta is None:
            errors.append(f"{rel}: missing article-meta byline")
            continue
        token = sync_dates.ARTICLE_DATE_RE.search(meta.group(2))
        if token is None:
            errors.append(f"{rel}: article-meta byline carries no publication date token")
            continue
        if token.group(0) != article["badge"]:
            errors.append(f"{rel}: byline date `{token.group(0)}` does not match frontmatter pubDate `{article['badge']}` — run python tools/sync_dates.py or npm run publish:writing")

    # 3. projects/<slug>.html meta lines: date token must equal data/project-dates.json label
    try:
        registry = sync_dates.load_project_registry()
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        registry = {}
        errors.append(f"data/project-dates.json: unreadable or invalid — {exc}")
    for path in sorted((ROOT / "projects").glob("*.html")):
        if path.name == "index.html":
            continue
        rel = path.relative_to(ROOT).as_posix()
        slug = path.stem
        text = path.read_bytes().decode("utf-8")
        meta = sync_dates.PROJECT_META_RE.search(text)
        if meta is None:
            errors.append(f"{rel}: cannot parse `<p class=\"meta\">Yunseop Im · <date> · ...` project meta line")
            continue
        token = meta.group(2).strip()
        if slug not in registry:
            errors.append(f"{rel}: no entry in data/project-dates.json for project `{slug}`")
            continue
        expected = registry[slug]
        if token != expected:
            errors.append(f"{rel}: project date `{token}` does not match data/project-dates.json `{expected}` — run python tools/sync_dates.py")
        elif re.match(r"^\d{4}$", token):
            errors.append(f"{rel}: bare year-only project date `{token}` reads as stale; use month-year (e.g. Nov 2026)")
        elif not re.match(r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}( – .+)?$", token):
            errors.append(f"{rel}: project date `{token}` is not month-year format (e.g. Jun 2026 or Sep 2026 – Present)")

if errors:
    print("site validation failed:")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)

print(f"site validation passed ({len(TEXT_FILES)} text artifacts checked)")
