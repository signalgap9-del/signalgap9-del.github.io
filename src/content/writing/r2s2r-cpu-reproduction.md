---
title: "Agents write control, they do not inhabit it: CPU-only reproduction of InSpatio-R2S2R and its latency-gate gap"
description: "Direct CPU-only reproduction of both public InSpatio-R2S2R MuJoCo suites (4/4 dual-arm PiPER and 2/2 6-DoF classical episodes passing safety and p95 gates), plus a code-level finding in gate.py where max_step_latency_ms checks only p95_step_ms and allows 1,399 ms single-step spikes to pass silently."
pubDate: "2026-12-26"
kind: "system-report"
evidence:
  - "Direct headless MuJoCo execution on an 8-vCPU CPU-only GCP VM using OSMesa rendering; all SHA-256 contract hashes, per-episode latencies, and contact metrics come from the recorded sim2real_station_scorecard_v1 JSON artifacts."
  - "Code-level inspection of inspatio/InSpatio-R2S2R (src/r2s2r/code_policy/gate.py, evaluate.py, commands.py) and arXiv:2612.21930v1."
topics:
  - "Physical AI"
  - "Agent Verification"
  - "Robotics Evaluation"
  - "Control Boundaries"
  - "Industrial AI"
abstract: "Reproduces the public InSpatio-R2S2R (arXiv:2612.21930v1) MuJoCo evaluation harness on commodity CPU-only compute across both public dev suites (2/2 6-DoF classical episodes and 4/4 dual-arm PiPER episodes, 0.0 N unwanted contact, 100% safety pass). Inspecting the raw scorecards alongside src/r2s2r/code_policy/gate.py surfaces a concrete evaluation gap: the acceptance key max_step_latency_ms checks only p95_step_ms (0.013 ms), allowing 1,399 ms single-step act() spikes (108,475x p95 and 140x a 100 Hz tick) to pass gating with zero warnings. Discusses why separating initialization from closed-loop worst-case latency gates is essential when transferring code-policy harnesses to industrial and semiconductor equipment."
limitations:
  - "This reproduction covers only the public dev splits (4 episodes across 2 objects for PiPER and 2 episodes for the 6-DoF quickstart), not the 22-object / 220-case benchmark, sealed evaluation splits, or physical PiPER hardware trials."
  - "Both reproduced controllers are deterministic Python scripts (qwen_pickbin.py and articulated_classical.py); this experiment tests the contract-bound evaluation and gating harness rather than learned VLA or world-model generalization."
  - "Per-step phase localization of the 1,399 ms spike (step-0 initialization versus mid-motion closed-loop replanning) and real SocketCAN/ROS 2 hardware watchdog behavior were not exercised on physical hardware."
references:
  - title: "InSpatio-R2S2R: An Open-Source Real-to-Sim-to-Real System for Learning Robot Manipulation from Simulation (arXiv:2612.21930v1)"
    url: "https://www.alphaxiv.org/abs/2612.21930"
  - title: "InSpatio-R2S2R GitHub repository"
    url: "https://github.com/inspatio/InSpatio-R2S2R"
  - title: "alphaXiv ML Paper Audits discussion thread (lisa-verify)"
    url: "https://www.alphaxiv.org/communities/ml-paper-audits/posts/inspatio-r2s2r-s-max-step-latency-ms-gate-checks-only-p95-step-ms-1-399-ms-act"
  - title: "LISA — Laboratory for Industrial and Scientific Agents"
    url: "https://github.com/signalgap9-del/laboratory-for-industrial-and-scientific-agents"
  - title: "A Multi-Agent Prover–Verifier Framework for Root Cause Analysis in Semiconductor Manufacturing (Google & Micron, arXiv:2612.19555)"
    url: "https://arxiv.org/abs/2612.19555"
---

**Contents** [1. Why reproduce an evaluation harness on CPU-only compute](#1-why-reproduce-an-evaluation-harness-on-cpu-only-compute) [2. Measured reproduction results](#2-measured-reproduction-results) [3. The gate.py finding: 1,399 ms spikes passing a 25 ms latency gate](#3-the-gatepy-finding-1399-ms-spikes-passing-a-25-ms-latency-gate) [4. Why this transfers directly to industrial equipment verification](#4-why-this-transfers-directly-to-industrial-equipment-verification) [5. Limitations](#5-limitations) [6. References](#6-references)

## 1. Why reproduce an evaluation harness on CPU-only compute

Most physical-AI commentary focuses on headline manipulation success rates while ignoring the harness that decides whether a policy is eligible to touch hardware. In industrial environments—semiconductor process tools, high-rate PLC/CNC machining cells, and continuous process lines—the evaluation gate *is* the safety boundary.

[InSpatio-R2S2R (`arXiv:2612.21930v1`)](https://www.alphaxiv.org/abs/2612.21930) stood out because its open-source `r2s2r code-policy` harness encodes five engineering invariants that rarely appear together in public robotics repositories:

1. **Cryptographic run binding:** every scorecard records SHA-256 hashes of the task contract (`contract_sha256`), simulator backend (`backend_sha256`), and candidate controller (`policy_sha256`).
2. **Static AST inspection:** `ast_warnings` flags disallowed imports or privileged simulator access before execution.
3. **Hard separation between task success and safety invariants:** completing every subgoal while violating table, bin, self, or inter-arm contact limits still fails the gate (`safety_invariant_rate >= 1.0`).
4. **Per-regime gating:** high performance on `public_left` cannot hide a regression on `public_right`.
5. **Latency gating** enforced alongside functional pass rates.

I ran both public MuJoCo suites headless on an 8-vCPU CPU-only GCP instance (OSMesa software rendering, `workers=1`, no thresholds altered) to verify whether the loop reproduces cleanly without GPUs and to inspect the raw per-step scorecard metrics.

## 2. Measured reproduction results

![CPU-only reproduction results for InSpatio-R2S2R showing PiPER per-episode wall times and step latency distributions against gate budgets](/assets/r2s2r_cpu_reproduction.png)

### PiPER Dual-Arm MuJoCo (`piper_public_pickbin`, `dev` split)

- **Controller:** `policies/qwen_pickbin.py` (`policy_sha256=ff679c95…cc46e3`)
- **Contract / backend:** `contract_sha256=cbafa397…20970`, `backend_sha256=294537e2…1aea9`
- **Gate verdict:** `PASSED` (6/6 checks: `4/4` episodes, `12/12` subgoals, `4/4` safety, `0.0 N` across table/bin/self/inter-arm contacts, `p95_step_latency_ms = 0.013 ms <= 25.0 ms`)

| Seed | Regime | Object | Steps | Max Lift (mm) | Bin Shift (mm) | `p95_step_ms` | `mean_step_ms` | `max_step_ms` | Wall (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `public_left` | `obj_000022` | 1,671 | 160.65 | 0.03 | 0.0110 | 0.8468 | **1,399.34** | 3.36 |
| 3 | `public_left` | `obj_000010` | 1,885 | 194.35 | 0.00 | 0.0129 | 0.7085 | **1,318.95** | 3.97 |
| 2 | `public_right` | `obj_000022` | 1,744 | 181.06 | 0.80 | 0.0123 | 0.2773 | **466.39** | 2.89 |
| 4 | `public_right` | `obj_000010` | 1,817 | 192.71 | 0.00 | 0.0136 | 0.2650 | **464.93** | 3.24 |

### 6-DoF Classical Quickstart (`articulated_6dof_pickbin_demo`, `dev` split, `stage1`)

- **Controller:** `policies/articulated_classical.py` (`policy_sha256=7772a322…3b9e8`)
- **Contract / backend:** `contract_sha256=2e4ea752…044b7`, `backend_sha256=9bd8bc02…02841`
- **Gate verdict:** `PASSED` (5/5 checks: `2/2` episodes, `4/4` subgoals, `2/2` safety, `p95_step_latency_ms = 0.031 ms <= 80.0 ms`)
- **Per-episode spikes:** Seed 101 hit `max_step_ms = 422.37 ms` (835 steps, `p95 = 0.0325 ms`, `0.91 s` wall); Seed 102 hit `max_step_ms = 70.48 ms` (798 steps, `p95 = 0.0283 ms`, `0.52 s` wall).

## 3. The gate.py finding: 1,399 ms spikes passing a 25 ms latency gate

Inspecting the raw scorecards alongside `src/r2s2r/code_policy/gate.py` exposed a concrete gap between the contract key name and what the hard gate enforces:

```python
max_lat = ac.get("max_step_latency_ms")
if max_lat is not None:
    p95_ms = float(summary.get("p95_step_ms", 0.0))
    _record(
        "p95_step_latency_ms",
        round(p95_ms, 3),
        f"<= {max_lat}",
        p95_ms <= float(max_lat),
    )
```

Three consequences follow directly from that code path:

1. **`max_step_latency_ms` gates only `p95_step_ms`:** on `piper_public_pickbin`, `p95_step_ms = 0.0129 ms` clears the `25.0 ms` limit by nearly 2,000×, while single-step `act()` latency spikes to **`1,399.3 ms`**—**108,475× higher than `p95`**, **56× above the 25 ms contract value**, and **140× above a 100 Hz control tick (10 ms)**.
2. **Non-blocking warning thresholds miss `1.4 s` stalls completely:** `commands.py` prints `[LATENCY SPIKE WARN]` only above `3,000 ms`, and `evaluate.py` logs a diagnostic hint only above `2,000 ms`. Neither blocks the gate.
3. **Why `p95` is insufficient for closed-loop hardware:** across a 1,800-step episode, up to ~90 steps can stall for seconds without shifting `p95_step_ms` above `0.02 ms`. Any gate targeting physical hardware needs explicit separation between **`max_init_step_latency_ms`** (one-time planning before motion) and a hard **`max_closed_loop_step_latency_ms`** bound once actuators are active.

I also posted this code-level finding with full reproduction hashes to [alphaXiv's `ml-paper-audits` community](https://www.alphaxiv.org/communities/ml-paper-audits/posts/inspatio-r2s2r-s-max-step-latency-ms-gate-checks-only-p95-step-ms-1-399-ms-act) so the authors can clarify step-0 vs. closed-loop phase timing and ROS 2 watchdog bounds.

## 4. Why this transfers directly to industrial equipment verification

During all 7,117 reproduced PiPER steps, the LLM (`qwen_pickbin.py`) generated **zero** tokens. Its role happened strictly offline: synthesizing a deterministic Python controller whose kinematics, lift clearance (`160–194 mm`), placement stability (`bin_shift_mm_max <= 0.80 mm`), parking accuracy (`<= 0.096 deg`), and zero-contact safety (`0.0 N`) could be checked before touching a robot.

That is the same architectural principle I build around in [LISA](https://github.com/signalgap9-del/laboratory-for-industrial-and-scientific-agents) for semiconductor equipment operations, high-rate PLC/CNC telemetry, and precision manufacturing processes:

- **Agents write and propose offline or at supervisory timescales** (`0.1–1 Hz`); they do not inhabit fast deterministic control loops (`100 Hz–20 kHz`).
- **Independent deterministic verifiers**—contract hashes, Z3 coupled-envelope checks, OpenCASCADE geometric oracles, statistical process control, and worst-case latency gates—decide what is allowed to execute.

## 5. Limitations

- **Public `dev` split only:** this reproduction covers the 4-episode PiPER dev split and 2-episode 6-DoF quickstart, not the full 22-object / 220-case benchmark, sealed splits, or real-robot trials reported in `arXiv:2612.21930v1`.
- **Deterministic code policies only:** both reproduced controllers are deterministic scripts; this report evaluates the contract-bound MuJoCo gating harness, not learned VLA (`pi_0.5`) or world-model (`INTACT`) performance.
- **No physical PiPER watchdog test:** whether the `1,399 ms` spike occurs strictly at step 0 before motion begins and how the physical SocketCAN/ROS 2 driver responds to a 1.4-second pause require per-step phase traces and hardware-in-the-loop verification.

## 6. References

- InSpatio Team (2026). *InSpatio-R2S2R: An Open-Source Real-to-Sim-to-Real System for Learning Robot Manipulation from Simulation.* [arXiv:2612.21930v1](https://www.alphaxiv.org/abs/2612.21930) · [GitHub](https://github.com/inspatio/InSpatio-R2S2R).
- alphaXiv `ml-paper-audits` thread (Dec 2026): [InSpatio-R2S2R's `max_step_latency_ms` gate checks only `p95_step_ms`](https://www.alphaxiv.org/communities/ml-paper-audits/posts/inspatio-r2s2r-s-max-step-latency-ms-gate-checks-only-p95-step-ms-1-399-ms-act).
- Ghosh, K. et al. (2026). *A Multi-Agent Prover–Verifier Framework for Root Cause Analysis in Semiconductor Manufacturing.* Google & Micron Technology. [arXiv:2612.19555](https://arxiv.org/abs/2612.19555).
- LISA — Laboratory for Industrial and Scientific Agents: <https://github.com/signalgap9-del/laboratory-for-industrial-and-scientific-agents>.
