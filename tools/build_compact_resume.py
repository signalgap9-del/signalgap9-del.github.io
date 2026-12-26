# Builds the compact 2-page recruiter PDF (assets/Yunseop_Im_Resume.pdf)
# from resume-print.html, reusing Education/Skills sections from resume.html.
import re, subprocess, os, sys

sys.stdout.reconfigure(encoding='utf-8')

with open('resume.html', encoding='utf-8') as f:
    full = f.read()
edu = re.search(r'<section>\s*<h2>Education</h2>.*?</section>', full, re.S)
skills = re.search(r'<section[^>]*>\s*<h2>Skills</h2>.*?</section>', full, re.S)
edu_html = edu.group(0) if edu else ''
skills_html = skills.group(0) if skills else ''
print('education found:', bool(edu), '| skills found:', bool(skills))

CSS = """
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family:Georgia,'Times New Roman',serif; color:#111; font-size:8.6pt; line-height:1.38; }
  .wrap { max-width:720px; margin:0 auto; }
  h1 { font-size:15pt; font-weight:400; letter-spacing:-.01em; }
  .role { font-size:9pt; color:#333; margin-top:2px; }
  .contact { font-family:Arial,sans-serif; font-size:7.4pt; color:#555; margin-top:5px; }
  .contact a { color:#555; text-decoration:none; }
  header { padding-bottom:8px; border-bottom:1.5px solid #111; margin-bottom:10px; }
  h2 { font-family:Arial,sans-serif; font-size:7.2pt; font-weight:700; letter-spacing:.13em; text-transform:uppercase; color:#555; margin:11px 0 6px; border-bottom:.5px solid #ddd; padding-bottom:2px; }
  .item { margin-bottom:7px; }
  .item .head { display:flex; justify-content:space-between; gap:14px; align-items:baseline; }
  .item h3 { font-size:8.8pt; font-weight:700; }
  .when { font-family:Arial,sans-serif; font-size:6.8pt; color:#666; white-space:nowrap; }
  .sub { font-family:Arial,sans-serif; font-size:7.2pt; color:#666; margin-top:1px; }
  .sub a { color:#1a44c8; text-decoration:none; }
  p.d, ul li { font-size:8.4pt; color:#222; }
  p.d { margin-top:2px; }
  ul { margin:2px 0 0 14px; }
  .summary { font-size:8.6pt; color:#222; }
"""

def item(title, when, sub, desc):
    return ('  <div class="item">\n'
            f'    <div class="head"><h3>{title}</h3><span class="when">{when}</span></div>\n'
            f'    <div class="sub">{sub}</div>\n'
            f'    <p class="d">{desc}</p>\n'
            '  </div>\n')

spine = ''.join([
  item('CPU-Only Reproduction of InSpatio-R2S2R &amp; Latency-Gate Analysis', 'Dec 2026',
    'alphaXiv ml-paper-audits + system report · <a href="https://www.alphaxiv.org/communities/ml-paper-audits/posts/inspatio-r2s2r-s-max-step-latency-ms-gate-checks-only-p95-step-ms-1-399-ms-act">Post</a> · <a href="https://signalgap9-del.github.io/writing/r2s2r-cpu-reproduction.html">Write-up</a>',
    'Reproduced both public MuJoCo suites CPU-only — 4/4 dual-arm PiPER episodes (p95 step 0.013 ms, 0.0 N unwanted contact) — and showed the published gate passes 1,399 ms single-step spikes (108,475&times; p95) with zero warnings.'),
  item('LISA — Laboratory for Industrial and Scientific Agents', 'Open source',
    'Verification control plane + post-training harness · <a href="https://github.com/signalgap9-del/laboratory-for-industrial-and-scientific-agents">Code</a> · <a href="https://signalgap9-del.github.io/writing/vericad-oracle-design.html">Oracle</a> · <a href="https://signalgap9-del.github.io/writing/z3-solver-agent-verification.html">Z3 guide</a>',
    'OpenCASCADE geometric oracle (6 checkers, 9/9 deterministic unit tests), Z3 SMT coupled-envelope gates, hash-chained replayable evidence, MCP server, verifier-filtered SFT/QLoRA/DPO pipeline.'),
  item('LivePair — Autonomous video-input agent system', '2026 – Present',
    'Independent product, solo-built · <a href="https://livepairai.com">livepairai.com</a> · <a href="https://signalgap9-del.github.io/writing/multimodal-agent-architecture.html">Architecture</a>',
    'Real-time multimodal agent (screen/camera/mic in, proactive actions out) on Cloudflare Workers + Durable Objects: split perception/tool-action lanes, per-session lease authorities, persistent structured cognition, per-tenant RAG, lock-free micro-USD billing, public MCP server — cost cut $12 &rarr; $8/hour.'),
  item('NVIDIA/NVSentinel — GPU fault-detection fixes', '2026',
    'Upstream open source, Go/Kubernetes · <a href="https://github.com/NVIDIA/NVSentinel/pull/1533">PR #1533</a> · <a href="https://github.com/NVIDIA/NVSentinel/pull/1535">PR #1535</a>',
    'Two merged PRs: syslog monitor now seeks boot start rather than journal tail after reboots (preserving pre-startup GPU XID events); authored the consolidated HealthEvent data-model reference.'),
  item('FreightScaler — weather-aware freight routing SaaS', 'Jun 2026',
    'Independent project · <a href="https://github.com/signalgap9-del/peachtree-dispatch">Code</a> · <a href="https://signalgap9-del.github.io/projects/freightscaler.html">Case study</a>',
    'Multi-tenant AWS serverless SaaS: NL2Opt 3-agent pipeline (NL &rarr; VRP constraints &rarr; OR-Tools &rarr; explanation), pgvector hybrid RAG, ML delay model behind four fail-closed promotion gates, 24 ADRs.'),
  item('Bounded-Time Deterministic Simulation — US 2026/0212314 A1', 'Published 2026',
    'US patent application · <a href="https://signalgap9-del.github.io/writing/bounded-deterministic-simulation-patent.html">Note</a>',
    'Deterministic bounded-time simulation execution with verifiable state-transition guarantees under strict step-latency constraints.'),
])

exp = ''.join([
  item('AI Engineer, ingkle', 'Jan 2027 –',
    'Full-time · South Korea · manufacturing data/AI software',
    'Build the agent layer for semiconductor wet-process/cleaning equipment operations under Korean government R&amp;D programs — diagnosis over multivariate sensor traces and PLC telemetry, process-knowledge ontology reasoning, human-approved parameter adjustments verified against operating envelopes and interlocks.'),
  item('AI Engineer, AinX', 'Nov – Dec 2026',
    'Full-time · South Korea',
    'Co-developed a Temporal-orchestrated multi-agent platform for mechanical design — engineering changes across 3D CAD, 2D drawings, and CAE configurations over MCP tools, geometric interference/clearance checks gating every mutation on network-isolated customer infrastructure.'),
  item('Software Engineer, AI Systems — independent contractor', '2025 – 2026',
    'Contract · South Korea',
    'Built and operated an LLM support system serving 5,000+ members across 10+ communities; deterministic verification layer cut unsupported claims from 25% to 10% of sampled responses.'),
  item('System Engineer, Namu ICT — Samsung 5G cloud platform', 'May – Nov 2023',
    'South Korea',
    'Diagnosed peak-hour slowdowns across carrier deployments (unindexed queries, pool saturation); automated log extraction, query-regression checks, and OpenStack monitoring.'),
])

edu_c = re.sub(r'font-size:\.92rem;?', '', edu_html)
skills_c = re.sub(r'font-size:\.92rem;?', '', skills_html)

doc = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="description" content="Compact print resume of Yunseop Im, AI engineer — verifiable agent systems, post-training, physical and industrial AI."><meta name="robots" content="noindex"><title>Yunseop Im — Resume</title><style>{CSS}</style></head>
<body><div class="wrap">
<header>
  <h1>Yunseop Im</h1>
  <p class="role">AI Engineer — verifiable agent systems, post-training, physical &amp; industrial AI</p>
  <p class="contact"><a href="mailto:signalgap9@gmail.com">signalgap9@gmail.com</a> · <a href="https://signalgap9-del.github.io">signalgap9-del.github.io</a> · <a href="https://github.com/signalgap9-del">github.com/signalgap9-del</a> · <a href="https://www.linkedin.com/in/yunseop-im-207a7215a/">linkedin.com/in/yunseop-im-207a7215a</a> · South Korea · open to EU/UK/US — Dutch Orientation Year visa expected early 2027, no NL sponsorship needed</p>
</header>
<section><h2>Research interests</h2><p class="summary">Verifiable agent systems for physical and industrial AI: proof-gated execution, post-training, and solver-backed verification over real equipment and engineering data.</p></section>
<section><h2>Selected artifacts &amp; publications</h2>
{spine}</section>
<section><h2>Experience</h2>
{exp}</section>
{edu_c}
{skills_c}
</div></body></html>'''

with open('resume-print.html', 'w', encoding='utf-8') as f:
    f.write(doc)
print('resume-print.html written:', len(doc), 'bytes')

chrome = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
out = os.path.abspath('assets/Yunseop_Im_Resume.pdf')
subprocess.run([chrome, '--headless', '--disable-gpu', '--no-pdf-header-footer',
    '--print-to-pdf=' + out, 'file:///' + os.path.abspath('resume-print.html').replace('\\', '/')],
    capture_output=True, timeout=60)

from pypdf import PdfReader
r = PdfReader('assets/Yunseop_Im_Resume.pdf')
t = ''.join((p.extract_text() or '') for p in r.pages).lower()
print('PDF pages:', len(r.pages), '| ainx:', 'ainx' in t, '| phone:', '9162' in t)
