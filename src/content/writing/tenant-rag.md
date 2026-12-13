---
title: "Per-tenant RAG isolation in multi-tenant AI SaaS"
description: "How to design tenant-isolated RAG for a multi-tenant AI SaaS: per-user vector stores vs shared store with server-enforced metadata filters, quota math, GDPR deletion, and cross-tenant leak failure modes."
pubDate: "2026-12-04"
kind: "field-guide"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "Multi-Tenant RAG"
  - "Tenant Isolation"
  - "Vector Databases"
  - "AI Security"
abstract: "Explains tenant-isolation choices for multi-tenant retrieval systems: per-user stores, shared stores with server-enforced metadata filters, quota design, and deletion boundaries. Evidence combines production design constraints with the Gemini File Search API contract; it is architecture guidance rather than a benchmark of retrieval quality."
limitations:
  - "The article does not compare retrieval quality across vector databases or embedding models."
  - "Quota figures are provider- and tier-specific and must be rechecked against current pricing and limits before capacity planning."
  - "Server-side filter enforcement prevents a class of accidental cross-tenant retrieval, but it is not a complete authorization or compliance design by itself."
references:
  - title: "Gemini File Search documentation"
    url: "https://aistudio.google.com/docs/file-search"
  - title: "Gemini File Search document metadata reference"
    url: "https://aistudio.google.com/api-reference/file-search/documents"
  - title: "Google AIP-160 list-filter syntax"
    url: "https://google.aip.dev/160"
---

"Add RAG to your SaaS" is the easy part. The hard part nobody warns you about: in a multi-tenant product, **retrieval is a security boundary**. If tenant A's query can surface tenant B's documents, you don't have a search bug — you have a data breach with a latency SLA. This post is the design I use, in two phases, and the failure modes that decide which one you actually need.

## The two architectures

Every managed vector/RAG service forces a choice. Both are legitimate; they fail in different places.

|  | Phase 1 — siloed stores | Phase 2 — shared store + metadata |
| --- | --- | --- |
| Layout | One store per tenant; `user_id → store_name` map in your datastore | One shared store; every doc tagged `customMetadata:{tenant_id}` |
| Retrieval call | Attach only that tenant's store per request | Always pass `metadata_filter` set *server-side* |
| Isolation strength | Physical — impossible to cross | Logical — depends on your filter never being bypassed |
| Scaling ceiling | Provider project quotas (per-store limits, total project cap) | Index size, metadata-filter latency |
| GDPR delete | Drop the whole store — clean | Delete by metadata — eventual consistency |
| Best for | Up to a few thousand tenants | 10k+ tenants, cost pressure |

## The rule that matters most

> Tenant scope is enforced in the **request builder**, never trusted from the client.

In the shared-store design, the single most dangerous line of code in your system is a `metadata_filter` assembled from a client-supplied parameter. One missing parameter and every tenant's documents are retrievable. The filter must be constructed server-side from the *authenticated* session — the client can narrow within their own scope, never widen it.

## Quota math is a design input, not an afterthought

Managed RAG billing has non-obvious multipliers that determine your unit economics before you write a line of product code. The facts I plan around (verify against your provider's current docs — these change):

-   Store size is billed at roughly **3× input bytes** (input + embeddings + index overhead)
-   Indexing is charged per token; **query-time embedding is free**; retrieved chunks bill as normal input tokens on that turn
-   Provider projects have a **project-wide total quota** shared across all stores — per-tenant stores don't get per-tenant quota
-   Per-file size caps and per-store size caps constrain what "unlimited uploads" can mean

Worked example: with a 40MB-per-user cap and a 1TB project quota, your ceiling is ~8,000 full-cap tenants — not the 100k your marketing page hopes for. Per-user limits (doc count, file size, total bytes) are therefore **the cost control**, and they should differ by plan tier while isolation stays identical for everyone.

## Failure modes I've seen (and designed against)

1.  **Unscoped attachment.** A code path attaches "the knowledge store" without scoping to the requesting user. Cross-tenant leak. Fix: the request builder takes the authenticated user as a required argument — no default, no optional.
2.  **Client-supplied filters.** Frontend sends `?tenant_id=`. Trivially exploitable. Fix: filter built from session, client params can only narrow.
3.  **Stale index after delete.** User deletes a document; the vector store still serves it for hours. Fix: treat retrieval freshness as part of the delete contract, not best-effort.
4.  **Quota bypass via concurrency.** Per-user limits checked at upload but not at query time. Fix: enforce at both boundaries.
5.  **Store proliferation.** Phase-1 silo design hits the provider's project-wide store cap at exactly the moment you're scaling. Fix: know your ceiling *before* you need Phase 2, and keep the retrieval interface identical across both so migration is a backend swap, not a rewrite.

## The meta-lesson

Multi-tenant RAG is where "it works in the demo" goes to die. The demo has one user; production has adversarial neighbors. The design that survives is boring: scope enforced server-side, quotas as first-class limits, deletion as a contract, and a migration path between isolation architectures that doesn't change your API. Get those four right and the retrieval quality questions — chunking, reranking, hybrid search — are the fun part you actually get to spend time on.
