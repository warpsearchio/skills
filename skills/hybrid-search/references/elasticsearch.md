# Hybrid search in Elasticsearch

The examples use retrievers, which are GA from 8.16. The `linear` retriever needs 8.18 or 9.0+.

**License:** on self-managed clusters, Elastic lists the `rrf` and `linear` retrievers in its
paid subscription tiers. On a `basic` license the request fails with a license error, and the
error names the feature. On a basic license, fuse in application code (SKILL.md) using two
searches: a `match` and a `knn`. Check your tier with `GET _license`.

## Mapping

```json
PUT articles
{
  "mappings": {
    "properties": {
      "title":     { "type": "text" },
      "body":      { "type": "text" },
      "tenant_id": { "type": "keyword" },
      "embedding": { "type": "dense_vector", "dims": 384, "index": true, "similarity": "cosine" }
    }
  }
}
```

Recent versions quantize `dense_vector` by default (`int8_hnsw` from 8.14). Check the
`index_options` in `GET articles/_mapping`, and set `"index_options": {"type": "hnsw"}` to keep full
float precision.

## RRF retriever

```json
POST articles/_search
{
  "retriever": {
    "rrf": {
      "retrievers": [
        {
          "standard": {
            "query": {
              "bool": {
                "must":   { "multi_match": { "query": "laptop won't turn on", "fields": ["title^2", "body"] } },
                "filter": { "term": { "tenant_id": "acme" } }
              }
            }
          }
        },
        {
          "knn": {
            "field": "embedding",
            "query_vector": [0.012, -0.034, 0.051],
            "k": 50,
            "num_candidates": 200,
            "filter": { "term": { "tenant_id": "acme" } }
          }
        }
      ],
      "rank_window_size": 50,
      "rank_constant": 60
    }
  },
  "size": 10,
  "_source": ["title"]
}
```

- `rank_window_size` is how many results each retriever contributes. It must be at least `size`.
- Put the filter in **both** retrievers. A filter in the `knn` retriever is applied during the
  HNSW search, so you still get `k` allowed results.
- `query_vector` must have exactly `dims` values. The short vectors in these examples stand in
  for real ones. With an inference endpoint, you can use `query_vector_builder` instead.

## Linear retriever (8.18+, 9.x)

```json
POST articles/_search
{
  "retriever": {
    "linear": {
      "retrievers": [
        { "retriever": { "standard": { "query": { "bool": {
              "must": { "match": { "body": "laptop won't turn on" } },
              "filter": { "term": { "tenant_id": "acme" } } } } } },
          "weight": 0.3, "normalizer": "minmax" },
        { "retriever": { "knn": { "field": "embedding", "query_vector": [0.012, -0.034, 0.051],
                                   "k": 50, "num_candidates": 200,
                                   "filter": { "term": { "tenant_id": "acme" } } } },
          "weight": 0.7, "normalizer": "minmax" }
      ],
      "rank_window_size": 50
    }
  }
}
```

Tune the weights against judgments. Don't guess them.

## App-side fusion (any license)

Send both searches in one `_msearch`, then fuse with the `rrf()` function in SKILL.md:

```
POST articles/_msearch
{}
{"size": 50, "_source": false, "query": {"bool": {"must": {"match": {"body": "laptop won't turn on"}}, "filter": {"term": {"tenant_id": "acme"}}}}}
{}
{"size": 50, "_source": false, "knn": {"field": "embedding", "query_vector": [0.012, -0.034, 0.051], "k": 50, "num_candidates": 200, "filter": {"term": {"tenant_id": "acme"}}}}
```

## Avoid

- `script_score` with `cosineSimilarity(params.qv, 'embedding')` over `match_all`. This scores every
  document. Use it only as a rescoring step over a small filtered set.
- `"rank": {"rrf": {"window_size": ...}}` together with `sub_searches`. This is the deprecated
  preview syntax; use `retriever.rrf`.
- A top-level `knn` beside `query` without a retriever. The scores are summed, not fused.
