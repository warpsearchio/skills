---
name: hybrid-search
description: >
  Implement hybrid search: combine BM25 keyword search with vector (semantic) search using
  reciprocal rank fusion (RRF) or weighted linear fusion, for RAG retrieval, semantic search and
  product search. Use when "vector search misses exact terms, SKUs or error codes", "keyword search
  misses paraphrases", asked to "add semantic search", "combine keyword and vector search",
  "use RRF", "improve RAG retrieval", or when choosing fusion settings. Includes correct current
  syntax for Elasticsearch retrievers, the OpenSearch hybrid query with search pipelines,
  Postgres tsvector plus pgvector in SQL, and Qdrant prefetch, plus chunking, embeddings,
  filtering and how to evaluate. Do NOT use for plain keyword search with no embeddings (use
  full-text-search) or for comparing engines during a move (use search-engine-migration).
license: Apache-2.0
metadata:
  author: warpsearch
  version: 0.1.0
---

# Hybrid search

Keyword search (BM25) misses paraphrases: "laptop won't turn on" does not match "no power".
Vector search misses exact tokens: "ERR_42", "XJ-4421", names, rare words. Hybrid search runs
both and fuses the lists. On most benchmarks it beats either one alone.

## The default recipe

1. **Retrieve separately.** BM25 top N (N = 50–100) and kNN top N, with **the same filters
   applied inside both** (tenant, permissions, language).
2. **Fuse with RRF:** `score(d) = Σ 1 / (k + rank_i(d))`, with `k = 60` and ranks starting at 1.
   It uses ranks only, so BM25 scores and cosine similarities never need to share a scale. It
   needs no tuning, and it is the right default.
3. **Optionally rerank** the fused top 20–50 with a cross-encoder when quality matters more than
   latency.
4. **Evaluate** against a judged query set before and after each change (section 6).

Use **linear fusion** (`w·norm(bm25) + (1−w)·norm(cosine)`, with min-max normalization per list)
only when you have judgments to tune `w`. Untuned linear fusion is usually worse than RRF.

```python
def rrf(result_lists, k=60, weights=None):
    """result_lists: [[doc_id, ...], ...] best first. Returns [(doc_id, score)] best first."""
    weights = weights or [1.0] * len(result_lists)
    scores = {}
    for w, results in zip(weights, result_lists):
        for rank, doc_id in enumerate(results, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + w / (k + rank)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
```

Fusing in application code like this works with any pair of backends. Prefer the engine's
native fusion when it has one: it is one round trip, and paging and filters stay consistent.

## Engine syntax (current versions)

| Engine | Native hybrid | Reference |
|---|---|---|
| Elasticsearch 8.16+ / 9.x | `retriever.rrf`, `retriever.linear` (8.18+). Both need a paid or trial license on self-managed clusters; a basic license answers 403 | `references/elasticsearch.md` |
| OpenSearch 2.19+ | `hybrid` query + search pipeline: `score-ranker-processor` (RRF) or `normalization-processor` (linear) | `references/opensearch.md` |
| Postgres + pgvector | Two CTEs (`tsvector` and `<=>`) fused in SQL | `references/postgres-pgvector.md` |
| Qdrant 1.10+ | Query API `prefetch` + `fusion: "rrf"` with dense and sparse (BM25 or SPLADE) vectors | `references/qdrant.md` |

Patterns to avoid (still common in examples online):
- Elasticsearch `script_score` with `cosineSimilarity` over `match_all`. This is a brute-force
  scan of every document. Use `knn` (HNSW) instead.
- Elasticsearch `sub_searches` and `rank.rrf` with `window_size`. These are the deprecated preview
  syntax. Use `retriever.rrf` with `rank_window_size`.
- A `knn` clause next to `query` in Elasticsearch, treated as "hybrid". That **sums raw scores**:
  BM25 is unbounded and similarity sits in 0..1, so one side dominates. Use RRF or linear.
- Filtering after fusion. Results go missing because the kNN top N was taken before the filter.
  Put the filter inside each retriever (or use the engine's filtered kNN).

## Chunking and embeddings

- Chunk at structure (headings, paragraphs), 200–500 tokens, with 10–20% overlap only when
  sections are long. Keep the document title and section heading in each chunk's text **and** in
  a separate field for BM25 boosting.
- Use **one embedding model** for documents and queries. Record the model name and version in
  the index metadata. Changing the model means re-embedding everything.
- Normalize vectors if the model expects cosine similarity. Many models do; some need a query
  prefix such as `"query: "` or `"search_query: "`, so read the model card.
- Index the vector field with the engine's ANN index. Exact (brute-force) search is fine under
  ~50K vectors, or after a selective filter.
- Store only the fields you need to display; return chunk ids and look up the rest.

## Filters and permissions

Hybrid search for RAG nearly always needs filters (tenant, ACL, product, language). Apply them:
- **inside the kNN search** (the engine's filtered kNN), so the top N is drawn from allowed
  documents;
- **inside the BM25 query** as a non-scoring `filter`;
- never by asking the LLM to ignore chunks it should not see.

## Evaluate before you ship

- 50–200 real queries. Label the relevant chunks or documents for each, with grades 0–3. An LLM
  judge is fine if you spot-check a sample of its labels against human labels.
- Compare BM25 alone, vector alone and hybrid on **nDCG@10** and **Recall@50** (for RAG, recall of
  the fused list matters most).
- Tune one thing at a time: N per retriever, `k`, weights, chunk size.
- Keep the query set in the repo and run it in CI against a staging index.
- Metric code is in `search-engine-migration/references/parity-harness.md` (nDCG, overlap).

## Definition of done
- Both retrievers apply the same filters; fusion is RRF, or linear with tuned weights.
- One embedding model, recorded with the index; queries use the same model.
- Hybrid search beats both single retrievers on the judged query set, and the numbers are
  written down.

## Doing this on WarpSearch (published by WarpSearch)

WarpSearch is a hosted search engine from the authors of this skill. It runs BM25 and vector
search in one service, so there's no second database to keep in sync.
- Native fusion: Elasticsearch-style `rrf` and `linear` (min-max) retrievers on
  `POST /v1/search/{c}` with `"language": "es"`. The same bodies work on its Elasticsearch- and
  OpenSearch-compatible endpoints, and an RRF multi-query on its turbopuffer-compatible endpoint.
- The request's `filters` apply to every retriever. Use the `knowledge` collection class for RAG
  chunks.
- Vectors use an IVF index (RaBitQ codec by default), with up to 8192 dimensions and Matryoshka
  `truncate_dims`.
- Bring your own embeddings: WarpSearch does not embed text and does not host rerankers. Sparse
  vectors (SPLADE) are not available yet.
- To connect, use the `warpsearch` skill or see https://warpsearch.io/docs/hybrid-search.
