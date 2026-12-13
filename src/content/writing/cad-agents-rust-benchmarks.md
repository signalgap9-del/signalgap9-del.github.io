---
title: "Open-source Rust CAD tools and agent benchmarks: SolidCraft, CADCraft, CADBench, and CADAgentBench"
description: "Research review by Yunseop Im on pure-Rust MCP-native open-source CAD tools (SolidCraft, CADCraft) and 2026 mechanical engineering AI benchmarks (CADBench, CADAgentBench), examining why in-loop checks fail unseen verifiers and how to evaluate CAD agents properly."
pubDate: "2026-12-04"
kind: "analysis"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "CAD Agents"
  - "SolidCraft"
  - "CADCraft"
  - "CADBench"
  - "CADAgentBench"
  - "Model Context Protocol"
abstract: "Research review of two open-source Rust CAD tools and two mechanical-engineering benchmarks. The article uses the benchmark evidence to separate executable parametric modeling, in-loop solver feedback, and isolated final verification; it is a review of public artifacts rather than a rerun of the benchmark suite."
limitations:
  - "The benchmark results are taken from the cited public benchmark materials and may change as models, harnesses, and task versions evolve."
  - "SolidCraft and CADCraft are early open-source tools; their MCP surfaces are useful testbeds but not evidence of production CAD parity."
  - "The article does not independently execute CADBench or CADAgentBench tasks."
references:
  - title: "SolidCraft repository"
    url: "https://github.com/tangency-labs/solidcraft/"
  - title: "CADCraft repository"
    url: "https://github.com/storytold/cadcraft/"
  - title: "CADBench"
    url: "https://arxiv.org/abs/2605.10873"
  - title: "CADAgentBench"
    url: "https://arxiv.org/abs/2612.06015"
---

For years, AI research in mechanical design was stuck in an awkward gap. Commercial CAD suites were locked behind heavy Windows GUIs and per-seat licensing that made automated evaluation sandboxes painful to run at scale, while academic datasets focused on single-turn sketch-and-extrude generation with no assembly constraints, no physical verification, and no multi-step tool loop.

In 2026, two developments started closing that gap from opposite ends: **pure-Rust, MCP-native open-source CAD tools** built explicitly to be driven by AI agents, and **multi-step, physics-verified benchmarks** that grade real engineering workflows rather than visual similarity. Here is a practical review of the key public tools and papers—and what their failure modes mean for Applied AI engineers.

## 1\. Pure-Rust, MCP-native CAD tools: SolidCraft and CADCraft

Two open-source projects released in 2026 stand out because they treat AI agent interoperability as a first-class interface rather than a brittle GUI macro bolted on afterward:

-   **[SolidCraft](https://github.com/tangency-labs/solidcraft/) (3D parametric CAD in pure Rust):** Implements parametric sketches with its own constraint solver, timeline-based features (extrude, revolve, sweep, loft, fillet, chamfer, shell, draft, holes, threads, patterns, mirror, split/combine), and assemblies with joints, motion studies, contact sets, and interference checks. Crucially, it ships a headless Model Context Protocol server (`solidcraft-cli mcp`) that lets an agent drive design sessions programmatically—and validates itself against an analytic/FreeCAD oracle (75 of 76 public reference parts matching volume, area, center of mass, and bounding box).
-   **CADCraft (2D drafting in pure Rust):** A clean-room AutoCAD-style 2D drafting tool reading DXF (R12–2018) and DWG (via `acadrust`) and exposing its drafting commands to agents over MCP. While still early in commercial parity, it proves out the same agent-first pattern for 2D drawings and drafting automation.

Neither tool claims to replace Siemens NX, CATIA, or SolidWorks in enterprise manufacturing tomorrow. Their importance for Applied AI is architectural: **fast, headless, pure-Rust binaries with native MCP servers turn CAD into an executable sandbox**—just like a Docker container with `cargo test` turned software engineering into a verifiable RL and eval environment. Public comparative runs (such as ModelRift's SolidCraft vs. MitCAD headless MCP benchmarks) already demonstrate agents constructing multi-component assemblies with working revolute joints and grading exported STEP geometry automatically for watertightness, solid/empty probe points, volume, and surface area.

## 2\. What 2026 benchmarks actually reveal: CADBench vs. CADAgentBench

Two landmark 2026 benchmarks clarify what current frontier models can and cannot do in CAD and mechanical engineering:

| Benchmark | Scope & Inputs | Grading & Oracle | Key Empirical Failure Modes |
| --- | --- | --- | --- |
| [CADBench](https://arxiv.org/abs/2605.10873) (May 2026) | `18,000` multimodal samples across 6 families (DeepCAD, Fusion 360, ABC, MCB, Objaverse); 5 input modalities (clean/noisy meshes, single/multi-view renders). | `6` metrics spanning geometric fidelity, executability, and program compactness; STEP families stratified by B-rep face count. | (1) Reconstruction quality degrades sharply with B-rep complexity; (2) CAD-specialized models are brittle under modality shift; (3) model rankings invert across metrics. |
| [CADAgentBench](https://arxiv.org/abs/2612.06015) (Dec 2026) | `200` public end-to-end mechanical engineering tasks grounded in industrial parts and published standards (with perturbed dimensions to block memorization); closed-ended reconstruction + open-ended structural design optimization. | Interactive sandbox with 3D rendering and an in-loop solver, graded by an **isolated rule-based verifier** checking true-scale geometry and unseen load cases. | Strongest frontier agent reaches `75.0%` overall; dense engineering drawings remain hard even with 3D rendering; **design agents overfit in-loop checks and fail the unseen final judge**. |

## 3\. Three engineering takeaways for building CAD & engineering agents

### Takeaway 1: Separate in-loop solver feedback from held-out verification

The sharpest finding in CADAgentBench is that open-ended design agents **overfit the in-loop solver checks and fail the unseen final verifier**. This is the physical-engineering version of a coding agent hardcoding test fixtures. Any serious evaluation harness for engineering agents must keep two separate layers: fast, structured in-loop diagnostics (geometry validity, interference, local constraint checks) that help the agent self-repair, and an isolated held-out verifier (unseen load cases, perturbed tolerances, cross-assembly checks) that the agent never sees during execution.

### Takeaway 2: Never rely on a single metric or VLM-as-judge

CADBench shows that model rankings literally flip depending on whether you score visual renders, executability, or exact B-rep fidelity—and CADAgentBench shows that dense 2D drawings still trip up multimodal agents even when 3D rendering is available. Visual similarity scores and VLM judges miss subtle dimensional, tolerance, or interference defects that break real manufacturing. Executable STEP/B-rep geometric checks and deterministic physics/constraint verifiers should be the primary grading signal, with model judges demoted to secondary diagnostics.

### Takeaway 3: Model + harness + tool design must be co-engineered

When an agent fails a multi-step CAD workflow, the root cause is often not raw spatial reasoning alone—it is an ambiguous tool schema, missing measurement feedback, unhandled autosave/recovery state, or lack of rollback after a failed boolean operation. Open-source Rust CAD tools with native MCP interfaces give researchers and Applied AI engineers a clean, reproducible testbed to study how tool ergonomics, harness guardrails, and post-training interact without proprietary lock-in.

> The path to trustworthy engineering AI is not bigger single-turn mesh generators. It is executable parametric tools, disciplined agent harnesses, and isolated physical verifiers that catch silent overfitting before a design ever reaches production.
