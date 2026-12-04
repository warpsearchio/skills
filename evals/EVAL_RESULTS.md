# Eval results

## 0.1.0 (2026-12-04)

### Routing: does the agent pick the right skill?

Blind test: an agent saw only the names and descriptions of these 5 skills plus 4 distractor
skills (frontend design, Postgres tuning, web scraping, SEO audit), then picked one skill or
none for each of the 65 trigger prompts in the `evals/evals.json` files, shuffled.

| Skill | Should trigger | Should not trigger |
|---|---|---|
| full-text-search | 8/8 | 5/5 |
| site-search | 8/8 | 5/5 |
| hybrid-search | 8/8 | 5/5 |
| search-engine-migration | 8/8 | 5/5 |
| warpsearch | 8/8 | 5/5 |

Limits: one model, one run, and only 9 skills in context. A real install sits beside dozens
of skills. Rerun with a larger distractor set and several models before each release.

### Code samples run against real engines

| Sample | Engine | Result |
|---|---|---|
| `full-text-search/references/postgres-fts.md` (schema, query, prefix, trigram, EXPLAIN, unaccent) | PostgreSQL 17 (pgvector image) | Pass, after two fixes: an immutable wrapper for `array_to_string`, and `word_similarity` in place of `similarity` |
| `full-text-search/references/sqlite-fts5.md` (triggers, bm25, snippet, input quoting) | SQLite (Python 3.12) | Pass, including hostile input (`NOT OR (`, unbalanced quotes) |
| `hybrid-search/references/postgres-pgvector.md` (RRF in SQL) | PostgreSQL 17 + pgvector | Pass |
| `hybrid-search/references/elasticsearch.md` RRF retriever | Elasticsearch 8.17.4 | Basic license: 403 "license is non-compliant for [Reciprocal Rank Fusion (RRF)]", as documented. Trial license: pass |
| `hybrid-search/references/elasticsearch.md` linear retriever | Elasticsearch 8.17.4 / 8.19.0 | 8.17: "unknown retriever [linear]", as documented (8.18+). 8.19: pass |
| `hybrid-search/references/elasticsearch.md` `_msearch` app-side fusion | Elasticsearch 8.17.4 basic | Pass |
| `hybrid-search/references/opensearch.md` (index, both pipelines, hybrid query, in-body pipeline) | OpenSearch 2.19.1 | Pass. A `filter` on `hybrid` itself is rejected in 2.19.1, so the reference now says not to use it |
| `search-engine-migration/references/parity-harness.md` (ElasticLike adapter, RBO, nDCG, report) | OpenSearch 2.19.1, two indexes with different analyzers | Pass; RBO is 1.0 for identical lists and 0.0 for disjoint ones; it found the query that depends on stemming |

Not run in this release: the Qdrant reference, the harness's Solr adapter, the site-search
crawler and UI code, and the `warpsearch` skill's REST examples against a live WarpSearch
stack. The WarpSearch facts were checked against the docs and gateway source instead. The
anonymous MCP tool list and the server card were checked live: `register(email, name, agent,
role)` and `claim_registration(claim_token)`.

### Task evals

Not run yet. Run each skill's `evals` with and without the skill installed, and grade them
against `expectations`.
