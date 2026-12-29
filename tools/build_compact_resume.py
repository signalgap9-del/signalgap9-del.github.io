# Exports assets/Yunseop_Im_Resume.pdf from resume-print.html and verifies it.
# ARCHITECTURE (2026-12-29): resume-print.html is the single source of truth for
# print-resume content -- hand-edited, reviewed, verified. Earlier this script
# GENERATED the HTML from embedded content blocks plus regex-extracted sections
# of resume.html; the extraction silently failed (mismatched <h2> text) and the
# embedded blocks drifted stale (wet-process framing, thin entries), producing
# a regressed PDF. Do not reintroduce a second copy of the content here.
import subprocess
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

src = os.path.abspath("resume-print.html")
if not os.path.exists(src):
    sys.exit("FATAL: resume-print.html missing")

with open(src, encoding="utf-8") as f:
    html = f.read()
for banned in ("wet-process", "cleaning equipment", "Co-developed", "research-engineering"):
    if banned.lower() in html.lower():
        sys.exit(f'FATAL: banned framing "{banned}" in resume-print.html -- fix content before exporting')
if "AinX" not in html:
    sys.exit("FATAL: real employer name missing -- the print PDF must use AinX (user directive)")

chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
out = os.path.abspath("assets/Yunseop_Im_Resume.pdf")
url = "file:///" + src.replace(os.sep, "/")
result = subprocess.run(
    [chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
     "--print-to-pdf=" + out, url],
    capture_output=True, timeout=60)
if result.returncode != 0:
    sys.exit("FATAL: chrome pdf export failed: " + result.stderr.decode("utf-8", "replace")[:400])

from pypdf import PdfReader

rd = PdfReader(out)
t = "".join((p.extract_text() or "") for p in rd.pages).lower()
pages = len(rd.pages)
print("PDF pages:", pages, "| ainx:", "ainx" in t, "| wet-process:", "wet-process" in t,
      "| co-developed:", "co-developed" in t, "| size:", os.path.getsize(out))
if pages > 2:
    sys.exit("FATAL: PDF exceeds 2 pages -- tighten density in resume-print.html")
