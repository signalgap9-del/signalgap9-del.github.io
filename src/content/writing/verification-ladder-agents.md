---
title: "Verification is a ladder, not a competition"
description: "Types, tests, solvers, and proof assistants answer the same question at five different strengths. The expensive mistake is treating them as rivals — or standing on the wrong rung."
pubDate: "2026-12-18"
kind: "analysis"
evidence:
  - "synthesis of published primary sources (project repositories, arXiv, vendor engineering writing), date-stamped December 2026; positions grounded in the author's independent research program"
topics:
  - "AI Agents"
  - "Agent Verification"
  - "Property-Based Testing"
  - "SMT Solvers"
  - "Formal Methods"
abstract: "Argues that static types, database constraints, property-based testing, SMT solvers, and proof assistants form a single verification ladder of strictly increasing strength, and that the engineering skill is rung selection — matching the cost of failure to the cost of proof. Covers the stateful-testing and shadow-model patterns, the counterexample-as-product principle, and why LLM proof generation inverted the economics of formal methods in 2026."
limitations:
  - "This is a synthesis of published work and practitioner experience, not a controlled comparison of verification techniques on a shared corpus."
  - "The Lean 4 ecosystem assessment is date-stamped December 2026; several cited projects are pre-1.0 and the landscape is moving monthly."
  - "Rung assignment is judgment-dependent: the operational/catastrophic failure-cost boundary differs across organizations and regulatory regimes."
references:
  - title: "Hypothesis — property-based testing for Python"
    url: "https://hypothesis.readthedocs.io/"
  - title: "Z3 theorem prover — Microsoft Research"
    url: "https://github.com/Z3Prover/z3"
  - title: "google/anneal — Rust-to-Lean 4 verified compilation"
    url: "https://github.com/google/anneal"
  - title: "SeQLean — proof challenges for LLM-generated SQL (arXiv 2611.33181)"
    url: "https://arxiv.org/abs/2611.33181"
  - title: "Cedar — AWS policy language with formally verified core"
    url: "https://www.cedarpolicy.com/"
  - title: "The Lean 4 theorem prover"
    url: "https://lean-lang.org/"
  - title: "LISA — Laboratory for Industrial and Scientific Agents (independent research)"
    url: "https://github.com/signalgap9-del/laboratory-for-industrial-and-scientific-agents"
---

**Contents** [1. The question never changes](#question) [2. Five rungs, one ladder](#ladder) [3. The workhorse nobody uses properly](#workhorse) [4. Solvers: ask the inverted question](#solvers) [5. What LLMs did to proofs](#proofs) [6. Picking your rung](#choosing) [7. The bet](#bet)

## 1. The question never changes

Coding agents made artifact generation cheap. In my own work — independent research on verification infrastructure for agents — the bottleneck is no longer producing the change. It is deciding whether the change is *true*. And I keep watching engineers relitigate the same argument: property-based testing versus solvers versus proof assistants, as if these were competing ideologies with fans.

They are not competitors. Every verification technique answers exactly one question — *does this artifact satisfy its specification?* What differs is how much of the answer you are buying: a few sampled points, a bounded space searched exhaustively, or a mathematical guarantee over everything, forever. That makes the techniques a **ladder of strictly increasing strength**, and the skill that matters is rung selection — because standing one rung too low is how money quietly copies itself in a database, and standing one rung too high is how a team burns a quarter proving correct a login form.

## 2. Five rungs, one ladder

| Rung | Technique | What you are actually buying | What it cannot catch |
| --- | --- | --- | --- |
| 1 | Static types | Shape correctness at module boundaries | Any behavioral invariant |
| 2 | Database constraints | Invariants enforced on *all* writers, including the ones that bypass your application | Anything spanning tables in time — sequence bugs |
| 3 | Property-based testing | Invariants under thousands of random interaction sequences, with automatic minimal counterexamples | The needle-in-a-haystack configuration random search never visits |
| 4 | SMT solvers | Absence of counterexamples across a bounded constraint space — proved, not sampled | Unbounded recursive state-transition logic |
| 5 | Proof assistants | A machine-checked guarantee over all inputs, including infinite spaces | Nothing inside the model — but the model itself, and the spec, can still be wrong |

Read the rightmost column carefully, because it is the whole argument: each rung exists precisely to catch the failure mode of the rung below it. Types cannot see behavior, so we write tests. Tests cannot see the sequences nobody imagined, so we randomize the sequences. Randomization cannot promise exhaustive coverage of a configuration space, so we invoke solvers. Solvers cannot reason about unbounded state machines, so — for the few cores where it matters — we reach for proof.

The mistake is never using these tools. The mistake is the argument about which one is *best*.

## 3. The workhorse nobody uses properly

The highest-ROI rung, and the most neglected, is stateful property-based testing — Hypothesis's `RuleBasedStateMachine` in the Python world. The idea is almost insultingly simple: declare the operations of your system as rules, declare the invariants, and let the engine press your buttons in random order ten thousand times.

Two properties earn it a place in any serious system:

**Sequence coverage.** Humans write tests for sequences they can imagine. The interesting bugs — rollback-after-commit, cancel-twice, the stale draft that resurrects — live in sequences nobody imagined. A random walk through operation space finds them in seconds.

**Shrinking.** When a 200-step random sequence violates an invariant, the engine automatically deletes the irrelevant steps and hands you a 4-step minimal reproducer. This is the part I think is undervalued even by people who use the tool: *an oracle that cannot tell you where it failed is half an oracle.* The shrinker is what makes the oracle actionable.

There is one more pattern here that deserves its own name, because it is the single strongest cheap technique I know: the **shadow model**. Write a deliberately stupid, obviously correct in-memory reference implementation of your complex real system — thirty lines of dictionaries next to your recursive SQL and cache invalidation logic. Drive both with the same generated operation sequences. Assert they agree after every step. The moment they diverge, you have localized a defect in the implementation you actually ship, using an oracle you did not have to design. This is differential testing with a *generated* oracle — and it is, not coincidentally, exactly the architecture the formal-methods community converged on for production systems, minus the proof.

Honest limits, because they define where the ladder continues: random search is not exhaustive search, so a violation hiding in exactly one point of a billion-configuration space will not be found by sampling. And state machines execute single-threaded — interleaving race conditions are invisible to this rung and belong to database serialization guarantees, not test generators.

## 4. Solvers: ask the inverted question

Where property testing samples, SMT solvers like Z3 *prove absence of counterexamples* within the encoded space. The practical pattern is one inversion: never ask "is my configuration correct?" Ask instead — **does there exist any valid input for which my invariant fails?**

The solver answers in one of two ways, and both are valuable. `unsat` means exhaustive verification: no counterexample exists anywhere in the encoded space. `sat` means the solver hands you the exact counterexample assignment — the precise inputs that break you.

That second output is the underused one, and it deserves a principle: **the counterexample is the product.** A solver used as a pass/fail gate is half-deployed. The counterexample assignment is machine-readable evidence of exactly where the failure lives — which is precisely what an agent needs to repair its own work. The verification loop and the correction loop close through the same object.

Two implementation rules generalize across every use I have found. Store conditions as *data* — a small JSON AST in the database, compiled to solver expressions by one recursive translator — so new business rules never touch solver code. And keep everything in integers: dates as epochs, quantities scaled, enums as bounded domains. Floating point is where solver performance goes to die.

## 5. What LLMs did to proofs

The top rung deserves an honest explanation, because its economics inverted in the last two years and most engineers have not updated.

Proof assistants like Lean 4 rest on the Curry–Howard correspondence: propositions are types, proofs are programs, and proof-checking is type-checking. The consequence that matters is not the mathematics — it is the trust architecture. Type-checking is mechanical and decidable, performed by a kernel small enough to audit. Which means **a proof that compiles is correct regardless of who or what wrote it.** The generator can be unreliable, because the checker cannot be fooled.

Historically this was useless in practice, because humans wrote the proofs — hundreds of lines of tedious formal manipulation per invariant. The economics killed it. What changed: the human now writes only the *statement* — three to five lines, essentially a type signature, the only part anyone reads — and the LLM generates the proof body that nobody reads, iterating against kernel errors until it compiles. Spec authorship and proof authorship become physically separate trust domains. The agent literally cannot cheat, because the artifact it must satisfy is not its own.

This is no longer speculative. As of December 2026, the ecosystem is real but young: Google's `anneal` compiles Rust into Lean 4 verification conditions with exactly this statement–origin separation (alpha stage, pure slices only). `SeQLean` proves or refutes the equivalence of LLM-generated SQL queries — and returns a counterexample *database* when they differ, which is the counterexample-as-product principle again, one rung up. AWS Cedar remains the production proof of the pattern: a few hundred lines of authorization core formally verified, with the production implementation validated against the model by differential testing.

Note what Cedar implies, because it is the practical takeaway: the unit of proof is the **small, pure, stable core** — permission arithmetic, state machines, conservation logic. Nobody is verifying whole applications. Nobody should.

## 6. Picking your rung

The selection rule I use reduces to one question: *what does failure cost, and how loudly does it announce itself?*

**Operational failures** — expensive but fixable, and loud when they occur — justify rungs one through four. This is 99% of business logic. A disciplined pipeline of types, constraints, stateful property tests, and solver checks on the combinatorial surfaces will catch essentially everything, in days of investment rather than months.

**Catastrophic silent failures** — conservation of money, authorization logic — are the candidates for the top rung. But even here, there is an intermediate move most teams skip, and it is the one I would actually recommend first: build the small pure reference implementation and differential-test production against it. This is the Cedar architecture without the proof, it catches most defects at a fraction of the cost, and — the elegant part — the reference implementation is *exactly the artifact a future proof effort would formalize*. Nothing is thrown away. The invariants you write today as property-test assertions are the draft theorem statements of tomorrow.

That last point generalizes into the habit I think matters most: **write invariants down, whatever rung you are on.** The enforcement strength can be upgraded later. The knowledge of what must always be true cannot be retrofitted cheaply — and in an agent-written codebase, the invariants are the only part nobody can delegate.

## 7. The bet

The agent era moved the engineering bottleneck from writing code to judging it. Everyone feels this. Fewer people have noticed that judgment itself has a ladder — and that almost every argument about verification tooling is really a failure to say which rung you are standing on.

My bet, and the shape of the research program I am building in the open: the durable artifact of the next few years is not the code agents write. It is the verification infrastructure that decides what their code is worth — oracles that return counterexamples instead of vibes, invariants as first-class assets, and a clear-eyed sense of how much truth each layer buys. The teams that understand the ladder will ship agent-written systems they can actually defend. The ones still arguing about which rung is best will still be arguing when the invoice for a skipped rung arrives.
