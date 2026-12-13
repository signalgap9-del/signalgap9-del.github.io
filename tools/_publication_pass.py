from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

CSS = """
  .abstract { background:#fff; border:1px solid #e0e0e0; border-radius:10px; padding:18px 22px; margin:22px 0 28px; }
  .abstract h2 { font-size:0.78rem; margin:0 0 8px; text-transform:uppercase; letter-spacing:0.1em; color:#777; }
  .abstract p { margin:0 0 8px; }
  .abstract .evidence { color:#666; font-size:0.86em; margin:0; }
  .references li { margin:5px 0; }
"""

DATA = {
"agent-architecture-evals.html": {
"abstract": "Examines production agent architecture as a systems problem rather than a prompting problem: execution cores, reliability boundaries, environment-state evaluation, and recurring harness failure modes. The article compares public open-source artifacts with the author's devin-harness implementation; it does not claim a new controlled benchmark.",
"limitations": [
"The anatomy is a synthesis of selected public systems, not an exhaustive taxonomy of all agent runtimes.",
"pass^k is discussed as an evaluation discipline; this article does not report a new controlled model comparison.",
"devin-harness is the author's own artifact, so its presence here is implementation evidence rather than independent validation."
],
"references": [
("devin-harness repository", "https://github.com/signalgap9-del/devin-harness"),
("production-starter repository", "https://github.com/signalgap9-del/production-starter"),
("UK Government i.AI repositories", "https://github.com/i-dot-ai"),
("Inspect AI evaluation framework", "https://github.com/UKGovernmentBEIS/inspect_ai")
]},
"agent-harnesses-rlvr-engineering.html": {
"abstract": "Synthesizes recent RLVR and agent-harness research to answer a narrow question: what must change when agents move from code into CAD and physical engineering workflows? The method is primary-source comparison across Agent-RLVR, GVPO, BSR, CodeV-R1, CADAgentBench, and production harness patterns. The physical-engineering translation is a design inference, not a measured training result.",
"limitations": [
"This is a literature and systems synthesis, not an independent replication of the cited training results.",
"The solver-as-oracle translation for mechanical engineering is reasoned from software and EDA evidence; it still needs domain-specific measured benchmarks.",
"The post-training economics discussion is constrained to open-weight MoE serving and does not claim a completed RLVR training run by the author."
],
"references": [
("CADAgentBench: Benchmarking LLM Agents on End-to-End Mechanical Engineering Workflows", "https://arxiv.org/abs/2612.06015"),
("Agent-RLVR: Training Software Engineering Agents via Guidance and Environment Rewards", "https://arxiv.org/abs/2506.11425"),
("Group Verification-based Policy Optimization for Interactive Coding Agents", "https://proceedings.iclr.cc/paper_files/paper/2026/hash/4d42cada32bb5119df5e5a2f0704c014-Abstract-Conference.html"),
("Behavioral Self-Rewarding (BSR)", "https://doi.org/10.48550/arxiv.2610.12598"),
("CodeV-R1: Reasoning-Enhanced Verilog Generation", "https://dlnext.acm.org/doi/10.52202/085713-5160"),
("Inkling 2 Small model release", "https://thinkingmachines.ai/news/inkling-2-small/")
]},
"agent-operations-production.html": {
"abstract": "A public-evidence field synthesis on what makes long-running agents product-grade: context management, durable state, execution isolation, permissions, evaluation, recovery, cost control, and auditability. The method is source-by-source comparison of vendor documentation, research papers, operational posts, and public benchmarks; it does not depend on private access to any vendor system.",
"limitations": [],
"references": []
},
"agents.html": {
"abstract": "Artifact report for devin-harness, an operating layer for autonomous coding agents. The article describes the implemented hook, guard, ledger, review-gate, and dispatch mechanisms; the evidence is the open-source repository itself, not an independent evaluation of agent safety.",
"limitations": [
"The artifact shows that deterministic controls can be implemented, not that they prevent every unsafe or incorrect agent action.",
"There is no controlled comparison against uninstrumented agent operation in this article.",
"The corpus and review gates reflect the author's operating model and need external use before broader claims are justified."
],
"references": [
("devin-harness repository", "https://github.com/signalgap9-del/devin-harness"),
("Claude Code permissions documentation", "https://code.claude.com/docs/en/permissions"),
("OpenAI Agents documentation", "https://developers.openai.com/api/docs/guides/agents/running-agents"),
("Model Context Protocol introduction", "https://modelcontextprotocol.io/introduction")
]},
"bounded-deterministic-simulation-patent.html": {
"abstract": "Systems breakdown of US patent application US 2026/0212314 A1: a structure-bounded deterministic simulation design for freight-network operations under congestion. Evidence is the published patent text and the measurements disclosed there; this is not a peer-reviewed validation of the approach outside the described system.",
"limitations": [
"A published patent application is evidence of a disclosed design, not evidence of broad commercial deployment or independent validation.",
"The reported operation-count measurements apply to the described bounded simulation structure and workload model; they should not be generalized to all simulation systems.",
"The Rust argument is an engineering fit analysis, not a controlled language benchmark."
],
"references": [
("US Patent Application US 2026/0212314 A1", "https://patents.google.com/patent/US20260212314A1"),
("Rust ownership model — The Rust Book", "https://doc.rust-lang.org/book/ch04-00-understanding-ownership.html"),
("CADAgentBench, cited here as adjacent evidence for deterministic engineering evaluation", "https://arxiv.org/abs/2612.06015")
]},
"cad-agents-rust-benchmarks.html": {
"abstract": "Research review of two open-source Rust CAD tools and two mechanical-engineering benchmarks. The article uses the benchmark evidence to separate executable parametric modeling, in-loop solver feedback, and isolated final verification; it is a review of public artifacts rather than a rerun of the benchmark suite.",
"limitations": [
"The benchmark results are taken from the cited public benchmark materials and may change as models, harnesses, and task versions evolve.",
"SolidCraft and CADCraft are early open-source tools; their MCP surfaces are useful testbeds but not evidence of production CAD parity.",
"The article does not independently execute CADBench or CADAgentBench tasks."
],
"references": [
("SolidCraft repository", "https://github.com/tangency-labs/solidcraft/"),
("CADCraft repository", "https://github.com/storytold/cadcraft/"),
("CADBench", "https://arxiv.org/abs/2605.10873"),
("CADAgentBench", "https://arxiv.org/abs/2612.06015")
]},
"freightscaler.html": {
"abstract": "Architecture report for FreightScaler, an independent freight-risk intelligence project. Evidence comes from the public repository, deployed application, architecture decision records, and implementation history; the article is a retrospective system report rather than a measured customer case study.",
"limitations": [
"FreightScaler is an independent project, not evidence of large-scale production customer usage.",
"The live deployment demonstrates operability but does not by itself validate the larger scaling axes discussed in the architecture documents.",
"Some optimization and ML components are design or prototype evidence rather than fully mature production behavior."
],
"references": [
("FreightScaler repository", "https://github.com/signalgap9-del/peachtree-dispatch"),
("FreightScaler live deployment", "https://d23c97ytqgl4xu.cloudfront.net/"),
("Google OR-Tools documentation", "https://developers.google.com/optimization"),
("OptiMUS: Scalable Optimization Modeling with (MI)LP Solvers and Large Language Models", "https://arxiv.org/abs/2402.10172")
]},
"graphrag-ecommerce.html": {
"abstract": "Uses e-commerce catalog questions to examine where chunk-and-embed retrieval fails and where graph structure helps. Evidence is bounded by the graphrag-lab artifact: a small reproducible Python/SQLite implementation with tests, not a production commerce benchmark.",
"limitations": [],
"references": [
("graphrag-lab repository", "https://github.com/signalgap9-del/graphrag-lab"),
("GraphRAG: From Local to Global", "https://arxiv.org/abs/2404.16130"),
("vLLM structured-output documentation", "https://docs.vllm.ai/en/stable/")
]},
"manufacturing-ai-agents-verification.html": {
"abstract": "Argues that industrial AI adoption is controlled less by model capability than by two missing layers: operational context and machine-checkable verification. The article is an evidence-informed opinion drawing on manufacturing interoperability standards, industrial ontology work, and recent agent-verification research; it does not claim a completed semiconductor-equipment benchmark.",
"limitations": [
"This is an opinionated synthesis, not a controlled study of manufacturing adoption.",
"The ontology argument is grounded in standards and prior art, but the author's equipment-ontology program is still early and lacks a public measured benchmark.",
"Geometric solver checks are only one verification layer; process, safety, and operational constraints require additional evidence before similar claims can be made.",
"The semiconductor-equipment framing concerns operations and manufacturing context, not semiconductor device physics or materials research."
],
"references": [
("ISA-95 standards committee — Enterprise–Control Integration", "https://www.isa.org/standards-and-publications/isa-standards/isa-standards-committees/isa95"),
("Industrial Ontologies Foundry", "https://www.industrialontologies.org/"),
("OPC Unified Architecture — OPC Foundation", "https://opcfoundation.org/about/opc-technologies/opc-ua/"),
("Agent-RLVR: Training Software Engineering Agents via Guidance and Environment Rewards", "https://arxiv.org/abs/2506.11425"),
("CADAgentBench: Benchmarking LLM Agents on End-to-End Mechanical Engineering Workflows", "https://arxiv.org/abs/2612.06015"),
("vericad artifact", "https://github.com/signalgap9-del/vericad")
]},
"multimodal-agent-architecture.html": {
"abstract": "System report for LivePair, an independent autonomous video-input agent product. The article describes the implemented split-agent architecture, edge session state, metering and billing correctness mechanisms, provider routing, and deployment gates. Evidence is the operating implementation and internal measurements described in the article; no independent audit is claimed.",
"limitations": [],
"references": [
("Cloudflare Durable Objects WebSocket documentation", "https://developers.cloudflare.com/durable-objects/best-practices/websockets/"),
("Cloudflare Durable Object lifecycle documentation", "https://developers.cloudflare.com/durable-objects/concepts/durable-object-lifecycle/"),
("OpenMeter usage-event documentation", "https://openmeter.io/docs/metering/events/usage-events"),
("BigQuery Storage Write API documentation", "https://docs.cloud.google.com/bigquery/docs/write-api-intro")
]},
"onprem-ai-services.html": {
"abstract": "Operational analysis of why enterprise on-premise AI behaves commercially like a service relationship rather than a one-time software install. The argument is based on deployment constraints and operating experience; it is not a market survey or pricing study.",
"limitations": [
"The article is an operational argument, not a quantitative market analysis.",
"Contract structure, buyer maturity, regulatory exposure, and internal platform capacity can change the conclusion materially.",
"The author's evidence is strongest in technical deployment and operations; it should not be read as legal or procurement advice."
],
"references": [
("Running LLM inference on customer GPUs — companion field guide", "/writing/onprem-llm.html"),
("vLLM documentation", "https://docs.vllm.ai/en/stable/"),
("SGLang repository", "https://github.com/sgl-project/sglang")
]},
"onprem-llm.html": {
"abstract": "Field guide to serving LLMs on customer-controlled GPUs: memory management, quantization, guided decoding, prefix caching, quality regression, and operational ownership. Evidence combines official serving-stack documentation, the vLLM paper, and production operating constraints; it is not a universal benchmark across hardware types.",
"limitations": [
"Performance characteristics depend heavily on model, GPU generation, quantization method, prompt distribution, and concurrency; the article does not provide a portable benchmark number.",
"Documentation and implementation details change quickly in vLLM and SGLang, so exact configuration guidance should be rechecked before deployment.",
"The article reflects production operating constraints but does not cover every security, compliance, or procurement requirement."
],
"references": [
("vLLM documentation", "https://docs.vllm.ai/en/stable/"),
("SGLang repository", "https://github.com/sgl-project/sglang"),
("Efficient Memory Management for LLM Serving with PagedAttention", "https://arxiv.org/abs/2309.06180"),
("SGLang memory-cache implementation", "https://github.com/sgl-project/sglang/tree/main/python/sglang/srt/mem_cache")
]},
"oss-stack.html": {
"abstract": "Adoption notes on open-source infrastructure used in production AI systems: serving, tracing, agent orchestration, MCP tools, retrieval, evaluation, and routing. The article is a curated engineering opinion grounded in official documentation and operating experience, not a comprehensive benchmark.",
"limitations": [
"The recommendations are context-dependent and intentionally conservative; they are not a claim that one stack is universally best.",
"The article does not benchmark latency, cost, or quality across the listed tools.",
"Open-source project capabilities and licenses change, so adoption decisions should re-check current documentation."
],
"references": [
("vLLM documentation", "https://docs.vllm.ai/en/stable/"),
("SGLang repository", "https://github.com/sgl-project/sglang"),
("Langfuse documentation", "https://langfuse.com/docs"),
("LangGraph documentation", "https://docs.langchain.com/oss/python/langgraph/persistence"),
("Model Context Protocol introduction", "https://modelcontextprotocol.io/introduction"),
("Ragas documentation", "https://docs.ragas.io/en/stable/"),
("LiteLLM documentation", "https://docs.litellm.ai/docs/")
]},
"postgres-internals.html": {
"abstract": "Database field guide for multi-tenant backends: MVCC visibility, serialization anomalies, lock granularity, EXPLAIN BUFFERS, and Row-Level Security planner behavior. Evidence is grounded in PostgreSQL documentation and production-style failure analysis; examples are explanatory rather than a substitute for reproducing behavior on the target schema.",
"limitations": [
"PostgreSQL planner and locking behavior depends on version, statistics, schema, indexes, data distribution, and concurrency; examples are not universal predictions.",
"The article explains diagnostic reasoning but does not provide a benchmark harness for every claim.",
"Operational migration advice must still be tested against the target production workload and maintenance window."
],
"references": [
("PostgreSQL MVCC introduction", "https://www.postgresql.org/docs/current/mvcc-intro.html"),
("PostgreSQL transaction isolation", "https://www.postgresql.org/docs/current/transaction-iso.html"),
("PostgreSQL explicit locking", "https://www.postgresql.org/docs/current/explicit-locking.html"),
("PostgreSQL EXPLAIN documentation", "https://www.postgresql.org/docs/current/using-explain.html"),
("PostgreSQL Row-Level Security", "https://www.postgresql.org/docs/current/ddl-rowsecurity.html")
]},
"rl-environments-data-engines.html": {
"abstract": "Analyzes the RL-environments hiring wave as evidence that post-training advantage is shifting from annotation volume toward executable tasks, verifiers, trajectory capture, and evaluation discipline. The method is public-evidence synthesis across job specifications, papers, benchmarks, and open-source training infrastructure; it is not a claim about any company's private roadmap.",
"limitations": [],
"references": [
("DeepSeek-R1", "https://arxiv.org/abs/2501.12948"),
("Agent-RLVR", "https://arxiv.org/abs/2506.11425"),
("verl repository", "https://github.com/volcengine/verl"),
("OpenRLHF repository", "https://github.com/OpenRLHF/OpenRLHF"),
("prime-rl repository", "https://github.com/PrimeIntellect-ai/prime-rl"),
("Scale AI RL Environments role specification", "https://scale.com/careers/4729820005"),
("Terminal-Bench 3.0", "https://www.tbench.ai/news/terminal-bench-3-0"),
("awesome-applied-ai-agents source map", "https://github.com/signalgap9-del/awesome-applied-ai-agents")
]},
"tenant-rag.html": {
"abstract": "Explains tenant-isolation choices for multi-tenant retrieval systems: per-user stores, shared stores with server-enforced metadata filters, quota design, and deletion boundaries. Evidence combines production design constraints with the Gemini File Search API contract; it is architecture guidance rather than a benchmark of retrieval quality.",
"limitations": [
"The article does not compare retrieval quality across vector databases or embedding models.",
"Quota figures are provider- and tier-specific and must be rechecked against current pricing and limits before capacity planning.",
"Server-side filter enforcement prevents a class of accidental cross-tenant retrieval, but it is not a complete authorization or compliance design by itself."
],
"references": [
("Gemini File Search documentation", "https://aistudio.google.com/docs/file-search"),
("Gemini File Search document metadata reference", "https://aistudio.google.com/api-reference/file-search/documents"),
("Google AIP-160 list-filter syntax", "https://google.aip.dev/160")
]},
"vericad-oracle-design.html": {
"abstract": "Artifact report for vericad, a verification oracle for CAD-generating agents. The article describes implemented geometric checks, machine-readable failure feedback, verifier tests, and a deliberately narrow RLVR reward boundary. Evidence is the open-source repository and its tests, not a completed demonstration of improved end-to-end CAD generation.",
"limitations": [],
"references": [
("vericad repository", "https://github.com/signalgap9-del/vericad"),
("vericad checker implementation", "https://github.com/signalgap9-del/vericad/blob/9d1de050c88f8138e5331b1d876b85dc928a1c69/vericad/verify.py"),
("vericad verifier tests", "https://github.com/signalgap9-del/vericad/blob/9d1de050c88f8138e5331b1d876b85dc928a1c69/tests/test_verify.py"),
("vericad reward boundary", "https://github.com/signalgap9-del/vericad/blob/9d1de050c88f8138e5331b1d876b85dc928a1c69/vericad/reward.py"),
("CADAgentBench", "https://arxiv.org/abs/2612.06015")
]}
}


def esc_items(items):
    return "\n".join(f"  <li>{x}</li>" for x in items)


def ref_items(items):
    out=[]
    for label,url in items:
        out.append(f'  <li><a href="{url}">{label}</a></li>')
    return "\n".join(out)

for name, cfg in DATA.items():
    path = ROOT / "writing" / name
    text = path.read_text(encoding="utf-8")
    if 'class="abstract"' not in text:
        text = text.replace("</style>", CSS + "</style>", 1)
        block = f'''
<div class="abstract">
<h2>Abstract</h2>
<p>{cfg["abstract"]}</p>
</div>
'''
        text, n = re.subn(r'(<p class="meta"[^>]*>.*?</p>)', r'\1\n' + block, text, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError(f"meta insertion failed for {name}")

    insertion = ""
    if cfg["limitations"]:
        insertion += f'''
<h2 id="limitations">Limitations</h2>
<ul>
{esc_items(cfg["limitations"])}
</ul>
'''
    if cfg["references"]:
        insertion += f'''
<h2 id="references">References</h2>
<ul class="references">
{ref_items(cfg["references"])}
</ul>
'''
    if insertion and 'id="references"' not in text:
        text = text.replace('<div class="cta">', insertion + '\n<div class="cta">', 1)

    path.write_text(text, encoding="utf-8")
    print(f"updated {name}")
