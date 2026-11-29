# 10-Minute Final Presentation — outline, timing & speaker notes

Target 8 slides, ~75 s each, live demo inside slides 4–6 (or play the recording). Put **real numbers and screenshots** from your own drill where marked ★.

| # | Min | Slide | Say / show |
|---|---|---|---|
| 1 | 0:00–1:00 | **Problem** | "Outages are inevitable; slow diagnosis is not." On-call needs to answer: Is it broken? Where? Why? How badly? Show the 3 questions that drive the design. |
| 2 | 1:00–2:15 | **Design** | `docs/architecture.png`. Three services, one OTel Collector, Tempo/Loki/Prometheus → Grafana, Alertmanager, Chaos Mesh. Why a single collector; why trace_id in logs. |
| 3 | 2:15–3:30 | **SLOs & error budget** | Checkout journey; 99.9 % available, 99.9 % < 300 ms; 43 min budget. Burn-rate alerting (14.4× 1h/5m page, 6× 6h/30m ticket) – one sentence on why not simple thresholds. |
| 4 | 3:30–4:30 | **Demo 1: healthy system** | ★ Grafana RED + SLO dashboard, a trace waterfall, a log line → trace jump. |
| 5 | 4:30–6:45 | **Demo 2: incident** | ★ Inject +400 ms on inventory. Narrate like on-call: alert → SLO dashboard (latency burns, errors don't) → p95-by-service → trace → log → mitigate → recovery. Show alert in Slack/alert-sink with timestamps. |
| 6 | 6:45–7:45 | **Results** | ★ Table: detection time, mitigation time, budget consumed; test results (14 pytest, 4 promtool scenarios, load numbers p95 61 ms baseline vs 463 ms faulted). |
| 7 | 7:45–9:00 | **Challenges & what we learned** | Pick 2–3 real ones (e.g. histogram bucket must include 0.3 s; honor_labels; Loki OTLP structured metadata; alert `for:` tuning/noise; first alert delay vs windows). Postmortem headline + top 2 action items. |
| 8 | 9:00–10:00 | **Next steps** | kube-state-metrics, exemplars, per-hop timeouts/retries, tail sampling, alert tuning on Loghub/NAB replay, SLO-as-code (Sloth/Pyrra), CI chaos. Questions. |

### Demo safety net
Record the full drill (`make drill`, screen-record Grafana + alert-sink) before presenting. If the live stack misbehaves, play the recording at 2× and narrate.

### Roles (suggested — update with the real split; each intern should own ≥ 1 milestone)
App & instrumentation • Pipeline (collector/Prometheus/Loki/Tempo) • Dashboards & SLOs • Alerting & chaos • Postmortem & docs/presentation.

### Rehearsal checklist
- [ ] Timed run ≤ 10:00 • [ ] Every ★ filled with real data • [ ] Tabs pre-opened (Grafana ×2, Prometheus alerts, alert-sink, Tempo trace) • [ ] Fault & reset commands in a terminal • [ ] Recording ready
