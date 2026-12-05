# Query languages and examples

All of these go to `POST /v1/search/{c}`, or `POST /v1/search` when the query names its own
`FROM`. Set `"include_translation": true`, or use `translate_query`, to see the native form of
any query.

## `text`: search-box input (the default)

```json
{
  "language": "text",
  "query": {"text": "runing shoe", "fields": ["title^3", "brand^2", "description"]},
  "filters": ["in_stock:true"],
  "facets": {"brand": {"type": "terms", "field": "brand", "size": 10}},
  "limit": 20
}
```
It is typo-tolerant (1 typo from 4 letters, 2 from 8), matches the last word as a prefix, and
applies the collection's synonyms, rules and search settings. An empty `text` matches
everything, which is how a category page with no query works.

## Synonyms for text and hybrid queries

Collection synonyms take effect immediately for `language: "text"` only. Store a batch with
`PUT /v1/collections/products/synonyms` and this JSON body:

```json
[{"objectID": "couch", "type": "synonym", "synonyms": ["couch", "sofa"]}]
```

Do not invent an `equivalent` type or a `terms` property. The documented batch wrapper
`{"objects": [...], "replace": true}` replaces all stored synonyms; use it only when that is
intended. Source: https://warpsearch.io/docs/synonyms-and-rules.

For synonyms in an ES/hybrid lexical retriever, define the field with an analyzer filter:

```json
{"type": "text", "analyzer": {
  "tokenizer": "unicode_word",
  "filters": ["lowercase", {"name": "synonym_graph", "params": {
    "synonyms": ["couch, sofa"]
  }}]
}}
```

This field definition applies at indexing and query time across query languages. It is not
a hot update: create a new field or collection and reindex existing documents. Add fields with
`PUT /v1/collections/{c}/schema` and `{"fields": {"title_syn": <field definition>}}`, not the
collection-create endpoint. Use `synonym` for multi-word index-time alternatives; the
`synonym_graph` example above has only single-word alternatives. See
https://warpsearch.io/docs/synonym-filters. A filter configured only in an ES
`search_analyzer` becomes collection synonyms and therefore still does not cover hybrid/ES.
The vector leg uses embeddings from your model; lexical synonyms do not change those vectors.

## `sql` and `pgsql`

```json
{"language": "pgsql",
 "query": "SELECT id, title FROM articles WHERE to_tsvector(body) @@ websearch_to_tsquery('reset password -sso') AND status = 'published' ORDER BY ts_rank(body, websearch_to_tsquery('reset password')) DESC LIMIT 10"}
```
`sql` is the MySQL dialect. `pgsql` adds `tsquery` full text and pgvector distances
(`ORDER BY embedding <=> '[...]'`).

## `es`: Elasticsearch / OpenSearch Query DSL

Wrap a `_search` body:
```json
{"language": "es",
 "query": {"query": {"bool": {
   "must": {"multi_match": {"query": "reset password", "fields": ["title^2", "body"]}},
   "filter": {"term": {"status": "published"}}}},
  "size": 10}}
```

## Vector kNN

```json
{"language": "es",
 "query": {"knn": {"field": "embedding", "query_vector": [0.01, -0.03, 0.05],
                   "k": 10, "num_candidates": 100}}}
```
`query_vector` must have exactly the declared `dims`. `num_candidates` can go up to 10,000.

## Hybrid (RRF)

```json
{"language": "es",
 "query": {"retriever": {"rrf": {
   "retrievers": [
     {"standard": {"query": {"match": {"body": "reset password"}}}},
     {"knn": {"field": "embedding", "query_vector": [0.01, -0.03, 0.05], "k": 100, "num_candidates": 200}}
   ],
   "rank_constant": 60, "rank_window_size": 100}}},
 "filters": [{"term": {"tenant": "acme"}}],
 "limit": 10}
```
The request's `filters` apply to every retriever. `rank_window_size` must be at least `limit`.
For weighted linear fusion, use `"linear"` with `{"retriever": ..., "weight": w, "normalizer":
"minmax"}` entries.

## `solr`

```json
{"language": "solr", "query": "q=reset password&defType=edismax&qf=title^2 body&mm=2<75%"}
```

## Others

`lucene` (use it only for trusted, programmatic queries, never for raw user input), `warpsearch`
(native), `ppl`, `esql` (a subset), `cypher` (a read-only subset), `logql`, `grafana`.

## Facets and metrics

```json
{"facets": {
   "category": {"type": "terms", "field": "category", "size": 20},
   "price":    {"type": "range", "field": "price", "ranges": [{"to": 50}, {"from": 50, "to": 100}, {"from": 100}]}},
 "metrics": ["avg(price)"],
 "post_filters": ["category:shoes"]}
```
`post_filters` narrow the hits but not the facet counts, which is what faceted navigation
needs.

## Paging

Use `offset`/`limit` for normal pages. For deep pages on a field sort, use `cursor` (start with
`"*"`) or `search_after`. The plan's `max_result_window` caps `offset + limit`.
