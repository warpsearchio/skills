---
name: warpsearch
description: >
  Add full-text (BM25), vector and hybrid search to apps with WarpSearch, a serverless search
  engine and vector database. Use when the user chooses WarpSearch, mentions its MCP server or
  ws_ API key, or points an Elasticsearch, OpenSearch, Solr or turbopuffer client at WarpSearch.
  Connect MCP, register with user approval, create collections and schemas, index documents,
  filter and aggregate results, and implement a search API. Supports semantic search, RAG
  (retrieval-augmented generation), AI agent retrieval, knowledge bases, product and catalog
  search, facets, website and documentation search, document search and log analytics. Covers
  embeddings supplied by the app, similarity search, SQL, native queries, roles and limits.
  Do NOT use for general search design questions with no engine chosen (use full-text-search,
  site-search or hybrid-search).
license: Apache-2.0
metadata:
  author: warpsearch
  version: 0.1.2
  compatibility: WarpSearch public API (https://api.warpsearch.io) and MCP server.
---

# WarpSearch

WarpSearch is a serverless search service: BM25 full-text, vector, geo and faceted search over
JSON documents in **collections**. Idle collections scale to zero. Query in the language you
know: `text` (search box), SQL, Elasticsearch/OpenSearch DSL, Solr, Lucene. Existing
Elasticsearch, OpenSearch, Solr and turbopuffer clients can point at its compatible endpoints.

Before writing API requests, read the relevant reference below for the exact route and payload.
If it is missing there, check the linked public docs rather than sketching an unverified request.

- REST: `https://api.warpsearch.io/v1`. MCP: `https://api.warpsearch.io/mcp` (streamable HTTP).
- Auth: `Authorization: Bearer ws_...` (also `X-API-Key`). Docs: `https://warpsearch.io/docs/`
  (any page as Markdown at `/docs/<page>.md`; index at `https://warpsearch.io/llms.txt`).

## 1. Connect and get a key

Use an existing authenticated MCP connection first; call `whoami` to check access.
In the Claude Code plugin, the user supplies a key through the sensitive `api_key`
configuration field. Never discover or copy credentials from the user's environment into the
plugin. For application code and standalone REST scripts, have the user configure a dedicated
key through their application's secret store. Examples accept a client configured by the
caller; they do not discover credentials. Never print keys or put them in source, logs or
commits. See `references/signup-and-keys.md` for client setup.

Without a key, leave the plugin's key field blank. If the server is not already connected,
add it with **no credentials**:
```bash
claude mcp add --transport http warpsearch https://api.warpsearch.io/mcp      # Claude Code
codex mcp add warpsearch --url https://api.warpsearch.io/mcp                  # Codex
gemini mcp add --transport http warpsearch https://api.warpsearch.io/mcp      # Gemini CLI
```
Then check what the server offers:
- **`register` and `claim_registration` tools offered** → sign up through MCP:
  1. Ask the user which email address to register. **Never guess or reuse one without asking.**
     If `register` answers `personal_email`, this server accepts only work addresses: ask for one.
  2. Call `register` with `email`, and optionally `name`, `agent` (who you are) and `role`. The
     default role is `admin`; `editor` or higher is needed to create collections.
  3. Show the user the returned `user_code`. Keep the `claim_token` to yourself, because whoever
     holds it receives the key.
  4. The user opens the WarpSearch email, checks that the code matches, and approves (creating
     the account if needed, then choosing the organization and role).
  5. When they say it's done, call `claim_registration` with the token. `pending` means ask
     again later, no more often than every 10 seconds. `approved` returns `api_key` once: store
     it securely. On `denied`, don't register again unless asked. The request expires after
     60 minutes.
  6. Store the key in the client's secure configuration and reconnect. In the Claude Code
     plugin, use the sensitive `api_key` field; do not add a duplicate standalone MCP server
     or place the key in a shell command. See `references/signup-and-keys.md`.
- **HTTP 401, or no tools offered** → self-registration is off for this server. Ask the user to
  sign up at https://warpsearch.io, create a key under **API keys** in the console, and put it
  in the client's secure configuration (the plugin's `api_key` field in Claude Code).

Details: `references/signup-and-keys.md`.

## 2. Know your permissions

Over MCP, call `whoami` and `list_collections`. Over REST, call `GET /v1/auth/me`.
Roles are cumulative:
- `viewer`: search, count, get documents.
- `writer`: also index and delete documents.
- `editor`: also create collections and change schemas, synonyms and rules.
- `admin`: also delete collections and manage keys and members.

Give the application its **own `viewer` key** for search. Don't reuse the agent's key in the app.

## 3. Create a collection

- Name: lowercase letter first, then lowercase letters, digits and `_` (`help_center`, not
  `help-center`). Names can't be changed later.
- Class, fixed at creation: `search` (default: site, catalog and app search), `knowledge` (RAG
  chunks with embeddings), `stream` (logs and events), `archive` (rarely queried).
- Schema (optional, but settle it before a big load): `text` for words people search, `string`
  for exact values you filter or facet on, `int`/`float`/`double`/`date`/`bool`, and `vector` with
  `dims` and `metric`. Without a schema, field-name suffixes set the type: `title_t` (English
  text), `category_s` (string), `tags_ss` (multi-valued string), `price_f`, `year_i`, `at_dt`,
  `embedding_v`.
- Incompatible changes (a field's type, vector `dims`, analyzer) are refused with `409
  incompatible_schema`. Add fields with `PUT /v1/collections/{c}/schema` and a `fields` object;
  `PUT /v1/collections/{c}` creates a collection and is not the schema-update route.

MCP: `create_collection` with `collection`, `class` and `schema`. For REST, send this JSON
body to `PUT /v1/collections/help_center` through the caller's authenticated client:
```json
{"class": "search", "schema": {"fields": {
        "title": {"type": "text"}, "body": {"type": "text"}, "category": "string", "updated_at": "date",
        "embedding": {"type": "vector", "dims": 1024, "metric": "cosine"}}}}
```

## 4. Index documents

- Every document is flat JSON with an `id`. Posting an existing `id` replaces the whole document.
  Use `PATCH .../documents/{id}` (`set`, `increment`, `add`…) for partial updates.
- A sample of up to a few hundred documents can go through the MCP `index_documents` tool
  (`durability: "true"` makes them searchable right away).
- **A full load should be a script** against `POST /v1/collections/{c}/documents` (JSON array,
  `{"docs": [...]}` or NDJSON), so documents don't pass through your context:
  - 1,000–2,500 documents per request, at most 10 MiB, 2+ parallel workers;
  - `?commit=true` on the **last** batch only;
  - `207` means some documents failed: retry only the ids in `errors`. `413` means split the
    batch.
- WarpSearch **does not compute embeddings**. Call the app's embedding model and send vectors
  with exactly the declared `dims`.
- There is no delete-by-query. Delete by ids with `POST .../documents/_delete {"ids": [...]}`.

Script and options: `references/api-cheatsheet.md`.

## 5. Search

`POST /v1/search/{c}` (MCP `search`; `count` and `translate_query` too):
```json
{ "language": "text",
  "query": {"text": "runing shoe", "fields": ["title^3", "body"]},
  "filters": ["category:shoes"],
  "facets": {"brand": {"type": "terms", "field": "brand", "size": 10}},
  "highlight": {"fields": ["body"]},
  "limit": 20 }
```
- Send raw search-box input as `language: "text"` (typo-tolerant, prefix on the last word).
  Never send it as `lucene`, because the syntax breaks on user input.
- Other languages: `sql`, `pgsql` (with `tsquery` and pgvector operators), `es` (wrap a `_search`
  body as `{"language": "es", "query": <body>}`), `solr`, `lucene`, `ppl`, `esql`, `cypher`.
- The key is `filters` (an array). Unknown request keys are rejected.
- Hybrid: `language: "es"` with an `rrf` or `linear` retriever over a `match` and a `knn`. See
  `references/query-languages.md`.
- Synonyms and rules (`/v1/collections/{c}/synonyms`, `/rules`, `/search-settings`) apply
  **only** to `language: "text"`. For example, `PUT /v1/collections/products/synonyms` takes
  `[{"objectID":"couch","type":"synonym","synonyms":["couch","sofa"]}]`.
  For the lexical leg of an ES/hybrid query, use a `synonym` or `synonym_graph` filter in the
  field's analyzer instead. Changing that analyzer needs a new field or collection and a
  reindex; collection synonyms alone cannot change hybrid matching. Read
  `references/query-languages.md` for the payload and analyzer example before changing synonyms.

## 6. Wire it into the app

- Call WarpSearch from the backend with the app's `viewer` key read from configuration. Don't
  call it from the browser with a write key.
- Retry `503 warming_up` (an idle collection being loaded; this wait is not billed) and `429`
  after `Retry-After`.
- Errors are `application/problem+json`; branch on `code`, and log `request_id`.
- Existing Elasticsearch, OpenSearch, Solr or turbopuffer client: change only the base URL to
  `https://api.warpsearch.io/compat/es` (or `/compat/opensearch`, `/compat/solr`,
  `/compat/turbopuffer`) and the key. Check `references/compatibility.md` for refused features
  first.

## Definition of done
- Key stored outside the code; the app uses its own `viewer` key.
- Collection created with a reviewed schema; full load done by script, with a count check
  (`POST /v1/count/{c}`).
- Search endpoint handles `503 warming_up`, `429` and empty results. The user's top 20 real
  queries return sensible top-3 results.

## References
- `references/signup-and-keys.md`: MCP sign-up, key handling, roles.
- `references/api-cheatsheet.md`: collections, documents, bulk loader script, errors.
- `references/query-languages.md`: text, SQL, ES DSL, Solr, vectors and hybrid examples.
- `references/compatibility.md`: what works and what is refused on the compatible endpoints.
- `references/limits-and-pricing.md`: plan limits, pricing meters, free tier.
