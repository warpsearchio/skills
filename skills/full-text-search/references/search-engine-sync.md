# Keeping a search index in sync with the database

The database is the source of truth and the index is a copy that can be rebuilt. Design for
three operations: **upsert by id**, **delete by id**, and **full reindex**.

## Transactional outbox (recommended default)

Write the change and an outbox row in the same transaction. A worker reads the outbox and
indexes in batches.

```sql
CREATE TABLE search_outbox (
  seq        bigserial PRIMARY KEY,
  entity     text   NOT NULL,      -- 'article'
  entity_id  bigint NOT NULL,
  op         text   NOT NULL CHECK (op IN ('upsert', 'delete')),
  created_at timestamptz NOT NULL DEFAULT now()
);
```

```python
# Worker loop (Python + psycopg). Idempotent: it re-reads current state by id, so replays are safe.
BATCH = 500

def drain(conn, index_client):
    with conn.transaction():
        rows = conn.execute(
            "SELECT seq, entity_id, op FROM search_outbox ORDER BY seq "
            "LIMIT %s FOR UPDATE SKIP LOCKED", (BATCH,)).fetchall()
        if not rows:
            return 0
        ids = sorted({r[1] for r in rows})
        current = {r[0]: r for r in conn.execute(
            "SELECT id, title, body, tags, status, updated_at FROM articles WHERE id = ANY(%s)",
            (ids,)).fetchall()}
        upserts = [to_search_doc(current[i]) for i in ids if i in current and current[i][4] == 'published']
        deletes = [i for i in ids if i not in current or current[i][4] != 'published']
        if upserts:
            index_client.bulk_upsert(upserts)      # raises on failure, so the transaction rolls back
        if deletes:
            index_client.bulk_delete(deletes)
        conn.execute("DELETE FROM search_outbox WHERE seq <= %s", (rows[-1][0],))
        return len(rows)
```

- Re-read the row instead of trusting the event payload. Out-of-order events then cannot index stale
  data.
- A row that is unpublished or deleted becomes a **delete** in the index. Otherwise you get
  "zombie" results.
- `FOR UPDATE SKIP LOCKED` lets several workers run in parallel.
- Alert on outbox lag (`now() - min(created_at)`).

## Bulk indexing rules (any engine)

- Batch 500–5,000 documents, or 5–10 MB per request, whichever comes first. Use 2–4 parallel
  workers for big loads.
- Read the per-item result of each bulk response. Bulk APIs return HTTP 200 even when some items
  failed (Elasticsearch `errors: true`; other engines return 207 or a list of failures). Retry only
  the failed items, with backoff.
- Don't force a refresh or commit on every batch during a bulk load. Refresh once at the end.

## Full reindex without downtime

1. Create a new index or collection (`articles_v2`) with the new schema.
2. Start dual-writing: the worker writes to both the old and the new index.
3. Backfill by streaming the table in primary-key order (`WHERE id > last_id ORDER BY id LIMIT n`).
4. Compare counts and run the query test set against the new index.
5. Switch reads. Use an alias swap where the engine supports aliases, or a config value the app
   reads.
6. Keep the old index for a rollback window, then delete it.

## Change data capture

Debezium or Postgres logical replication into Kafka, then a sink to the engine. Use it when many
services write to the tables, or when you can't add an outbox. The cost: one more system to run,
and schema changes need care. The search document should still be built by your code, not mapped
1:1 from table rows.
