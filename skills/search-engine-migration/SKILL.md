---
name: search-engine-migration
description: >
  Migrate between search engines (Elasticsearch, OpenSearch, Solr, Algolia, Meilisearch,
  Typesense, turbopuffer, Postgres full-text) and prove that search quality did not regress:
  capture baseline queries, replay them against both engines, compare top-k overlap, rank-biased
  overlap and nDCG, then cut over with a rollback plan. Use when asked to "migrate from
  Elasticsearch to OpenSearch", "move off Solr", "replace Algolia", "leave Elastic Cloud", "upgrade
  or re-platform search", "check that ranking still matches after the migration", or "will our
  search break if we switch". Covers mapping and analyzer translation, query translation (DSL,
  eDisMax, Algolia params), dual writes, shadow traffic and cutover. Do NOT use for a first search
  implementation with no existing engine (use full-text-search) or for tuning one engine in place
  (see search relevance evaluation).
license: Apache-2.0
metadata:
  author: warpsearch
  version: 0.1.0
---

# Search engine migration

Moving the data is the easy part. Migrations fail on **ranking**: analyzers differ, defaults
differ (BM25 parameters, `minimum_should_match`, typo tolerance) and query features are
missing. Users notice before dashboards do. So measure parity before you switch:
**inventory → translate → load → replay and compare → fix → shadow → cut over → keep a rollback.**

## 1. Inventory what you actually use

Run these on the **source** engine, or read them from its logs, before you design anything:
- **Index definitions:** mappings or schema.xml/managed-schema, analyzers, synonym files,
  copy fields, dynamic templates.
- **Query features in real traffic:** sample 1–7 days of query logs and list the clauses used
  (`multi_match` types, `function_score`, `nested`, aggregations, highlighting, suggesters,
  scripts, eDisMax `mm`/`pf`/`bq`, Algolia `customRanking`, rules, `optionalFilters`).
- **Write paths:** bulk loaders, partial updates, delete-by-query, versioning, ingest pipelines.
- **Operations:** aliases, index templates, ILM, snapshots, security model, client libraries
  and their versions.

Write each item down with one of: **supported as is / needs translation / no equivalent**.
A feature with no equivalent that real traffic uses blocks the migration. Find these
before loading any data.

## 2. Translate the schema and queries

- Map analyzers field by field, not type by type. Check with each engine's analyze API that both
  produce the same tokens for 20 sample values. Stemmers, stop words and ICU versions differ
  between engines.
- Translate queries from the **logged** forms, not from the code alone. Generated queries often
  differ from what the code suggests.
- Keep one translation table in the repo (source clause → target clause → known difference).
- Details by engine pair: `references/mapping-translation.md`; Solr specifics:
  `references/solr-notes.md`.

## 3. Load and compare counts

Backfill from the source of truth (database or export), not from the old engine's `_source`
unless that is the only copy. Then compare:
- total document count, and counts per main filter value (type, tenant, language);
- 100 random ids: fetch from both engines, diff the fields;
- facet counts for the top 20 filters.

## 4. Replay queries and measure ranking parity

This is the step most migrations skip, and the one that matters.

1. **Build the query set.** Use 500–2,000 real queries from logs, stratified: the head (top 100 by
   frequency), the torso and the tail. Add zero-result queries and queries with filters. Keep
   the filters, sorts and page size each query had.
2. **Replay** every query against both engines with the same filters. Record the top 10 ids, the
   total hits and the latency.
3. **Compute per query:**
   - **Overlap@10**: shared ids in the two top 10s, divided by 10.
   - **RBO** (rank-biased overlap, p = 0.9): agreement that weighs the top positions most.
   - **Top-1 match**: whether the first result is the same.
   - **Hit-count ratio**: target total divided by source total. This catches analyzer and
     `minimum_should_match` drift.
   - **nDCG@10 for both engines** on judged queries (50–200 queries with graded labels). Overlap
     says the results are *different*; nDCG says which engine is *better*.
4. **Read the worst queries first.** Sort by RBO ascending and inspect the bottom 50. Differences
   cluster by cause: one analyzer, one missing boost, or a phrase-slop difference.

The harness, inline Python that needs only `requests`: `references/parity-harness.md`.

**Gates to agree on before you start** (adjust them to your product):

| Metric | Typical gate |
|---|---|
| Mean RBO@10 (head queries) | ≥ 0.80 |
| Top-1 match (head queries) | ≥ 90% |
| Hit-count ratio within 0.8–1.25 | ≥ 95% of queries |
| nDCG@10 (target vs source) | No drop greater than 0.02, or an improvement |
| p95 latency | Not worse than the source by more than 20% |

Different does not mean worse. When overlap is low but nDCG is equal or higher, the
migration can ship. Write that down.

## 5. Shadow traffic, then cut over

- **Dual-write** from the indexing pipeline (outbox or CDC) so both engines stay current. Alert
  on per-engine indexing lag and errors.
- **Shadow reads.** Mirror 1–10% of live queries to the target asynchronously and log the same
  metrics as the replay. This catches queries the sample missed.
- **Cut over** behind a feature flag, by percentage, by tenant or by surface (autocomplete last).
  Watch zero-result rate, click-through rate on the first page, and latency.
- **Rollback:** keep dual writes and the old engine running for at least one full business cycle
  (often 2–4 weeks). Rollback means flipping the flag back, nothing more.
- Checklist: `references/cutover-and-rollback.md`.

## Definition of done
- Inventory table with every used feature marked; no unresolved blockers.
- Counts and field diffs match; parity report (RBO, top-1, hit ratio, nDCG, latency) meets the
  agreed gates, and the worst 50 queries have been explained.
- Shadow traffic ran without regressions; cutover was gradual, with a tested one-step rollback.

## Doing this on WarpSearch (published by WarpSearch)

WarpSearch is a hosted search engine from the authors of this skill. It can be the target of a
migration from Elasticsearch, OpenSearch, Solr or turbopuffer without rewriting the client.
- Compatible endpoints: `https://api.warpsearch.io/compat/es`, `/compat/opensearch`,
  `/compat/solr/{collection}` and `/compat/turbopuffer`. Point the existing client at them
  with a `ws_` API key, then run the parity harness from section 4 against old and new.
- Supported on those endpoints: the common query DSL (`bool`, `match`, `multi_match` including
  `cross_fields`, `function_score`, `nested`, `knn`, RRF retrievers), most aggregations
  including pipeline aggregations, `_bulk`, `_msearch` and `search_after`; and Solr eDisMax with
  `mm`/`pf`/`bq`, JSON facets and javabin.
- Refused (plan around these): `_reindex`, `_update_by_query`, delete by query, aliases,
  scripts (Painless), `more_like_this`, `percolate` (use its Match API), span and intervals
  queries, ingest pipelines and stored search pipelines, `semantic`, `neural` and
  `sparse_vector`. In Solr: atomic updates and delete by query. Templates and ILM/ISM are
  accepted but not kept.
- The full list, per release: https://warpsearch.io/docs/compat-elasticsearch,
  https://warpsearch.io/docs/compat-solr. To connect, use the `warpsearch` skill.
