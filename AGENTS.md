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

`sync_dates.py` rewrites: `writing/index.html` card badges, `writing/<slug>.html` byline tokens (so committed HTML stays correct even if a rebuild was skipped), and `projects/<slug>.html` meta dates from the registry. It is deterministic and idempotent; `--check` exits 1 when anything is out of sync. Machine-readable ISO dates in meta tags/JSON-LD are not badges and stay ISO. Career and education dates in `experience/`, `resume.html`, and the homepage timeline are content, not publication badges — do not sync them.

## Public-fact constraints

- Never write the employer name. Public reference only: "AI startup" or "AI startup building manufacturing design software".
- Current role title: "Lead AI Engineer" or "lead AI engineer". Never use compound slash titles such as "Applied AI & Full-Stack Engineer".
- Current employer domain is manufacturing design software. Do not present semiconductor equipment makers, automotive OEMs, or equipment telemetry as employer customers or employer work.
- Semiconductor equipment operations are an independent research direction only, framed around AI agents, operational ontologies, equipment data, and verification. Never frame it as semiconductor materials/devices research.
- ingkle is not a semiconductor equipment manufacturer. Verified public description: manufacturing data/AI software company; industrial data platform, PLC/equipment connectivity, MES/ERP/QMS integration, AI/ontology work. Do not use ingkle as portfolio positioning evidence.
- Personal work must be labeled "independent research", "independent project", or "open source" and must not be tied to the employer.

## Writing bar

All public copy follows the professional-writing-gate: established terminology only, measured claims, limitations stated, evidence linked, no keyword stuffing or coined buzzword compounds. Resume content must be derived from polished public writing and verified project artifacts, not invented ad hoc.
