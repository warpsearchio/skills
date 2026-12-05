# Cutover and rollback checklist

## Before shadow traffic
- [ ] Dual writes are live, with a lag metric and an error alert for each engine.
- [ ] The backfill finished; total and per-filter counts match within 0.1%.
- [ ] The parity report meets the gates, and the worst 50 queries have been explained.
- [ ] The target's client timeouts, retries and circuit breaker are configured. A slow target must
      never slow down live requests.
- [ ] The target's capacity has been tested at 2× peak QPS with realistic filters.

## Shadow
- [ ] Mirror reads asynchronously (fire-and-forget) on a sample of 1–10%.
- [ ] Log the same metrics as the offline replay. Compare daily.
- [ ] Watch for queries that error only on the target: they mean features the inventory missed.

## Cutover
- [ ] A feature flag routes reads by percentage, tenant or surface.
- [ ] Ramp: 1% → 10% → 50% → 100%, holding each step for at least one daily traffic cycle.
- [ ] Watch: zero-result rate, first-page click-through rate, searches per session (a rise means
      users are reformulating), p95/p99 latency, error rate.
- [ ] Autocomplete and other latency-critical surfaces switch last.

## Rollback
- [ ] One action: flip the flag. No data movement.
- [ ] Dual writes continue until the decommission date, so the old engine stays current.
- [ ] Write down the triggers in advance, for example "zero-result rate +20% over 1h" or "p95 > 2×
      baseline over 15 min".

## Decommission
- [ ] At least 2–4 weeks at 100% with no rollback.
- [ ] Take a final snapshot or export of the old engine, then stop the dual writes, then shut it down.
- [ ] Remove the flag and the old client code.
