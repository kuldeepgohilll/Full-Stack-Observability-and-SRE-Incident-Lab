# Chaos Experiments

Run each as a game-day: **write the hypothesis first**, change one thing, observe only through the dashboards, then write down what you saw.

| # | Experiment | File / command | Hypothesis (edit it!) | Look for |
|---|---|---|---|---|
| 1 | Kill inventory pods every 60 s | `make chaos-kill` | 2 replicas + readiness probes keep checkout under budget | error bursts at each kill; time to recover; which alert (if any) fires |
| 2 | +400 ms network delay on inventory (5 min) | `make chaos-latency` | p95 > 300 ms within 1–2 min; latency fast-burn pages within ~3–5 min | p95-by-service: inventory & everything above it; trace waterfall gap |
| 3 | orders pods unavailable (2 min) | `make chaos-orders` | gateway 502s, availability fast-burn pages | all checkouts fail; inventory traffic drops to ~0 (a *negative* signal) |
| 4 | CPU stress on one orders pod (stretch) | `kubectl apply -f deploy/chaos/04-cpu-stress-orders.yaml` | partial degradation: tail latency only | p99 vs p50 divergence; one pod vs the other |

Docker-only equivalents: `make fault-latency` (≈ exp. 2), `make fault-errors` (30 % errors).

## Observation sheet (copy per experiment)
```
Experiment:                    Start (UTC):            End (UTC):
Hypothesis:
First signal noticed (what / where / when):
Alerts: name | pending at | firing at | delivered at (alert-sink)
Detection time (fault start -> first alert):
Which dashboard panel pointed at the culprit?   Which trace/log confirmed it?
Budget consumed (% of 30-day budget):
Surprises / what the hypothesis got wrong:
```
Budget consumed ≈ `(error_ratio_during × minutes_during) / (0.001 × 43200 min)`.

## Safety
Chaos Mesh only touches pods labelled `app in (inventory, orders)` in namespace `shop`. Never point it at a shared cluster without approval; `make chaos-stop` removes all experiments.
