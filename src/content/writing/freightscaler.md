---
title: "Building a real-time freight risk intelligence SaaS, serverless-first"
description: "Architecture teardown of FreightScaler: React/TypeScript frontend on CloudFront, AWS serverless backend (Lambda, DynamoDB, OR-Tools VRP), NWS/NOAA hazard feeds, multi-tenant quotas and idempotency, 24 ADRs, Terraform and promote/rollback CI/CD."
pubDate: "2026-12-04"
kind: "system-report"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "AWS Serverless"
  - "Multi-Tenant SaaS"
  - "OR-Tools"
  - "Distributed Systems"
abstract: "Architecture report for FreightScaler, an independent freight-risk intelligence project. Evidence comes from the public repository, deployed application, architecture decision records, and implementation history; the article is a retrospective system report rather than a measured customer case study."
limitations:
  - "FreightScaler is an independent project, not evidence of large-scale production customer usage."
  - "The live deployment demonstrates operability but does not by itself validate the larger scaling axes discussed in the architecture documents."
  - "Some optimization and ML components are design or prototype evidence rather than fully mature production behavior."
references:
  - title: "FreightScaler repository"
    url: "https://github.com/signalgap9-del/peachtree-dispatch"
  - title: "FreightScaler live deployment"
    url: "https://d23c97ytqgl4xu.cloudfront.net/"
  - title: "Google OR-Tools documentation"
    url: "https://developers.google.com/optimization"
  - title: "OptiMUS: Scalable Optimization Modeling with (MI)LP Solvers and Large Language Models"
    url: "https://arxiv.org/abs/2402.10172"
---

[FreightScaler](https://github.com/signalgap9-del/peachtree-dispatch) answers a deceptively simple question: *which route exposes my cargo to the least risk?* It compares route alternatives not just by travel time but by live weather risk, official NWS alerts, and road-event exposure — with per-segment explanations, saved route watchlists, and a multi-tenant SaaS account layer. This post is the architecture teardown: how a solo engineer takes a product from "Lambda function" to a platform with four documented architectural eras, 24 ADRs, and a live deployment.

## Phase 1: the serverless wedge

The product started where most data products should: a route-risk query API on AWS Lambda + DynamoDB, a React/TypeScript frontend on CloudFront, and honest data boundaries. The key product decision was doctrinal, not technical — **if a data source is unavailable, the UI says so instead of showing fabricated data.** Every downstream trust decision (alerts, thresholds, watchlists) depends on users believing the numbers, so fake-data fallbacks were ruled out by design.

## Phase 2–4: when scaling axes diverge, monoliths lose

Each growth phase was triggered by a concrete user demand, and each broke a different axis of the system:

| Phase | User trigger | What broke | Architectural response |
| --- | --- | --- | --- |
| Route risk query | Initial product | Nothing yet | Lambda + DynamoDB, fully serverless |
| Fleet telemetry | "Show my 50 trucks live" | ~28M GPS events/day, WebSocket fan-out | Kafka + TimescaleDB hypertable + nginx LB |
| Freight marketplace | "Find a carrier for this corridor" | 500 concurrent bids, real-time ranking | CQRS + optimistic locking + Redis Sorted Set |
| Settlement | "Weather delayed it — who pays?" | Multi-step payment across services | Saga orchestrator + atomic wallet + idempotency |

The lesson encoded in ADR-0024: telemetry is *write-heavy*, tracking is *connection-heavy*, bidding is *contention-heavy*, settlement is *consistency-heavy*. These are different scaling axes — a monolith cannot scale them independently, which is why the platform evolved into services, not because "microservices" was a goal.

## The backend decisions that matter

Twenty-four ADRs document the reasoning. The load-bearing ones:

-   **Serverless-first, hybrid where it earns it (ADR-0001/0002).** Lambda+DynamoDB for request/response paths; dedicated compute only where connection counts or write throughput demand it.
-   **DynamoDB as the operational store (ADR-0003)** with PostGIS hybrid for geospatial queries (ADR-0006) — single-table design for access patterns, real geometry where geometry is the query.
-   **Async OR-Tools optimization (ADR-0004).** The multi-stop VRP solver runs off the request path; an ML shadow workflow can influence solver edge costs only after passing explicit promotion gates — offline evaluation before online authority.
-   **Dual-ledger quota + idempotency (ADR-0009/0011).** Every mutating API accepts idempotency keys; usage metering and plan entitlements (FREE/PRO/TEAM/INTERNAL) are enforced server-side with structured quota errors. Billing is deliberately not wired — the entitlement boundary exists so payment can slot in later without touching the API contract.
-   **RAG-hybrid search (ADR-0016) and NL2OPT agent design (ADR-0017)** — the platform's intelligence layer is designed as retrieval + optimization, not a chat wrapper.

## The frontend: density without deception

The React/TypeScript client renders segment-level risk breakdowns — rain, flood, wind, heat, winter — so users see *why* a corridor scores differently, not just a number. Saved routes live in a private watchlist with per-route monitoring thresholds and manual refresh. A `/status` page exposes live data-source health, frontend retry/fallback counters, and browser performance snapshots — the operational transparency is part of the product, not an internal tool.

## Engineering hygiene as a feature

The repo carries the same discipline the harness blog post describes: GitHub Actions for CI, nightly runs, security scanning (Trivy), Terraform plan/apply separation, promote-to-prod and rollback workflows, CODEOWNERS, dependabot, and a PR template. Deployment is not an afterthought — `promote-prod.yml` and `rollback.yml` are first-class pipelines because a solo engineer's safety net *is* the pipeline.

## What I'd do differently / what's next

The honest gaps: billing isn't wired, the marketplace phase is documented more than deployed, and the settlement saga exists as design + foundation rather than a live money path. Those boundaries are deliberate — entitlement and saga contracts landed before the risky parts did.

The through-line across both this project and my agent work is the same: **the structure is the product**. Whether it's a freight-risk graph or an agent lifecycle, the leverage comes from getting the data model, the failure semantics, and the verification loops right — before adding surface area.
