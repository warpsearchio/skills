# Hybrid search in Qdrant

Qdrant does keyword search through **sparse vectors**: BM25-style weights with the `idf`
modifier, or a learned sparse model such as SPLADE. The Query API (1.10+) fuses them with dense
vectors using `prefetch`.

## Collection

```json
PUT /collections/articles
{
  "vectors": { "dense": { "size": 384, "distance": "Cosine" } },
  "sparse_vectors": { "bm25": { "modifier": "idf" } }
}
```

The `idf` modifier makes Qdrant compute inverse document frequency on the server. You send term
frequencies as sparse vectors: token ids or hashes and their counts. FastEmbed's `Qdrant/bm25`
model produces them. Recent Qdrant versions can also make them on the server from text.

## RRF query

```json
POST /collections/articles/points/query
{
  "prefetch": [
    { "query": { "indices": [1012, 5531, 9077], "values": [1.0, 1.0, 2.0] }, "using": "bm25", "limit": 50 },
    { "query": [0.012, -0.034, 0.051], "using": "dense", "limit": 50 }
  ],
  "query": { "fusion": "rrf" },
  "filter": { "must": [ { "key": "tenant_id", "match": { "value": "acme" } } ] },
  "limit": 10,
  "with_payload": ["title"]
}
```

- A top-level `filter` applies to every prefetch.
- Create a payload index on fields you filter by:
  `PUT /collections/articles/index {"field_name": "tenant_id", "field_schema": "keyword"}`.
- Alternatives to `rrf`: `"fusion": "dbsf"` (distribution-based score fusion), or a nested prefetch
  that reranks the fused set with a multivector (ColBERT) query.
