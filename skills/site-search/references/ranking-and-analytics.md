# Ranking and analytics for site search

## Field weights (starting point)

| Field | Weight | Why |
|---|---|---|
| `section_title` | 4 | The most specific statement of what the section is about |
| `page_title` | 3 | The context the section sits in |
| `hierarchy` (breadcrumbs) | 1.5 | Catches "billing webhooks" when only the parent page says "Billing" |
| `content` | 1 | |

Elasticsearch / OpenSearch:
```json
{
  "query": {
    "bool": {
      "must": {
        "multi_match": {
          "query": "rate limit",
          "type": "best_fields",
          "fields": ["section_title^4", "page_title^3", "hierarchy^1.5", "content"],
          "operator": "and",
          "tie_breaker": 0.3
        }
      },
      "should": [
        { "match_phrase": { "content": { "query": "rate limit", "slop": 2 } } }
      ],
      "filter": [
        { "term": { "lang": "en" } },
        { "term": { "version": "v3" } }
      ]
    }
  },
  "highlight": { "fields": { "content": { "number_of_fragments": 1, "fragment_size": 160 } },
                 "encoder": "html", "pre_tags": ["<mark>"], "post_tags": ["</mark>"] }
}
```

Postgres: weight `section_title` as `A`, `page_title` as `B` and `content` as `D` in the
`tsvector` (see the full-text-search skill).

## Version and content-type scoping

- By default, filter to the latest version and the user's language. Let users switch.
- Demote rather than hide some content types: multiply the score by 0.5 for `type:changelog` or
  `type:blog` (`function_score` with a filter weight in Elasticsearch/OpenSearch, or `bq` in Solr).

## Synonyms worth adding on day one

- Product and feature renames ("workspace" ⇔ "organization", after a rebrand).
- What users type compared with your docs' terms ("sign in" ⇔ "login" ⇔ "log in", "delete" ⇔
  "remove").
- Abbreviations ("k8s" ⇒ "kubernetes", "SSO" ⇒ "single sign-on").

Prefer query-time synonyms, so you can change them without a reindex.

## Query logging

Log one row per query and one per click:

```sql
CREATE TABLE search_log (
  id          bigserial PRIMARY KEY,
  at          timestamptz NOT NULL DEFAULT now(),
  session_id  text NOT NULL,
  query       text NOT NULL,
  filters     jsonb,
  hit_count   int NOT NULL,
  clicked_url text,
  clicked_pos int
);

-- Zero-result queries this week
SELECT lower(query) q, count(*) n FROM search_log
WHERE at > now() - interval '7 days' AND hit_count = 0
GROUP BY 1 ORDER BY n DESC LIMIT 50;

-- Queries with results but no clicks
SELECT lower(query) q, count(*) searches,
       count(*) FILTER (WHERE clicked_url IS NOT NULL) clicks
FROM search_log WHERE at > now() - interval '7 days' AND hit_count > 0
GROUP BY 1 HAVING count(*) >= 5
ORDER BY clicks::float / count(*) ASC, searches DESC LIMIT 50;
```

Don't log personal data typed into the box (emails, order numbers) without a retention policy.
To measure whether a ranking change helped, see the relevance evaluation section of the
search-engine-migration skill (`references/parity-harness.md`).
