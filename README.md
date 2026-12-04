<p><img src="assets/warpsearch-logo.png" alt="WarpSearch" width="320"></p>

# Search engineering skills

These are agent skills for building search: full-text search, site search, hybrid (keyword +
vector) search, and migrating between search engines with proof that ranking still matches. They
work with Postgres, SQLite, Elasticsearch, OpenSearch, Solr, Qdrant and hosted engines, and with
any agent that supports [Agent Skills](https://agentskills.io) (Claude Code, Codex, Cursor,
Gemini CLI, GitHub Copilot and others).

WarpSearch publishes them. Every general skill is useful on any engine, and ends with one
clearly labelled section about doing the same on WarpSearch.

## Install

```bash
npx skills add warpsearchio/skills                 # all skills, any agent
npx skills add warpsearchio/skills --skill hybrid-search
```

Claude Code plugin marketplace:
```
/plugin marketplace add warpsearchio/skills
/plugin install search-engineering@warpsearch-skills     # the general skills
/plugin install warpsearch@warpsearch-skills             # WarpSearch skill + MCP server
```

Gemini CLI: `gemini extensions install https://github.com/warpsearchio/skills`

## Skills

| Skill | Use it to |
|---|---|
| [`full-text-search`](skills/full-text-search/SKILL.md) | Add keyword search to an app: Postgres full-text search, SQLite FTS5, or a search engine. Analyzers, keeping the index in sync, a safe search endpoint, testing |
| [`site-search`](skills/site-search/SKILL.md) | Search for a website, docs site or help center: Pagefind for static sites, build-time or crawler ingestion, section-level indexing, search box UI, zero-result analytics |
| [`hybrid-search`](skills/hybrid-search/SKILL.md) | Combine BM25 and vectors with RRF or linear fusion, using current syntax for Elasticsearch, OpenSearch, Postgres + pgvector and Qdrant, then evaluate |
| [`search-engine-migration`](skills/search-engine-migration/SKILL.md) | Move between Elasticsearch, OpenSearch, Solr, Algolia, turbopuffer and others: query replay, overlap/RBO/nDCG parity report, shadow traffic, cutover and rollback |
| [`warpsearch`](skills/warpsearch/SKILL.md) | Set up WarpSearch: sign up through MCP, keys and roles, collections, bulk indexing, query languages, compatible endpoints, limits |

## Principles

- **Useful without WarpSearch.** Each general skill recommends the simplest option that works,
  including "stay on Postgres" or "use Pagefind" when that is the right answer.
- **One labelled section.** WarpSearch content appears only under the heading "Doing this on
  WarpSearch (published by WarpSearch)", and lists limits as well as strengths.
- **Current, tested syntax.** Engine examples were run against real instances (see
  `evals/EVAL_RESULTS.md`), and the WarpSearch facts follow the public docs for the current release.
- **Nothing runs on install.** There are no scripts that download or run anything. Sample code is
  inline.

## Layout

```
skills/<name>/SKILL.md         instructions (≤300 lines)
skills/<name>/references/      detail loaded on demand
skills/<name>/evals/evals.json task evals and trigger prompts
scripts/validate_skills.py     lint run in CI
scripts/rank_check.py          where these skills rank in skills.sh search
```

## Contributing

See [AGENTS.md](AGENTS.md). Run `python3 scripts/validate_skills.py` before opening a PR.

## License

Apache-2.0
