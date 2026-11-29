import time


async def test_error_injection_returns_500(inv):
    await inv.post("/admin/fault", json={"latency_ms": 0, "error_rate": 1.0})
    assert (await inv.get("/stock")).status_code == 500
    assert (await inv.get("/healthz")).status_code == 200  # health/admin are never faulted


async def test_latency_injection_slows_requests(inv):
    await inv.post("/admin/fault", json={"latency_ms": 200, "error_rate": 0})
    t = time.perf_counter()
    await inv.get("/stock")
    assert time.perf_counter() - t >= 0.2


async def test_reset_restores_normal(inv):
    await inv.post("/admin/fault", json={"latency_ms": 0, "error_rate": 1.0})
    await inv.post("/admin/fault", json={"latency_ms": 0, "error_rate": 0})
    assert (await inv.get("/stock")).status_code == 200


async def test_fault_validation(inv):
    assert (await inv.post("/admin/fault", json={"latency_ms": -5})).status_code == 422
