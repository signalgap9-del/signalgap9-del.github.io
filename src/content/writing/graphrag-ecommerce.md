---
title: "GraphRAG for e-commerce — why product catalogs break naive RAG"
description: "Build-in-public field guide to GraphRAG retrieval over e-commerce data: why SKUs, variants, compatibility, and bundles defeat chunk-and-embed RAG, how hybrid BM25 + knowledge-graph expansion answers relational queries, and the retrieval-evaluation boundaries of the reproducible graphrag-lab artifact."
pubDate: "2026-12-04"
kind: "artifact-report"
evidence:
  - "migrated legacy article; evidence status remains as stated in the text"
topics:
  - "GraphRAG"
  - "Hybrid Retrieval"
  - "Knowledge Graphs"
  - "E-Commerce Search"
abstract: "Uses e-commerce catalog questions to examine where chunk-and-embed retrieval fails and where graph structure helps. Evidence is bounded by the graphrag-lab artifact: a small reproducible Python/SQLite implementation with tests, not a production commerce benchmark."
limitations:
  - "The catalog is the easy part; the edges are the work. Products arrive with structured attributes from feeds — building compatibility and bundle edges requires either good source data or inference, and inferred edges are wrong often enough to need confidence scores and human review queues."
  - "Cold-start catalogs have no graph. A new seller with 50 SKUs and sparse attributes gives traversal nothing to walk. Hybrid retrieval carries the load until the graph densifies — design for the sparse case, not the mature one."
  - "Real-time commerce breaks batch assumptions. Flash sales, inventory syncs, and price changes mean the graph and the state store drift continuously. The architecture only works if the state join is genuinely live — a cached \"current price\" is a support ticket."
  - "Not every query needs the graph. \"Tell me about this jacket's material\" is a chunk retrieval question. Route by intent — unconditional traversal adds latency and noise to questions that didn't need it."
references:
  - title: "graphrag-lab repository"
    url: "https://github.com/signalgap9-del/graphrag-lab"
  - title: "GraphRAG: From Local to Global"
    url: "https://arxiv.org/abs/2404.16130"
  - title: "vLLM structured-output documentation"
    url: "https://docs.vllm.ai/en/stable/"
---

**Contents** [1\. The shopping questions that demos can't answer](#problem) [2\. Why chunk-and-embed fails on catalogs](#why-naive-fails) [3\. What a product graph actually buys you](#graph) [4\. Architecture: from catalog to cited answer](#arch) [5\. Multi-tenancy and the catalog graph](#tenancy) [6\. Honest limits](#limits) [7\. Reference implementation and retrieval evaluation](#repo)

## 1\. The shopping questions that demos can't answer

Every "AI shopping assistant" demo works the same way: embed the product descriptions, retrieve the top-k similar chunks, let the LLM write a nice paragraph. It demos beautifully — and then a real user asks something the demo never covered:

-   "Which phone cases fit the iPhone 15 Pro *and* are in stock?"
-   "What's a cheaper alternative to this laptop that takes the same charger?"
-   "Show me everything in the camera bundle minus the lens I already own."
-   "Is this jacket compatible with my existing 3-season tent?"
-   "What did buyers who returned this item say was wrong with it?"

None of these are questions about what a product *says*. They're questions about how products *relate* — to devices, to each other, to inventory state, to other customers' outcomes. The catalog is a relational database wearing a text corpus's clothing, and chunk-and-embed retrieval reads it like prose. That's the gap.

The failure pattern is structural and easy to reproduce: the system answers what products *are*, while users ask what products *work with, replace, contain, and cost right now*.

**Build-in-public boundary:** this post separates the production architecture reasoning from the small public artifact. [graphrag-lab](https://github.com/signalgap9-del/graphrag-lab) implements the retrieval mechanism — deterministic heuristic entity extraction, SQLite persistence, pure-Python BM25, and 1-hop graph expansion — but it does *not* implement a commerce catalog, LLM extraction, embeddings, multi-tenant traversal, or a measured information-retrieval benchmark. Those distinctions are the point of publishing the artifact: the mechanism is inspectable without pretending the lab is the product.

## 2\. Why chunk-and-embed fails on catalogs

Four mechanical failures, not a "bad embeddings" problem:

### 2.1 Variants explode the chunk

A single product page describes a product *family*: "Winter Jacket — navy/S/¥89,000, black/M/¥89,000, olive/L/¥92,000." Chunked and embedded as text, the SKU-level distinctions — which colorway is in stock, which size runs small per reviews — smear into one undifferentiated blob. The model answers about "the jacket" when the user asked about "the navy S."

### 2.2 Compatibility is a relation, not a description

"Fits iPhone 15 Pro" rarely appears verbatim in the case's description — it lives in a compatibility table, a structured attribute, or a fitment note buried in spec sheet row 14 of 22. Embedding similarity can't join "iPhone 15 Pro" to "Model A2849, A3089, A3090" — those are identifier lookups, and dense retrieval is famously weak on identifiers.

### 2.3 State changes faster than text

Price, stock, and promotions are mutable state. An embedding indexed last week confidently describes a jacket at ¥89,000 that's now ¥109,000 and sold out in the user's size. Retrieval returns *descriptions of the past* while the user needs the *present*.

### 2.4 Bundle and alternative questions are set operations

"Everything in the bundle except X" or "cheaper alternatives that share the charger spec" are not similarity searches — they're intersections, differences, and joins over product relationships. No amount of chunk tuning produces a set operation.

**The pattern:** catalog questions are relational queries — compatibility joins, set differences, state lookups. Naive RAG answers "what does this product say." Shopping asks "what works with this, costs this, and exists right now." Different problem, different machinery.

## 3\. What a product graph actually buys you

Represent the catalog as entities and edges instead of text spans:

```
Product("Winter Jacket") ──has_variant──▶ SKU("navy-S")
SKU("navy-S") ──priced_at──▶ ¥89,000 · stock: 14
Product("Phone Case X") ──compatible_with──▶ Device("iPhone 15 Pro")
Product("Camera Bundle") ──contains──▶ Lens("50mm") + Body + Strap
Product("Laptop A") ──uses_charger──▶ ChargerSpec("65W USB-C")
Product("Laptop B") ──uses_charger──▶ ChargerSpec("65W USB-C")
SKU("navy-S") ──mentioned_in──▶ Review("runs small")
```

The failing queries become traversals and joins:

-   "Cases that fit iPhone 15 Pro and are in stock" → traverse `compatible_with` edges to the device node, join to `priced_at`/`stock` — a graph query plus a state lookup, not a text search.
-   "Cheaper alternatives with the same charger" → find Laptop A's `uses_charger` spec, traverse *incoming* edges to all products sharing it, filter by price — set intersection over relations.
-   "Bundle minus the lens" → expand `contains`, subtract the excluded entity, return the remainder with individual prices.
-   "What did returners complain about" → traverse `mentioned_in` edges filtered to negative-sentiment reviews — an aggregation no single chunk contains.

Same principle as the engineering-data version of this problem: **the graph produces the candidate set retrieval can't reach; the LLM then answers over assembled, current, cited context.** The graph handles relations; a separate live lookup handles mutable state (price/stock) — conflating the two is how you get confident answers about yesterday's inventory.

## 4\. Architecture: from catalog to cited answer

Catalog data SKUs · specs · reviews Normalize + link variants → SKUs attrs → entities fitment → edges Product graph entities + edges compatibility · bundles tenant-scoped Hybrid retrieval BM25 + dense \+ graph traversal \+ live state join LLM cited answer

### 4.1 Ingestion: SKUs and relations before embeddings

-   **Variants decompose to SKUs.** Each sellable unit becomes a node with its own attributes — the atomic unit of truth, not the marketing page.
-   **Compatibility tables become edges.** Fitment data — "case X fits devices A, B, C" — is already structured in most catalogs; parsing it into typed edges is cheaper than hoping embeddings infer it.
-   **Mutable state stays out of the index.** Price and stock live in the transactional store and are joined at query time. Indexing them into vectors guarantees stale answers.
-   **Reviews aggregate into signals.** "Runs small," "charger fits loosely" are per-SKU sentiment edges — retrieval can surface them as evidence, not just prose.

### 4.2 Retrieval: relations first, similarity second

1.  **Entity resolution.** Map the query's product/device/brand mentions to graph nodes — "iPhone 15 Pro" must resolve to the canonical device node, or every downstream traversal is wrong.
2.  **Graph traversal for relational intent.** Compatibility, bundle membership, shared specs, review aggregation — these are edge walks with filters, executed as queries, not searches.
3.  **Hybrid text retrieval for the rest.** BM25 for exact model numbers and SKUs (dense retrieval is weak on identifiers); dense embeddings for semantic queries ("warm winter jacket under ¥100k").
4.  **Live state join.** Price/stock/promotions are fetched at answer time from the source of truth — never from the index.

### 4.3 Generation: schema-constrained, cited, honest

The serving layer uses vLLM's structured-output machinery — xgrammar-backed JSON-schema constraints via `response_format` — so every answer is `{recommendations[], citations[], caveats[]}` where citations point into retrieved context. Two rules that matter in commerce specifically:

-   **Never invent SKUs.** Every recommended product must be a node the traversal actually returned — the schema constraint makes the model emit structured references, and the application layer validates each `sku_id` against the candidate set before rendering. A hallucinated product that doesn't exist is a return-shipping cost, not a typo.
-   **State claims cite the live lookup.** "In stock," "¥89,000" must come from the query-time join, and the answer should carry the freshness of that lookup — a price quoted from the index is a bug, not a hallucination, and it's worse because it looks authoritative.

## 5\. Multi-tenancy and the catalog graph

Commerce catalogs are multi-tenant by nature: marketplaces host thousands of sellers, each with private inventory, pricing rules, and sometimes confidential supplier terms. The graph inherits the boundary problem — and commerce raises the stakes, because a cross-tenant traversal doesn't just leak data, it can leak *pricing strategy*.

The working pattern is the same discipline as multi-tenant RAG generally:

-   `tenant_id` (or `seller_id`) is a mandatory predicate on every node, edge, and traversal — enforced in the query layer, never trusted from the client.
-   Entity resolution is scoped: "Model X" from seller A's catalog and seller B's catalog are different products; a shared namespace merges them incorrectly.
-   Public catalog data (a manufacturer's spec sheet) can legitimately be shared across tenants — but the *edges derived from it* (who sells it, at what price) stay tenant-scoped. Sharing nodes and scoping edges is the nuanced version of this problem that flat vector stores handle worse.

## 7\. Reference implementation and retrieval evaluation: what the artifact verifies

The retrieval mechanism behind the design is implemented in [graphrag-lab](https://github.com/signalgap9-del/graphrag-lab), a zero-dependency Python/SQLite lab: deterministic heuristic entity and relation extraction, SQLite persistence, pure-Python BM25, and weighted fusion with 1-hop graph expansion. It is intentionally small enough to read in one sitting.

```
# requires Python 3.10+; no pip install needed
python -m graphrag.cli index examples/corpus
python -m graphrag.cli query "engineering change order approval" --graph-weight 0.9
python -m graphrag.cli query "effectivity" --graph-weight 0.0
python -m unittest tests.test_pipeline -v
```

At the time of this revision, the repository's unittest suite passes locally (**8/8 tests on December 5, 2026**). The tests verify useful but narrow properties: overlapping chunking is stable, heuristic extraction finds capitalized entities and co-occurrence relations, SQLite persists the graph, keyword retrieval returns relevant chunks, disabling graph weight disables the boost, and graph expansion changes ranking for at least one query.

The limitations matter just as much:

-   **No LLM extraction.** The graph builder is a regex/heuristic baseline, so typed relations and lowercase domain terms are missing or noisy.
-   **No embeddings or vector search.** "Sparse" means a compact BM25 implementation, not semantic retrieval.
-   **No commerce schema.** The example corpus is PLM/revision-control documentation; the e-commerce mapping in this post is architecture reasoning, not a shipped catalog implementation.
-   **No tenant isolation.** The lab is single-user SQLite. The tenancy section above is production design guidance, not implemented artifact behavior.
-   **No IR benchmark.** The tests show that graph expansion can reorder results; they do not measure nDCG, recall@k, or answer quality on a labeled commerce query set.

That is still useful evidence — just smaller evidence. The artifact demonstrates the shape of graph-augmented retrieval and makes the fusion mechanism reproducible. The next honest step is a labeled query suite over a realistic catalog corpus, then a comparison of BM25-only, dense-only, and graph-fused retrieval before any claim that GraphRAG improves production commerce answers.
