# On-call Runbook

## The 5-minute triage loop (use for every alert)
1. **Scope** – *Checkout SLO & Error Budget* dashboard: which SLO burns, how fast, since when?
2. **Localise** – *Service Overview*: which service's p95 or error ratio moved **first**? Downstream services drag upstream ones, so the earliest mover is the suspect.
3. **Explain** – open a slow/error trace (Tempo) and read the waterfall: which span owns the time or carries the error?
4. **Confirm** – click the span's *Logs* link (or the `trace_id` in a log line): what did that service say?
5. **Mitigate first, fix later** – roll back / restart / remove fault / scale. Write down the time.
6. **Verify** – burn rate and p95 return under threshold; alert resolves; note the time.

Handy queries
```promql
histogram_quantile(0.95, sum by (le, service) (rate(app_request_duration_seconds_bucket[1m])))   # who is slow?
sum by (service, status_code) (rate(app_requests_total{status_code=~"5.."}[1m]))                # who is failing?
```
```logql
{service_name="inventory"} |= "ERROR"                    # errors in one service
{service_name=~".+"} |= "trace_id=<paste-id>"            # everything for one request
```
```traceql
{ duration > 300ms }          { status = error }          { resource.service.name = "inventory" && duration > 300ms }
```

## Alert playbooks
### CheckoutAvailabilityFastBurn
5xx on checkout. Compare 5xx by service: if only gateway → look at its logs ("upstream failure"); if orders → 503s mean inventory is down/erroring; if inventory → its own errors. Pod kills show as bursts that recover on their own (check restarts: `kubectl -n shop get pods`). Mitigation: restart/rollback the culprit; `make fault-reset` (compose) or `make chaos-stop` (k8s) in drills.
### CheckoutAvailabilitySlowBurn
Smaller, longer error leak (e.g. 30 % of one dependency's calls). File a ticket; find via 5xx-by-service and error traces over the last 6 h.
### CheckoutLatencyFastBurn
Over-300 ms share is high. Use p95-by-service; the service whose *own* span is long is the culprit (a network delay shows as a gap between a client span and its server span).
### CheckoutLatencySlowBurn
Creeping latency: compare p95 now vs yesterday; look for a deploy, traffic change or saturation (CPU stress).
### CheckoutP95LatencyHigh
Early warning, usually precedes the latency page by minutes. Start step 2 of the loop.
### CheckoutNoTraffic
Gateway not serving. Check pods/containers, then whether the **collector** is down (`TelemetryPipelineDown`) – absent data ≠ healthy system.
### TelemetryPipelineDown
Collector unreachable → dashboards go stale. `docker compose logs otel-collector` / `kubectl -n shop logs deploy/otel-collector`.

## Notifications
Default receivers are webhooks to `alert-sink` (`curl localhost:5001`). For Slack/email use `alertmanager.slack-email.example.yml`.
Keep secrets out of git: on Compose mount the real file from outside the repo (add it to `.gitignore`); on Kubernetes create a Secret and mount it instead of the ConfigMap.
Test routing without waiting for an incident: `amtool alert add TestPage severity=page slo=checkout-availability --alertmanager.url=http://localhost:9093`.
