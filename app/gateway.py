"""gateway: public entry point. /api/checkout is the SLO-critical user journey."""
import logging
import os

import httpx
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.common import create_app, slog

app = create_app("gateway")
ORDERS_URL = os.getenv("ORDERS_URL", "http://orders:8000")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory:8000")
client = httpx.AsyncClient(timeout=float(os.getenv("UPSTREAM_TIMEOUT", "2.0")))


class Checkout(BaseModel):
    sku: str = "sku-book"
    qty: int = Field(1, ge=1, le=10)


@app.get("/api/products")
async def products():
    try:
        r = await client.get(f"{INVENTORY_URL}/stock")
        r.raise_for_status()
    except httpx.HTTPError as exc:
        slog(logging.ERROR, "products upstream failed", error=type(exc).__name__)
        return JSONResponse({"error": "upstream failure"}, status_code=502)
    return {"products": list(r.json().keys())}


@app.post("/api/checkout")
async def checkout(body: Checkout):
    try:
        r = await client.post(f"{ORDERS_URL}/orders", json=body.model_dump())
    except httpx.HTTPError as exc:
        slog(logging.ERROR, "checkout upstream failed", error=type(exc).__name__)
        return JSONResponse({"error": "upstream failure"}, status_code=502)
    if r.status_code >= 500:
        slog(logging.ERROR, "checkout upstream 5xx", upstream_status=r.status_code)
        return JSONResponse({"error": "upstream failure"}, status_code=502)
    return JSONResponse(r.json(), status_code=200 if r.status_code == 201 else r.status_code)
