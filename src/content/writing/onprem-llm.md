---
title: "Running LLM inference on customer GPUs — an on-prem serving field guide"
description: "A production field guide to self-hosted LLM serving: vLLM vs SGLang internals (PagedAttention, RadixAttention, continuous batching), quantization trade-offs, structured output enforcement with xgrammar JSON schemas, prefix caching for RAG workloads, and operating inference on customer GPUs."
pubDate: "2026-12-04"
kind: "field-guide"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "On-Premise LLM Serving"
  - "vLLM"
  - "SGLang"
  - "Structured Outputs"
  - "GPU Inference"
abstract: "Field guide to serving LLMs on customer-controlled GPUs: memory management, quantization, structured-output enforcement, prefix caching, quality regression, and operational ownership. Evidence combines official serving-stack documentation, the vLLM paper, and production operating constraints; it is not a universal benchmark across hardware types."
limitations:
  - "Performance characteristics depend heavily on model, GPU generation, quantization method, prompt distribution, and concurrency; the article does not provide a portable benchmark number."
  - "Documentation and implementation details change quickly in vLLM and SGLang, so exact configuration guidance should be rechecked before deployment."
  - "The article reflects production operating constraints but does not cover every security, compliance, or procurement requirement."
references:
  - title: "vLLM documentation"
    url: "https://docs.vllm.ai/en/stable/"
  - title: "vLLM structured outputs documentation"
    url: "https://docs.vllm.ai/en/stable/features/structured_outputs/"
  - title: "vLLM automatic prefix caching documentation"
    url: "https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/"
  - title: "SGLang repository"
    url: "https://github.com/sgl-project/sglang"
  - title: "Efficient Memory Management for LLM Serving with PagedAttention"
    url: "https://arxiv.org/abs/2309.06180"
  - title: "SGLang memory-cache implementation"
    url: "https://github.com/sgl-project/sglang/tree/main/python/sglang/srt/mem_cache"
---

**Contents** [1\. Why "just call the API" fails in enterprise](#why) [2\. The serving stack: vLLM and SGLang under the hood](#stack) [3\. Hardware reality: fitting the model into GPUs you didn't choose](#hardware) [4\. Structured outputs: making machine-readable output reliable](#guided) [5\. Prefix caching: the feature that decides RAG economics](#prefix) [6\. Quality as a regression surface](#quality) [7\. Operations you didn't sign up for](#ops) [8\. When on-prem doesn't make sense](#honest)

## 1\. Why "just call the API" fails in enterprise

Every AI feature demo eventually hits the same wall. The product works against OpenAI or Gemini, the demo lands, and then the customer's security review arrives: regulated records, unreleased IP, customer data under residency constraints — none of it can be sent to a third-party endpoint. Not "shouldn't," *can't*. The data residency constraint is contractual, sometimes regulatory, and non-negotiable.

At that point "add an LLM feature" silently becomes "operate an LLM inference service." You now own:

-   **The GPUs** — hardware the customer bought, possibly last year, possibly a mixed fleet of SKUs you didn't select.
-   **The serving stack** — vLLM, SGLang, or TGI: batching, scheduling, memory management, and their failure modes.
-   **The quality surface** — a frozen model version whose outputs you must regression-test forever, because there's no provider silently improving it underneath you.
-   **The pager** — no provider status page. When inference degrades at 2am customer time, it's your problem.

This guide is what that ownership actually looks like in production — the mechanisms that matter, the configuration that decides whether it works, and the places where the cloud-API intuition actively misleads you.

## 2\. The serving stack: vLLM and SGLang under the hood

Both vLLM and SGLang expose an OpenAI-compatible API, so at the application layer they look interchangeable. They aren't — the differences are in how they manage the two scarcest resources in inference: **GPU memory** and **attention computation**.

### Continuous batching: the baseline everyone has

Naive inference processes one request at a time — generate all tokens for request A, then request B. GPU utilization collapses because generation is memory-bandwidth-bound: you're shuffling weights for a handful of tokens at a time. Continuous (iteration-level) batching re-schedules at *every decode step*: finished requests leave the batch, new requests join mid-flight, and the GPU stays saturated as long as the queue is non-empty.

This is table stakes in both engines — it's why a single A100-class card can serve dozens of concurrent users instead of one. If a serving stack doesn't do this, it's a demo engine, not a production engine.

### PagedAttention (vLLM): memory management for the KV cache

The KV cache — stored attention keys and values for every generated token — grows linearly with sequence length and is the dominant memory consumer during serving. vLLM's core contribution is **PagedAttention**: it manages the KV cache the way an OS manages virtual memory. Cache blocks are fixed-size pages that can be non-contiguous in physical memory, allocated on demand, and freed the moment a sequence finishes.

The naive alternative — pre-allocating a contiguous buffer sized for the model's maximum context per request — wastes 60–80% of KV memory on real-world traffic where most sequences are far shorter than the max. Paging turns that waste into usable batch capacity, which is why vLLM's throughput numbers became the reference point the whole field measured against.

### RadixAttention (SGLang): prefix caching as a first-class structure

SGLang attacks the same problem from a different angle. Its **RadixAttention** stores the KV cache in a radix tree keyed by token prefixes: when a new request arrives, the engine finds the longest cached prefix and reuses its KV state instead of recomputing it.

Why this matters enormously for RAG and agent workloads: every request in a retrieval system shares a long, identical prefix — system prompt, tool definitions, few-shot examples — before the retrieved context diverges. With RadixAttention, that shared prefix is computed once and reused across thousands of requests. On our workloads, prefix caching routinely cuts time-to-first-token and prefill cost by an order of magnitude for the shared portion of the prompt. It's the difference between RAG being economically viable on-prem and being a latency/cost disaster.

vLLM has since added its own automatic prefix caching that achieves similar effects, so the practical takeaway is: **check that prefix caching is enabled and verify it's actually hitting** — a misconfigured cache silently falls back to full prefill on every request, and nothing errors.

### The decision

|  | vLLM | SGLang |
| --- | --- | --- |
| Memory model | PagedAttention — paged KV blocks | RadixAttention — prefix tree reuse |
| Prefix reuse | Automatic prefix caching (v1) | Radix tree, per-request longest-match |
| Structured output | structured outputs API; xgrammar/guidance backends (version-dependent) | xgrammar backend, OpenAI `response_format` |
| Distributed | TP/PP/DP, well-trodden | TP/DP/EP, strong on large clusters |
| Ecosystem | Largest — most examples, quantization coverage | Fast-moving; strong on agentic/RAG patterns |

In practice: for a first deployment, pick whichever your team can operate — both are OpenAI-compatible, so the application doesn't care. For RAG-heavy workloads, SGLang's radix caching is the more interesting bet; for maximum quantization flexibility and community support, vLLM is the safer default.

## 3\. Hardware reality: fitting the model into GPUs you didn't choose

Cloud inference assumes you pick the hardware. On-prem inverts that: the customer already owns the GPUs — last year's purchase, a mixed fleet, whatever was cheapest at procurement time. Your serving configuration has to degrade gracefully across SKUs you didn't select.

### The memory budget equation

What actually has to fit in VRAM:

```
VRAM required ≈ model weights + KV cache + activation overhead
```

Weights are the easy part — a 8B model at FP16 is ~16GB, at 4-bit AWQ ~5GB. The KV cache is the variable that bites you: it scales with *batch size × context length*. A 32k-token context at batch 32 across a 70B model can easily exceed the weights themselves. This is why "the model fits" is never the right question — "the model plus realistic KV cache at our target concurrency fits" is.

### Quantization: not optional, the baseline

On customer hardware, quantization stops being an optimization and becomes a launch requirement. The practical options, in order of maturity:

-   **AWQ / GPTQ (4-bit)** — mature, well-supported in both engines, quality loss usually acceptable for instruction-tuned models. This is the workhorse for consumer-grade and older datacenter GPUs.
-   **FP8** — on Hopper-class hardware (H100), FP8 weights + FP8 KV cache roughly doubles effective capacity with minimal quality loss. If the customer has H100s, this is the configuration to reach for first.
-   **FP16/BF16** — only if the model genuinely fits with headroom for KV cache at your concurrency target. Don't default to it.

The failure mode to avoid: discovering at deployment that the model fits in weights but OOMs the moment real traffic creates KV pressure. Benchmark with *your* context lengths and *your* batch sizes, not the model card's headline numbers.

### Multi-GPU serving

When one card isn't enough, tensor parallelism (`--tp N`) splits each layer across N GPUs. It works, but it demands fast interconnect — NVLink within a node is fine, PCIe-only multi-GPU setups will bottleneck at the all-reduce operations. A realistic rule: **prefer a smaller quantized model on one GPU over a bigger model stretched across a slow interconnect.** Latency under TP scales with communication, and for interactive workloads TTFT matters more than peak throughput.

## 4\. Structured outputs: making machine-readable output reliable

This is the section most "LLM feature" writeups skip, and it's where production systems live or die. In a document-grounded product, the model must return not just text but *citations tied to retrieved sources*, *fields that fit a schema*, *output that downstream code can consume without a parser that apologizes.*

"Prompt the model to return JSON" gives you JSON-shaped text most of the time. Production needs a guarantee. That's what **structured-output enforcement** provides: constraints applied *during* generation, at the token level, so invalid output is never produced rather than filtered afterward.

### How it works mechanically

At each decode step, the engine computes logits over the vocabulary, then a structured-output backend masks out every token that would violate the constraint. The model literally cannot emit a token that breaks the schema. Current vLLM documentation frames this as **structured outputs**: JSON schema, regex, enum choices, context-free grammars, and structural tags are passed through the OpenAI-compatible API or engine parameters. Backend support is version-dependent; current releases emphasize xgrammar and guidance backends, while older `guided_*` request fields and the `lm-format-enforcer` backend have been removed. Treat exact flags as deployment-time configuration to verify against the pinned serving version, not as a stable application contract.

### What this looks like in code

Against a vLLM or SGLang OpenAI-compatible endpoint, constrained generation is just a request parameter — no post-processing needed:

```
response = client.chat.completions.create(
    model="customer-model",
    messages=[{"role": "user", "content": prompt}],
    temperature=0,
    response_format={
        "type": "json_schema",
        "json_schema": {
            "name": "grounded_answer",
            "schema": {
                "type": "object",
                "properties": {
                    "answer": {"type": "string"},
                    "citations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "doc_id": {"type": "string"},
                                "quote": {"type": "string"}
                            },
                            "required": ["doc_id", "quote"]
                        }
                    },
                    "confidence": {"type": "number"}
                },
                "required": ["answer", "citations", "confidence"]
            },
        }
    }
)
```

The schema constraint matters because the serving backend enforces it during generation rather than asking the model to try to comply. For citation grounding specifically, we constrain the model to emit `doc_id` references from the retrieved set — the citation isn't the model's memory of a source, it's a pointer the grammar forced it to populate. That converts "the model usually cites correctly" into "the model structurally cannot emit output outside the schema" — a much stronger property for a high-stakes domain where a malformed or fabricated reference is a real-world error. Schema validity still does not prove that the selected citation is semantically correct; that requires a separate verifier.

vLLM's Python API exposes the same capability more directly via `StructuredOutputsParams` — choice, regex, JSON schema, or raw grammar — which is useful when you want constraints that don't map cleanly onto OpenAI's `response_format` (e.g., a custom EBNF grammar for a domain-specific citation format).

### The caveat nobody mentions

Structured-output enforcement has a cost: constrained tokens can fight the model's learned distribution, occasionally producing lower-quality text inside the valid structure. And overly complex schemas increase compile/masking overhead per step. The practical guidance: constrain the *shape* (JSON schema, required fields, enums) aggressively, but leave the *content* of string fields free — don't grammar-constrain natural language answers unless you have a measured reason to.

## 5\. Prefix caching: the feature that decides RAG economics

Retrieval-augmented generation has a structural inefficiency: the system prompt, tool definitions, domain instructions, and few-shot examples are *identical across every request* — often 2–8k tokens — while only the retrieved documents and user query differ. Naive serving recomputes the KV state for that shared prefix on every single request.

Prefix caching eliminates this. The engine caches KV state keyed by token prefix; identical prefixes hit the cache and skip prefill entirely. On workloads where the shared prefix dominates prompt length — which describes nearly every production RAG deployment — this is the single highest-leverage serving feature you can enable.

### Making it actually work

-   **Stabilize the prefix.** Cache hits require token-identical prefixes. A timestamp, a rotating few-shot example, or a per-request nonce anywhere in the system prompt silently destroys hit rates. Put all per-request content (retrieved docs, user query, conversation history) *after* the stable prefix — cache is prefix-based, so anything before the divergence point is reusable, anything after isn't.
-   **Verify hits, don't assume them.** Both engines expose prefix-cache metrics (hit rate, cached tokens). A dashboard showing `prefix_cache_hit_rate` near zero means your prefix isn't stable — find the nondeterminism before tuning anything else.
-   **Size the cache to your working set.** The cache is finite GPU memory. If your stable prefixes exceed cache capacity, you'll see thrash — hits followed by evictions followed by misses. This is a capacity-planning problem, not a tuning problem.

RadixAttention (SGLang) does longest-prefix matching in a radix tree, so it handles *partial* prefix overlap — two requests sharing the first 4k of a 6k-token prefix still reuse 4k. vLLM's automatic prefix caching works at block granularity with similar effect. For multi-tenant RAG where different tenants share the system prompt but diverge on retrieved content, this partial-match capability is what makes tenant isolation and cache efficiency compatible rather than opposed.

## 6\. Quality as a regression surface

Here's the asymmetry that catches teams: a cloud model improves silently underneath you; your on-prem model is frozen at whatever checkpoint you deployed. Every config change — quantization level, structured-output grammar, temperature, context-length truncation — is a potential quality regression that no provider will warn you about.

The working setup:

-   **Golden-set regression tests.** A fixed corpus of real queries — the awkward ones, the ambiguous ones, the ones that broke last quarter — with expected properties (must cite doc X, must refuse, must produce schema-valid output). Run on every config change, same as you run unit tests on code. Cheap to build, catches the regressions that matter.
-   **Faithfulness, not fluency.** Score answers against their retrieved sources — does the answer actually follow from the cited chunks? A confident wrong answer with a fabricated citation is categorically worse than no answer. In high-stakes domains where a wrong answer propagates downstream, this is the metric that matters.
-   **Confidence gating.** Below a threshold, escalate to human review instead of generating. Structured-output enforcement gives you structured confidence signals; use them. "I don't know" is a feature in high-stakes domains.
-   **Version everything.** Model checkpoint, serving engine version, quantization method, grammar definitions — all pinned and recorded. When a customer asks "why did the answer change after the update," you need to reproduce the exact serving config that produced it.

## 7\. Operations you didn't sign up for

The cloud API hid an operational surface that on-prem hands back to you:

-   **You are the observability stack.** No provider dashboard. You need metrics for queue depth, time-to-first-token, inter-token latency, prefix-cache hit rate, KV-cache utilization, error rates — plus alerting routed to someone who can actually fix it. Both engines expose Prometheus endpoints; wire them to your existing monitoring rather than inventing parallel observability.
-   **Updates are change-managed.** Model upgrade, engine upgrade, driver update — each is a regression surface requiring golden-set runs. "Just redeploy" is a documented process with rollback criteria, not a kubectl command.
-   **The network is hostile.** Customer firewalls, proxies, air-gapped segments are the norm. Telemetry pipelines that assume outbound internet access silently fail — the deployment works, the monitoring doesn't, and you find out during the incident.
-   **Capacity is a forecast.** Cloud autoscaling doesn't exist on-prem. If traffic doubles, you need a pre-agreed answer: queue, degrade, or provision more GPUs on a lead time measured in weeks.

## 8\. When on-prem doesn't make sense

The contrarian section, because the honest answer matters more than the elegant one. On-prem LLM serving is the right answer when data residency is a hard constraint — regulated industries, defense-adjacent work, IP-sensitive customer data. It's the *wrong* answer when:

-   **The constraint is preference, not requirement.** If the data could legally go to an API with a zero-retention agreement, the operational overhead of self-hosting rarely pays for itself at small scale.
-   **Traffic is spiky and unpredictable.** You can't autoscale GPUs you don't have. Cloud's elasticity is worth real money for bursty workloads.
-   **The model must be frontier.** On-prem economics favor smaller, specialized models (7B–70B class, quantized). If the product genuinely needs GPT-4-class reasoning, on-prem costs exceed the API by an order of magnitude.
-   **There's no one to operate it.** This is an inference service, not a model download. If nobody owns serving config, quality regression, and the pager, it will work in the demo and fail in production.

The teams that make on-prem work treat it like the infrastructure it is — with the same operational rigor as the databases and queues around it. The leverage isn't in model selection; it's in the unglamorous layers: serving configuration, prefix-cache economics, structured output guarantees, and knowing when to say "I don't know."
