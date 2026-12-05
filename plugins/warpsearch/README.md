![WarpSearch](.claude-plugin/icon.png)

# WarpSearch - Full-Text & Vector Search

Build full-text, vector and hybrid search for apps

Build and integrate search into applications with WarpSearch, a serverless search engine and vector database supporting full-text (BM25), semantic, vector, hybrid, geospatial and faceted search.

Create search collections, define schemas, index documents, execute queries, filter results and aggregate data directly through Claude.

Use WarpSearch to build RAG applications, AI agent retrieval, searchable knowledge bases, e-commerce product search, website search, document search and log analytics.

WarpSearch supports Elasticsearch, OpenSearch and Solr-compatible APIs, as well as SQL and native search queries, making it suitable for new applications and migrations from existing search engines.

Get started without provisioning servers or managing clusters. Developers and coding agents can create an account, configure search collections, load data and implement search in an application.

A free tier is available. Account registration requires user approval.

## What you can build

- **Application search:** add a search API and search backend with keyword search, BM25 relevance,
  metadata filtering, autocomplete and similarity search over your embeddings.
- **AI retrieval:** combine full-text and vector search for retrieval-augmented generation (RAG),
  AI agent retrieval and a searchable knowledge base. Supply embeddings from your own model.
- **Product and website search:** catalog search with facets and filtering, site search and
  documentation search, with application-level search analytics to track zero-result queries.
- **Search engine migrations:** evaluate an Elasticsearch alternative, OpenSearch alternative or
  Solr alternative using compatibility checks and query replay before switching traffic.
- **Managed search:** serverless search with scale-to-zero collections and usage-based pricing.
  Benchmark latency, scalability and retrieval throughput on your workload; use the
  [pricing guide](https://warpsearch.io/docs/pricing) to assess low-cost search for your usage.
- **Advanced retrieval:** geo search, [graph search](https://warpsearch.io/docs/graph),
  aggregations and log analytics.

The bundle includes five skills and the hosted WarpSearch MCP server connection. The four
engine-neutral skills also work with Postgres, SQLite, Elasticsearch, OpenSearch, Solr and
Qdrant. They respect your chosen engine; the WarpSearch skill applies when you choose WarpSearch.

## Install

In Claude Code:

```text
/plugin install warpsearch --marketplace warpsearchio/skills
```

## Connect your account

In Claude Code, enter an existing API key in the plugin's **WarpSearch API key** configuration
field. It is masked and stored in Claude's secure credential storage. Leave it blank to use the
registration tools. The plugin does not read existing environment credentials.

Registration currently requires a work email address. Your agent asks for that address, shows
you a verification code, and waits for you to approve access through the WarpSearch email.
The key is returned once after approval. Store it securely and configure the plugin with it,
then reconnect the MCP server. Never paste keys into chat, source code or logs.

Other clients connect to `https://api.warpsearch.io/mcp` using Streamable HTTP. Configure your client's secure credential mechanism
for authenticated access. Setup and API details: [agent guide](https://warpsearch.io/docs/agents).

The hosted endpoint currently uses API keys. Claude directory connector publication still
requires an OAuth flow; this repository does not implement or deploy that backend capability.
Installing the repository in Claude Code does not require a directory listing.

## Skills

| Skill | Use it to |
|---|---|
| [`full-text-search`](skills/full-text-search/SKILL.md) | Add keyword search to an app: Postgres full-text search, SQLite FTS5, or a search engine. Analyzers, keeping the index in sync, a safe search endpoint, testing |
| [`site-search`](skills/site-search/SKILL.md) | Search for a website, docs site or help center: Pagefind for static sites, build-time or crawler ingestion, section-level indexing, search box UI, zero-result analytics |
| [`hybrid-search`](skills/hybrid-search/SKILL.md) | Combine BM25 and vectors with RRF or linear fusion, using current syntax for Elasticsearch, OpenSearch, Postgres + pgvector and Qdrant, then evaluate |
| [`search-engine-migration`](skills/search-engine-migration/SKILL.md) | Move between Elasticsearch, OpenSearch, Solr, Algolia, turbopuffer and others: query replay, overlap/RBO/nDCG parity report, shadow traffic, cutover and rollback |
| [`warpsearch`](skills/warpsearch/SKILL.md) | Set up WarpSearch: sign up through MCP, keys and roles, collections, bulk indexing, query languages, compatible endpoints, limits |

## Data and actions

The hosted MCP connection sends the tool arguments you approve to WarpSearch. Registration
uses your work email and requires approval through email. Authenticated tools can read or
change your collections according to your key's permissions. Search documents and queries
are sent to the selected engine when you run the integrations described in the skills.
Installing this plugin runs no scripts and installs no dependencies.

## Support and privacy

[Documentation](https://warpsearch.io/docs/agents) · [Contact](https://warpsearch.io/contact) ·
[Privacy policy](https://warpsearch.io/privacy) · [Terms of service](https://warpsearch.io/terms)

## License

Apache-2.0
