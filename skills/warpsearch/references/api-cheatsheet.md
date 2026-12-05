# REST API cheat sheet

Base: `https://api.warpsearch.io`. REST calls require an authenticated HTTP client; configure
it using the dedicated application key as described in `signup-and-keys.md`.
The OpenAPI 3.1 description is at `https://warpsearch.io/openapi.yaml`.

## Collections

| Call | Role | Notes |
|---|---|---|
| `GET /v1/collections` | viewer | Collections you can see |
| `PUT /v1/collections/{c}` | editor | Create, `201`. Body: `description`, `class`, `labels`, `metadata`, `schema`, `clone` |
| `GET /v1/collections/{c}` | viewer | Details |
| `PATCH /v1/collections/{c}` | editor | Description, labels, metadata |
| `GET` / `PUT /v1/collections/{c}/schema` | viewer / editor | `PUT` adds fields; incompatible changes answer `409 incompatible_schema` |
| `DELETE /v1/collections/{c}` | admin | `202`; the collection answers `409 collection_deleting` until it's gone |
| `PUT /v1/collections/{new}` with `{"clone": {"from": "old", "documents": true}}` | editor | Backup, or try out relevance settings |

Name rule: `^[a-z][a-z0-9_]*$`. Errors: `400 invalid_collection_name`, `409 already_exists`.

## Documents

| Call | Role | Notes |
|---|---|---|
| `POST /v1/collections/{c}/documents` | writer | JSON array, `{"docs": [...]}` or NDJSON. Query: `commit=true`, `durability=true\|strong`, `all_or_none=true` |
| `GET /v1/collections/{c}/documents/{id}` | viewer | Readable once committed |
| `PATCH /v1/collections/{c}/documents/{id}` | writer | `{"set": {...}, "increment": {...}, "upsert": true}` |
| `POST /v1/collections/{c}/documents/_patch` | writer | Bulk patches |
| `DELETE /v1/collections/{c}/documents/{id}` | writer | `?commit=true` |
| `POST /v1/collections/{c}/documents/_delete` | writer | `{"ids": [...], "commit": true}` |
| `POST /v1/count/{c}` | viewer | Check a load |

Responses: `200 {"status":"ok","indexed":N,"failed":0,"took_ms":..}`. `207` on partial failure,
with `errors: [{index, id, code, message}]`; codes include `unknown_field` and
`invalid_value`. `400` when every document failed. `413` when the batch is too large.

## Bulk loader (Python, needs only `requests`)

Pass a `requests.Session` already configured by the calling application for this endpoint.
This helper handles batching and retries; it does not load or set credentials.

```python
import json, time

API = "https://api.warpsearch.io/v1"
H = {"Content-Type": "application/x-ndjson"}

def post(client, collection, docs, commit=False, attempt=0):
    body = "\n".join(json.dumps(d, ensure_ascii=False) for d in docs) + "\n"
    r = client.post(f"{API}/collections/{collection}/documents",
                      params={"commit": "true"} if commit else None,
                      data=body.encode(), headers=H, timeout=120)
    if r.status_code in (429, 503) and attempt < 8:            # rate limited / warming up
        time.sleep(float(r.headers.get("Retry-After", 2 ** attempt)))
        return post(client, collection, docs, commit, attempt + 1)
    if r.status_code == 413 and len(docs) > 1:                  # batch too large: split it
        mid = len(docs) // 2
        return post(client, collection, docs[:mid]) + post(client, collection, docs[mid:], commit)
    if r.status_code == 207:                                    # retry only the failures
        failed_ids = {e["id"] for e in r.json().get("errors", [])}
        retry = [d for d in docs if d["id"] in failed_ids]
        if attempt < 3:
            return post(client, collection, retry, commit, attempt + 1)
        return [e for e in r.json()["errors"]]
    if r.status_code == 400:
        return r.json().get("errors", [r.json()])
    r.raise_for_status()
    return []

def load(client, collection, docs_iter, batch=2000):
    batch_docs, failures = [], []
    for d in docs_iter:
        batch_docs.append(d)
        if len(batch_docs) == batch:
            failures += post(client, collection, batch_docs); batch_docs = []
    failures += post(client, collection, batch_docs, commit=True) # commit once, at the end
    return failures
```

For loads over about 1 GB, run 2–4 of these in parallel over separate slices of the source.

## Errors

The format is RFC 9457 `application/problem+json`, with `code`, `detail` and `request_id`.
Branch on `code`:

| Status / code | Meaning | Do |
|---|---|---|
| `503 warming_up` | Idle collection is loading | Retry after `Retry-After` (not billed) |
| `429 rate_limited`, `too_many_concurrent_requests` | Plan rate or concurrency limit | Retry after `Retry-After`; read the `RateLimit-*` headers |
| `409 incompatible_schema` | Schema change would break stored documents | New collection, or clone and reindex |
| `400 invalid_collection_name`, `invalid_class` | Bad create request | Fix the name or class |
| `404` | No such collection, or no role on it | Check `list_collections` |
| `403 forbidden` | Role too low | Ask for a higher-role key |
| `413` | Batch over the plan limit | Split it |
