---
title: "Designing a verification oracle for CAD-generating AI agents"
description: "Build-in-public teardown of vericad, a machine-checkable verifier for applied AI agents generating CAD: geometric constraints, structured evaluation feedback, RL environments, post-training reward design, scientific simulation limits, and reproducible artifacts."
pubDate: "2026-12-05"
kind: "artifact-report"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "Applied AI Agents"
  - "Machine-Checkable Verifiers"
  - "Evaluation"
  - "RL Environments"
  - "RLVR"
  - "Post-Training"
abstract: "Artifact report for vericad, a verification oracle for CAD-generating agents. The article describes implemented geometric checks, machine-readable failure feedback, verifier tests, and a deliberately narrow RLVR reward boundary. Evidence is the open-source repository and its tests, not a completed demonstration of improved end-to-end CAD generation."
limitations:
  - "Insertion checking is a sampled linear sweep. No rotational insertion, deformable parts, friction, or assembly-order planning."
  - "Dimension checking is bounding-extent measurement, not GD&T. Positional and feature dimensions need richer datum semantics."
  - "exec() is not a security boundary. Production use requires disposable containers, no network, CPU/memory budgets, and artifact-size limits. Oracle correctness and sandboxing are separate problems."
  - "Boolean operations can fail on degenerate geometry. Those failures are reported as verification failures, never silent passes, but they still limit task breadth."
  - "The task suite is narrow. Peg-in-hole is a verifier-verifying canonical case, not evidence of broad CAD capability."
  - "No measured agent uplift yet. The next credible claim is not \"agents got better\"; it is a controlled comparison of repair success with and without structured oracle feedback."
references:
  - title: "vericad repository"
    url: "https://github.com/signalgap9-del/vericad"
  - title: "vericad checker implementation"
    url: "https://github.com/signalgap9-del/vericad/blob/9d1de050c88f8138e5331b1d876b85dc928a1c69/vericad/verify.py"
  - title: "vericad verifier tests"
    url: "https://github.com/signalgap9-del/vericad/blob/9d1de050c88f8138e5331b1d876b85dc928a1c69/tests/test_verify.py"
  - title: "vericad reward boundary"
    url: "https://github.com/signalgap9-del/vericad/blob/9d1de050c88f8138e5331b1d876b85dc928a1c69/vericad/reward.py"
  - title: "CADAgentBench"
    url: "https://arxiv.org/abs/2612.06015"
---

The CAD agent demo is convincing right up until you ask a harder question: *can the pin actually enter the hole?* A language model can emit build123d, CadQuery, or OpenSCAD code that produces a plausible rendering. But visual plausibility is not physical validity. Parts can overlap in volume, axes can miss each other by half a millimeter, a dimension can drift outside tolerance, or the final part can be impossible to insert along its own assembly path.

Coding agents became useful because compilers and tests give them cheap, machine-checkable feedback. Physical engineering does not start with that oracle. [vericad](https://github.com/signalgap9-del/vericad) is my small, public attempt to build one: given a task specification and candidate CAD code, execute the geometry on a real CAD kernel, check explicit constraints, and return a structured verdict that an agent harness, evaluation gate, or RL environment can consume directly.

**Artifact status.**  
Repository: [github.com/signalgap9-del/vericad](https://github.com/signalgap9-del/vericad) (commit [`9d1de05`](https://github.com/signalgap9-del/vericad/tree/9d1de050c88f8138e5331b1d876b85dc928a1c69))  
Validation at time of writing: `python tests/test_verify.py` → **9/9 verifier tests passed** locally on December 5, 2026.  
Scope: early oracle core on a canonical peg-in-hole task. There are **no measured agent uplift, benchmark, or post-training results yet**.

**Contents** [1\. Why companies should care](#why-it-matters) [2\. The oracle contract](#contract) [3\. What vericad checks](#checks) [4\. Machine-first failure feedback](#machine-feedback) [5\. Design decisions that matter](#design-decisions) [6\. Evaluation and RLVR reward boundaries](#reward) [7\. Verifying the verifier](#trust) [8\. Honest limitations](#limits) [9\. Next smallest verification steps](#next)

## 1\. Why companies should care

For companies applying AI to engineering, manufacturing, robotics, or scientific workflows, the hard problem is not getting a model to produce a plausible artifact. It is deciding whether that artifact is correct enough to enter a production loop. A machine-checkable verifier changes four things at once:

-   **Inference-time reliability:** failed candidates become structured repair signals instead of silent bad output. The harness can say *what* violated the specification, not merely that the answer looks wrong.
-   **Evaluation discipline:** the same checker can gate candidate releases, while held-out tasks measure whether repair behavior generalizes rather than memorizes the verifier.
-   **RL environments and data engines:** executable tasks plus verifiers turn agent trajectories into trainable data. Without the oracle, a post-training pipeline is collecting expensive noise.
-   **Customer trust:** industrial users do not need another demo that looks right. They need systems that can fail loudly before a design change propagates into a bill of materials, a machined part, or a maintenance workflow.

The point is not that CAD generation is solved. It is that even a narrow oracle creates a better engineering surface: agents can be corrected, evaluated, and eventually trained against something more solid than preference judgments.

## 2\. The oracle contract

vericad's contract is deliberately small:

```
task spec + candidate CAD source
        │
        ▼
execute candidate with build123d/OCP
        │
        ▼
parts + declared datums
        │
        ▼
constraint checkers ──▶ structured Verdict
        │                     │
        │                     ├──▶ agent self-repair feedback
        │                     └──▶ evaluation / RLVR reward signal
        ▼
verification failures are data, not exceptions
```

The candidate must expose two things at module scope: `parts`, a dictionary of solids in final assembly positions, and `datums`, named geometric references such as axes and planes. That second requirement is intentional. vericad does not try to infer that a cylindrical face is "the pin axis" from raw B-rep geometry; feature recognition is a separate research-grade problem. Requiring the agent to declare its datums makes the verification contract exact, and declaring what you built is part of engineering rigor.

The stable output object is a `Verdict`: task id, solved flag, weighted score, per-constraint results, optional execution error, and metrics. It is machine-readable first because the primary consumer is not a human reading a report — it is a harness deciding what to do next.

## 3\. What vericad checks

The current checker set is small but covers the canonical failure modes of assembly generation:

| Constraint | Measured quantity | Why it matters |
| --- | --- | --- |
| `interference_free` | Boolean intersection volume in mm³ | Rigid parts cannot occupy the same volume; this catches oversized pins and misplaced solids. |
| `coaxial` | Axis angle in degrees plus shortest perpendicular axis offset in mm | A pin and hole can both "look vertical" while missing each other enough to fail assembly. |
| `clearance` | Minimum distance between solids in mm | Separates intentional contact, unsafe proximity, and impossible gaps. |
| `face_mate` | Plane normal parallelism and separation | Checks whether mating faces are actually seated, not just nearby. |
| `dimension` | Bounding extent along a measurement direction against bilateral tolerance | Catches wrong driving dimensions without pretending to be full GD&T. |
| `insertion` | Sampled swept interference along an assembly axis | A valid final position is not enough if the part cannot physically get there. |

The canonical task is deliberately humble: a pin inserted into a plate hole. It is simple enough to verify by hand, but rich enough to exercise interference, coaxiality, dimension tolerance, and insertion. That is what a first oracle should look like. If the checker cannot be trusted on peg-in-hole, it has no business evaluating turbine blades.

## 4\. Machine-first failure feedback

Failure feedback is written for a machine consumer. It carries the measured value, the violated bound, and the direction of repair in as few tokens as practical:

```
INTERFERENCE: 'pin' overlaps 'plate' by 8.412 mm³ (limit 0.001 mm³). Rigid parts
cannot occupy the same volume — shrink the inserted feature, enlarge the receiving
feature, or correct placement.
```

This is different from a human design review. A human can interpret ambiguity, inspect a model, and infer intent. An agent loop needs a compact, structured contradiction between requirement and artifact: which constraint failed, by how much, and which geometric direction might repair it. The text rendering is only a projection of the underlying structured result; downstream systems can consume the measured values directly.

## 5\. Design decisions that matter

### 5.1 The oracle returns verdicts, not exceptions

`evaluate_source` is designed not to raise for candidate failure. Syntax errors, missing datums, degenerate geometry, and kernel failures all become structured failure verdicts. This is not just API hygiene. If the oracle crashes whenever the candidate is malformed, an RL policy can learn the wrong lesson: crash the checker rather than satisfy the task.

### 5.2 Explicit datums beat fragile inference

It would be convenient if the verifier could infer every semantic feature from shape alone. It would also make the first version depend on the least reliable part of the system. Production CAD assemblies already carry semantic mates and named references. vericad follows that discipline: the candidate must declare the axes and planes it claims satisfy the task. The checker then evaluates geometry against a precise contract.

### 5.3 Process feedback and held-out evaluation must stay separate

In-loop diagnostics are allowed to be verbose because they guide repair. Release evaluation must be stricter and held out because it measures generalization. Mixing the two creates a familiar failure mode: the agent learns the verifier's idiosyncrasies instead of the engineering task. The verifier is part of the environment; it is not automatically a benchmark.

### 5.4 A CAD kernel is not physics

OpenCASCADE can answer geometry-level questions: intersection, distance, bounds, swept collisions. It does not by itself validate stress, thermal behavior, manufacturability, assembly order under friction, or real material deformation. In scientific and physical simulation, a simulator is itself a model. Its verification-and-validation status bounds every reward computed inside it. vericad is therefore a *geometry oracle*, not a universal physical truth machine.

## 6\. Evaluation and RLVR reward boundaries

The repository includes a small reward adapter shaped like the reward functions used by RL post-training frameworks. The design is conservative:

-   execution failure receives zero;
-   partial credit is a weighted constraint score scaled by `0.4`;
-   a fully solved assembly adds a `1.0` solved bonus;
-   per-constraint pass/fail outcomes are exported in the reward info dictionary.

The important constraint is asymptotic: shaped partial credit must never approach the solved bonus. Otherwise the policy learns the shape rather than the task. The per-constraint breakdown matters for the same reason. Reward hacking often appears first as one checker flipping across epochs while the rest of the task stagnates.

**Boundary:** the current repo contains a thin verl-style adapter and reward logic, not a validated distributed training integration. There are no RLVR training curves or measured post-training lift yet. Those claims wait for a containerized harness, a broader task suite, and measured experiments.

## 7\. Verifying the verifier

An oracle you cannot trust is worse than no oracle. False passes teach agents to exploit the checker; false failures poison otherwise good training data. The test suite therefore pins behavior against reference assemblies whose correct verdict is known by construction:

-   a correct pin/plate assembly must pass all constraints;
-   a 5.3 mm pin in a 5.0 mm hole must fail interference with positive overlap volume;
-   a parallel axis displaced by 0.5 mm must report approximately 0.5 mm of coaxial offset;
-   a 22 mm pin must fail a 25 ± 0.5 mm dimension as *undersized*, not merely wrong;
-   missing datums must fail loudly as verification blocked;
-   broken candidate code must become a structured execution-error verdict;
-   the insertion checker must accept the correct pin path;
-   partial reward must remain below solved reward;
-   formatted feedback must stay compact and machine-consumable.

These are not impressive benchmark numbers. They are more basic and more important: evidence that the measurement instrument behaves correctly on cases where the answer is known. Before scaling task breadth, the oracle must survive its own tests.

## 9\. Next smallest verification steps

1.  **Containerize execution:** isolate candidate code with resource budgets before expanding model-generated evaluation volume.
2.  **Add adversarial task breadth:** multi-part assemblies, ordering constraints, offset holes, chamfer requirements, and malformed datum contracts.
3.  **Separate in-loop and held-out checks:** keep repair diagnostics available to the agent while holding out final verifier variants for evaluation.
4.  **Measure repair uplift:** compare first-pass and multi-turn repair success with verbose geometric feedback against a binary pass/fail baseline.
5.  **Only then test post-training integration:** verifier-filtered SFT data or a small RLVR run, published with task definitions, reward code, seeds, and negative results intact.

That sequencing is the point of the project. In applied AI, a verifier is not a garnish added after a model demo. It is the measurement instrument that determines whether the demo, the product loop, the evaluation suite, and eventually the post-training data engine are measuring anything real at all.
