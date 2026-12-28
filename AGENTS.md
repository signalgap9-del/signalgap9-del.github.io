# AGENTS.md — public portfolio/site

## Verification

```bash
python tools/validate_site.py
```

A change is not done until the validator passes and the user-visible page has been inspected locally or in a browser preview.

## Dates

Publication dates have exactly one source of truth each; never hand-edit a date token in committed HTML.

- **Writing articles**: frontmatter `pubDate` in `src/content/writing/<slug>.md`. Displayed as month-year (`DEC 2026`) in the article byline and in `writing/index.html` card badges.
- **Project date labels**: `data/project-dates.json` (with the evidence for each date). Displayed in `projects/<slug>.html` meta lines as `Jun 2026` or a range like `Sep 2026 – Present`. Never a bare year — year-only dates read as stale.

Workflow when adding or re-dating an article:

```bash
# 1. set pubDate in src/content/writing/<slug>.md (npm run new:article scaffolds this)
# 2. if the article is newly published (draft flipped off), regenerate its page:
npm run publish:writing    # astro build + copies dist/writing/*.html into writing/
# 3. propagate every date badge into the hand-written shell pages:
python tools/sync_dates.py
# 4. verify:
python tools/validate_site.py
```

Sitemap freshness: after any content change, run `python tools/update_sitemap.py` before committing — it regenerates `sitemap.xml` lastmod values from git history (the honest freshness signal Google uses for crawl priority). Never hand-edit sitemap lastmod. Note: there is no legitimate API for periodic indexing requests — sitemap accuracy is the real lever.

`sync_dates.py` rewrites: `writing/index.html` card badges, `writing/<slug>.html` byline tokens (so committed HTML stays correct even if a rebuild was skipped), and `projects/<slug>.html` meta dates from the registry. It is deterministic and idempotent; `--check` exits 1 when anything is out of sync. Machine-readable ISO dates in meta tags/JSON-LD are not badges and stay ISO. Career and education dates in `experience/`, `resume.html`, and the homepage timeline are content, not publication badges — do not sync them.

## Public-fact constraints

- Current employer (since Jan 2027): ingkle — the user is an AI Engineer there, and ingkle MAY be named publicly. Verified facts: ingkle is a manufacturing data/AI software company (industrial data platform, PLC/equipment connectivity, MES/ERP/QMS integration, AI/ontology work) — NOT a semiconductor equipment manufacturer. Frame the work as physical AI for autonomous process operation of precision machining lines producing hard-to-cut semiconductor equipment parts, under Korean national government-funded R&D programs (user-verified domain 2026-12-28: the Hana Materials consortium project — ultrasonic hybrid machining of SiC/ceramic parts; NOT wet-process/fab-side equipment). Concrete vocabulary: fault detection and predictive maintenance over high-rate CNC/PLC telemetry (spindle load, vibration, ultrasonic-assisted cutting power); solver-verified parameter adjustments checked against operating envelopes and interlock constraints; evaluation infrastructure on frozen process-trace fixtures. The user works at the equipment layer itself — NOT the MES/ERP/QMS integration side of the platform business, and NOT the wafer/fab-side process-control world (virtual metrology, wafer quality prediction): the context is semiconductor manufacturing EQUIPMENT makers, the machines themselves. Never frame it as semiconductor materials/devices research. Never write vague abstractions ('checked execution rather than plausible text') when the concrete mechanism is known.
- Former employer (Nov 2026 – Dec 2026): a small AI startup building manufacturing design software. NEVER write its name in any public artifact — the founder is sensitive. Public reference only: "AI startup" or "AI startup building manufacturing design software".
- Current role title: "AI Engineer" at ingkle. Never use "Lead AI Engineer" anywhere for the startup stint either — a one-month tenure makes the title read inflated (user directive). Never use compound slash titles.
- Personal work must be labeled "independent research", "independent project", or "open source" and must not be tied to any employer.

## Writing bar

All public copy follows the professional-writing-gate: established terminology only, measured claims, limitations stated, evidence linked, no keyword stuffing or coined buzzword compounds. No em-dashes as clause connectors in prose (user directive 2026-12-29) — restructure with colons, commas, parentheses, or periods; project/role title separators are exempt. Em-dash overuse reads as AI-generated slop. Resume content must be derived from polished public writing and verified project artifacts, not invented ad hoc.

## Resume PDF naming exception (user directive 2026-12-27)

The downloadable PDF resume is a job-application document recruiters carry, not public web copy. It MUST use the real former-employer name (AinX) — matching the private print-resume rule. The anonymization rule applies to blog posts, articles, and public web prose. resume-print.html is the PDF build template and is exempted in tools/validate_site.py; resume.html and all other public pages stay anonymized.
