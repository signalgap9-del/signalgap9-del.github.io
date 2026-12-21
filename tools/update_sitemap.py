"""Regenerate sitemap.xml lastmod dates from git history.

Each URL's lastmod is the commit date of the last commit that touched its
source file — the honest freshness signal Google uses for crawl prioritization.
Run after any content change, before commit. Deterministic, idempotent.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://signalgap9-del.github.io"


def url_for(rel):
    rel = rel.replace("\\", "/")
    if rel == "index.html":
        return BASE + "/"
    if rel.endswith("/index.html"):
        return BASE + "/" + rel[: -len("index.html")]
    return BASE + "/" + rel


def priority_for(rel):
    rel = rel.replace("\\", "/")
    if rel == "index.html":
        return "1.00"
    if rel in ("research/index.html", "writing/index.html"):
        return "0.95"
    if rel.startswith("writing/") or rel == "artifacts/index.html":
        return "0.90"
    if rel.startswith("projects/"):
        return "0.85"
    return "0.80"


def collect_pages():
    pages = []
    for dirpath, _dirs, files in os.walk(ROOT):
        rel_dir = os.path.relpath(dirpath, ROOT)
        if rel_dir.startswith(("src", "tools", "dist", "node_modules", ".git", "data")):
            continue
        for f in files:
            if not f.endswith(".html"):
                continue
            if f.startswith(("google", "_")):
                continue
            pages.append(os.path.relpath(os.path.join(dirpath, f), ROOT))
    return sorted(set(pages))


def lastmod_for(rel):
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cs", "--", rel],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out or None
    except subprocess.CalledProcessError:
        return None


def main():
    entries = []
    undated = []
    for rel in collect_pages():
        lm = lastmod_for(rel)
        if lm is None:
            undated.append(rel)
            continue
        entries.append((url_for(rel), lm, priority_for(rel)))

    order = {BASE + "/": 0}
    entries.sort(key=lambda e: (order.get(e[0], 1), -int(e[2].replace(".", "")), e[0]))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, lm, pri in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{url}</loc>")
        lines.append(f"    <lastmod>{lm}</lastmod>")
        lines.append(f"    <priority>{pri}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")

    out = os.path.join(ROOT, "sitemap.xml")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"sitemap.xml: {len(entries)} urls regenerated from git history")
    if undated:
        print(f"note: {len(undated)} pages have no git history yet (new files):")
        for u in undated[:5]:
            print("  -", u)
    return 0


if __name__ == "__main__":
    sys.exit(main())
