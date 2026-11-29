# SLIs, SLOs and Error Budgets

**Critical user journey:** `POST /api/checkout` on the gateway.

| | SLI (good events / valid events) | SLO | Error budget |
|---|---|---|---|
| Availability | requests with status < 500 / all requests | **99.9 %** over 30 days | 0.1 % ≈ 43 min of full outage per 30 d |
| Latency | requests completing ≤ 300 ms / all requests | **99.9 %** over 30 days | 0.1 % of requests may be slower |

* 4xx (e.g. out of stock) are **not** errors for the SLI – the user got a correct answer.
* Slow-and-failed requests count against both SLOs.
* Why 99.9 %? It is the brief's example; it forces the team to reason about budget math. Adjust `0.001` in rules **and** the dashboard generator together if you change it.

## Burn-rate alerting
Burn rate = (observed error ratio) / (budget). Burn 1.0 spends the budget exactly over the window.

| Alert | Condition | `for` | Severity | Meaning |
|---|---|---|---|---|
| `Checkout{Availability,Latency}FastBurn` | burn > 14.4 over **1h AND 5m** | 1m | page | 2 % of the 30-day budget gone in one hour |
| `Checkout{Availability,Latency}SlowBurn` | burn > 6 over **6h AND 30m** | 5m | ticket | 5 % gone in six hours |
| `CheckoutP95LatencyHigh` | p95 > 300 ms (5m) | 1m | warning | early symptom alert |
| `CheckoutNoTraffic` | gateway rate = 0 | 2m | page | total outage / telemetry gap |
| `TelemetryPipelineDown` | collector target down | 1m | ticket | blind spot |

The short window (5m / 30m) makes alerts **reset quickly** after recovery; the long window prevents paging on blips.
`for:` values are short so the lab fires in minutes; production would use longer ones.

## Dashboards
* **Checkout SLO & Error Budget** – SLIs and budget-remaining gauges over the *selected time range* (set the range to your SLO window, e.g. 30 d), burn-rate time series with the 14.4 threshold, p95 vs 300 ms, firing alerts.
* **Service Overview** – RED per service, logs, error traces.

## Tuning with realistic data (optional)
Replay noisy workloads (Loghub logs, Numenta Anomaly Benchmark series, Google/Alibaba cluster traces) into the load pattern or `promtool test rules` input series to check how often each alert would have paged; record false-positive counts in the repo.
