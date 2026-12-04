# Solr migration notes

## Read the real configuration

- `managed-schema` or `schema.xml`: field types and analyzer chains (both `index` and `query`
  analyzers, which often differ), `copyField`, `dynamicField`, `uniqueKey`.
- `solrconfig.xml`: request handlers and their **defaults** (`/select` often sets `defType`,
  `qf`, `mm`, `pf` and `bq`). Applications often send only `q=`, and the handler does the rest. If
  you miss these defaults, nothing will match.
- Synonym, stop word and protected word files (`synonyms.txt`, `stopwords.txt`,
  `protwords.txt`).
- Plugins: custom `QParserPlugin`, `SearchComponent`, `UpdateRequestProcessor`.

## eDisMax parameters and what they mean

| Param | Meaning | Translation trap |
|---|---|---|
| `qf` | Fields and boosts to search | Fields can have different analyzers; matching is per field |
| `mm` | Minimum should match, e.g. `2<-1 5<80%` | Applies **after** stop word removal, which differs per field |
| `pf`, `pf2`, `pf3` | Phrase, bigram and trigram boosts | Usually 30%+ of the ranking signal. Don't drop them |
| `ps`, `ps2`, `ps3`, `qs` | Phrase slop (implicit phrases and explicit quoted phrases) | |
| `tie` | Tie breaker across fields (`dis_max`) | Default 0 means best field only |
| `bq`, `bf`, `boost` | Additive boost query, additive function, multiplicative boost | `boost` is multiplicative, the others add to the score |
| `uf` | User fields allowed in query syntax | Security: restricts which fields users can query |
| `sow` | Split on whitespace before analysis | Affects multi-word synonyms |
| `lowercaseOperators` | Treat `and`/`or` as operators | Default changed across Solr versions |

## Things with no direct equivalent elsewhere

- **DataImportHandler**: removed in Solr 9. Rebuild it as a loader script or CDC pipeline.
- Join query parser, block join (`{!parent}`, `{!child}`): becomes `nested` or denormalization.
- Atomic updates with `_version_`-based optimistic concurrency: target engines handle versions
  differently.
- Streaming expressions and the `/export` handler.
- Function queries in `fl` (pseudo-fields).
- `relatedness()` in the JSON Facet API: comparable to `significant_terms` in ES/OS.

## Checking analyzer parity

Run Solr's analysis API and the target's analyze API over the same sample of values from every
`qf` field:
```
GET /solr/<core>/analysis/field?analysis.fieldtype=text_en&analysis.fieldvalue=Running+Shoes&wt=json
```
and on ES/OS: `POST <index>/_analyze {"field": "title", "text": "Running Shoes"}`. Diff the token
lists. Most ranking drift after a Solr migration comes from stemmer and stop word differences
found this way.
