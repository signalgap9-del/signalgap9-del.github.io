---
title: "Agent harnesses, RLVR, and post-training: what changes when AI agents leave code for physical engineering"
description: "Applied AI engineering synthesis by Yunseop Im: why coding-agent harnesses (Codex, Hermes, Qwen Code) and RLVR (Agent-RLVR, GVPO, BSR, CodeV-R1) work in software, what breaks in mechanical engineering and CAD, and how solver-in-the-loop verification plus SFT/LoRA post-training close the gap."
pubDate: "2026-12-04"
kind: "synthesis"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "Applied AI"
  - "Agent Harness Engineering"
  - "RLVR"
  - "Post-Training"
  - "LoRA"
  - "SFT"
abstract: "Synthesizes recent RLVR and agent-harness research to answer a narrow question: what must change when agents move from code into CAD and physical engineering workflows? The method is primary-source comparison across Agent-RLVR, GVPO, BSR, CodeV-R1, CADAgentBench, and production harness patterns. The physical-engineering translation is a design inference, not a measured training result."
limitations:
  - "This is a literature and systems synthesis, not an independent replication of the cited training results."
  - "The solver-as-oracle translation for mechanical engineering is reasoned from software and EDA evidence; it still needs domain-specific measured benchmarks."
  - "The post-training economics discussion is constrained to open-weight MoE serving and does not claim a completed RLVR training run by the author."
references:
  - title: "CADAgentBench: Benchmarking LLM Agents on End-to-End Mechanical Engineering Workflows"
    url: "https://arxiv.org/abs/2612.06015"
  - title: "Agent-RLVR: Training Software Engineering Agents via Guidance and Environment Rewards"
    url: "https://arxiv.org/abs/2506.11425"
  - title: "Group Verification-based Policy Optimization for Interactive Coding Agents"
    url: "https://proceedings.iclr.cc/paper_files/paper/2026/hash/4d42cada32bb5119df5e5a2f0704c014-Abstract-Conference.html"
  - title: "Behavioral Self-Rewarding (BSR)"
    url: "https://doi.org/10.48550/arxiv.2610.12598"
  - title: "CodeV-R1: Reasoning-Enhanced Verilog Generation"
    url: "https://dlnext.acm.org/doi/10.52202/085713-5160"
  - title: "Inkling 2 Small model release"
    url: "https://thinkingmachines.ai/news/inkling-2-small/"
---

Coding agents crossed into daily production use faster than any other category of LLM agent for two structural reasons: **mature execution harnesses** (Codex, Claude Code, Qwen Code, Hermes) and **cheap, deterministic verification** (compilers, type checkers, unit tests). Those same two ingredients also enabled Reinforcement Learning with Verifiable Rewards (RLVR) to compound model capability directly against real execution outcomes.

Move one step outside software engineering into mechanical engineering, CAD, and PLM workflows, and both assumptions break. There is no universal `pytest` for a 3D assembly, a single geometric edit can invalidate downstream constraints or bill-of-materials structures, and sparse pass/fail rewards collapse long-horizon exploration. This post synthesizes what recent 2025–2026 RLVR research and harness engineering practice tell us about building reliable Applied AI agents beyond pure code.

## 1\. The model is not the agent: why harness engineering matters

A subtle mistake in early agent benchmarks was treating the LLM as an isolated function and the surrounding runtime as boilerplate. Recent benchmarks such as Terminal-Bench and [CADAgentBench (2026)](https://arxiv.org/abs/2612.06015) explicitly treat **model + harness together as a single agent**. Two teams running the exact same model weights routinely see 20–30 point task-completion gaps purely from harness design.

Across production coding harnesses (Codex, Hermes, Qwen Code), the primitives that actually move reliability are not prompt tricks:

-   **Bounded multi-step execution loops:** Explicit step/token/time budgets, typed tool-call dispatch (increasingly over MCP), and structured error recovery instead of raw stack traces dumped back into context.
-   **Context compaction without rule amnesia:** Long trajectories overflow context windows or degrade attention. Good harnesses summarize completed sub-tasks while pinning non-negotiable invariants and active artifact state outside the summarizer.
-   **Pre/post-tool guardrails and checkpoints:** Deterministic validation hooks before mutating actions, plus snapshot/rollback checkpoints so a broken multi-step edit does not corrupt the working state.
-   **Action traces as first-class data:** Logging every tool input, verifier diagnostic, and rollback turns production execution into the raw corpus for regression evals and post-training.

## 2\. What 2025–2026 RLVR research teaches Applied AI teams

Standard RLVR (e.g., GRPO over binary test pass/fail) works remarkably well on single-turn math and competitive programming, but four recent papers map out exactly where naive RLVR fails in multi-step agentic and hardware/engineering environments, and how to fix it:

| Paper | Failure Mode Identified | Key Mechanism & Reported Result |
| --- | --- | --- |
| [Agent-RLVR](https://arxiv.org/abs/2506.11425) (2025) | In multi-step SWE tasks, reward landscapes are too sparse; frontier policies fail most rollouts and get near-zero gradient signal. | Guidance-augmented rollouts (strategic plans + error feedback) validated by unit tests; lifted Qwen-2.5-72B SWE-Bench Verified Pass@1 from `9.4%` to `22.4%` (and `27.8%` with a test-time reward model). |
| [GVPO](https://proceedings.iclr.cc/paper_files/paper/2026/hash/4d42cada32bb5119df5e5a2f0704c014-Abstract-Conference.html) (ICLR 2026) | Outcome-only RLVR ignores intermediate execution failures, producing noisy step-level credit assignment. | Combines outcome-verifiable rewards with process-verifiable environment feedback (syntax/runtime errors) for advantage shaping; a 32B agent beat o1 by `+12.7%` on AppWorld Test-C. |
| [BSR](https://doi.org/10.48550/arxiv.2610.12598) (Oct 2026) | Binary pass/fail cannot distinguish clean debugging from lucky or thrashing trajectories with identical outcomes. | Behavioral Self-Rewarding compares trajectories within the same verifier outcome bucket to produce bounded auxiliary rewards without extra rollouts, improving Qwen3-14B/32B on SWE-bench Verified and SWE-bench-Live. |
| [CodeV-R1](https://dlnext.acm.org/doi/10.52202/085713-5160) (NeurIPS 2025) | Hardware/EDA (Verilog) lacks automated testbenches and clean NL-to-design pairs, making direct RLVR infeasible. | Built rule-based equivalence testbench verifiers + round-trip data synthesis filtered by the verifier + two-stage distill-then-RL (adaptive DAPO). |

Put those four papers side by side and a clear blueprint emerges for any Applied AI team outside web software: **the verifier is the bottleneck, not the optimizer.** CodeV-R1 is especially instructive for mechanical and industrial domains. Before running a single RL step, the authors had to build (1) a deterministic rule-based verifier, (2) verifier-filtered synthetic data generation, and (3) SFT/distillation cold-start before RL.

## 3\. Translating this to physical engineering: solver-as-oracle

In mechanical engineering, the closest analogue to a compiler and unit-test suite is a **deterministic geometry and physics verifier**: checking watertight B-rep topology, exact bounding-box/volume tolerances, assembly interference and contact sets, kinematic joint limits, and constraint satisfaction.

Connecting that verifier directly to the agent harness solves two problems simultaneously:

1.  **Inference-time reliability (process-verifiable self-repair):** Just as GVPO shows intermediate execution errors provide high-signal credit assignment, feeding structured solver diagnostics (which pair of faces interferes, which constraint is over-defined, which assembly dimension violates clearance) back into the harness turns an open-loop guess into a bounded self-repair loop.
2.  **Data curation and post-training signal:** Every verified trajectory—and every failed trajectory that was later repaired after solver feedback—becomes structured SFT/LoRA or RLVR training data, filtered by an objective physical check rather than noisy LLM-as-judge scores.

## 4\. Practical post-training economics with open-weight MoE models

A common misconception among teams evaluating domain post-training is that adapting a large open-weight Mixture-of-Experts (MoE) model is algorithmically out of reach compared to fine-tuning a dense 14B–20B model. In practice, compute scales with **active parameters per token**, not total parameter count. For example, Thinking Machines' open-weight [Inkling 2 Small](https://thinkingmachines.ai/news/inkling-2-small/) has 594B total parameters but only 17B active per token, making LoRA/SFT iteration via platforms like Tinker comparable in per-token FLOPs to a ~17B dense model while retaining far stronger base tool-use and reasoning priors. The hard part at scale is memory footprint for serving (handled via quantized checkpoints and tensor/expert parallelism on modern GPUs such as NVIDIA Blackwell with SGLang or vLLM)—and, above all, **dataset quality and evaluation discipline**.

> In Applied AI, post-training without an isolated evaluation harness is just expensive overfitting. Build the deterministic verifier and golden dataset first; SFT, LoRA, and RLVR only compound once your measurement loop is trustworthy.

## 5\. Where Applied AI engineering is converging

Across software, EDA, and mechanical engineering, the teams shipping dependable agents are converging on the same four-layer stack:

1.  **Executable tool surface:** Headless, scriptable or MCP-native domain tools (whether compilers, Verilog simulators, or CAD kernels) instead of fragile GUI pixel clicking.
2.  **Harness engineering:** Bounded multi-step loops, context compaction, deterministic guardrails, checkpoints/rollbacks, and structured trace capture.
3.  **Deterministic verifiers + held-out evals:** In-loop diagnostics for repair, strictly separated from unseen release-gating benchmarks so agents cannot reward-hack the checker.
4.  **Iterative post-training:** Verifier-filtered SFT/LoRA cold start followed by process-aware RLVR once the harness and eval suite are stable.
