# Postgres full-text search

This works on PostgreSQL 12 and later (stored generated columns). It was tested on PostgreSQL 17.

## Schema: a weighted, generated `tsvector`

```sql
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- unaccent() is not IMMUTABLE, so wrap it to use it in a generated column.
CREATE OR REPLACE FUNCTION immutable_unaccent(text) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
  AS $$ SELECT public.unaccent('public.unaccent'::regdictionary, $1) $$;

-- array_to_string() is not IMMUTABLE either.
CREATE OR REPLACE FUNCTION immutable_array_to_string(text[]) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE
  AS $$ SELECT array_to_string($1, ' ') $$;

CREATE TABLE articles (
  id         bigint PRIMARY KEY,
  title      text NOT NULL,
  body       text NOT NULL DEFAULT '',
  tags       text[] NOT NULL DEFAULT '{}',
  status     text NOT NULL DEFAULT 'published',
  updated_at timestamptz NOT NULL DEFAULT now(),
  search     tsvector GENERATED ALWAYS AS (
      setweight(to_tsvector('english', immutable_unaccent(coalesce(title, ''))), 'A')
   || setweight(to_tsvector('english', immutable_unaccent(coalesce(immutable_array_to_string(tags), ''))), 'B')
   || setweight(to_tsvector('english', immutable_unaccent(coalesce(body, ''))), 'D')
  ) STORED
);

CREATE INDEX articles_search_idx ON articles USING GIN (search);
CREATE INDEX articles_title_trgm_idx ON articles USING GIN (title gin_trgm_ops);
```

- Weights `A` > `B` > `C` > `D` boost the title over the body when ranking.
- A generated column keeps the index in sync with no triggers and no worker.
- For several languages, store a `regconfig` column (for example `lang regconfig`) and call
  `to_tsvector(lang, ...)`. Do the same at query time.

## Query: safe parsing, ranking, snippets

```sql
-- $1 = raw user input, e.g. 'postgres "full text" -mysql'
SELECT id, title,
       ts_rank_cd(search, q, 32) AS rank,
       ts_headline('english', body, q,
                   'MaxFragments=2, MinWords=5, MaxWords=20, StartSel=<mark>, StopSel=</mark>') AS snippet
FROM articles, websearch_to_tsquery('english', immutable_unaccent($1)) AS q
WHERE search @@ q
  AND status = 'published'
ORDER BY rank DESC, updated_at DESC
LIMIT 20;
```

- `websearch_to_tsquery` accepts what people type: quoted phrases, `-exclude` and `or`. It never
  raises a syntax error. Don't use `to_tsquery` on user input, because it raises on stray `&`, `:`
  or `(`.
- `ts_rank_cd(..., 32)` scales the rank into 0..1. Flag `1` divides by `1 + log(length)`, which
  softens the bias toward long documents.
- Run `ts_headline` only on the rows you return. It reparses each document and is slow.
- Put the `status`, tenant and permission filters in `WHERE`. They don't affect rank.

## Prefix search and typos

```sql
-- Prefix on the last word ("postgr" -> "postgres"): build the tsquery yourself.
SELECT to_tsquery('english', string_agg(quote_literal(w) || ':*', ' & '))
FROM unnest(regexp_split_to_array(trim('full postgr'), '\s+')) AS w;

-- Typo-tolerant title lookup with pg_trgm (fine for short fields).
-- word_similarity matches the typed word against the closest part of the title;
-- plain similarity()/% compares whole strings and misses typos inside long titles.
SELECT id, title, word_similarity($1, title) AS sim
FROM articles
WHERE $1 <% title         -- uses the trigram GIN index; threshold pg_trgm.word_similarity_threshold (0.6)
ORDER BY sim DESC
LIMIT 10;
```

A common pattern is to run the `tsvector` query first. If it returns 0 rows, fall back to the
trigram query. Combining both scores in one `ORDER BY` is possible, but hard to tune.

## Where it stops

| Limitation | Effect | Workaround |
|---|---|---|
| No IDF and no BM25 | Common terms rank like rare ones | Extensions such as `pg_search` (ParadeDB) or VectorChord-bm25 add BM25, or use a search engine |
| No fuzzy match inside `tsquery` | Typos return nothing | `pg_trgm` fallback, or an engine |
| Facet counts with `GROUP BY` over large match sets | Slow on every keystroke | Pre-aggregate, or use an engine |
| Built-in dictionaries | No CJK segmentation, weak Hebrew and Arabic | Extensions (`pg_bigm`, `zhparser`) or an engine |
| `ts_headline` cost | Slow snippets on big bodies | Store a short `summary` column for snippets |
| Search load on the primary | Search competes with writes | Read replica, or a separate engine |

## Checks

```sql
EXPLAIN ANALYZE SELECT id FROM articles
WHERE search @@ websearch_to_tsquery('english', 'full text search') LIMIT 20;
-- On a table of realistic size, expect "Bitmap Index Scan on articles_search_idx".
-- (On a few test rows the planner prefers a Seq Scan; SET enable_seqscan = off to check.)
-- A Seq Scan on a big table usually means a config mismatch: the query must use the
-- same regconfig ('english') as the column.
```
