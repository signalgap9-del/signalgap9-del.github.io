---
title: "UNSAT is a proof: a practical guide to verifying agent actions with Z3"
description: "A hands-on field guide to using the Z3 SMT solver as a verification gate for LLM agent actions: operating envelopes with coupled constraints, cross-object invariants over discrete world state, the propose-encode-solve-apply loop, and honest limits on what logic can prove about physical systems. All examples executed against z3-solver from PyPI."
pubDate: "2026-12-24"
kind: "field-guide"
evidence:
  - "Every code example in this article was executed against the z3-solver package from PyPI; outputs shown are real program output, not paraphrase."
  - "The operating-envelope numbers are illustrative teaching values, not data from any specific production tool."
topics:
  - "Agent Verification"
  - "Z3 SMT Solver"
  - "AI Agents"
  - "Constraint Solving"
  - "Industrial AI Agents"
  - "Guardrails"
abstract: "Explains how to use an SMT solver as a deterministic verification gate between what an LLM agent proposes and what a system applies. Covers satisfiability as proof, coupled continuous constraints, discrete cross-object invariants, the solver's dual role as gate and oracle, integration architecture, and the limits of formal checking for physical-world actions."
limitations:
  - "The examples are minimal teaching instances; production envelopes involve more variables, units, and temporal state than shown here."
  - "A satisfied solver proves consistency with the encoded constraints only; correctness of the constraints themselves is a separate engineering obligation."
  - "The author applies this pattern in equipment-operations research systems, not yet in a customer production deployment."
references:
  - title: "Z3 theorem prover — GitHub repository"
    url: "https://github.com/Z3Prover/z3"
  - title: "z3-solver — PyPI"
    url: "https://pypi.org/project/z3-solver/"
  - title: "De Moura and Bjørner — Z3: An Efficient SMT Solver (TACAS 2008)"
    url: "https://doi.org/10.1007/978-3-540-78800-3_24"
---

**Contents** [1. The agent proposes. Who disposes?](#problem) [2. What an SMT solver actually gives you](#smt) [3. Example one: the coupled constraint that language models miss](#envelope) [4. Example two: discrete facts, cross-object invariants](#discrete) [5. The architecture: propose, encode, solve, apply](#architecture) [6. What logic cannot prove](#limits) [7. When you do not need a solver](#wennnot)

## 1. The agent proposes. Who disposes?

The agent wave has produced a thousand ways to make models *act* and very few ways to *check* what they propose. The dominant answer today is a second model: an LLM judge, a guardrail prompt, a critic agent. This answer has a structural flaw that nobody should accept quietly: **the checker shares the failure modes of the checked.** Both are statistical text generators. Both can be confidently wrong in the same direction, especially about numbers.

Meanwhile, in the parts of engineering where mistakes are expensive, a different kind of checker has existed for two decades: the SMT solver. It does not generate text, it does not have opinions, and it cannot be persuaded by a confident tone. Its negative answer is not a suspicion. It is a proof.

This guide is about wiring that checker between your agent and the world. I use it for agents operating on industrial equipment, where a wrong parameter is a scrapped lot or a damaged tool, but the pattern applies anywhere an agent's action must satisfy hard constraints: infrastructure changes, financial operations, robot motion parameters, database migrations.

## 2. What an SMT solver actually gives you

Strip the academic packaging and a solver like Z3 (Microsoft Research's open-source SMT solver, the de facto standard) does exactly one thing:

You declare **variables** and **constraints** over them. It answers one of two things:

- **SAT**, with a *model*: a concrete assignment of values satisfying every constraint. An existence proof, with the witness attached.
- **UNSAT**: no assignment exists. This is not "probably inconsistent." It is a mathematical proof that the constraints cannot be jointly satisfied, full stop.

Two capabilities follow that prompts and judges structurally cannot offer:

1. **The gate.** Encode the rules that must always hold (the operating envelope, the safety invariants). Encode the agent's proposed action. If the conjunction is UNSAT, the action is *impossible*, not merely discouraged. There is no confidence score to threshold, no judge to prompt-inject.
2. **The oracle.** Flip the direction: fix what the agent wants and ask the solver whether *any* valid completion exists, and for one. The solver does not just forbid, it finds. This is the difference between a rule checker and a reasoning engine.

Install is one line, the Python bindings ship as a normal package:

```bash
pip install z3-solver
```

## 3. Example one: the coupled constraint that language models miss

Here is a failure class I care about specifically, because LLMs commit it reliably: **the coupled constraint.** Consider an agent that adjusts recipe parameters on a plasma cleaning process. The equipment operating envelope:

```
200 ≤ rf_power ≤ 600        (Watts)
50 ≤ pressure ≤ 500         (mTorr)
rf_power × pressure ≤ 180000    (plasma stability limit)
```

The first two constraints are box constraints, one variable each. The third couples two variables. Language models handle box constraints fine, because each one can be checked locally in the text. Coupled constraints are where they slip: each parameter individually inside its range, the combination physically impossible.

Encoding and checking, with real executed output:

```python
from z3 import *

rf_power = Real('rf_power')
pressure = Real('pressure')

envelope = And(200 <= rf_power, rf_power <= 600,
               50 <= pressure, pressure <= 500,
               rf_power * pressure <= 180000)

def check_action(name, proposed_rf, proposed_p):
    s = Solver()
    s.add(envelope)
    s.add(rf_power == proposed_rf, pressure == proposed_p)
    print(f"{name}: rf={proposed_rf}W p={proposed_p}mTorr -> {s.check()}")

check_action("proposal A", 500, 300)
check_action("proposal B", 550, 400)
```

```
proposal A: rf=500W p=300mTorr -> sat
proposal B: rf=550W p=400mTorr -> unsat
```

Read proposal B carefully: 550W is inside [200, 600]. 400 mTorr is inside [50, 500]. Every individual check passes, and the action is impossible anyway, because 550 × 400 = 220,000 violates the stability limit. An LLM judge eyeballing this proposal sees two reasonable numbers. The solver sees the proof of impossibility. This is the entire argument in one example.

And the oracle direction, same machinery:

```python
s = Solver()
s.add(envelope)
s.add(rf_power == 550)   # the agent insists on 550W; does ANY pressure work?
if s.check() == sat:
    print(f"valid operating point: pressure = {s.model()[pressure]}")
```

```
valid operating point: pressure = 51
```

The solver did not just judge. It answered the counterfactual: yes, a valid point exists, here is one. In a production loop this is how a gate becomes an assistant: not "no," but "no, and the feasible region looks like this."

## 4. Example two: discrete facts, cross-object invariants

Continuous parameters are half the world. The other half is discrete logic over the state of many objects: this lot may only enter a tool that supports its recipe, and the tool must have a free slot. Neither fact is knowable at training time; both are knowable at action time. This is exactly the class that prompt rules handle worst, because the answer depends on the world, not the text.

Here is the pattern fully encoded in Z3, executed:

```python
from z3 import *

Tool, (WB03, WB07) = EnumSort('Tool', ['wetbench_03', 'wetbench_07'])
Recipe, (RCA1, RCA2) = EnumSort('Recipe', ['clean_rca1', 'clean_rca2'])
can_run = Function('can_run', Tool, Recipe, BoolSort())
slots = Function('slots', Tool, IntSort())

# Ground facts, asserted from the system of record at decision time:
truth = {(WB03, RCA1): True, (WB03, RCA2): True,
         (WB07, RCA1): True, (WB07, RCA2): True}

def world_facts(s):
    for (t, r), v in truth.items():
        s.add(can_run(t, r) == v)
    s.add(slots(WB03) == 2)
    s.add(slots(WB07) == 0)

T = Const('T', Tool)
valid_route = And(can_run(T, RCA2), slots(T) > 0)
```

The gate, evaluating the agent's concrete proposal to route the RCA2 lot into wetbench_07:

```python
s = Solver()
world_facts(s)
s.add(T == WB07, valid_route)
print(s.check())
```

```
unsat
```

Impossible, and provably so: the tool supports the recipe, but it has zero free slots. Note what happened architecturally: the *rule* (recipe must match, slot must exist) is universal; the *facts* (which tool runs what, current slot counts) are ground assertions injected from the system of record at decision time. The model never gets to assert facts. It proposes; the world testifies; the solver judges.

The oracle again:

```python
s2 = Solver()
world_facts(s2)
s2.add(valid_route)
if s2.check() == sat:
    print(f"valid routing exists: T = {s2.model()[T]}")
```

```
valid routing exists: T = wetbench_03
```

The solver rerouted around the blocked tool in milliseconds. One solver, two duties: forbid the impossible, find the feasible.

## 5. The architecture: propose, encode, solve, apply

The production shape of this pattern, compressed:

```
agent proposes action (typed JSON, schema-validated first)
        │
        ▼
encode: parameters become solver variables,
        constraints = invariants + ground facts from system of record
        │
        ▼
solve: milliseconds for instances of this size
        │
   UNSAT │ SAT
        │    │
   reject,  apply (or human-approve, depending on blast radius)
   return counterfactual
   to agent
```

Details that matter more than the diagram:

**Facts come from the system of record, never from the model.** The slot counts and capabilities in the example were ground truth injected at check time. The moment you let the agent assert facts about the world, you have rebuilt the trust problem inside your verifier.

**The model never sees the raw constraint system as a suggestion box.** The solver's UNSAT is returned to the agent as feedback, and in my experience this materially improves the next proposal: the agent iterates against a signal it cannot argue with, which is the same dynamic that made coding agents useful.

**Human approval composes with this, it does not compete with it.** For high-blast-radius actions the flow is propose, solver-check, then human approve. The solver does not replace the human; it guarantees the human never wastes attention on an impossible proposal, and never approves one by accident.

**Latency is a non-issue at this scale.** Instances with dozens of variables and mixed arithmetic solve in milliseconds. If your constraint systems grow to thousands of nonlinear variables, you will think about solver selection and decomposition, but most action-verification workloads are small, because actions are small.

## 6. What logic cannot prove

Measured claims, because verification attracts theology:

**SAT means consistent with the encoded constraints, nothing more.** If your operating envelope is wrong, the solver faithfully certifies wrong actions. The constraints are engineering knowledge: tool specifications, safety analyses, process windows. Encoding them correctly is the actual work, and it is human work.

**The solver verifies the action, not the outcome.** A parameter set inside the envelope can still produce a bad result on a degraded tool. Verification here is a necessary condition, the first gate, not a guarantee of process quality. Physics gets the final vote, always.

**Physical state is not logical state.** Whether the interlock is engaged *right now* is a sensor question, not a theorem. Software verification ends where hardware safety begins, and safety-critical interlocks belong in hardwired circuits that no software, verified or not, can override.

**Some constraint classes get expensive.** Nonlinear real arithmetic is decidable but can be slow as instance size grows. In practice: keep action-verification instances small, use linear fragments where possible, and remember that a solver is one tool among several.

## 7. When you do not need a solver

Honesty cuts both ways, so: much verification does not need Z3 at all.

If your invariants are fixed-shape checks on values already in hand (is this probability in [0,1], is this enum valid, does this required field exist), plain validation code is simpler, faster to read, and easier to maintain. Reach for the solver when at least one of these holds:

- Constraints **couple multiple variables**, so case-by-case checks multiply into a mess (the plasma envelope).
- You need the **oracle direction**: not just validating proposals but finding feasible completions, schedules, or routings.
- The constraint system is **declared once, evaluated against many fact patterns**: ground facts change every decision, rules do not (the routing example).

The third case is where the solver quietly replaces an entire category of hand-written validation logic: the rules live in one declarative place, and every decision re-evaluates them against fresh facts, instead of scattering half-remembered checks across a codebase.

The broader context for readers following my other work: types and schema validation belong at the boundary, where values first enter the system. The solver gate belongs at the decision point, where actions meet the current state of the world. Physical interlocks belong in hardware. These are three layers of one defense, and the middle layer is the one most agent systems are missing entirely. The tooling is one pip install away, it answers in milliseconds, and its refusals come with proofs attached.
