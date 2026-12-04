# Hybrid search in Postgres (tsvector + pgvector)

Tested on PostgreSQL 17 with pgvector 0.8. Everything stays in one database and one query.

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE chunks (
  id        bigserial PRIMARY KEY,
  doc_id    bigint NOT NULL,
  tenant_id text   NOT NULL,
  title     text   NOT NULL,
  content   text   NOT NULL,
  embedding vector(384) NOT NULL,
  tsv       tsvector GENERATED ALWAYS AS (
              setweight(to_tsvector('english', title), 'A') ||
              setweight(to_tsvector('english', content), 'D')) STORED
);

CREATE INDEX chunks_tsv_idx ON chunks USING GIN (tsv);
CREATE INDEX chunks_emb_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX chunks_tenant_idx ON chunks (tenant_id);
```

## RRF in one query

```sql
-- $1 = query text, $2 = query embedding ('[0.01,-0.03,...]'), $3 = tenant
WITH keyword AS (
  SELECT id, row_number() OVER (ORDER BY ts_rank_cd(tsv, q) DESC) AS rnk
  FROM chunks, websearch_to_tsquery('english', $1) q
  WHERE tsv @@ q AND tenant_id = $3
  ORDER BY ts_rank_cd(tsv, q) DESC
  LIMIT 50
),
semantic AS (
  SELECT id, row_number() OVER (ORDER BY embedding <=> $2::vector) AS rnk
  FROM chunks
  WHERE tenant_id = $3
  ORDER BY embedding <=> $2::vector
  LIMIT 50
)
SELECT c.id, c.title,
       coalesce(1.0 / (60 + k.rnk), 0) + coalesce(1.0 / (60 + s.rnk), 0) AS rrf_score
FROM keyword k
FULL OUTER JOIN semantic s USING (id)
JOIN chunks c USING (id)
ORDER BY rrf_score DESC
LIMIT 10;
```

## Filtered kNN in pgvector

An HNSW scan returns `hnsw.ef_search` candidates (40 by default) **before** the `WHERE` filter
is applied. With a selective filter (a single tenant out of thousands), you get too few rows or none.
Fixes, in order:
- pgvector 0.8+: `SET hnsw.iterative_scan = relaxed_order;` makes the scan continue until it has
  enough rows that pass the filter.
- Raise `SET hnsw.ef_search = 200;` for the query.
- Partition by tenant, or add a partial index per large tenant.
- For small tenants, exact search is fast enough: the btree on `tenant_id`, then sort by distance.

Check with `EXPLAIN ANALYZE`: the semantic CTE should use `chunks_emb_idx`, or an exact scan of
the tenant's rows when that tenant is small.

## When to move off Postgres for this

- `ts_rank_cd` is not BM25, so keyword ranking is the weaker half of the fusion.
- With tens of millions of vectors, HNSW index builds need a lot of memory, and filtered recall
  becomes hard to manage.
- Search load competes with transactional load.
