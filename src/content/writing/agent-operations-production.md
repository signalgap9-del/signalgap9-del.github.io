---
title: "AI agent operations: what makes long-running Devin-class agents product-grade"
description: "A public-evidence guide to AI agent operations: long-running AI agents, agent harness design, context engineering and compaction, subagents, permissions and hooks, memory, audit trails, inference cost and latency, evaluation benchmarks, failure recovery, and human handoff."
pubDate: "2026-12-05"
kind: "synthesis"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "AI agent operations"
  - "long-running AI agents"
  - "agent harness"
  - "context engineering"
  - "subagents"
  - "agent evaluation"
abstract: "A public-evidence field synthesis on what makes long-running agents product-grade: context management, durable state, execution isolation, permissions, evaluation, recovery, cost control, and auditability. The method is source-by-source comparison of vendor documentation, research papers, operational posts, and public benchmarks; it does not depend on private access to any vendor system."
limitations:
  - "No proprietary internals are claimed. This article does not assert how Devin's private planner, model router, compaction prompts, training data, scheduler, or production implementation works beyond what public docs and posts explicitly say."
  - "Public documentation is a moving target. Sources were reviewed on December 5, 2026. Several documented surfaces are beta, development-status, or explicitly evolving, including parts of OpenTelemetry's GenAI conventions and vendor agent platforms."
  - "Vendor-reported numbers are labeled, not independently verified. That applies to Cognition's customer and eval claims, Anthropic's internal token/eval measurements, and benchmark results published by model or agent vendors."
  - "Open artifacts are not proof of production internals. Cognition's public repositories, community hackathon projects, Agent Memory Repo, OpenHands, and benchmark harnesses are valuable evidence, but none is a complete open-source copy of a proprietary production agent."
  - "Benchmark comparability is limited. Differences in subsets, harnesses, tools, retries, resource limits, contamination, and verifier quality can dominate headline scores. Treat benchmarks as operational instruments, not truth machines."
references:
  - title: "Cognition: What We Learned Building Cloud Agents"
    url: "https://cognition.com/blog/what-we-learned-building-cloud-agents"
  - title: "Devin enterprise deployment"
    url: "https://docs.devin.ai/enterprise/deployment/overview"
  - title: "Devin Memory"
    url: "https://docs.devin.ai/product-guides/memory"
  - title: "Devin API"
    url: "https://docs.devin.ai/api-reference/overview"
  - title: "CognitionAI GitHub"
    url: "https://github.com/CognitionAI"
  - title: "OpenHands paper"
    url: "https://arxiv.org/abs/2407.16741"
  - title: "Claude Code context"
    url: "https://code.claude.com/docs/en/context-window"
  - title: "Claude Managed Agents"
    url: "https://platform.claude.com/docs/en/managed-agents/overview"
  - title: "OpenAI Agents runtime"
    url: "https://developers.openai.com/api/docs/guides/agents/running-agents"
  - title: "LangGraph persistence"
    url: "https://docs.langchain.com/oss/python/langgraph/persistence"
  - title: "Anthropic context engineering"
    url: "https://www.anthropic.com/research/effective-context-engineering-for-ai-agents"
  - title: "OpenTelemetry GenAI conventions"
    url: "https://github.com/open-telemetry/semantic-conventions-genai"
  - title: "SWE-bench Verified"
    url: "https://www.swebench.com/verified"
---

"Devin-class" is useful shorthand for a category, not a claim about one vendor's private implementation: **long-running AI agents** that can receive a software-engineering task, work inside a shell, browser, editor, and repository, pause for asynchronous human or CI feedback, resume with state intact, and produce an auditable artifact. The interesting question is not whether a model can write code. It is what operational machinery lets the system keep working safely after the demo ends.

That machinery is the real subject of **AI agent operations**. It spans context engineering, summarization and compaction, external state, sandboxed execution, permissions, hooks, memory, subagents, inference cost and latency, evaluation, failure recovery, human handoff, audit trails, and deployment control. This article uses only public evidence: Cognition's public docs, engineering posts, benchmark artifacts, and open-source artifacts; OpenHands; Claude Code and Claude Managed Agents documentation; OpenAI Agents SDK documentation; LangGraph, Temporal, E2B, OpenTelemetry, Langfuse, and LiteLLM documentation; and public benchmark material. Where a number comes from a vendor, it is labeled as vendor-reported.

**Scope boundary:** Cognition now publishes a meaningful amount of implementation-adjacent evidence, but not Devin's proprietary planner, model mix, compaction prompts, scheduler internals, training data, or production source code. Public docs can prove that a product surface or architectural pattern exists; they cannot prove the private implementation details behind it.

## 1\. The model is not the product

The unit of production value is not the LLM. It is the **agent harness**: the repeatable system that decides what the model sees, what it may do, where execution happens, how state survives failure, and how the result is verified. A useful mental model is:

```
              ┌──────────────────────────────────────────────────────┐
              │                  PRODUCT EXPERIENCE                  │
              │ task intake · progress UI · review · human handoff   │
              └──────────────────────────────────────────────────────┘
                                   │
┌────────────────────────────────────────────────────────────────────┐
│                         AGENT OPERATIONS                           │
│                                                                    │
│  context compiler ─┐                                               │
│  memory & skills   ├─► model loop ─► permission gate ─► tools      │
│  event history   ──┘        │             │             sandbox    │
│                             │             │             browser    │
│  budgets / rate limits ◄────┘             │             shell      │
│  audit traces / evals ◄───────────────────┘             files      │
│                                                                    │
│  checkpoints · retries · sleep/resume · incident and deploy gates  │
└────────────────────────────────────────────────────────────────────┘
                                   │
                    source control · tickets · CI/CD · cloud
```

The public record strongly supports this framing. OpenHands — an open platform inspired by Devin but not evidence about Devin's internals — describes an architecture with three explicit components: an agent abstraction, an event stream of actions and observations, and a runtime that executes shell, Python, file, and browser actions inside a sandbox ([OpenHands paper, ICLR 2025](https://arxiv.org/abs/2407.16741)). Cognition's public enterprise documentation describes a different but structurally familiar separation: a cloud-resident, stateless "brain" and a "Devbox" execution environment with a shell, browser, and editor; deployment choices determine where that Devbox runs ([Devin enterprise deployment docs](https://docs.devin.ai/enterprise/deployment/overview)). Devin Outposts make the split even clearer: inference and planning remain in Devin's cloud while command execution, file edits, and repository access run on customer-operated machines through an outbound worker connection ([Outposts docs](https://docs.devin.ai/cloud/outposts/overview)).

Model choice still matters, but as a dependency of the harness rather than the whole product. Cognition's public post about rebuilding Devin for Claude Sonnet 4.5 is unusually candid here: the vendor says the new model's awareness of its context window, self-note-taking behavior, and parallel tool use forced changes in prompts, context management, memory handling, and architecture ([vendor engineering post](https://cognition.com/blog/devin-sonnet-4-5-lessons-and-challenges)). Whatever one thinks of the specific numbers in that post, the engineering lesson is robust: swapping models is not like swapping a stateless autocomplete endpoint. Model behavior interacts with compaction, tool batching, memory, and verification loops.

For CTOs and staff engineers, the practical conclusion is uncomfortable but useful: **AI engineering for agents is mostly systems engineering around the model**. The model is the probabilistic decision core. The product is everything that makes that core safe, recoverable, observable, and economically viable.

## 2\. The operating loop: state, context, execution, permissions, recovery

A production agent loop is not "messages in, text out." It is closer to a control system:

```
1. Authenticate actor + scope the session
   └─ user/service identity, repo scope, environment, budget, policy version

2. Compile context for this step
   └─ stable instructions, task state, relevant memory, skill descriptions,
      fresh repo state, recent artifacts, selected event summaries

3. Model proposes the next action
   └─ answer, tool call, handoff, approval request, or completion claim

4. Deterministic gates decide what may execute
   └─ permissions, hooks, schema validation, tenant/ACL injection, budget checks

5. Execute in an isolated runtime
   └─ shell/files/browser/MCP/tool server, with timeout and resource limits

6. Record the result as state
   └─ append action + observation to event log, update checkpoint, usage,
      artifacts, provenance, and audit trail

7. Verify, pause, recover, or continue
   └─ tests/evals, human approval, retry from checkpoint, sleep/resume,
      escalation, rollback, or next loop iteration
```

The most important distinction is between the **state of the work** and the **context shown to the model**. They are not the same object:

| Layer | What it should hold | Public analogue |
| --- | --- | --- |
| **Event truth** | Append-only actions, observations, approvals, errors, retries, and artifacts with correlation IDs | OpenHands' event stream; OpenAI Agents tracing; Devin audit-log API |
| **Compiled context** | The smallest high-signal token set needed for the next model decision | Anthropic's context-engineering guidance; Claude Code context-window docs |
| **Thread checkpoint** | Resumable execution state at a node, turn, or workflow step | LangGraph checkpointers; OpenAI resumable run state; Temporal event history |
| **Long-term memory** | Curated preferences, decisions, environment gotchas, and reusable facts across sessions | LangGraph stores; Devin Memory; Agent Memory Repo |
| **Machine state** | Filesystem, running processes, installed dependencies, browser/session state | Devin environment snapshots; E2B sandbox pause/resume |
| **Policy state** | Actor identity, roles, allowed tools, network egress, secrets scope, budget, approval requirements | Devin RBAC/audit APIs; Claude permissions; Managed Agents permission policies |

### Compaction is a projection, not a source of truth

Anthropic defines context engineering as curating the optimal token set under the model's finite attention budget, and recommends compaction, structured note-taking, and subagents as different responses to long context ([Anthropic context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)). Claude Code's public docs make the implementation problem concrete: after compaction, project rules and memory can be re-injected from disk, skill descriptions are rebuilt, invoked skill bodies have token caps, a fresh git snapshot can be read, and up to five recently touched files can be re-read ([Claude Code context docs](https://code.claude.com/docs/en/context-window)). The exact details are product-specific, but the architectural lesson generalizes:

> A summary is a lossy rendering of state for a model. The durable system must keep the raw event history, critical invariants, artifacts, and recovery metadata outside that summary.

This is why production harnesses pin non-negotiable rules in files or policy engines rather than relying on a conversation summary. Claude Code explicitly documents that permission rules are enforced by Claude Code, not by the model ([Claude permissions docs](https://code.claude.com/docs/en/permissions)). That sentence captures a central product-grade rule: prompts can steer behavior, but they are not an authorization boundary.

### Recovery has to be designed before the first failure

OpenAI's Agents SDK documentation distinguishes four ways to carry state into the next turn and warns not to mix local replay with server-managed state accidentally. Its approval flow is especially important: a sensitive tool call creates an interruption plus resumable state, and the application resumes the same run rather than starting a fresh user turn ([OpenAI agent runtime docs](https://developers.openai.com/api/docs/guides/agents/running-agents), [guardrails and approvals](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)). LangGraph similarly separates thread-scoped checkpoints from cross-thread stores and uses interrupts for human-in-the-loop pauses ([LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)).

Temporal is the mature distributed-systems reference point. Its durable-execution model records each step in an event history, replays completed steps without re-executing them, and resumes after worker or dependency failures ([Temporal durable execution](https://docs.temporal.io/durable-execution)). Its error-handling guidance adds the part agent teams often forget: activities can execute more than once, so side effects need idempotency keys ([Temporal error handling](https://docs.temporal.io/best-practices/error-handling)). Agent loops amplify this requirement because retries can be triggered by model timeouts, tool crashes, worker rescheduling, human edits, or a model simply repeating a tool call after losing context.

## 3\. Why long-running tasks break naive chatbot architecture

A chatbot is optimized around a synchronous request/response turn. Real engineering work is asynchronous. The agent opens a pull request, waits for CI, receives review comments, reruns tests, asks for credentials, waits for a human decision, and then continues minutes or days later. That violates nearly every hidden assumption in a chatbot deployment:

| Naive chatbot assumption | What happens in a long-running agent | Production requirement |
| --- | --- | --- |
| State fits in conversation history | Shell output, files, browser state, diffs, approvals, and tool errors dwarf the context window | External event log + selective context compiler + compaction with invariants pinned outside it |
| A process lives for one request | Work pauses for CI, review, rate limits, humans, and dependency outages | Durable checkpoints, explicit session status, sleep/resume, event-driven wakeups |
| Retry means resend the prompt | Resending can duplicate emails, migrations, PRs, purchases, or cloud resources | Idempotency keys, side-effect ledger, compensation/rollback paths |
| The human is synchronously present | Approval may arrive hours later from a different interface | Serialized approval state and resumable runs, not a new improvised turn |
| Latency means model response latency | Wall-clock time includes queueing, model calls, tool execution, retries, approval waits, and idle gaps | Phase-level telemetry and separate latency budgets per phase |
| Cost is tokens in/out | Cost includes retries, subagents, tool/API fees, sandbox time, cache misses, failed runs, and verification loops | End-to-end cost ledger and hard budgets at session/team/customer scope |

Cognition's public engineering post argues this point strongly. It says simple containerized agents cannot reliably survive asynchronous software-development gaps, and claims Cognition solved the problem by snapshotting full machine state — memory, process trees, and filesystem — at the hypervisor level so compute can shut down while idle and resume when CI or review feedback arrives. Treat that as a vendor implementation claim, but note the architectural problem it identifies is real ([What We Learned Building Cloud Agents](https://cognition.com/blog/what-we-learned-building-cloud-agents)). E2B's public sandbox documentation demonstrates the same general primitive in a productized API: pause a sandbox and resume its filesystem and memory state later ([E2B sandbox persistence](https://docs.e2b.dev/sandbox/persistence)). Devin's usage documentation separately says idle sessions sleep by default after five minutes and do not consume usage while sleeping ([Devin usage docs](https://docs.devin.ai/admin/billing/usage)).

### Measure the right latency and cost

Inference latency matters, but single-call latency is only one component of user-visible completion time. A useful operational model is:

```
T_wallclock = T_queue
            + Σ(T_model_call)        // input size, reasoning, output length, TTFT vs total
            + Σ(T_tool_execution)    // shell, browser, tests, CI polling, network
            + Σ(T_retry_backoff)     // transient failures and rate limits
            + Σ(T_permission_wait)   // human or policy approval
            + Σ(T_orchestration)     // provisioning, snapshot restore, scheduling
            - T_parallel_overlap     // only where parallelism is safe

C_task = Σ(C_model_tokens)
       + Σ(C_tool_or_search_calls)
       + Σ(C_sandbox_time)
       + Σ(C_verification_and_review)
       + C_failed_or_abandoned_attempts
       - C_cache_and_reuse_savings
```

This decomposition changes optimization priorities. If tests dominate wall time, a faster model does little. If input tokens dominate inference cost, compaction and tool-result clearing may matter more than a cheaper output model. If failed attempts dominate, the cheapest improvement is not a model downgrade; it is a better verifier or tighter task scope. If approval waits dominate, human handoff design is the bottleneck.

The tooling is catching up. Claude Managed Agents documents session budgets as hard spend ceilings priced continuously at public list rates, with sessions pausing at the cap rather than disappearing ([Managed Agents budgets](https://platform.claude.com/docs/en/managed-agents/budgets)). LiteLLM supports budgets across proxy, organization, team, project, key, customer, tag, tool, and even agent-session scopes ([LiteLLM budgets](https://docs.litellm.ai/docs/proxy/budgets)). OpenTelemetry's GenAI conventions are still marked development-status, but they now define agent spans, tool execution spans, and token metrics explicitly intended for usage and cost approximation ([agent spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md), [token metrics](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-token-metrics.md)). Langfuse ties traces, token/cost capture, quality scores, and production evaluation together in an AI-engineering loop ([Langfuse observability](https://langfuse.com/docs/observability/overview)).

## 4\. Subagents and parallelism: compression helps, uncontrolled writes multiply conflict

Subagents are attractive for three legitimate reasons:

1.  **Context compression:** a worker can read thousands of tokens of logs, files, or web pages and return a short summary without polluting the main context.
2.  **Constraint enforcement:** a read-only explorer can lack write tools entirely; a low-cost model can handle a bounded task while an expensive model handles synthesis.
3.  **Independent verification:** a clean-context reviewer or tester can inspect a diff without inheriting the implementation agent's rationalizations.

Claude Code documents exactly this operational tradeoff: each subagent gets its own context window, custom prompt, tool access, and the parent's permission rules, while its requests count toward the same usage limits as the main conversation. It also warns that subagent descriptions themselves consume context and become expensive when overgrown ([Claude Code subagents](https://code.claude.com/docs/en/sub-agents)).

Anthropic's multi-agent research post supplies the cost warning. In its internal analysis, agents used about 4× more tokens than chat interactions and multi-agent systems about 15× more; token usage alone explained roughly 80% of performance variance in the analyzed browsing evaluation. Those are vendor-reported internal measurements, not universal constants, but the economic direction is clear: parallelism can buy capability by spending more total tokens, not by making work free ([Anthropic multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)).

Cognition's two public posts are best read as a maturing design rule rather than a contradiction. In 2025, Walden Yan argued against naive multi-agent systems because parallel agents make implicit decisions that later conflict ([Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents)). In 2026, Cognition said a narrower class works in practice: multiple agents contribute intelligence while writes stay single-threaded ([Multi-Agents: What's Actually Working](https://cognition.com/blog/multi-agents-working)). That is a crisp operational heuristic for any agent platform.

| Use subagents when | Avoid or tightly constrain them when |
| --- | --- |
| The task is read-only research, search, exploration, or log compression | Multiple workers can edit overlapping files or mutable resources |
| The output is compressible into a small, structured summary | The result depends on shared taste, architecture, ordering, or implicit decisions |
| The worker can be isolated by tool permissions or an isolated worktree | Subtasks have hidden dependencies or unclear ownership |
| A clean-context verifier improves recall precisely because it lacks prior rationale | Reviewer and implementer enter unbounded re-litigation loops |
| A cheaper specialist model meets the quality bar for a bounded step | The added coordination cost exceeds the serial-path cost |

The production pattern is therefore not "swarm everything." It is **single-writer execution with parallel intelligence**: parallel explorers, critics, testers, and advisors; one authoritative writer or merger; explicit ownership boundaries; typed handoff contracts; and budget limits per branch. Benchmarks and batch evaluations are a separate case — there, parallelism is often safe because each run is intentionally isolated.

## 5\. Evaluation and benchmarks are operational machinery, not leaderboard decoration

Strong teams treat **agent evaluation** as a production control loop:

```
production traces
  → failure clustering and human review
  → minimized reproduction cases
  → deterministic end-state + process assertions
  → pre-deploy regression gate
  → canary / shadow deployment
  → telemetry, budgets, incident review
  → new production traces
```

OpenAI's own agent evaluation guidance is simple but correct: inspect traces, convert observed failures into repeatable cases, define checks for final responses and important intermediate actions, then rerun before and after workflow changes ([OpenAI agent workflow evaluation](https://developers.openai.com/api/docs/guides/agent-evals)). Langfuse frames the same loop as offline experiments on datasets plus online evaluation on live traces ([Langfuse evaluation concepts](https://langfuse.com/docs/evaluation/core-concepts)).

### Public benchmarks are necessary but not sufficient

SWE-bench is valuable because it evaluates final repository state through tests rather than rewarding persuasive text. SWE-bench Verified is a human-filtered 500-instance subset, and its "Bash Only" view uses the same mini-SWE-agent harness across models to make language-model comparison more apples-to-apples; the full leaderboard intentionally compares complete agent systems with different scaffolds ([SWE-bench Verified](https://www.swebench.com/verified)). This is an important admission: benchmark results measure **model + harness + environment**, not a model in isolation.

But benchmark governance itself is now part of agent operations. In February 2026 OpenAI said it no longer evaluates SWE-bench Verified for frontier launches because of contamination and flawed tests. In its audit of 138 frequently failed problems, OpenAI reports that 59.4% had material test-design or problem-description issues; it also reports evidence that frontier models could reproduce gold patches or problem specifics, implying training exposure ([OpenAI benchmark analysis](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)). Whether or not every team accepts OpenAI's conclusion, the operational lesson stands: a benchmark is a living artifact with contamination, saturation, verifier quality, and harness-version risk.

Verifier quality is not only a release-gate concern. The same machine-checkable discipline has become the scarce input to post-training itself: the companion reading on [why frontier AI companies are hiring RL environment engineers](/writing/rl-environments-data-engines.html) traces how executable environments and adversarially robust verifiers turned into a hiring bottleneck and a training-cost lever. Teams building agent operations infrastructure and teams building training environments are increasingly solving the same problem from opposite ends — one gates what the agent ships, the other shapes what the model becomes.

The original Devin SWE-bench report is a useful labeling exercise. Cognition reported 13.86% end-to-end resolution on a random 25% subset of SWE-bench and published its harness plus output diffs ([Cognition technical report](https://cognition.com/blog/swe-bench-technical-report), [public artifacts](https://github.com/CognitionAI/devin-swebench-results)). That was transparent for a vendor result, but it was still vendor-reported, subset-based, and not directly comparable to every full-set baseline. The correct takeaway is not cynicism; it is measurement discipline.

Other benchmarks expose different operational properties. τ-bench evaluates tool-agent-user interactions against final database state and introduced `pass^k`, the probability of succeeding across all `k` repeated trials. The paper reports that even strong function-calling agents were inconsistent, with GPT-4o below 25% on `pass^8` in the retail domain ([τ-bench paper](https://arxiv.org/abs/2406.12045)). Terminal-Bench's release notes show another mature concern: infrastructure noise. Version 4.0 calibrated CPU, memory, and time resources, removed saturated or flaky tasks, and set a flat eight-hour agent timeout after observing that resource settings and output-token limits can distort measurements ([Terminal-Bench 4.0 notes](https://www.tbench.ai/news/terminal-bench-4-0)).

### A private evaluation suite should test operations, not just answers

-   **Environment-state correctness:** tests, database rows, generated artifacts, repository diff, external side effects.
-   **Process compliance:** permission prompts occurred, forbidden commands never executed, tenant filters were server-injected, approval was bound to the exact action arguments.
-   **Recovery behavior:** kill the worker mid-run, drop a stream, inject a tool timeout, duplicate a webhook, compact context, then verify resume semantics and idempotency.
-   **Human handoff:** approval state remains meaningful after hours, rejection reasons reach the agent, changed arguments require new approval.
-   **Reliability under repetition:** track `pass^k` or repeated-run variance, not only best-of-n success.
-   **Economics:** cost per successful artifact, p50/p95 wall-clock by phase, retry amplification, cache hit rate, human interventions per completed task.

## 6\. Skills and hooks are reusable operational leverage

Skills, memory, hooks, and permissions solve different problems. Treating them as interchangeable creates either token bloat or a false security boundary.

| Mechanism | Best use | What it is not |
| --- | --- | --- |
| **Skill** | A deliberately authored, reusable procedure loaded when relevant — how to test, deploy, triage, review, or investigate | Not a hard security control; not a dump of every fact into every prompt |
| **Memory** | Learned preferences, corrections, decisions, and environment gotchas carried across sessions | Not a transcript archive; not team policy by default; not a place for secrets |
| **Hook** | Lifecycle interception for policy enforcement, context injection, validation, logging, or rewriting before/after events | Not a sandbox; not a substitute for network, filesystem, identity, or tool isolation |
| **Permission policy** | Authorization boundary deciding what tools/actions may run, ask, or be denied | Not prompt advice; not complete if execution-plane isolation is weak |

The Agent Skills format is now a public cross-tool standard: a directory with a required `SKILL.md`, YAML frontmatter, instructions, and optional scripts/reference material ([Agent Skills specification](https://agentskills.io/specification)). Claude Code says skill bodies load only when used, which makes them a progressive-disclosure mechanism rather than permanent prompt weight ([Claude Code skills](https://code.claude.com/docs/en/skills)). Devin's docs likewise say skills are reusable `SKILL.md` procedures, support the open standard, can be discovered in repositories or installed at personal/org/enterprise scope, and can use `allowed-tools` for scoped pre-approval while active ([Devin Skills](https://docs.devin.ai/product-guides/skills)).

Devin's memory documentation gives a clean separation: memory is personal within an organization, stores preferences/corrections/lessons rather than session summaries or secrets, and lives in a persistent Git repository of Markdown notes. It also describes conflict handling when parallel sessions write to the same memory drive and a background "Dreaming" process that consolidates and reorganizes memory ([Devin Memory docs](https://docs.devin.ai/product-guides/memory)). Cognition has open-sourced the underlying format as [Agent Memory Repo](https://github.com/AgentMemoryRepo/agentmemoryrepo). Again, the open spec does not prove all hosted-product behavior, but it is real public evidence of the memory pattern.

### Hooks turn operations into code at the control points

Claude Code hooks are user-defined shell commands, HTTP endpoints, MCP calls, LLM prompts, or subagents fired at lifecycle events such as `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `Stop`, subagent start/stop, and compaction events ([Claude hooks reference](https://code.claude.com/docs/en/hooks)). Devin CLI documents a similar public hook surface: hooks can enforce policies, add context, log actions, modify permissions, block actions, or rewrite tool input at events including `PreToolUse`, `PostToolUse`, `PermissionRequest`, `Stop`, `PostCompaction`, and session lifecycle transitions ([Devin hooks](https://docs.devin.ai/cli/extensibility/hooks/overview)).

The highest-value uses are boring and deterministic:

-   Block destructive shell commands, writes to secret paths, direct production deploys, or dependency confusion patterns.
-   Inject tenant, repository, revision, or change-ticket context server-side rather than trusting the model to remember it.
-   Append every action and approval decision to a tamper-evident ledger with session and turn correlation IDs.
-   Require a test or browser verification after the final edit before accepting a completion claim.
-   Rehydrate non-negotiable operating rules after compaction.

One caution hides in Devin's public hook contract: exit code `2` blocks an action, but other non-zero exits are logged as errors and do not block. That is reasonable for resilience, but security-critical hooks should be designed to fail closed at a stronger layer whenever possible — tool permissions, network policy, filesystem isolation, or a wrapper around the side-effecting system. A monitoring hook that crashes should not become the only thing standing between an agent and production.

## 7\. Business impact: reliability, cost control, auditability, deployment confidence

Executives do not buy context windows or hook events. They buy throughput, risk reduction, and confidence. The translation layer looks like this:

| Engineering primitive | Operational metric | Business effect |
| --- | --- | --- |
| Event ledger + checkpoints + idempotency | Recovered runs without duplicate side effects; interventions per completed task | Less babysitting, fewer incidents, higher delegated throughput |
| Context compiler + memory + skills | First-pass success, repeated instruction rate, tokens per successful artifact | Faster onboarding of agents to real organizational workflows |
| Permissions + sandbox + network egress control | Denied/asked/allowed decisions by scope; violations reaching execution | Smaller blast radius and clearer security review |
| Tracing + audit logs + offline transcript review | Time to reconstruct an incident; percentage of actions attributable to actor, session, and approval | Compliance readiness and postmortem quality |
| Budgets + model routing + cache-aware context | Cost per merged PR/resolution/incident, retry amplification, idle spend | Predictable unit economics rather than surprise inference cost |
| Evaluation gates + canaries + versioned prompts/skills/tools | Regression pass rate, rollback time, drift by release | Deployment confidence as models and harnesses change |

The deployment point is easy to miss. Anthropic's multi-agent production post says long-running agents cannot all be upgraded at once because they may be anywhere in a stateful process; it describes rainbow deployments that keep old and new versions running while traffic gradually shifts ([Anthropic production reliability discussion](https://www.anthropic.com/research/multi-agent-research-system)). That is not a model problem. It is release engineering for probabilistic stateful workers.

Vendor case numbers should be handled with the same care as benchmark numbers. Cognition's cloud-agents post says Itaú, an eleven-month customer with nearly 17,000 engineers, completed migrations 5–6× faster, auto-remediated 70% of static-analysis security vulnerabilities, and doubled test coverage. Those are vendor-reported customer outcomes, not independently audited measurements, but they point at the right executive scoreboard: migration throughput, vulnerability remediation rate, coverage, review capacity, and cost per accepted change.

This is also where "AI utilization" becomes real. A skill turns one engineer's hard-won deployment procedure into repeatable leverage. A hook turns one painful incident into a permanent control. A subagent turns a senior engineer's review attention into a bounded, parallelizable service. Memory turns corrections into compounding organizational context. None of those benefits survive if the surrounding system cannot prove what ran, what it cost, who approved it, and whether the final state passed evaluation.

## 8\. What engineers should build and learn next

The fastest path is not to recreate a full Devin clone. It is to build one narrow vertical slice with production-grade controls from day one.

### Days 0–30: one workflow, one measurable artifact

1.  Pick a bounded workflow with a verifiable artifact: dependency upgrade, incident triage report, test repair, migration PR, or support-resolution draft.
2.  Implement an append-only action log, one isolated execution environment, one deterministic permission gate, one budget, and one end-state evaluation.
3.  Instrument model, tool, retry, approval, and orchestration latency separately. Do not average them into a meaningless "agent latency" number.
4.  Write down the human handoff contract: when the agent asks, what exactly the approver sees, what state is serialized, and what happens on rejection.

### Days 31–60: durability and context discipline

1.  Add checkpoints and failure drills: kill the worker, duplicate a webhook, expire a token, corrupt a tool result, compact mid-task, and resume.
2.  Build a context compiler with explicit inputs and token budgets. Separate event truth, memory, skills, and active task state.
3.  Introduce skills only after the same instructions recur. Version them like code and test them like production configuration.
4.  Make irreversible or external side effects idempotent and approval-bound.

### Days 61–90: controlled parallelism and operational maturity

1.  Start with read-only explorer and clean-context reviewer subagents. Keep writes single-threaded unless ownership boundaries are mechanical.
2.  Add trace-to-dataset mining: every production failure either becomes a regression case, a documented limitation, or a consciously accepted risk.
3.  Run repeated-trial reliability tests and cost-outcome analysis. A 90% demo that is 40% repeatable is not a 90% product.
4.  Practice release operations: version prompts, tools, skills, policies, and harness code together; canary; rollback; preserve compatibility for in-flight sessions.

The learning agenda for AI engineering teams is correspondingly broad: distributed systems recovery and idempotency; authorization and sandboxing; observability; inference cost/latency modeling; evaluation design; secure data boundaries; and the organizational design of review. The model is moving fast, but these are compounding skills that survive model turnover.

## Public evidence map

This section is intentionally compact: what each source actually proves, and what it does not.

| Public source | What it proves | What it does not prove |
| --- | --- | --- |
| [Cognition: What We Learned Building Cloud Agents](https://cognition.com/blog/what-we-learned-building-cloud-agents) | Cognition publicly describes VM-level isolation, full-machine snapshot/resume, orchestration, governance, and integration as hard cloud-agent problems; includes vendor-reported implementation and customer outcomes. | Does not disclose source code, scheduler internals, exact planner/model composition, or independently validate customer metrics. |
| [Devin enterprise deployment](https://docs.devin.ai/enterprise/deployment/overview), [Outposts](https://docs.devin.ai/cloud/outposts/overview), [environment docs](https://docs.devin.ai/onboard-devin/environment) | Public product surface: brain/Devbox separation, isolated session machines, snapshot-booted environments, outbound self-hosted workers, deployment choices. | Does not reveal proprietary hypervisor, control-plane, model-routing, or compaction implementation details. |
| [Devin Memory](https://docs.devin.ai/product-guides/memory), [Agent Memory Repo](https://github.com/AgentMemoryRepo/agentmemoryrepo), [Devin Skills](https://docs.devin.ai/product-guides/skills), [Devin hooks](https://docs.devin.ai/cli/extensibility/hooks/overview) | Documented memory/skills/hooks surfaces: Git-backed Markdown memory, open memory format, Agent Skills standard, lifecycle hooks that can block/rewrite/inject context. | Open formats and docs do not prove every hosted behavior or private tuning. Memory docs are product evidence; the open repo is a spec/artifact. |
| [Devin API](https://docs.devin.ai/api-reference/overview), [audit logs](https://docs.devin.ai/api-reference/v3/audit-logs/enterprise-audit-logs), [AI Guardrails](https://docs.devin.ai/enterprise/features/ai-guardrails), [usage docs](https://docs.devin.ai/admin/billing/usage) | Documented RBAC, service-user attribution, enterprise audit-log APIs, guardrail violation records, usage metering, and sleep behavior. | Does not make audit retention, enforcement quality, or enterprise fit automatically sufficient for every regulated environment. |
| [CognitionAI GitHub](https://github.com/CognitionAI) | Public artifacts exist: [SWE-bench methodology/results](https://github.com/CognitionAI/devin-swebench-results), [QA-Devin examples](https://github.com/CognitionAI/qa-devin), [Kubernetes Outposts reference operator](https://github.com/CognitionAI/devin-outpost-k8s), [blockdiff](https://github.com/CognitionAI/blockdiff), [marketplace plugins](https://github.com/CognitionAI/devin-marketplace). Community hackathon examples such as [d3n](https://github.com/brendanm12345/d3n) and [DevSim](https://github.com/ellenjxu/DevSim) also exist. | These are not the proprietary Devin core. Hackathon projects are experiments, not evidence of production reliability or adoption. |
| [OpenHands paper](https://arxiv.org/abs/2407.16741) and project | Open evidence for event-stream state, action/observation loops, sandboxed shell/Python/browser runtime, skills, delegation, and benchmark integration. | OpenHands is not Devin and should not be treated as a copy of Devin's proprietary internals. |
| [Claude Code context](https://code.claude.com/docs/en/context-window), [subagents](https://code.claude.com/docs/en/sub-agents), [hooks](https://code.claude.com/docs/en/hooks), [permissions](https://code.claude.com/docs/en/permissions), [skills](https://code.claude.com/docs/en/skills) | Detailed public evidence for compaction survival rules, separate subagent contexts, lifecycle hooks, non-model permission enforcement, and progressive skill loading. | Product docs describe Claude Code behavior; they are not a universal guarantee for every harness. |
| [Claude Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview), [budgets](https://platform.claude.com/docs/en/managed-agents/budgets), [session observability](https://platform.claude.com/docs/en/managed-agents/session-observability), [compaction API](https://platform.claude.com/docs/en/build-with-claude/compaction) | Shows agent-harness capabilities being productized: managed sessions, sandboxes, compaction, usage/cost inspection, budgets, OpenTelemetry-oriented observability. | Does not remove the need for application-specific policy, evaluation, data boundaries, or incident response. |
| [OpenAI Agents runtime](https://developers.openai.com/api/docs/guides/agents/running-agents), [guardrails/approvals](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals), [tracing](https://developers.openai.com/api/docs/guides/agents/integrations-observability), [evaluation](https://developers.openai.com/api/docs/guides/agent-evals) | Public patterns for agent loops, session state choices, approval interruptions, resumable state, traces, and converting failures into repeatable evaluations. | Does not make every application using the SDK durable, secure, or correctly evaluated; those remain application responsibilities. |
| [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [Temporal durable execution](https://docs.temporal.io/durable-execution), [E2B persistence](https://docs.e2b.dev/sandbox/persistence) | Independent public implementations/documented primitives for checkpoints, long-term stores, event-history replay, idempotency guidance, and sandbox pause/resume. | One primitive does not solve agent semantics; correctness still depends on state modeling, side-effect design, and operational discipline. |
| [Anthropic context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), [multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system), [building effective agents](https://www.anthropic.com/research/building-effective-agents) | Vendor-published engineering lessons on finite attention budgets, compaction, structured memory, subagent compression, production checkpoints/tracing/rainbow deployments, and token-cost tradeoffs. | Internal measurements such as 4×/15× token multipliers and eval improvements are vendor-reported, not universal constants. |
| [OpenTelemetry GenAI conventions](https://github.com/open-telemetry/semantic-conventions-genai), [Langfuse](https://langfuse.com/docs/observability/overview), [LiteLLM budgets](https://docs.litellm.ai/docs/proxy/budgets) | The observability/cost-control stack is standardizing around agent spans, tool spans, token metrics, traces, cost tracking, budgets, and production evaluation loops. | OpenTelemetry GenAI conventions are development-status; telemetry does not itself enforce policy or guarantee correct cost attribution. |
| [SWE-bench Verified](https://www.swebench.com/verified), [OpenAI's 2026 critique](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), [τ-bench](https://arxiv.org/abs/2406.12045), [Terminal-Bench 4.0](https://www.tbench.ai/news/terminal-bench-4-0) | Benchmarks can test end-state correctness, repeated reliability, harness sensitivity, verifier quality, and infrastructure noise. | A leaderboard score is not a production SLO. Contamination, saturation, task quality, harness differences, and subset choices matter. |
