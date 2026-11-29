# SRE Observability & Incident Lab

A multi-service demo app, fully instrumented with **OpenTelemetry**, observed with **Prometheus + Loki + Tempo + Grafana**,
guarded by **SLOs, error-budget dashboards and Alertmanager alerts**, then deliberately broken with **Chaos Mesh** so
we can practise what on-call engineers do: detect, diagnose, mitigate, and write a **blameless postmortem**.

![architecture](docs/architecture.png)

| Milestone | Where it lives |
|---|---|
| 1. Multi-service demo app | `app/` (gateway → orders → inventory), `Dockerfile`, `docker-compose.yml`, `deploy/kubernetes/app.yaml` |
| 2. OpenTelemetry metrics, logs, traces | `app/common.py`, `deploy/config/otel/collector.yaml` |
| 3. Prometheus / Loki / Tempo / Grafana | `deploy/config/{prometheus,loki,tempo,grafana}`, dashboards in `deploy/config/grafana/dashboards` |
| 4. SLIs, SLOs, error-budget dashboards | `deploy/config/prometheus/rules/slo.rules.yml`, [docs/SLO.md](docs/SLO.md), dashboard *Checkout SLO & Error Budget* |
| 5. Alertmanager → Slack / email | `deploy/config/prometheus/rules/alerts.rules.yml`, `deploy/config/alertmanager/` |
| 6. Chaos Mesh failure injection | `deploy/chaos/`, [docs/CHAOS.md](docs/CHAOS.md) |
| 7. Blameless postmortem | [docs/postmortem/](docs/postmortem/) |

## Quick start (laptop, ~3 minutes) — Docker Compose

Prereqs: Docker + Docker Compose v2.

```bash
make up                     # builds the app image, starts app + full stack + 10 rps of synthetic traffic
open http://localhost:3000  # Grafana (anonymous admin, demo only) -> folder "SRE Lab"
```

| URL | What |
|---|---|
| http://localhost:3000 | Grafana: *Service Overview (RED + logs + traces)*, *Checkout SLO & Error Budget* |
| http://localhost:9090 | Prometheus (Alerts tab shows rule state) |
| http://localhost:9093 | Alertmanager |
| http://localhost:5001 | alert-sink: lists alerts Alertmanager delivered (stand-in for Slack/email) |
| http://localhost:8080/api/products | the app (gateway); `POST /api/checkout {"sku":"sku-book","qty":1}` |

### Run the incident drill (compose)
```bash
make drill        # 2 min baseline -> +400 ms latency in inventory for 7 min -> 3 min recovery. Logs UTC timeline.
# or by hand:
make fault-latency   # ... watch Grafana / Alerts ... then
make fault-reset
```
Then follow [docs/RUNBOOK.md](docs/RUNBOOK.md) to diagnose, and fill in [docs/postmortem/](docs/postmortem/).

## Chaos Mesh on Kubernetes (kind)

Prereqs: Docker, [kind](https://kind.sigs.k8s.io), kubectl, helm.
```bash
make k8s-up          # kind cluster + image + stack (kubectl apply -k deploy/) + Chaos Mesh (helm)
make chaos-latency   # NetworkChaos: +400 ms on inventory for 5 min
make chaos-kill      # PodChaos schedule: kill all inventory pods every 60 s
make chaos-orders    # PodChaos pod-failure on orders for 2 min
make chaos-stop      # remove experiments
kubectl -n shop logs deploy/alert-sink -f      # alerts as they are delivered
```
Same Grafana/Prometheus/Alertmanager URLs as above (kind maps the ports to localhost).

### Slack / email notifications
1. Create a Slack *Incoming Webhook* (and/or an SMTP app password).
2. `cp deploy/config/alertmanager/alertmanager.slack-email.example.yml deploy/config/alertmanager/alertmanager.yml`, edit the placeholders (**never commit real secrets** – use the `.env`/Secret approach in the runbook for shared repos).
3. `docker compose restart alertmanager` (or `kubectl apply -k deploy/ && kubectl -n shop rollout restart deploy/alertmanager`).

## Tests & validation (no Docker needed)
```bash
pip install -r requirements-dev.txt
make test       # 14 pytest tests: services, fault injection, end-to-end gateway→orders→inventory
make validate   # + promtool rule check and 4 alert unit tests, amtool config check (if installed)
```
Results and measured numbers: [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md).

## Repo layout
```
app/            FastAPI services + shared OTel/fault-injection module (common.py)
alert_sink/     tiny webhook receiver (demo Slack/email substitute)
loadgen/        open-loop load generator that prints SLI numbers
deploy/
  config/       ALL stack config, shared by compose and Kubernetes (single source of truth)
  kubernetes/   manifests (+ kind config);  kustomization.yaml builds ConfigMaps from config/
  chaos/        Chaos Mesh experiments
tests/          pytest suite
tools/          gen_dashboards.py (dashboards-as-code)
docs/           architecture, API, SLOs, runbook, chaos plan, postmortem, presentation, reflections
```
## Project Screenshots

### Grafana Dashboard
![Grafana Dashboard](SRE/grafana-dashboard.png)

### Prometheus Targets
![Prometheus Targets](SRE/prometheus-targets.png)

### Kubernetes Pods
![Kubernetes Pods](SRE/kubernetes-pods.png)

### Alertmanager
![Alertmanager](SRE/alertmanager.png)
## Design decisions (short)
* **One OTel Collector** between apps and backends: apps only know OTLP; swapping a backend is a collector-config change.
* **Custom RED metrics** (`app_requests_total`, `app_request_duration_seconds`) with an explicit **0.3 s bucket**, so the latency SLI is exact, not interpolated.
* **Logs carry `trace_id`** → Grafana jumps log line → trace (Loki derived field) and span → logs (Tempo `tracesToLogs`).
* **Multi-window multi-burn-rate alerts** (Google SRE Workbook) rather than raw thresholds: page on fast burn, ticket on slow burn.
* **In-app fault endpoint** (`/admin/fault`) so the drill also works on plain Docker; **Chaos Mesh** is the realistic version on Kubernetes.
* Business errors (404/409) are *not* counted against the error budget; only 5xx are.

## Known limitations / next steps
* Demo credentials/anonymous Grafana admin and in-memory storage: **lab only**.
* No kube-state-metrics, so pod restarts are seen indirectly (via request errors) – adding it is a good stretch goal.
* Tail-based sampling, exemplars (metric → trace links) and Tempo service-graph metrics are not enabled yet.
* Use Loghub / NAB datasets for tuning alert thresholds against realistic noise (see docs/SLO.md).
