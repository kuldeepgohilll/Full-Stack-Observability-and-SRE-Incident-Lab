async def test_stock_lists_skus(inv):
    r = await inv.get("/stock")
    assert r.status_code == 200 and "sku-book" in r.json()


async def test_reserve_decrements_stock(inv):
    before = (await inv.get("/stock")).json()["sku-mug"]
    r = await inv.post("/reserve", json={"sku": "sku-mug", "qty": 2})
    assert r.status_code == 200
    assert (await inv.get("/stock")).json()["sku-mug"] == before - 2


async def test_unknown_sku_is_404(inv):
    assert (await inv.post("/reserve", json={"sku": "nope", "qty": 1})).status_code == 404


async def test_invalid_quantity_is_422(inv):
    assert (await inv.post("/reserve", json={"sku": "sku-mug", "qty": 99})).status_code == 422


async def test_healthz(inv):
    assert (await inv.get("/healthz")).json()["status"] == "ok"
