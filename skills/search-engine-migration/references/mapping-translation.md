# Mapping and query translation by engine pair

## Elasticsearch → OpenSearch

OpenSearch forked from Elasticsearch 7.10. Most of the 7.x DSL carries over. The differences:

| Elasticsearch | OpenSearch | Notes |
|---|---|---|
| `dense_vector` + `knn` (top-level or query) | `knn_vector` + `knn` query; `index.knn: true` | Different mapping and query shape |
| `retriever.rrf` / `linear` | `hybrid` query + search pipeline | See the hybrid-search skill |
| `semantic_text`, `sparse_vector`, ELSER | `neural`, `neural_sparse` + ML Commons models | Re-embed with the target's model |
| ES\|QL | PPL / SQL plugin | Rewrite the queries |
| ILM | ISM | Different policy format |
| `flattened` | `flat_object` | |
| Security API keys | Security plugin roles and users; SigV4 on AWS | Rewrite client auth |
| Clients 8.x reject OpenSearch | `opensearch-py`, `opensearch-java`, `opensearch-js` | Swap the client library |
| Runtime fields, `wildcard` field | partial support | Check before you plan on them |

Snapshots: an Elasticsearch 7.10 snapshot restores into OpenSearch 1.x/2.x. Data from 8.x needs a
reindex or a re-export.

## Solr → Elasticsearch / OpenSearch

| Solr | ES / OS |
|---|---|
| `schema.xml` `fieldType` with an `analyzer` chain | `settings.analysis` analyzer: tokenizer + filter names map closely (`solr.StandardTokenizerFactory` → `standard`, `solr.EnglishMinimalStemFilterFactory` → `stemmer` with `minimal_english`) |
| `copyField` | `copy_to`, or `multi_match` over the source fields |
| `dynamicField *_s` | `dynamic_templates` |
| `uniqueKey` | `_id` |
| eDisMax `qf` | `multi_match` `fields` with `^boost` |
| eDisMax `mm` | `minimum_should_match` (same syntax: `2<75%`) |
| eDisMax `pf` / `pf2` / `pf3` | `should` clauses of `match_phrase` (with `slop` = `ps`) |
| `bq` / `bf` / `boost` | `function_score`, or `should` with a boost |
| `fq` | `bool.filter` |
| `facet.field` / JSON Facet API | `terms` aggregation; `facet.range` → `range` / `histogram` |
| Grouping / collapse | `collapse` + `inner_hits` |
| Spellcheck component | `suggest` (term / phrase) |
| DataImportHandler | removed in Solr 9; replace with your own loader or CDC |

More in `solr-notes.md`.

## Algolia → a search engine

| Algolia | Engine equivalent |
|---|---|
| `searchableAttributes` order | Field boosts, earlier fields higher |
| Typo tolerance (default on) | `fuzziness: AUTO` on `match`, or the engine's search-box mode |
| `customRanking` (`desc(popularity)`) | `function_score` with `field_value_factor`, or a tie-breaking sort |
| `attributesForFaceting`, `facetFilters` | `keyword` fields + `terms` aggs + `filter` |
| `optionalFilters` | `should` clauses with a boost |
| Rules (pin, hide, promote) | Pinned-query features, or app-side reranking |
| Synonyms | Query-time synonym filter |
| `distinct` | `collapse` |
| `prefix_last` | `match_bool_prefix`, or `search_as_you_type` / edge n-grams |

Algolia's ranking is a tie-breaking cascade (typos, geo, words, filters, proximity, attribute,
exact, custom), not BM25. Expect low overlap on the head queries, and **judge**: don't target
overlap.

## Postgres full-text → a search engine

- Each `tsvector` weight (`A`–`D`) becomes a field with a boost.
- A `regconfig` per row becomes a field per language, or an analyzer per language.
- `websearch_to_tsquery` becomes `simple_query_string` (operators) or `match` with
  `operator: and`.
- `ts_rank_cd` becomes BM25. Ranking **will** change, and usually improves. Judge it.

## Translating logged queries

1. Parse the logs into a normalized form: text, filters, sort, page and features used.
2. Count the features. Translate the top features first, then 99% of the traffic, then decide about
   the long tail.
3. For each translated feature, add 3–5 queries to the replay set that exercise it.
