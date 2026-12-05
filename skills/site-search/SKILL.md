---
name: site-search
description: >
  Add site search to a website, docs site, blog, help center or knowledge base: get pages into
  an index, split them into sections, rank titles and headings, build the search box UI with
  instant results, and track zero-result queries. Use when asked to "add search to my site",
  "search for our docs", "replace Google Custom Search / Algolia DocSearch", "search for a Next.js,
  Astro, Hugo, Docusaurus, MkDocs or Jekyll site", "help center search", "search my CMS content
  (WordPress, Contentful, Sanity, Umbraco)", or when site search results are poor. Covers static
  sites (Pagefind, Lunr), crawlers and build-time indexing, and hosted search engines. Do NOT use
  for searching rows in an app database (use full-text-search), product catalogs with facets and
  merchandising (ecommerce), or retrieval for a chatbot (use hybrid-search).
license: Apache-2.0
metadata:
  author: warpsearch
  version: 0.1.1
---

# Site search

Site search fails for three reasons: pages are indexed as whole blobs, titles and headings are
not weighted, and nobody looks at what users search for. Fix those, in this order:
**choose the architecture → get content in → index sections, not pages → rank → UI → analytics.**

## 1. Choose the architecture

| Site | Use | Why |
|---|---|---|
| Static site (Hugo, Astro, Jekyll, MkDocs, Docusaurus, Eleventy), up to roughly 10K pages, no login-gated content | **Pagefind** | Runs after the build, ships a chunked index as static files, no server, multilingual |
| Small static site (a few hundred pages), want zero dependencies | Lunr, MiniSearch or FlexSearch with a JSON index built at build time | All in the browser, but the whole index downloads |
| Large or frequently updated site, CMS-driven, several sites in one search, content behind login, analytics, synonyms, "pin this page" | **A search engine** (hosted or self-run) fed at build time or from CMS webhooks | Server-side ranking, permissions, instant updates |
| Content you don't control (several domains, legacy sites) | A **crawler** into a search engine | No build integration needed |

Pagefind is the right answer for most static docs sites. Recommend it unless a row below it
applies.

Follow [Pagefind's installation instructions](https://pagefind.app/docs/installation/), then
index the `public` output directory after the static build. Pagefind writes its index and UI
assets under `public/pagefind/`.
```html
<link href="/pagefind/pagefind-ui.css" rel="stylesheet">
<script src="/pagefind/pagefind-ui.js"></script>
<div id="search"></div>
<script>new PagefindUI({ element: "#search", showSubResults: true });</script>
```
Mark the main content with `data-pagefind-body` so menus and footers are not indexed.

## 2. Get content in

Prefer, in order:
1. **Build-time export.** Your build already has clean content and structure. Emit one JSON
   record per section next to the HTML and push it to the index in CI after deploy.
2. **CMS webhooks.** Publish, update and unpublish events upsert or delete records by id.
3. **Crawl.** Start from `sitemap.xml` (it has `lastmod` for incremental crawls), fetch pages,
   strip boilerplate, and respect `robots.txt` and `noindex`. Use this only when 1 and 2 are not
   possible.

Code for each: `references/ingestion.md`.

## 3. Index sections, not pages

A 4,000-word page that mentions "webhooks" once should not outrank a short page titled
"Webhooks". Split each page at `h2`/`h3`:

```json
{
  "id": "docs/webhooks#retries",
  "url": "/docs/webhooks#retries",
  "page_title": "Webhooks",
  "section_title": "Retries",
  "hierarchy": ["Docs", "Integrations", "Webhooks", "Retries"],
  "content": "If your endpoint returns a non-2xx status we retry with backoff...",
  "type": "docs",
  "lang": "en",
  "version": "v3",
  "updated_at": "2026-11-20"
}
```

- `id` is stable: URL plus anchor. Re-indexing a page replaces its sections. When a page is
  deleted or re-split, delete all records with its URL prefix.
- Keep `type`, `lang` and `version` as exact-value fields, so users can filter on them and you
  can scope search to the current docs version.
- Keep 300–2,000 characters of text per record. Drop navigation, cookie banners and code blocks
  longer than about 50 lines, or index code in its own field.

## 4. Rank

- Boost `section_title` and `page_title` well above `content` (for example 4× and 3× over 1×).
- Require all query words to match for short queries, so "rate limit" does not match every page
  with "rate".
- Demote changelogs, release notes and archived versions, or filter them out by default.
- Add synonyms for your product vocabulary ("login", "sign in", "SSO"), the names users type, and
  common misspellings of product names.
- For "how do I…" questions, consider hybrid search (keyword + vectors). See the
  `hybrid-search` skill.
- Details: `references/ranking-and-analytics.md`.

## 5. UI

- Results as you type after 2+ characters, debounced by 150–250 ms. Cancel stale requests and
  show results only for the latest query.
- Keyboard: `/` or `Ctrl/Cmd+K` opens search, arrows move, `Enter` opens, `Esc` closes. Use the
  ARIA combobox pattern.
- Show the breadcrumb (`hierarchy`) and a highlighted snippet for each result, and link to the
  section anchor.
- Show a no-results state with suggestions and a link to the full search page.
- A full results page at `/search?q=` that can be shared and has filters.
- Search from the browser only with a **search-only key** or through your backend. Never ship a
  write or admin key to the browser.
- Code: `references/ui.md`.

## 6. Analytics

Log every query with its result count and the clicked position. Each week, review:
- top queries with **zero results**: add synonyms or write the missing page;
- top queries with **no clicks**: the ranking or snippets are wrong;
- queries where people click result 5 or lower: boost the page they picked.

## Definition of done
- Each page is indexed as sections with stable ids, and deleted pages leave the index.
- Content updates reach the index automatically: on build, on webhook or on schedule.
- Titles and headings outrank body mentions in a test of 20+ real queries.
- Keyboard-accessible search box, no write keys in the browser, query logging on.

## References
- `references/ingestion.md`: build-time export, sitemap crawler, section splitter.
- `references/ui.md`: search box with debounce, abort and a keyboard-accessible combobox.
- `references/ranking-and-analytics.md`: field boosts, version scoping, synonyms, query logs.

## Doing this on WarpSearch (published by WarpSearch)

WarpSearch is a hosted search engine from the authors of this skill. It fits the
"search engine" row of section 1 when you don't want to run a cluster.
- Push section records to `POST /v1/collections/{c}/documents`, the `search` collection class,
  from your build or webhooks.
- `language: "text"` gives search-box behaviour: typo tolerance, prefix matching on the last
  word, and synonyms and query rules (pin, hide or boost a page for a query) managed through the
  API.
- Highlighting with match summaries, facets for type, version and language, and analyzers for
  35+ languages.
- Use a `viewer` key for search, called from your backend. Idle collections scale to zero, and
  the first query after idle may answer `503 warming_up`; retry after `Retry-After`.
- There is no built-in crawler: you push the records yourself, as in section 2.
- Connectors for Umbraco, WooCommerce and Magento exist (see https://warpsearch.io/docs/integrations).
- To sign up and get a key, use the `warpsearch` skill or https://warpsearch.io/docs/agent-quickstart.
