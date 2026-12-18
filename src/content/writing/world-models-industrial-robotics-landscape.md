---
title: "How world models and learned policies actually drive industrial robots: a 2026 field map"
description: "A concrete breakdown of which models are trained on what data, how predictions physically move an industrial robot controller, how leading robotics companies split world models from VLAs, and our first measured benchmark inside LISA."
pubDate: "2026-12-18"
kind: "analysis"
evidence:
  - "primary-source survey of commercial industrial robotics systems (Path Robotics Obsidian, Novarc NovAI, HD Hyundai Robotics, Trener Robotics) and open-source world-model repositories verified December 2026, paired with a reproducible PyTorch + RK4 benchmark implemented in LISA (lisa.world_model)"
topics:
  - "World Models"
  - "Physical AI"
  - "Industrial Robotics"
  - "Reinforcement Learning"
  - "Model Predictive Control"
abstract: "Maps the end-to-end architecture connecting learned models to physical industrial robots — from perception and world models to bounded controller interfaces (Position Registers, external offsets, and ROS 2 drivers). Surveys commercial 2026 deployments alongside the four open-source world-model families (V-JEPA 2, TD-MPC2, Cosmos-Policy, PhysicsNeMo) and GPU physics simulators (MuJoCo Playground 1.0, Newton, Genesis), and reports our first reproducible benchmark in LISA comparing 1-step teacher-forcing against multi-step latent rollout consistency."
limitations:
  - "Commercial company architectures are synthesized from public technical documentation, interviews, and job descriptions as of December 2026, not proprietary source inspection."
  - "The LISA world-model benchmark runs on a deterministic 2-DOF planar manipulator (RK4 Lagrangian dynamics) on CPU; scaling to 6-DOF industrial arms and contact-rich molten-pool physics requires GPU simulation and site-specific safety validation."
  - "Hardware integration paths (Mitsubishi CR800 / PLC / ROS 2 drivers) describe standard industrial control boundaries rather than a certified safety design."
references:
  - title: "Path Robotics Obsidian — Weld World Model and RL Agent"
    url: "https://www.path-robotics.com/obsidian"
  - title: "Using AI to create Superhuman Robotic Welding — RoboticsTomorrow Q&A with Path Robotics (Dec 2026)"
    url: "https://www.roboticstomorrow.com/article/2026/12/using-ai-to-create-superhuman-robotic-welding/27414"
  - title: "Novarc Technologies NovAI — Adaptive Robotic Welding (Sep 2026)"
    url: "https://www.novarctech.com/company/press/how-ai-and-computer-vision-are-transforming-robotic-welding/"
  - title: "NVlabs/cosmos-policy — Fine-Tuning Video Models for Visuomotor Control and Planning (ICLR 2026)"
    url: "https://github.com/nvlabs/cosmos-policy"
  - title: "facebookresearch/vjepa2 — V-JEPA 2, V-JEPA 2.1, and V-JEPA 2-AC"
    url: "https://github.com/facebookresearch/vjepa2"
  - title: "nicklashansen/tdmpc2 — Scalable Model-Based Reinforcement Learning"
    url: "https://github.com/nicklashansen/tdmpc2"
  - title: "NVIDIA/physicsnemo — Open-Source Physics-AI Framework (MeshGraphNet, Transolver, FNO)"
    url: "https://github.com/NVIDIA/physicsnemo"
  - title: "google-deepmind/mujoco_playground — PyTorch Sim-to-Real Toolchain (v1.0, 2026)"
    url: "https://github.com/google-deepmind/mujoco_playground"
  - title: "newton-physics/newton — GPU-Accelerated Multi-Solver Physics Engine (Linux Foundation)"
    url: "https://github.com/newton-physics/newton"
  - title: "Genesis-Embodied-AI/genesis-world — Unified Multi-Physics Simulation Platform"
    url: "https://github.com/Genesis-Embodied-AI/genesis-world"
  - title: "MitsubishiElectric/melfa_ros2_driver — Official ROS 2 Driver for MELFA Industrial Robots"
    url: "https://github.com/MitsubishiElectric/melfa_ros2_driver"
  - title: "LISA — Laboratory for Industrial and Scientific Agents (lisa.world_model)"
    url: "https://github.com/signalgap9-del/laboratory-for-industrial-and-scientific-agents"
---

**Contents** [1. Four models, not one magic neural network](#1-four-models-not-one-magic-neural-network) [2. How AI outputs physically move an industrial robot](#2-how-ai-outputs-physically-move-an-industrial-robot) [3. How leading robotics companies split the stack in 2026](#3-how-leading-robotics-companies-split-the-stack-in-2026) [4. The 2026 open-source world-model and simulator stack](#4-the-2026-open-source-world-model-and-simulator-stack) [5. First measured benchmark in LISA (lisa.world_model)](#5-first-measured-benchmark-in-lisa-lisaworld_model)

## 1. Four models, not one magic neural network

When engineers ask *"what model do you actually train to control an industrial welding or fabrication robot?"*, the mistake is assuming a single end-to-end model handles vision, physics, planning, and motor actuation. In real production cells, the workload splits into **four distinct models**, each trained on different data at a different frequency:

| Role | Trained on | Concrete model family | What it outputs |
|---|---|---|---|
| **1. Perception / Metrology** | Synchronized camera frames (with semi-automated SAM 2 masks) + laser line scans | `YOLOv11-seg` / `SegFormer` (TensorRT, 10–15 ms) + deterministic geometry extractor | Low-dimensional physical state (seam center, root gap, molten-pool width, arc length, wire angle) |
| **2. World Model / Physics Surrogate** | Pre/during/post process transitions `(state_t, action_t) → state_{t+1}` and offline FEM/CFD rollouts | Latent dynamics (`V-JEPA 2-AC`, `TD-MPC2`), video diffusion (`Cosmos-Policy`), or mesh GNN (`PhysicsNeMo` MeshGraphNet / Transolver) | Predicted next physical state, thermal distortion, bead geometry, or cumulative reward value — **1,000x faster than FEM** |
| **3. Control Policy** | Trained **inside the world model** (RL) or on operator joystick-delta demonstrations (IL / Offline RL) | `PPO` / `TD3` / `IQL` residual policy, `CEM`/`MPPI` planner, or `LeRobot ACT` / `SPOT` | **Bounded residual deltas** `(Δy, Δz, Δangle, Δcurrent, Δspeed, Δweave)` — never unconstrained joint torques |
| **4. Supervisory Reasoning Agent** | CAD/STEP geometry, WPS specifications, operational ontology, simulator verdicts | Local or frontier LLM + MCP tools + deterministic simulation gate | Job selection, offline seam sequence, parameter bounds, recovery diagnosis, and audit evidence |

## 2. How AI outputs physically move an industrial robot

A neural network never replaces the 1 ms servo loop inside an industrial controller (such as a Mitsubishi MELFA CR800, FANUC R-30iB, or ABB OmniCore). Touching internal servo loops breaks safety certification and adds nothing because classical industrial controllers already track trajectories to sub-0.1 mm repeatability.

Instead, the AI stack connects through **narrow, hardware-clamped industrial interfaces**:

1. **Nominal path comes from deterministic geometry, not AI.** CAD seam extraction + Hand-Eye calibration ($T_{\text{base}}^{\text{seam}} = T_{\text{base}}^{\text{tcp}} \cdot T_{\text{tcp}}^{\text{cam}} \cdot T_{\text{cam}}^{\text{seam}}$) + laser/touch seam finding establishes the baseline 6-DOF trajectory.
2. **Real-time AI writes bounded offsets only (10–30 Hz).** On a Mitsubishi MELFA cell, the perception + residual policy node computes clamped seam-frame corrections (`Δy ∈ [-1.0, +1.0] mm`, `Δz ∈ [-0.5, +0.5] mm`, `ΔI ∈ [-10, +10] A`) and streams them via Mitsubishi's **Real-Time External Control (`MEXTL`) / `melfa_ros2_driver`** or PLC **Position Registers (PR) / CC-Link IE / OPC UA** into the running robot job.
3. **Hard safety stays physically outside AI.** Safety PLCs, light curtains, Safe Torque Off (STO), E-stops, and controller-level speed/zone clamps (ISO 10218 / ISO 13849) enforce non-negotiable physical limits regardless of what any model emits.

## 3. How leading robotics companies split the stack in 2026

Public technical disclosures and engineering job specifications from December 2026 show remarkable convergence across the companies actually shipping robots onto factory floors:

- **Path Robotics (`Obsidian`, US — tens of millions of welded inches):** Uses 2 cameras + 4 lasers around the torch for sub-millimeter point clouds, trains a **Weld World Model** of solid-liquid-solid welding physics, and trains an **RL agent inside that world model** for edge seam-by-seam welding. Notably, Path's own hiring structure splits **World Models** and **RL** (welding) from **Robot Learning / VLA** (part manipulation, fit-up, and assembly).
- **Novarc Technologies (`NovAI`, pipe welding):** Places an optical sensor milliseconds ahead of the arc and runs high-speed computer vision + neural networks to modulate arc voltage, wire feed speed, weave amplitude, and travel speed in real time, bootstrapped with operator pendant/joystick offset recording.
- **Factory VLA deployments (HD Hyundai Robotics, FAW, Trener Robotics, Boston Dynamics):** Consistently target **manipulation** — kitting, bin picking, part loading, machine tending, and assembly — where 5–20 mm vision-language generalization is the bottleneck rather than sub-millimeter thermal-process physics.

## 4. The 2026 open-source world-model and simulator stack

Engineers building this stack outside closed industrial vendors now have four mature Apache-2.0 / MIT open-source pillars:

| Pillar | Open-source repositories (verified Dec 2026) | License | What it gives you |
|---|---|---|---|
| **Latent Dynamics World Models** | [`facebookresearch/vjepa2`](https://github.com/facebookresearch/vjepa2) (`V-JEPA 2.1 / 2-AC`), [`nicklashansen/tdmpc2`](https://github.com/nicklashansen/tdmpc2) (324 checkpoints) | MIT | Fast decoder-free latent prediction + CEM/MPPI planning on a single 8–24 GB GPU |
| **Video World Model Policies** | [`NVlabs/cosmos-policy`](https://github.com/nvlabs/cosmos-policy) (`Cosmos-Predict2-2B`, ICLR 2026) | Apache-2.0 | Single-stage latent-frame injection predicting actions, future frames, and values (**6.0–8.9 GB inference VRAM**; 98.5% LIBERO, 93.6% real ALOHA) |
| **Continuum / Mesh Physics Models** | [`NVIDIA/physicsnemo`](https://github.com/NVIDIA/physicsnemo) (`MeshGraphNet`, `HybridMeshGraphNet`, `Transolver`, `FNO`) | Apache-2.0 | GNN and neural-operator surrogates over unstructured 3D meshes and FEM Zarr datasets for thermal/structural/fluid rollouts |
| **GPU Multi-Physics Oracles** | [`google-deepmind/mujoco_playground`](https://github.com/google-deepmind/mujoco_playground) (v1.0 PyTorch + `mujoco.sysid`), [`newton-physics/newton`](https://github.com/newton-physics/newton) (NVIDIA Warp), [`Genesis-Embodied-AI/genesis-world`](https://github.com/Genesis-Embodied-AI/genesis-world) | Apache-2.0 | Differentiable GPU physics, system identification from real robot logs, large-batch RL, and deterministic verification oracles |

## 5. First measured benchmark in LISA (`lisa.world_model`)

To turn this architecture into inspectable, reproducible code rather than diagrams alone, we implemented `lisa.world_model` inside [LISA](https://github.com/signalgap9-del/laboratory-for-industrial-and-scientific-agents): an exact 2-DOF planar robotic manipulator integrated with 4th-order Runge-Kutta (RK4 Lagrangian dynamics with gravity, Coriolis coupling, viscous damping, and obstacle collision checking), episode-grouped anti-leakage dataset splitting, a PyTorch latent dynamics world model, a receding-horizon CEM-MPC planner, and a machine-checkable physics oracle verifier.

On a controlled 160-episode benchmark (120 train / 20 val / 20 test split strictly by `episode_id`, 60 training epochs on CPU, 20-step open-loop rollout horizon @ 25 Hz, 4 obstacle-aware reach tasks):

| Model / Planner | 1-step RMSE | 20-step Rollout RMSE | 20-step EE Error | MPC Success Rate | Collisions |
|---|---:|---:|---:|---:|---:|
| Random baseline | — | — | — | 0% (0/4) | 0 |
| `wm-1step` (teacher forcing only, $K=1$) | **0.172** | 1.482 | 40.6 cm | 25% (1/4) | 0 |
| `wm-multistep` (latent consistency, $K=8$) | 0.258 | **0.876 (-41%)** | **31.0 cm** | **50% (2/4)** | 0 |
| `oracle-cem` (ground-truth RK4 simulator) | 0.000 | 0.000 | 0.0 cm | 50% (2/4) | 0 |

Two findings stand out even on this small CPU baseline:
1. **1-step loss lies about control quality.** The 1-step teacher-forcing model achieved lower 1-step error (`0.172` vs `0.258`) yet suffered severe autoregressive drift by step 20 (`1.482` vs `0.876`), cutting downstream MPC success in half (`25%` vs `50%`).
2. **Independent simulation oracles keep evaluation honest.** Because the oracle grades final goal tolerance, obstacle clearance, and joint limits strictly outside the learned model, both the multi-step improvement and the remaining ceiling of CEM horizon length (`50%` even under the exact oracle) remain immediately visible — establishing the exact baseline before scaling to GPU simulators (`MuJoCo Playground` / `Newton`) and longer-horizon learned value functions (`TD-MPC2`).
