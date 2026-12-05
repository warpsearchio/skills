# Analyzers: what makes words match

An analyzer turns text into terms: it **tokenizes**, then applies **filters** (lowercase,
accent folding, stemming, stop words, synonyms). The query is analyzed the same way. A document
matches when their terms meet.

## By language

| Content | Postgres FTS | Elasticsearch / OpenSearch | Notes |
|---|---|---|---|
| English prose | `english` | `english` analyzer | Stems, removes stop words |
| Other European languages | `german`, `french`, `spanish`… (`\dF` lists them) | the language analyzer, or `snowball` with the language | Fold accents with `unaccent` or `asciifolding` |
| Mixed or unknown languages | `simple` (no stemming) | `standard` + `icu_folding`, or detect the language per document and use one field per language | Stemming with the wrong language does damage |
| Chinese | extension `zhparser` | `smartcn` or `ik` plugin, or `cjk` bigrams | Has no spaces between words |
| Japanese | `pg_bigm` or `pgroonga` | `kuromoji` | |
| Korean | `pgroonga` | `nori` | |
| Hebrew, Arabic | weak support | `arabic`; Hebrew needs a morphological plugin (for example HebMorph) | Prefixes attach to words |
| Code, identifiers, SKUs | `simple` on a separate column | `keyword` + `lowercase` normalizer, or a pattern tokenizer | Never stem these |

## Mistakes that break matching

1. **Index and query analyzed differently**, for example indexing with `english` and querying with
   `simple`. The terms never meet. In Postgres this also skips the GIN index.
2. **Stemming identifiers**: "iPhone 15 Pro Max" or "ERR_CONN_RESET" mangled into stems.
   Keep a second, unstemmed field and search both.
3. **Exact-value fields analyzed**: filtering `category = "Home & Garden"` on an analyzed text
   field matches "garden" anywhere. Use `keyword`/`string`/`text` without analysis for filters
   and facets.
4. **No accent folding**: "cafe" doesn't find "café".
5. **Synonyms at index time** for a list that changes: every change needs a reindex. Apply
   synonyms at query time unless you have measured that index-time synonyms are needed.
6. **Stop words removed from short fields**: a title search for "The Who" or "to be or not to be"
   then matches nothing. Leave stop words in titles; BM25 already weighs common words down.
7. **Substring search done with n-grams on the body**: the index blows up. Use edge n-grams only
   on short fields (titles, names) for autocomplete.

## Test an analyzer before using it

```sql
-- Postgres
SELECT to_tsvector('english', 'Running shoes for runners'), websearch_to_tsquery('english', 'run shoe');
```
```http
# Elasticsearch / OpenSearch
POST _analyze
{ "analyzer": "english", "text": "Running shoes for runners" }
```
