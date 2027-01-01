# signalgap9-del.github.io

Public engineering portfolio for **Yunseop Im**: verifiable LLM agent systems, post-training infrastructure, operational ontologies, and industrial AI.

Live: https://signalgap9-del.github.io

## Structure

Static site served by GitHub Pages. Shell pages are hand-written HTML/CSS; writing articles are generated from `src/content/writing/*.md` frontmatter through the Astro pipeline (`npm run publish:writing`). Publication and project dates derive from single sources of truth and are propagated by `python tools/sync_dates.py` — see `AGENTS.md` for the workflow.

| Path | Content |
|---|---|
| `/` | Applied AI engineering home: position, contact, current platform work, selected evidence |
| `/research/` | Research program: agent platforms, verification, post-training, operational ontologies |
| `/artifacts/` | Canonical artifact inventory: LISA, research commons, production systems, upstream contributions |
| `/experience/` | Career narrative and evidence-backed experience record |
| `/writing/` | Publication-format technical notes with abstracts, limitations, and references |
| `/projects/` | Detailed case studies behind selected production/open-source systems |
| `/about.html` | Position, current work, evidence map, and current limits |
| `/resume.html` | Concise credential view derived from the public evidence trail |
| `/llms.txt` | Machine-readable site summary for LLM consumers |

## Editorial standard

The site is written for skeptical AI engineers, researchers, and technical recruiters. Public copy must:

- separate implemented, measured, inferred, and planned claims;
- use established terminology rather than coined buzzwords;
- state limitations explicitly;
- cite primary sources where external claims depend on them;
- label personal work as independent research, independent product/project, or open source;
- keep employer and customer details private;
- never tie independent semiconductor-equipment operations research to the user's employer.

## Author

**Yunseop Im** — AI Engineer (starting Jan 2027 at ingkle, working on physical AI for semiconductor equipment operations under Korean national R&D programs). Independent research in LISA on verifiable industrial agent systems.

- GitHub: [github.com/signalgap9-del](https://github.com/signalgap9-del)
- LinkedIn: [linkedin.com/in/yunseop-im-207a7215a](https://linkedin.com/in/yunseop-im-207a7215a)
- Writing: [signalgap9-del.github.io/writing](https://signalgap9-del.github.io/writing/)
- Resume: [signalgap9-del.github.io/resume.html](https://signalgap9-del.github.io/resume.html)

Open to Netherlands, EU, UK, and US AI engineering roles. Eligible for the Dutch Orientation Year (Zoekjaar) visa upon Mar 2027 Georgia Tech M.S. CS graduation; no NL sponsorship needed (IND reduced HSM salary criterion eligible).

## Validation

```bash
python tools/validate_site.py
```

The validation script checks internal links, required metadata, forbidden employer/domain phrasing, and the publication-format blocks required for writing articles.
