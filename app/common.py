"""Shared OpenTelemetry setup, RED metrics middleware and fault injection.

Every service calls create_app("<name>") which gives it:
  * traces  -> OTLP/HTTP -> OpenTelemetry Collector -> Tempo
  * metrics -> OTLP/HTTP -> OpenTelemetry Collector -> Prometheus (scrape :8889)
  * logs    -> OTLP/HTTP -> OpenTelemetry Collector -> Loki (every line carries trace_id)
  * /healthz and /admin/fault (runtime fault injection for local drills)
Set OTEL_ENABLED=false to run without any telemetry export (unit tests, quick local runs).
"""
import asyncio
import logging
import os
import random
import sys
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from opentelemetry import metrics, trace

OTEL_ENABLED = os.getenv("OTEL_ENABLED", "true").lower() == "true"
# 0.3 s is the latency SLO threshold, so it MUST be an explicit bucket boundary.
BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0]
KNOWN_NOISE = ("/healthz", "/admin")

log = logging.getLogger("shop")


class FaultConfig(BaseModel):
    latency_ms: int = Field(0, ge=0, le=10000)
    error_rate: float = Field(0.0, ge=0.0, le=1.0)


class FaultInjected(Exception):
    pass


FAULT = FaultConfig(
    latency_ms=int(os.getenv("FAULT_LATENCY_MS", "0")),
    error_rate=float(os.getenv("FAULT_ERROR_RATE", "0")),
)


def trace_id() -> str:
    ctx = trace.get_current_span().get_span_context()
    return format(ctx.trace_id, "032x") if ctx.is_valid else "-"


def slog(level: int, msg: str, **kv) -> None:
    """Structured-ish log line. trace_id=... lets Grafana jump from a log line to its trace."""
    extra = " ".join(f"{k}={v}" for k, v in kv.items())
    log.log(level, f"{msg} {extra} trace_id={trace_id()}".replace("  ", " "))


def _setup_telemetry(service: str) -> None:
    log.setLevel(logging.INFO)
    log.propagate = False
    if not log.handlers:
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(logging.Formatter(f"%(asctime)s %(levelname)s {service} %(message)s"))
        log.addHandler(console)
    if not OTEL_ENABLED:
        return

    from opentelemetry._logs import set_logger_provider
    from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
    from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
    from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    from opentelemetry.sdk.metrics.view import ExplicitBucketHistogramAggregation, View
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    # Endpoint comes from OTEL_EXPORTER_OTLP_ENDPOINT (e.g. http://otel-collector:4318)
    resource = Resource.create({
        "service.name": service,
        "service.namespace": "shop",
        "deployment.environment": os.getenv("ENV", "demo"),
    })
    tp = TracerProvider(resource=resource)
    tp.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tp)

    reader = PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=5000)
    mp = MeterProvider(
        resource=resource,
        metric_readers=[reader],
        views=[View(instrument_name="app.request.duration",
                    aggregation=ExplicitBucketHistogramAggregation(BUCKETS))],
    )
    metrics.set_meter_provider(mp)

    lp = LoggerProvider(resource=resource)
    lp.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(lp)
    log.addHandler(LoggingHandler(level=logging.INFO, logger_provider=lp))

    HTTPXClientInstrumentor().instrument()  # propagates W3C traceparent to downstream calls


def create_app(service: str) -> FastAPI:
    _setup_telemetry(service)
    app = FastAPI(title=f"shop-{service}")
    meter = metrics.get_meter(service)
    requests_total = meter.create_counter("app.requests", unit="1", description="HTTP requests handled")
    duration = meter.create_histogram("app.request.duration", unit="s", description="HTTP request latency")

    @app.middleware("http")
    async def observe(request: Request, call_next):
        path = request.url.path
        start = time.perf_counter()
        status = 500
        try:
            if not path.startswith(KNOWN_NOISE):
                if FAULT.latency_ms:
                    await asyncio.sleep(FAULT.latency_ms / 1000)
                if FAULT.error_rate and random.random() < FAULT.error_rate:
                    raise FaultInjected("injected failure")
            response = await call_next(request)
            status = response.status_code
            return response
        except Exception as exc:  # noqa: BLE001 - last line of defence, turn into a 500 + log
            slog(logging.ERROR, "request failed", path=path, error=type(exc).__name__)
            return JSONResponse({"error": "internal error"}, status_code=500)
        finally:
            if not path.startswith(KNOWN_NOISE):
                elapsed = time.perf_counter() - start
                known = {getattr(r, "path", None) for r in app.routes}
                attrs = {"service": service, "route": path if path in known else "other",
                         "method": request.method, "status_code": str(status)}
                requests_total.add(1, attrs)
                duration.record(elapsed, attrs)
                level = logging.ERROR if status >= 500 else logging.INFO
                slog(level, "request", method=request.method, path=path, status=status,
                     duration_ms=round(elapsed * 1000, 1))

    @app.get("/healthz")
    async def healthz():
        return {"status": "ok", "service": service}

    @app.get("/admin/fault")
    async def get_fault():
        return FAULT

    @app.post("/admin/fault")
    async def set_fault(cfg: FaultConfig):
        FAULT.latency_ms, FAULT.error_rate = cfg.latency_ms, cfg.error_rate
        slog(logging.WARNING, "fault config changed", latency_ms=cfg.latency_ms, error_rate=cfg.error_rate)
        return FAULT

    if OTEL_ENABLED:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        FastAPIInstrumentor.instrument_app(app, excluded_urls="healthz,admin")
    return app
