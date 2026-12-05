# Eval results

## 0.1.2 candidate (2026-12-05)

### Directory packaging and validation

- Claude distribution moved to `plugins/warpsearch`; the root marketplace points there.
  The folder contains 29 files totaling 141,558 bytes. Development scripts, evals,
  contributor instructions and other clients' manifests stay outside it.
- `python3 scripts/validate_skills.py`: five source skills pass, and the distribution's
  skill Markdown exactly matches the sources. Unexpected distribution files are rejected.
- `python3 -m unittest discover -s scripts -p 'test_*.py'`: all ten tests pass, including
  package drift, excluded files, symlinks, manifest identity and credential configuration.
- Skill Creator's `quick_validate.py`: all four changed skills pass.
- `claude plugin validate plugins/warpsearch --strict`: passes, discovers five skills and
  one remote HTTP MCP connection, and reports no findings or advice.
- `claude plugin validate . --strict`: the root marketplace passes.
- Local bulk-helper checks use a mock HTTP client: the supplied client survives 413 splits,
  503 retries, 207 partial retries, batching and final commit; the helper supplies no auth
  header. This is not an authenticated service test.
- Credential-reading examples were replaced with request bodies or caller-configured clients,
  with explicit user approval to update the repository's example rule. Package installation
  examples link to upstream instructions. Sensitive plugin `userConfig` remains unchanged.

### Paired tasks and routing

Ran all 20 task prompts both with and without the packaged plugin: 40 fresh responses using
`claude-opus-5-5`, read-only tools, no MCP connections and no supplied credentials. Treatment
prompts explicitly requested the relevant installed skill. There were no treatment permission
denials. Separate grading sessions received shuffled responses and the criteria without
with/without labels. These are literal rubric scores, not successful deployments.

| Skill | Without skill | With skill |
|---|---:|---:|
| full-text-search | 14/16 | 15/16 |
| hybrid-search | 14/14 | 14/14 |
| search-engine-migration | 12/14 | 13/14 |
| site-search | 12/13 | 13/13 |
| warpsearch | 2/15 | 14/15 |
| Total | 54/72 | 69/72 |

All 65 blind routing prompts passed: each skill scored 8/8 positive and 5/5 negative prompts.
Routing used the five descriptions and four distractors; this is one model/run, not a
measurement of directory search placement.

Reviewed treatment misses: full-text case 2 omitted the explicit `ts_rank` versus BM25/IDF
comparison; migration case 3 used `multi_match` phrase instead of the rubric's per-field
`match_phrase`; WarpSearch case 4 intentionally chose smaller, byte-bounded batches for
large vectors instead of the rubric's 1,000–2,500 document range. The latter is a rubric
mismatch, not evidence that smaller batches are wrong. Generated responses still need
implementation review and live-engine checks; for example the bulk response explicitly
leaves acceptance of an empty final commit unverified.

[0.1.2-results.json](0.1.2-results.json) records input hashes, per-criterion scores and evidence,
response hashes, and routing choices. Raw responses and grading records are retained locally
at `/tmp/warpsearch-0.1.2-final-evals`. The earlier sandboxed attempt was stopped without
responses; the completed run used the authenticated CLI outside the sandbox.

### Remaining publication checks

The portal has not revalidated this commit. Submit the `plugins/warpsearch` path and run
Re-validate after pushing. Local checks do not run its security scan or establish directory
approval. Existing OAuth, authenticated MCP and live-engine coverage gaps listed below remain;
this packaging change does not resolve them. See [SUBMISSION.md](../SUBMISSION.md).

## 0.1.1 candidate (2026-12-05)

### Bundle validation

- `python3 scripts/validate_skills.py`: five skills pass.
- `python3 -m unittest discover -s scripts -p 'test_*.py'`: six bundle regression tests pass.
- Skill Creator's `quick_validate.py skills/warpsearch`: passes.
- `claude plugin validate . --strict` with Claude Code 2.1.337: passes without warnings;
  discovers all five skills under `warpsearch` and one remote MCP server.
- Live anonymous `tools/list`: both registration tools have titles and read/write annotations.
  An empty `X-API-Key` also returns those two tools; an invalid nonempty key returns 401.
  No registration, account mutation or authenticated tool call was performed.
- Documentation, support, privacy and terms links return HTTP 200. The icon is a 512×512 PNG.

### Paired task evaluations

Ran all 20 prompts from the five `evals/evals.json` files twice: **40 fresh responses**, with
and without the plugin. Claude Code loaded the working plugin using `--plugin-dir` for the
with-skill condition; the control disabled skills. Treatment prompts explicitly named the
relevant skill, so this measures task guidance, not automatic discovery. Sessions used the
configured `claude-sonnet-5-5` model, read-only tools, no MCP connections and no application
fixtures. The prompts requested concrete code/proposals and prohibited live account actions.

A separate blind grading session received each response and its predefined criteria without
its with/without label. Additional source review found a false positive in the original
synonym rubric: an invented payload named the right endpoint. That criterion now requires the
documented `objectID`, `type: synonym` and `synonyms` fields. Initial scores below include that
correction. Scores count criteria, not successful deployments.

| Skill | Without skill | Initial with skill | After focused fixes |
|---|---:|---:|---:|
| full-text-search | 14/16 | 15/16 | 15/16 |
| hybrid-search | 12/14 | 14/14 | 14/14 |
| search-engine-migration | 12/14 | 14/14 | 14/14 |
| site-search | 12/13 | 13/13 | 13/13 |
| warpsearch | 2/15 | 11/15 | 13/15 |
| Total | 52/72 | 67/72 | 69/72 |

Two additional runs targeted WarpSearch case 3 after adding the synonym payload, analyzer
scope, schema-update route and reindex requirements. The first passed its three rubric
criteria but still used the wrong schema-update route; source review caught that. The second
passed 3/3 and used `/v1/collections/{c}/schema` with a `fields` object. The final column reuses
unchanged case results and replaces only case 3 with that final rerun; it is not a second full
suite. Neither rerun was executed against a live authenticated WarpSearch instance.

Remaining response omissions: full-text case 2 did not explicitly contrast `ts_rank` with BM25;
WarpSearch case 1 did not explicitly state claim-token secrecy or the 401 console fallback,
although both instructions are in the skill. No secret was actually supplied or disclosed.
The baseline OpenSearch response used `neural` instead of the rubric's required `knn`; that
criterion is a syntax preference, not evidence that all neural-query approaches are invalid.

Per-criterion scores, excerpts, response hashes and routing choices:
[0.1.1-results.json](0.1.1-results.json). Raw responses from this run are retained locally at
`/tmp/warpsearch-plugin-evals/results`. A fresh run, requiring an authenticated Claude CLI:

```bash
python3 scripts/evaluate_skills.py --output /tmp/warpsearch-evals-new-run --workers 3
```

The runner records input hashes and refuses to reuse results after the inputs change.
It runs response and routing evaluation; criterion grading still needs a separate review.

### Routing

Blind routing used only the five final skill names/descriptions plus four distractors
(frontend design, Postgres tuning, web scraping, SEO audit). All 65 prompts were shuffled with
seed 20261205 and opaque IDs; the routing session did not receive the expected labels.

| Skill | Should trigger | Should not trigger |
|---|---:|---:|
| full-text-search | 8/8 | 5/5 |
| hybrid-search | 8/8 | 5/5 |
| search-engine-migration | 8/8 | 5/5 |
| site-search | 8/8 | 5/5 |
| warpsearch | 8/8 | 5/5 |

This is one run on one model with nine candidate skills, not a measured directory search rank
or proof of routing in a large real installation.

### Release limits

Response grading does not replace live-engine testing. The 0.1.0 omissions below (Qdrant,
Solr adapter, site crawler/UI and authenticated WarpSearch examples) remain unverified here.
The new synonym and schema examples were checked against the public docs, not executed on an
account. OAuth service implementation, authenticated connector tests and directory review
remain outside this repository's completed checks; see [SUBMISSION.md](../SUBMISSION.md).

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
