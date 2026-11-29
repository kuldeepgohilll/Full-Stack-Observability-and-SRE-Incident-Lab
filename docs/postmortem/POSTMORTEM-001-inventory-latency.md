# Postmortem: Checkout latency SLO breach from slow inventory — DRAFT (fill in after your drill)
**Status:** DRAFT skeleton pre-filled from the drill design. Replace every `‹…›` with what *you* observed. Do not submit unedited.
**Authors:** ‹names›   **Severity:** SEV2 (simulated)   **Duration:** ‹mm:ss›   **Budget consumed:** ‹x %›

## Summary
At ‹HH:MM›Z a latency fault (+400 ms, Chaos Mesh NetworkChaos / `make fault-latency`) was applied to **inventory**. Every checkout, which calls inventory synchronously,
exceeded the 300 ms threshold while error rate stayed at 0 %. ‹Alert› paged at ‹HH:MM›Z. The fault was removed at ‹HH:MM›Z and the SLIs recovered by ‹HH:MM›Z.

## Impact
Reference measurement from our local load test (see TEST_RESULTS.md B): with the fault active **0 % of requests were ≤ 300 ms** (p95 ≈ 463 ms) and availability stayed 100 %.
In the drill: ‹N› checkout requests were slow over ‹minutes›; latency budget consumed ‹x %›.

## Timeline (UTC)
| Time | Event | Source |
|---|---|---|
| ‹ › | Fault injected | drill log |
| ‹ › | p95 (gateway checkout) crosses 300 ms | Grafana "Checkout p95 vs SLO" |
| ‹ › | `CheckoutP95LatencyHigh` firing | Prometheus Alerts |
| ‹ › | `CheckoutLatencyFastBurn` firing → page delivered | alert-sink / Slack |
| ‹ › | Responder opens SLO dashboard: latency burning, availability fine | |
| ‹ › | p95-by-service shows inventory moved first | Service Overview |
| ‹ › | Trace `‹trace_id›`: `inventory` server span ≈ 4xx ms; orders/gateway spans only wait | Tempo |
| ‹ › | Log line for that trace confirms ‹what it says› | Loki |
| ‹ › | Mitigation: ‹remove fault / roll back / scale› | |
| ‹ › | Burn rate < threshold; alerts resolved | Prometheus |

## Root cause
Trigger: injected 400 ms delay on inventory responses.
Contributing factors (assess honestly for your system): synchronous call chain with no per-hop timeout budget shorter than the SLO; no latency-based fallback/cache for stock reads;
‹your findings›.

## Detection
TTD = ‹first alert − fault start›; TTM = ‹mitigation − fault start›. Compare: would the 6 h/30 m slow-burn alert alone have caught this? Why do we also need the 1 h/5 m pair?

## What went well / poorly / lucky
‹…›

## Action items
| # | Action | Type | Owner | Priority |
|---|---|---|---|---|
| 1 | Add per-call timeout (e.g. 250 ms) + 1 retry budget in orders→inventory | mitigate | ‹ › | P1 |
| 2 | Alert on *dependency* latency (p95 inventory server spans) to localise faster | detect | ‹ › | P2 |
| 3 | Add exemplars so the p95 panel links straight to a slow trace | detect | ‹ › | P3 |
| 4 | Cache `/stock` reads in gateway (stale-while-revalidate) | prevent | ‹ › | P3 |
| 5 | Re-tune `for:` durations using ‹dataset› replay; record false-positive count | detect | ‹ › | P2 |

## Lessons learned
‹…›
