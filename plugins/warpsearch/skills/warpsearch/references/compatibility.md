# Compatible endpoints

This is current as of gateway v0.5.5. The live list is at
https://warpsearch.io/docs/compat-elasticsearch, `/docs/compat-opensearch`,
`/docs/compat-solr` and `/docs/compat-turbopuffer`. Check them before promising a feature.

Run a pre-flight check before switching a client: replay a sample of real requests against
WarpSearch and look for `unsupported_feature` errors and `Warning` headers. The
search-engine-migration skill has the full parity harness.

## Elasticsearch: `https://api.warpsearch.io/compat/es`

```python
from elasticsearch import Elasticsearch
es = Elasticsearch("https://api.warpsearch.io/compat/es", api_key="ws_...")
```
- It reports version 8.11.0. Clients must send `compatible-with=7` or `8`; `9` is rejected.
- **Works:** `_search`, `_msearch`, `_count`, `_bulk`, `_doc`, `_create`, `_update`, `_mget`,
  `_refresh`, index create/get/delete, `_mapping`, `_cat/indices|health|count`, scroll (emulated
  with from/size), `search_after`, `_data_stream`.
- **Queries:** `match` (operator, msm, fuzziness), `match_phrase`, `multi_match` (best_fields,
  most_fields, phrase, cross_fields), `combined_fields`, `term`/`terms`/`range`/`exists`/`prefix`/
  `wildcard`/`regexp`/`fuzzy`, `bool`, `dis_max`, `constant_score`, `boosting`, `function_score`
  (decay, `field_value_factor`, `random_score`), `query_string`, `nested`, geo, `collapse` +
  `inner_hits`, `post_filter`, `highlight`.
- **Vectors:** `dense_vector`, top-level and query `knn`, `retriever.rrf`, `retriever.linear`
  (minmax).
- **Aggregations:** terms, multi_terms, composite, histogram, date_histogram, range, filters,
  significant_terms, cardinality, percentiles, stats, top_hits, nested, and pipeline
  aggregations.
- **Refused:** `_reindex`, `_update_by_query`, `_delete_by_query`, aliases, PIT, `_analyze`,
  `_sql`, search templates, `_async_search`, scripts (`script_score` is allowed only for one
  vector-similarity call), `runtime_mappings`, span and intervals queries, `more_like_this`,
  `percolate` (use the Match API), `semantic`, `sparse_vector`, `top_metrics`, ingest
  pipelines, Kibana.
- **Accepted but not kept:** index templates, ILM. `PUT _settings` is acknowledged and ignored.
- **Known differences:** `_version` is always 1, and external versioning is ignored. `_source`
  is rebuilt, so dates can come back as epoch milliseconds.

## OpenSearch: `https://api.warpsearch.io/compat/opensearch`

The same coverage as `/compat/es`, but it reports OpenSearch 2.19.0. `knn_vector` and the `knn`
query work. Hybrid works with a `hybrid` query plus `search_pipeline` **in the request body**,
using `score-ranker-processor` (RRF). Refused: stored search pipelines, `normalization-processor`,
`neural`, `neural_sparse`, SigV4 auth (use the API key).

## Solr: `https://api.warpsearch.io/compat/solr/{collection}`

- **Handlers:** `select`, `query`, `get`, `update` (JSON), `suggest`, `terms`, `schema/fields`,
  `admin/ping`. Responses come as JSON or `wt=javabin`.
- **Works:** the standard parser, `{!dismax}` and `{!edismax}` with `qf`, `mm`, `pf`/`pf2`/`pf3`,
  `ps`, `tie`, `bq`, `bf`, `boost`; `fq` with tags; local params; `facet.field`/`query`/
  `range`/`pivot`; the JSON Facet API; `cursorMark`; grouping by one field; spellcheck; and
  updates with add, delete by id and commit.
- **Refused:** delete by query, atomic updates, `_version_`, XML/CSV update bodies, joins,
  `mlt`, `uf`, grouping by relevance. `rq={!rerank}` rescores all matches, with a warning.
- Auth: Bearer, or HTTP Basic with the key as the password.

## turbopuffer: `https://api.warpsearch.io/compat/turbopuffer`

```python
import turbopuffer
tpuf = turbopuffer.Turbopuffer(api_key="ws_...", base_url="https://api.warpsearch.io/compat/turbopuffer")
```
Remove `region`. Namespaces map to collections. **Works:** upsert rows or columns, deletes,
`rank_by` ANN, kNN, BM25 and their combinations, the usual filters, `aggregate_by`, `group_by`, and
multi-query RRF. **Answers 501:** patches, delete by filter, conditional writes, sparse kNN,
multi-vector, `embed`, model reranking.
