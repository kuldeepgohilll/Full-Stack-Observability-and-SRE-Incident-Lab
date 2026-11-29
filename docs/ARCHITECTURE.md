# Architecture & API Documentation

![architecture](architecture.png)  ([SVG](architecture.svg))

## Data flow
```mermaid
flowchart LR
  LG[loadgen] --> GW[gateway] --> OR[orders] --> INV[inventory]
  GW & OR & INV -- "OTLP/HTTP :4318 (traces, metrics, logs)" --> COL[OTel Collector]
  COL -- "OTLP gRPC" --> T[(Tempo)]
  COL -- "OTLP/HTTP /otlp" --> L[(Loki)]
  COL -- ":8889 /metrics" --> P[(Prometheus)]
  P -- "alerts" --> AM[Alertmanager] --> S[Slack / Email / alert-sink]
  T & L & P --> G[Grafana]
  CH[Chaos Mesh] -. "pod-kill / delay / stress" .-> INV & OR
```

## Telemetry contract
| Signal | Produced by | Path | Key names |
|---|---|---|---|
| Traces | FastAPI + httpx auto-instrumentation, custom spans (`db.*`) | OTLP → Collector → Tempo | `service.name`, W3C `traceparent` across hops |
| Metrics | custom OTel instruments in `app/common.py` middleware | OTLP → Collector → `:8889` → Prometheus | `app_requests_total{service,route,method,status_code}`, `app_request_duration_seconds_{bucket,sum,count}` (buckets incl. 0.3 s) |
| Logs | Python `logging` → OTel `LoggingHandler` | OTLP → Collector → Loki | label `service_name`; each line ends `trace_id=<32 hex>` |

Recording rules (`sli:*`) turn raw series into SLI ratios over 5m/30m/1h/6h windows.

## Service APIs
All services: `GET /healthz` → `{"status":"ok"}`; `GET|POST /admin/fault` (see below). Internal port 8000 (compose exposes gateway on 8080, inventory on 8083).

### gateway (public)
| Method & path | Body | Responses |
|---|---|---|
| `GET /api/products` | – | 200 `{"products":[...]}`; 502 upstream failure |
| `POST /api/checkout` | `{"sku":"sku-book","qty":1}` (qty 1–10) | 200 `{"order_id","sku","qty"}`; 404 unknown sku; 409 out of stock; 422 bad input; **502** upstream failure |

### orders (internal)
`POST /orders` `{sku, qty}` → 201 `{order_id,...}`; 404/409 passed through from inventory; **503** if inventory unreachable/5xx.

### inventory (internal)
`GET /stock` → 200 `{sku: count}`; `POST /reserve` `{sku, qty}` → 200 `{sku, reserved}`; 404 unknown sku; 409 insufficient stock. Stock auto-replenishes below 50.

### Fault injection (all services)
`POST /admin/fault` `{"latency_ms": 0-10000, "error_rate": 0.0-1.0}` – applied to every non-health/admin request of that service.
`GET /admin/fault` returns the current setting. Env defaults: `FAULT_LATENCY_MS`, `FAULT_ERROR_RATE`.
(No authentication: lab only. In production this endpoint must not exist.)

## Configuration (environment)
| Var | Default | Meaning |
|---|---|---|
| `SERVICE` | gateway | which module the container runs |
| `OTEL_ENABLED` | true | `false` disables all export (tests/local) |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | – | e.g. `http://otel-collector:4318` |
| `ORDERS_URL`, `INVENTORY_URL` | `http://orders:8000`, `http://inventory:8000` | downstream URLs |
| `UPSTREAM_TIMEOUT` | 2.0 | seconds before a downstream call is abandoned |

## Kubernetes mapping
`deploy/kustomization.yaml` creates ConfigMaps from `deploy/config/*` (same files compose mounts) and applies Deployments/Services in namespace `shop`.
Gateway/orders/inventory run 2 replicas with readiness/liveness probes; NodePorts expose Grafana 30300, Prometheus 30900, Alertmanager 30903, gateway 30080.
