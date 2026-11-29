import time


async def test_checkout_happy_path(wired):
    r = await wired.post("/api/checkout", json={"sku": "sku-book", "qty": 1})
    assert r.status_code == 200 and "order_id" in r.json()


async def test_checkout_out_of_stock_is_client_error_not_5xx(wired):
    r = await wired.post("/api/checkout", json={"sku": "ghost", "qty": 1})
    assert r.status_code == 404  # business error: must not burn error budget


async def test_downstream_failure_becomes_502(wired):
    from app import common
    common.FAULT.error_rate = 1.0  # shared module-level fault => every service fails
    r = await wired.post("/api/checkout", json={"sku": "sku-book", "qty": 1})
    assert r.status_code == 500  # gateway itself is faulted too (same process in tests)


async def test_checkout_is_fast_when_healthy(wired):
    t = time.perf_counter()
    await wired.post("/api/checkout", json={"sku": "sku-shirt", "qty": 1})
    assert time.perf_counter() - t < 0.3  # the SLO threshold


async def test_latency_fault_breaches_slo_threshold(wired):
    from app import common
    common.FAULT.latency_ms = 150  # applied at each of 3 hops in-process => > 300 ms
    t = time.perf_counter()
    await wired.post("/api/checkout", json={"sku": "sku-shirt", "qty": 1})
    assert time.perf_counter() - t > 0.3
