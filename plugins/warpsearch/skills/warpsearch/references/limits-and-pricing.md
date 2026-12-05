# Limits and pricing

Check the live values before you quote numbers to a user: https://warpsearch.io/pricing and
https://warpsearch.io/docs/limits-and-errors. Your own plan's limits come from
`GET /v1/auth/me` and `GET /v1/usage`. The MCP server's instructions also list them.

## Plan limits (as of 2026-12)

| | Free | Pay as you go |
|---|---|---|
| Collections | 1 | up to 20 |
| Storage | 1 GB | metered |
| Written data | 1 GB / month | metered |
| Queries | 10,000 / month, 5/s, 2 concurrent | 100/s (burst 200), 32 concurrent |
| Hits per response | 20 | 1,000 |
| Deepest result (`offset + limit`) | 1,000 | 100,000 |
| Facets | 5 × 20 buckets | 50, up to 10,000 buckets |
| Query timeout | 2 s | 30 s |
| Response size | 256 KiB | 16 MiB |
| Always warm, SLA | no | yes, 99.9% |

A free collection that isn't used for 30 days is deleted (its schema is kept).

Fixed limits: field names up to 127 bytes; indexed terms up to 255 bytes; vectors up to 8,192
dimensions; `num_candidates` up to 10,000; fuzzy edit distance up to 2; bulk requests up to
10 MiB. Document writes and deletes are exempt from the per-second query rate limit.

## How billing works

The model is data-based, with no compute meter. An idle collection is unloaded after 15 minutes,
and from then on only its storage is billed.

| Meter | Rate (USD) |
|---|---|
| Stored data | $0.08/GB-month for the first TB, lower above |
| Active data (loaded collections) | $1.00/GB-month, billed hourly while loaded |
| Always warm (no cold starts) | $1.10/GB-month, $2.20 with HA |
| Written data | $1.00/GB for the first TB a month, lower above. Each write request bills at least 32 KB |
| Data queried (search and knowledge classes) | $0.40/PB, at least 5 GB per query (≈ $2 per million small queries) |
| Returned data | $0.12/GB, the first 10 GB a month included on paid plans |

Pay as you go costs $10 a month and includes $10 of usage. Overage caps can be set.

## Cost tips

- Batch writes: 1,000–2,500 documents per request. Tiny requests each bill the 32 KB minimum.
- Return only the fields you display (`fields`), because returned data is metered.
- Let collections that see little traffic go idle and accept a cold start, or pay for Always warm
  on latency-critical ones.

## Not available yet

Built-in embeddings, hosted rerankers, sparse vectors (SPLADE), relevance experiments,
recommendations and opening and closing collections at runtime. The Shopify and BigCommerce
connectors are coming soon. The console's Integrations page is in beta.
