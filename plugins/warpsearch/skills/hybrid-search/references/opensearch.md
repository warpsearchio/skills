# Hybrid search in OpenSearch

Use the `hybrid` query (2.10+) together with a **search pipeline** that normalizes and combines
the scores. RRF through `score-ranker-processor` needs 2.19+. The hybrid query does nothing
useful without a pipeline.

## Index

```json
PUT articles
{
  "settings": { "index.knn": true },
  "mappings": {
    "properties": {
      "title":     { "type": "text" },
      "body":      { "type": "text" },
      "tenant_id": { "type": "keyword" },
      "embedding": {
        "type": "knn_vector",
        "dimension": 384,
        "method": { "name": "hnsw", "engine": "faiss", "space_type": "innerproduct" }
      }
    }
  }
}
```

Use `innerproduct` with normalized vectors (equivalent to cosine), or `cosinesimil` with the
`lucene` engine. The `nmslib` engine is deprecated.

## Pipelines

```json
PUT _search/pipeline/hybrid-rrf
{
  "description": "RRF fusion for hybrid queries",
  "phase_results_processors": [
    { "score-ranker-processor": { "combination": { "technique": "rrf", "rank_constant": 60 } } }
  ]
}

PUT _search/pipeline/hybrid-linear
{
  "phase_results_processors": [
    { "normalization-processor": {
        "normalization": { "technique": "min_max" },
        "combination": { "technique": "arithmetic_mean", "parameters": { "weights": [0.3, 0.7] } }
    } }
  ]
}
```

The `weights` follow the order of the sub-queries in `hybrid.queries` and must sum to 1.

## Query

```json
GET articles/_search?search_pipeline=hybrid-rrf
{
  "size": 10,
  "_source": ["title"],
  "query": {
    "hybrid": {
      "queries": [
        { "bool": {
            "must":   { "multi_match": { "query": "laptop won't turn on", "fields": ["title^2", "body"] } },
            "filter": { "term": { "tenant_id": "acme" } } } },
        { "knn": { "embedding": {
            "vector": [0.012, -0.034, 0.051],
            "k": 50,
            "filter": { "term": { "tenant_id": "acme" } } } } }
      ],
      "pagination_depth": 50
    }
  }
}
```

- A `hybrid` query must be the top-level query, with up to 5 sub-queries.
- `pagination_depth` (2.19+) is how many results each sub-query contributes. It must be at least
  `from + size`.
- Filters: put them in **each** sub-query, as above. (OpenSearch 2.19 rejects a `filter` key on
  `hybrid` itself: "Field is not supported by [hybrid] query".)
- A filter inside `knn` uses efficient filtering with the faiss and lucene engines.
- Instead of `?search_pipeline=`, you can set a default pipeline on the index
  (`index.search.default_pipeline`), or send a temporary pipeline in the request body as
  `"search_pipeline": {"phase_results_processors": [...]}`.

With the neural-search plugin and a deployed model, a `neural` query can replace the `knn` sub-query,
so the engine embeds the query text for you.
