---
title: "Control boundaries in Physical AI: why sub-millimeter robotics splits slow agents from fast policies"
description: "December 2026 benchmarks show frontier agents leading everyday robotics while remaining orders of magnitude too slow and coarse for continuous-contact industrial processes. The fix is not a bigger VLA — it is a three-frequency control architecture gated by deterministic oracles."
pubDate: "2026-12-18"
kind: "analysis"
evidence:
  - "synthesis of public December 2026 real-robot benchmarks (Positronic DROID, CurrentDojo, AA-Robotics), peer-reviewed robotic welding and imitation-learning papers, and open-source ROS 2 tooling"
topics:
  - "Physical AI"
  - "World Models"
  - "Agentic Robotics"
  - "Reinforcement Learning"
  - "Industrial AI"
  - "Agent Verification"
abstract: "Analyzes why generalist vision-language-action (VLA) models and cloud reasoning agents fail when applied directly to sub-millimeter industrial processes such as robotic arc welding, using December 2026 latency and accuracy benchmarks alongside peer-reviewed welding control literature. Argues for a three-frequency architecture — slow reasoning agents with simulation gates, fast specialized residual policies over explicit physical features, and deterministic PLC/robot controllers — showing that Physical AI inherits the same verification-first boundary problem as software and CAD agents."
limitations:
  - "This is a design analysis synthesized from public benchmarks, open datasets, and peer-reviewed papers, not an experimental report from a physical welding cell."
  - "Reported latency and success figures for frontier models (e.g., Positronic DROID, CurrentDojo, AA-Robotics) reflect December 2026 snapshots and vary with harness design and reasoning effort."
  - "Transferring simulation-trained policies to live industrial cells requires site-specific safety engineering (ISO 10218 / ISO 13849) beyond the software architecture discussed here."
references:
  - title: "GPT-6.3 Astra on DROID — Positronic Robotics (Dec 14, 2026)"
    url: "https://positronic.ro/gpt-6-3-astra-on-droid"
  - title: "CurrentDojo: Evaluating Frontier LLMs on Real Humanoids and Dexterous Hands — Current Robotics (Dec 2026)"
    url: "https://current-robotics.com/blog/currentdojo"
  - title: "AA-Robotics Real-Robot Leaderboard — Artificial Analysis (Dec 2026)"
    url: "https://www.withplayground.ai/leaderboard/benchmarks/aa-robotics"
  - title: "Agentic Robotics: Real2Sim, Graph-as-Policy, and Sim2Real — UC Berkeley AUTOLab (Nov 2026)"
    url: "https://berkeleyautomation.github.io/agentic-robotics/"
  - title: "InSync: Aligning System 1 and System 2 in Agentic Robotics via Reinforcement Learning"
    url: "https://insync-robotics.github.io/"
  - title: "RoboNeuron: Connecting MCP for LLM Agents with ROS 2 (arXiv 2512.10394)"
    url: "https://arxiv.org/abs/2512.10394"
  - title: "PHOENIX: A physics-informed and data-driven framework for robotic welding (Nature Communications, 2025)"
    url: "https://doi.org/10.1038/s41467-025-60164-y"
  - title: "Teaching robots to weld by leveraging human expertise (Robotics and Computer-Integrated Manufacturing, 2025)"
    url: "https://doi.org/10.1016/j.rcim.2025.103027"
  - title: "SPOT: SE(3) Pose Trajectory Diffusion for Object-Centric Manipulation (ICRA 2025)"
    url: "https://github.com/NVlabs/object_centric_diffusion"
  - title: "Welding sequence optimization for ship structural members using reinforcement learning (Springer, 2026)"
    url: "https://doi.org/10.1007/s44500-026-00028-7"
  - title: "Path Robotics Obsidian — Weld World Model and RL Agent"
    url: "https://www.path-robotics.com/obsidian"
  - title: "Using AI to create Superhuman Robotic Welding — RoboticsTomorrow Q&A with Path Robotics (Dec 2026)"
    url: "https://www.roboticstomorrow.com/article/2026/12/using-ai-to-create-superhuman-robotic-welding/27414"
  - title: "Novarc Technologies NovAI — Adaptive Robotic Welding (Sep 2026)"
    url: "https://www.novarctech.com/company/press/how-ai-and-computer-vision-are-transforming-robotic-welding/"
  - title: "WeldForge: CAD-to-robotic-weld open-source pipeline"
    url: "https://github.com/AntonioMoccia/weldforge"
---

**Contents** [1. Two numbers that kill the naive Physical AI pitch](#1-two-numbers-that-kill-the-naive-physical-ai-pitch) [2. Why generalist VLAs miss sub-millimeter tolerances](#2-why-generalist-vlas-miss-sub-millimeter-tolerances) [3. The three-frequency control stack](#3-the-three-frequency-control-stack) [4. Two different RL problems disguised as one](#4-two-different-rl-problems-disguised-as-one) [5. The cold-start data problem and how practitioners actually solve it](#5-the-cold-start-data-problem-and-how-practitioners-actually-solve-it) [6. The same thesis, one layer closer to physics](#6-the-same-thesis-one-layer-closer-to-physics)

## 1. Two numbers that kill the naive Physical AI pitch

Late-2026 robot benchmarks made a genuine milestone unmistakable. On the [AA-Robotics](https://www.withplayground.ai/leaderboard/benchmarks/aa-robotics) desktop-arm suite, OpenAI's GPT-6.3 Astra reached 96.0/100; on [CurrentDojo](https://current-robotics.com/blog/currentdojo), it led four real-robot embodiments at 67.8% full success; on [Positronic Robotics' DROID benchmark](https://positronic.ro/gpt-6-3-astra-on-droid), it hit 83.9% across 150 everyday tasks. Those results triggered a predictable wave of commentary claiming that specialized robotics policies are obsolete — just wire a frontier multimodal model to a robot arm and let it drive.

Read two more numbers from the same Positronic evaluation before believing that:

- **Median inference latency per call: 5.6 seconds** (p90: 7.8 seconds).
- **Fraction of episode time the arm spends frozen waiting for the model: 72%.** Throughput was 0.61 tasks/minute, compared with 1.83 for a human operator and 2.91 for a dedicated imitation policy (`FLUX-mimic-x`) — nearly 5x slower, before counting cloud API costs or air-gapped factory network constraints.

For picking up a shirt or pouring water, waiting 5.6 seconds is merely slow. For a continuous-contact industrial process such as robotic arc welding — moving at roughly 10 mm/s with an active molten pool — a 5.6-second stall either puts the torch 56 mm off-path or burns straight through the workpiece. The bottleneck is not intelligence. It is physics.

## 2. Why generalist VLAs miss sub-millimeter tolerances

If cloud reasoning models are too slow, the usual counterproposal is to train or fine-tune a generalist Vision-Language-Action (VLA) model end-to-end from camera pixels to robot actions. For household manipulation and coarse pick-and-place, that direction is productive. For precision industrial processes, it runs into two structural walls:

**Spatial precision.** Generalist pixel-to-action tokenization operates comfortably at ~5–20 mm accuracy. Robotic TIG/MIG gap tracking requires **0.3–0.5 mm** alignment. Even dedicated 3D point-cloud segmentation models on public welding datasets commonly land around several millimeters RMS, which is one order of magnitude too coarse to serve as the sole trajectory source.

**Safety and auditability.** An industrial cell worth hundreds of thousands of dollars cannot let an opaque neural network directly emit raw joint trajectories or bypass safety limits. Every parameter change has to be bounded, explainable against a Welding Procedure Specification (WPS), verified for collision and reachability in simulation, and kept physically outside hardwired safety circuits (ISO 10218 / ISO 13849).

What frontier reasoning models *actually* obsoleted is not fast specialized control — it is building a giant monolithic generalist VLA for slow planning, task decomposition, and offline program synthesis.

Production deployments in 2026 confirm this split cleanly. [Path Robotics' Obsidian](https://www.path-robotics.com/obsidian) — trained on tens of millions of welded inches in US factories — does not use a generalist VLA to control the weld bead; it pairs a sub-millimeter 2-camera/4-laser sensor stack with a **Weld World Model** of thermal-fluid welding physics and trains a **reinforcement learning agent inside that world model** for edge execution, reserving VLA/imitation learning for separate part-manipulation and fit-up tasks. Similarly, [Novarc Technologies' NovAI](https://www.novarctech.com/company/press/how-ai-and-computer-vision-are-transforming-robotic-welding/) runs high-speed optical vision directly ahead of the arc to modulate voltage, wire feed, weave amplitude, and travel speed in real time, while factory VLA rollouts (kitting, machine tending, part loading, assembly) stay on manipulation rather than sub-millimeter process control.

## 3. The three-frequency control stack

The architecture that reconciles frontier reasoning with sub-millimeter industrial reality is a strict separation by control frequency — closely aligned with late-2026 **Agentic Robotics** patterns such as UC Berkeley AUTOLab's [Real2Sim → Graph-as-Policy → Sim2Real](https://berkeleyautomation.github.io/agentic-robotics/) pipeline, [InSync](https://insync-robotics.github.io/) (which trains System 2 against a world-state verifier while keeping System 1 frozen), and [RoboNeuron](https://arxiv.org/abs/2512.10394) (MCP-to-ROS 2 middleware):

| Layer | Frequency | Owner | What it actually outputs |
| --- | --- | --- | --- |
| **Slow Brain (System 2)** | 0.1–1 Hz (offline / supervisory) | Local or frontier reasoning agent + operational ontology + simulation gate | Candidate WPS/job selection, CAD-derived seam plans (`WeldForge`), offline sequence plans, exception diagnosis — never raw motor commands |
| **Mid Brain (System 1)** | 10–30 Hz (real-time closed loop) | Specialized vision segmentation → explicit physical feature vector → compact residual policy | **Bounded residual deltas only** (e.g., lateral/vertical offset within ±1 mm, torch angle within ±3°, current within ±10 A) |
| **Fast Reflex (OT Controller)** | 100–1,000 Hz | Industrial robot controller + PLC + laser/touch/arc sensing + hardwired safety PLC | Baseline CAD/laser trajectory execution, 1 ms joint servo control, hardware clamps, E-stop / STO |

Two design choices make this stack work in real cells:

1. **Physical feature bottleneck instead of raw pixels into control.** Rather than feeding raw arc-glare frames directly into a policy network, production vision pipelines segment a small set of physical structures (molten pool, wire, arc, electrode/nozzle, groove edges) and extract deterministic geometric measurements (arc length, pool width, wire-to-groove distances, wire angle). Pairing this low-dimensional state with physics-informed instability forecasting — as demonstrated in *Nature Communications*' [PHOENIX](https://doi.org/10.1038/s41467-025-60164-y) framework — cuts data requirements dramatically and keeps the control loop inspectable.
2. **Offline code synthesis before online autonomy.** Following the AUTOLab Agentic Robotics model, the highest-leverage role for a coding/reasoning agent in a factory cell is offline: generating, testing, and iteratively repairing deterministic robot programs and simulation checks before anything executes on metal, while exposing only narrow, clamped write surfaces (Job No. selection, bounded parameter deltas, verified position-register offsets) at runtime.

## 4. Two different RL problems disguised as one

In industrial welding discussions, "reinforcement learning" is frequently treated as a single model. In practice it is two completely distinct Markov Decision Processes:

**Offline sequence and parameter optimization (distortion minimization).** Given a part with 10–30 weld seams, in what order, direction, and heat-input regime should they be welded to minimize peak thermal distortion and air-travel time? Running thermo-mechanical FEM inside an RL loop is too slow, so practical systems build a fast surrogate (e.g., XGBoost or GNN trained on 200–500 offline FEM simulations) and optimize over it with action-masked discrete RL (`MaskablePPO` / `DQN`) or continuous actor-critic methods (`TD3`). A November 2026 [Springer study](https://doi.org/10.1007/s44500-026-00028-7) on a 22-seam ship-block structure reported reducing peak out-of-plane distortion from 25.37 mm (median random sequence) to 15.86 mm in independent FEM replay.

**Online closed-loop residual correction (10–30 Hz).** Given live vision measurements, laser groove gap, and current/voltage, emit a small bounded delta on top of the baseline trajectory to keep bead width and penetration on target when fit-up varies. Here, starting with classical feedback control (P/PI with hard clamps) and progressing to imitation learning (`ACT`, [SPOT](https://github.com/NVlabs/object_centric_diffusion) object-centric SE(3) diffusion) or conservative offline RL (`IQL`/`CQL`) avoids unsafe live exploration on expensive equipment.

## 5. The cold-start data problem and how practitioners actually solve it

The hardest practical objection to industrial Physical AI is simple: *where does the training data come from when you start with zero recordings from a customer's cell?*

Four pragmatic stages bridge the gap without waiting years:

1. **Public multimodal corpora and synthetic simulation.** Public datasets already cover synchronized welding video, current/voltage waveforms, 3D surface scans, and robot trajectories (including AI Hub's robotic welding dataset, Zenodo Tandem-GMAW and ASIMOW datasets, Kaggle `KemppiPowerImages` with intentional 0–6 mm gap ramps, and Intel's multimodal welding dataset). Meanwhile, offline distortion RL requires zero factory recordings to bootstrap because FEM surrogates are generated in simulation.
2. **Shadow DAQ on existing taught programs.** Recording synchronized robot pose, welder current/voltage, laser profiler, and camera video passively during normal production yields thousands of frames from just a handful of welding runs; video-propagation tools like SAM 2 turn a small set of human-verified keyframes into full segmentation sets.
3. **Operator joystick-delta recording instead of full human mocap.** Putting motion-capture sensors on a human welder creates a hard human-arm-to-6-DOF-robot retargeting problem. Commercial welding automation systems avoid this by running the robot along a baseline path while a skilled operator applies real-time offset nudges via pendant/joystick — logging `(live physical state → operator delta)` directly in the robot's own action space.
4. **Controlled coupon DOE.** Running 30–50 inexpensive scrap-plate coupons with intentional gap and misalignment perturbations generates the off-nominal failure and recovery data that normal production rarely provides.

## 6. The same thesis, one layer closer to physics

Stepping back, Physical AI is not a separate engineering discipline from verifiable software and CAD agents — it is the same control-plane problem under stricter latency and safety laws.

The pattern repeats unchanged across every domain: **separate probabilistic generation from deterministic verification.** In coding agents, the oracle is the compiler and test suite. In CAD agents, it is a geometry kernel checking interference and clearance. In industrial operations, it is typed ontologies, bitemporal audit tables, and SMT solvers checking effectivity invariants. In Physical AI, it is kinematic collision simulators, hard physical clamps, laser metrology, and safety PLCs.

When those boundaries are explicit, an agent system stops looking like an unmanageable pile of tools and becomes one coherent loop: slow reasoning plans and diagnoses inside verified contracts, fast specialized policies handle real-time physics within bounded envelopes, and replayable evidence from every execution feeds the next cycle of model improvement.
