"""Generate the Grafana dashboards as JSON.  python tools/gen_dashboards.py"""
import json, pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "deploy/config/grafana/dashboards"
PROM, LOKI, TEMPO = {"type": "prometheus", "uid": "prometheus"}, {"type": "loki", "uid": "loki"}, {"type": "tempo", "uid": "tempo"}
_id = 0

def _p(kind, title, x, y, w, h, targets, ds=PROM, unit=None, desc="", opts=None, thresholds=None, **extra):
    global _id; _id += 1
    fc = {"defaults": {"unit": unit} if unit else {}, "overrides": []}
    if thresholds:
        fc["defaults"]["thresholds"] = {"mode": "absolute", "steps": thresholds}
        fc["defaults"]["color"] = {"mode": "thresholds"}
    p = {"id": _id, "type": kind, "title": title, "description": desc, "datasource": ds,
         "gridPos": {"x": x, "y": y, "w": w, "h": h}, "fieldConfig": fc, "options": opts or {},
         "targets": [dict(t, datasource=ds, refId=chr(65 + i)) for i, t in enumerate(targets)]}
    for k in ("min", "max", "decimals", "custom"):   # these belong inside fieldConfig.defaults
        if k in extra: fc["defaults"][k] = extra.pop(k)
    p.update(extra); return p

def ts(title, x, y, w, h, exprs, unit=None, desc="", **kw):
    return _p("timeseries", title, x, y, w, h, [{"expr": e, "legendFormat": l} for e, l in exprs], unit=unit, desc=desc, **kw)

def stat(title, x, y, w, h, expr, unit=None, thresholds=None, desc="", kind="stat", **kw):
    return _p(kind, title, x, y, w, h, [{"expr": expr, "instant": True}], unit=unit, thresholds=thresholds, desc=desc, **kw)

def dash(uid, title, panels, desc):
    return {"uid": uid, "title": title, "description": desc, "tags": ["sre-lab"], "schemaVersion": 39, "version": 1,
            "editable": True, "refresh": "10s", "time": {"from": "now-30m", "to": "now"}, "panels": panels,
            "templating": {"list": []}, "annotations": {"list": []}}

C = 'service="gateway",route="/api/checkout"'
RED, GRN, YEL = "red", "green", "yellow"

# ---------------------------------------------------------------- 1. RED overview
red = [
 ts("Request rate by service", 0, 0, 8, 8, [('sum by (service) (rate(app_requests_total[1m]))', "{{service}}")], "reqps"),
 ts("5xx error ratio by service", 8, 0, 8, 8, [('sum by (service) (rate(app_requests_total{status_code=~"5.."}[1m])) / sum by (service) (rate(app_requests_total[1m]))', "{{service}}")], "percentunit"),
 ts("p95 latency by service", 16, 0, 8, 8, [('histogram_quantile(0.95, sum by (le, service) (rate(app_request_duration_seconds_bucket[1m])))', "{{service}}")], "s",
    desc="Compare services: the one that jumps FIRST is usually the culprit; the others just inherit its latency."),
 ts("Latency percentiles - gateway checkout", 0, 8, 12, 8,
    [(f'histogram_quantile({q}, sum by (le) (rate(app_request_duration_seconds_bucket{{{C}}}[1m])))', f"p{int(q*100)}") for q in (0.5, 0.95, 0.99)], "s"),
 ts("Requests by status code (all services)", 12, 8, 12, 8, [('sum by (service, status_code) (rate(app_requests_total[1m]))', "{{service}} {{status_code}}")], "reqps"),
 _p("logs", "Logs (all services) - click a line, then 'Open trace'", 0, 16, 24, 10, [{"expr": '{service_name=~".+"} | detected_level != "debug"', "queryType": "range"}], ds=LOKI,
    opts={"showTime": True, "wrapLogMessage": True, "enableLogDetails": True, "sortOrder": "Descending"}),
 _p("table", "Error traces (Tempo / TraceQL)", 0, 26, 24, 9, [{"query": '{ status = error }', "queryType": "traceql", "limit": 20, "tableType": "traces"}], ds=TEMPO,
    desc="Click a trace ID to see the waterfall. Slow traces: change query to { duration > 300ms }."),
]
# ---------------------------------------------------------------- 2. SLO / error budget
BUD = "0.001"
def span_ratio(kind):
    if kind == "err":
        return f'(sum(increase(app_requests_total{{{C},status_code=~"5.."}}[$__range])) or vector(0)) / sum(increase(app_requests_total{{{C}}}[$__range]))'
    return f'1 - (sum(increase(app_request_duration_seconds_bucket{{{C},le="0.3"}}[$__range])) / sum(increase(app_request_duration_seconds_count{{{C}}}[$__range])))'
budget_th = [{"color": RED, "value": None}, {"color": YEL, "value": 0.25}, {"color": GRN, "value": 0.5}]
slo = [
 stat("Availability SLI (selected range)", 0, 0, 4, 5, f'1 - {span_ratio("err")}', "percentunit",
      [{"color": RED, "value": None}, {"color": GRN, "value": 0.999}], "SLO target 99.9 %", decimals=3),
 stat("Latency SLI: % under 300 ms", 4, 0, 4, 5, f'1 - {span_ratio("slow")}', "percentunit",
      [{"color": RED, "value": None}, {"color": GRN, "value": 0.999}], "SLO target 99.9 %", decimals=3),
 stat("Availability error budget remaining", 8, 0, 4, 5, f'1 - ({span_ratio("err")}) / {BUD}', "percentunit", budget_th,
      "100 % = no failures. 0 % or below = SLO breached for the selected window (set the time range to your SLO window, e.g. 30d).", kind="gauge", min=-1, max=1),
 stat("Latency error budget remaining", 12, 0, 4, 5, f'1 - ({span_ratio("slow")}) / {BUD}', "percentunit", budget_th, kind="gauge", min=-1, max=1),
 stat("Checkout traffic", 16, 0, 4, 5, 'sli:checkout_requests:rate5m', "reqps"),
 stat("Firing alerts", 20, 0, 4, 5, 'count(ALERTS{alertstate="firing"}) or vector(0)', None, [{"color": GRN, "value": None}, {"color": RED, "value": 1}]),
 ts("Availability burn rate (1.0 = spending budget exactly on schedule)", 0, 5, 12, 9,
    [(f'sli:checkout_error_ratio:rate{w}/{BUD}', w) for w in ("5m", "1h", "6h")], None,
    "Page when 1h AND 5m exceed 14.4. Ticket when 6h AND 30m exceed 6.", custom={"thresholdsStyle": {"mode": "line"}},
    thresholds=[{"color": GRN, "value": None}, {"color": RED, "value": 14.4}]),
 ts("Latency burn rate (share of requests > 300 ms / budget)", 12, 5, 12, 9,
    [(f'sli:checkout_slow_ratio:rate{w}/{BUD}', w) for w in ("5m", "1h", "6h")], None,
    thresholds=[{"color": GRN, "value": None}, {"color": RED, "value": 14.4}]),
 ts("Checkout p95 vs 300 ms SLO threshold", 0, 14, 12, 8,
    [('sli:checkout_latency_p95:rate5m', "p95"), ('vector(0.3)', "SLO threshold")], "s"),
 ts("Checkout error ratio vs 0.1 % budget", 12, 14, 12, 8,
    [('sli:checkout_error_ratio:rate5m', "error ratio"), (f'vector({BUD})', "budget")], "percentunit"),
 _p("table", "Active alerts", 0, 22, 24, 7, [{"expr": 'ALERTS{alertstate="firing"}', "instant": True, "format": "table"}], desc="From Prometheus; routing/notification state lives in Alertmanager (:9093)."),
]
OUT.mkdir(parents=True, exist_ok=True)
for name, d in {"service-overview.json": dash("red-overview", "Service Overview (RED + logs + traces)", red, "Rate, Errors, Duration per service with log and trace drill-down."),
                "slo-error-budget.json": dash("slo-budget", "Checkout SLO & Error Budget", slo, "99.9 % availability, 99.9 % < 300 ms; budget remaining and burn rates.")}.items():
    (OUT / name).write_text(json.dumps(d, indent=2)); print("wrote", name)
