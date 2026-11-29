# Test Results

Environment: Python 3.12, local processes (3 uvicorn workers, one per service), no containers, OTel export **off** for the load runs
(so numbers isolate application behaviour from the telemetry stack). Date: 2026-11-26.

## A. Automated checks (all passing)
| Check | Command | Result |
|---|---|---|
| Unit + fault-injection + end-to-end (gateway→orders→inventory) | `pytest -q` | **14 passed** |
| Prometheus recording + alert rules syntax | `promtool check rules` | 17 rules, SUCCESS |
| Alert behaviour on synthetic series (healthy / availability burn / latency burn / no-traffic) | `promtool test rules` | **4/4 scenarios SUCCESS** |
| Alertmanager config (default + Slack/email example) | `amtool check-config` | valid |
| OTel Collector pipeline config | `otelcol-contrib validate` (v0.111.0) | valid |
| Telemetry export (traces, metrics, logs) from all 3 services, `trace_id` in log lines | local fake OTLP receiver | received `/v1/traces`, `/v1/metrics`, `/v1/logs` |
| docker-compose / Kubernetes YAML | parsed with PyYAML | valid |

## B. Measured load results (20 rps open loop, 500 requests each, 80 % checkout / 20 % products)
| Scenario | Availability | p50 | p95 | p99 | % requests ≤ 300 ms |
|---|---|---|---|---|---|
| 1. Baseline | 100 % | 45.2 ms | 60.5 ms | 67.8 ms | 100 % |
| 2. Inventory +400 ms latency | 100 % | 445.6 ms | 462.8 ms | 476.8 ms | **0 %** |
| 3. Inventory 30 % errors | **70.8 %** (error ratio 29.2 %) | 38.1 ms | 59.6 ms | 64.9 ms | 100 % |
| 4. Fault removed (recovery) | 100 % | 45.5 ms | 61.0 ms | 68.8 ms | 100 % |

Raw JSON: `docs/results/*.json`. Reading: baseline comfortably meets both SLOs (p99 ≈ 68 ms ≪ 300 ms). Scenario 2 is a pure latency SLO breach with zero errors – exactly the case availability dashboards miss.
Scenario 3 is the reverse. Scenario 4 shows clean recovery once the fault is removed. At 20 rps, scenario 3 would consume the monthly availability budget (0.1 %) in about
`0.001 / 0.292 ≈ 0.34 %` of the month (~2.5 h) – see the burn-rate maths in SLO.md.

## C. Stack-level drill results — **to be completed by the team after running `make drill` / Chaos Mesh**
(These need the running stack, so they cannot be pre-filled; fill with real numbers and screenshots in `docs/results/`.)

| Experiment | Fault start (UTC) | First alert pending | Page firing | Delivered (alert-sink/Slack) | Detection time | Budget consumed |
|---|---|---|---|---|---|---|
| Latency +400 ms | | | | | | |
| Pod kill inventory | | | | | | |
| orders pod-failure | | | | | | |

Screenshots to attach: (1) RED overview during fault, (2) SLO dashboard with burn-rate > 14.4, (3) a Tempo waterfall showing the slow span, (4) Loki log line linked to that trace, (5) alert delivered.
