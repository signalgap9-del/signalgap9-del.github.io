#!/usr/bin/env python3
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIRS = ["writing", "projects", "research", "artifacts", "experience"]
TEXT_FILES = sorted(
    list(ROOT.glob("*.html"))
    + [p for directory in CONTENT_DIRS for p in (ROOT / directory).glob("*.html")]
    + [ROOT / "README.md", ROOT / "llms.txt"]
)

FORBIDDEN = [
    (re.compile(r"\bainx\b", re.I), "employer name must never appear in public artifacts"),
    (re.compile(r"\bingkle\b", re.I), "ingkle must not be used as portfolio positioning evidence"),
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

if errors:
    print("site validation failed:")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)

print(f"site validation passed ({len(TEXT_FILES)} text artifacts checked)")
