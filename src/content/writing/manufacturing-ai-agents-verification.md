---
title: "Manufacturing doesn't need smarter AI. It needs AI that can be checked."
description: "An evidence-informed opinion on industrial AI agents: why operational context and machine-checkable verification constrain adoption in equipment-intensive manufacturing more than model size does."
pubDate: "2026-12-04"
kind: "analysis"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "Industrial AI Agents"
  - "Manufacturing AI"
  - "Neuro-Symbolic Verification"
  - "Manufacturing Ontologies"
  - "Semiconductor Equipment"
  - "On-Premise AI"
abstract: "Argues that industrial AI adoption is controlled less by model capability than by two missing layers: operational context and machine-checkable verification. The article is an evidence-informed opinion drawing on manufacturing interoperability standards, industrial ontology work, and recent agent-verification research; it does not claim a completed semiconductor-equipment benchmark."
limitations:
  - "This is an opinionated synthesis, not a controlled study of manufacturing adoption."
  - "The ontology argument is grounded in standards and prior art, but the author's equipment-ontology program is still early and lacks a public measured benchmark."
  - "Geometric solver checks are only one verification layer; process, safety, and operational constraints require additional evidence before similar claims can be made."
  - "The semiconductor-equipment framing concerns operations and manufacturing context, not semiconductor device physics or materials research."
references:
  - title: "ISA-95 standard — Enterprise–Control System Integration"
    url: "https://www.isa.org/standards-and-publications/isa-standards/isa-95-standard"
  - title: "IOF Core Ontology"
    url: "https://spec.industrialontologies.org/portal/release/202603/core.html"
  - title: "Fraunhofer IOSB — open62541 OPC UA stack"
    url: "https://www.iosb.fraunhofer.de/en/projects-and-products/open62541.html"
  - title: "OPC Unified Architecture — OPC Foundation"
    url: "https://opcfoundation.org/about/opc-technologies/opc-ua/"
  - title: "Agent-RLVR: Training Software Engineering Agents via Guidance and Environment Rewards"
    url: "https://arxiv.org/abs/2506.11425"
  - title: "CADAgentBench: Benchmarking LLM Agents on End-to-End Mechanical Engineering Workflows"
    url: "https://arxiv.org/abs/2612.06015"
  - title: "vericad artifact"
    url: "https://github.com/signalgap9-del/vericad"
---

**Contents** [1\. The factory floor has heard this pitch before](#skeptic) [2\. Why manufacturing is the hardest environment for agents](#hard) [3\. Missing layer one: context has a 30-year-old name](#context) [4\. Missing layer two: verification, not model confidence](#verification) [5\. Why Europe is oddly well-positioned](#europe) [6\. What I'm building, and what I don't know yet](#building)

## 1\. The factory floor has heard this pitch before

If you want to understand how manufacturing will adopt AI agents, don't start with the technology. Start with the skepticism — because it is earned.

The people who run semiconductor equipment lines and automotive plants have sat through two decades of transformation pitches. ERP. IoT platforms. Industry 4.0. Digital twins that were mostly dashboards. Predictive maintenance pilots that died in the proof-of-concept graveyard because the vibration model didn't survive contact with a machine that was built in 1997 and modified twice since. Each wave left behind real improvements — and a deep, healthy instinct: *show me it works on my line, or don't waste my shift.*

I think that instinct is correct, and I say that as someone who builds AI agents for a living. The demo-driven culture of AI — impressive video, cherry-picked trajectory, "imagine what this means for your industry" — is precisely calibrated to fail in a place where a wrong action scraps a wafer lot worth more than the engineer watching it, or sends a robot arm into a fixture that costs a week of downtime. The people who work there know something the demo never mentions: **in manufacturing, the error budget is physical.**

So here is my opinion, stated plainly: the next wave of industrial AI will not be decided by who has the smartest model. It will be decided by who solves two boring-sounding layers that the hype cycle keeps skipping — context and verification. And the manufacturers and engineers who are most skeptical of AI hype are, whether they know it or not, already holding most of the pieces.

## 2\. Why manufacturing is the hardest environment for agents

Software agents became genuinely useful in the last two years for one reason: code is machine-checkable. A coding agent proposes a change, the compiler and test suite judge it, and the agent iterates against a signal it cannot argue with. The entire agentic wave — including the systems I work on — is downstream of that fact.

Now look at what an industrial agent faces:

-   **No public training data.** The internet contains millions of lines of open-source code and almost nothing about how a specific deposition chamber behaves when its throttle valve drifts. Process knowledge lives in the heads of engineers, in tuning logs nobody digitized, in tribal knowledge that retires when people do.
-   **The data can't leave the building.** Equipment parameters, recipes, yields — this is the crown-jewel IP of every fab and plant. Sending it to a third-party API is not a security review item; it's a non-starter. Whatever AI runs here runs on-premise, on hardware the customer owns, often air-gapped.
-   **The cost of a wrong answer is not a wrong answer.** A chatbot hallucinating a fact is embarrassing. An agent hallucinating a torque spec, a recipe step, or a BOM substitution is a scrapped lot, a damaged tool, or a person hurt.
-   **Everything is context.** The same alarm means different things depending on the recipe running, the chamber's maintenance history, the lot in process, and which upstream tool the wafer came from. Raw telemetry without that structure is noise.

This is why "just wrap GPT around your historian" demos die in a week. The model isn't the missing piece. The missing pieces are the two layers around it.

## 3\. Missing layer one: context has a 30-year-old name

Ask an LLM a question about your factory and it fails in a specific way: it doesn't know what your things *are*. Not the words — the relationships. That this equipment is a chamber belonging to a tool, that the tool runs recipes, that a recipe is a versioned object with parameters and change history, that a lot traces through equipment and time, that a BOM revision propagates into work instructions downstream. Strip away the relationships and every query becomes a bag of keywords.

The AI field is rediscovering this problem and calling it "ontologies" or "semantic layers" as if it were new. It is not new. Manufacturing has been building exactly this for thirty years: [ISA-95](https://www.isa.org/standards-and-publications/isa-standards/isa-95-standard)'s equipment/material/process models, the [IOF Core ontology](https://spec.industrialontologies.org/portal/release/202603/core.html), [OPC UA](https://opcfoundation.org/about/opc-technologies/opc-ua/) companion specifications, decades of painful semantic-integration work that never made headlines because it was plumbing. There is a whole discipline — with real theory, real standards, and real battle scars — that most AI engineers have never read.

My strong opinion: the manufacturing ontology work of the last thirty years is about to become some of the most valuable infrastructure in industrial AI, because agents need exactly what it provides — a machine-readable statement of what exists, how it relates, and what actions are even meaningful. Not embeddings of PDFs. Structure. When we ground retrieval and agent actions in a manufacturing ontology rather than embedding-only retrieval, the difference isn't accuracy-on-a-benchmark. It's that the agent stops proposing actions that are semantically impossible — querying a lot genealogy that doesn't exist, propagating a change into a BOM view that shouldn't carry it.

Europe, incidentally, has relevant institutional depth. Fraunhofer IOSB has long published and maintained industrial interoperability work, including the open-source [open62541 OPC UA stack](https://www.iosb.fraunhofer.de/en/projects-and-products/open62541.html) and AutomationML/OPC UA information-modeling projects. The broader European industrial habit of precision about what things are called and how they relate — sometimes mocked as pedantry — turns out to be exactly the discipline this problem requires.

## 4\. Missing layer two: verification, not model confidence

The second layer is the one I work on most directly, and the one I think matters most.

An LLM is a probabilistic generator. It will produce a CAD modification, a parameter change, a maintenance procedure — fluent, plausible, and wrong in ways it cannot feel. In software we fixed this with compilers and tests. Manufacturing needs the equivalent, and it turns out the equivalent exists: **solvers**. Geometry kernels that can check whether two parts interfere. Constraint solvers that can decide whether a design change violates a physical or process rule. Physics that does not care how confident the model sounded.

The architecture that works is not "bigger model." It's a loop: the neural side proposes, the symbolic side disposes. The agent generates a modification; a solver pipeline checks interference, contact, clearance, constraint integrity; failures go back into the agent as structured diagnostics it can repair against. [CADAgentBench](https://arxiv.org/abs/2612.06015) is useful recent evidence for this shape: interactive sandboxes, in-loop solvers, and isolated rule-based final verification measure different parts of the engineering workflow. Generation is probabilistic — validity is decided by checkers that share none of the model's failure modes. The literature is starting to call this neuro-symbolic AI, and the manufacturing version of it has a crisp property: *no unverified change reaches the physical world.*

And here is the part almost nobody talks about: once you have a checker, you have more than safety. You have a training signal. Verified-correct trajectories become fine-tuning data. Failure-repair pairs become preference data. [Agent-RLVR](https://arxiv.org/abs/2506.11425) shows the software-agent version of that loop: environment rewards and verifier-like guidance can become post-training signal. The verifier is not just a guardrail — it is the data engine that lets a small on-premise model get genuinely better at your factory's specific work, on your own GPUs, without a byte leaving the site. Verification is how industrial AI compounds.

## 5\. Why Europe is oddly well-positioned

From the outside, the AI race looks like a story about two countries. I think industrial AI is where that story breaks.

Consider what this domain actually demands: deep process knowledge (Europe's Mittelstand is dense with it); respect for craft and precision engineering; an installed base of the world's most advanced production equipment; ontology and semantics heritage (Fraunhofer, TU Dresden's knowledge representation school, decades of OPC UA work); and — the one American tech culture treats as a burden — a genuine insistence that critical data stays under your own control. In consumer AI, data sovereignty is friction. In industrial AI, it's simply the correct answer to "where does the inference run?" Eindhoven understands this. So does every automotive plant in Baden-Württemberg.

The US will keep winning the model layer. But models are increasingly a commodity input — and open-weight models are already good enough to do useful work when the layers around them are right. The scarce assets in industrial AI are context and verification, and those are built close to the machines, by people who respect what the machines do. That is not a race Europe is losing. Honestly, as a Korean engineer who grew up watching a manufacturing-heavy economy turn process knowledge into export power, it looks to me like the most natural fit in the world.

## 6\. What I'm building, and what I don't know yet

I work on exactly these two layers. I build agent harnesses that operate engineering software — CAD tools, PLM workflows — directly, and solver pipelines that verify what the agents propose before anything ships. I work on the post-training loop that turns verified outcomes into better small models, served on-premise because the data cannot leave. I am not neutral in this analysis; I've bet my career on it. But I've tried to argue it in a way you can check, because that's rather the point.

In the spirit of the skepticism I praised at the top, some honesty about what I don't know: I don't know yet how well solver verification scales to the full messiness of process constraints, beyond the geometric checks that already work. I don't know how much of the thirty-year ontology tradition transfers cleanly versus how much needs rebuilding for agents. And I know that the hardest part of this work isn't any algorithm — it's sitting with the engineers who actually run the lines, and earning enough of their trust to learn what the machine really does when it vibrates that way. I'm early in that education. The senior process engineers I've had the luck to work with have been generous teachers, and I try to write software that is worthy of what they know.

If you work on industrial AI in Europe or the US — especially if you're skeptical of most of what you read about it — I'd genuinely like to hear where you think this analysis is wrong. The factory floor has heard enough pitches. I'd rather have the argument.
