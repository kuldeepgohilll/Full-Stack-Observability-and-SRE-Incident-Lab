"""orders: creates orders. Calls inventory to reserve stock."""
import asyncio
import logging
import os
import random
import uuid

import httpx
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from opentelemetry import trace

from app.common import create_app, slog

app = create_app("orders")
tracer = trace.get_tracer("orders")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory:8000")
client = httpx.AsyncClient(timeout=float(os.getenv("UPSTREAM_TIMEOUT", "2.0")))
ORDERS: dict[str, dict] = {}


class NewOrder(BaseModel):
    sku: str
    qty: int = Field(1, ge=1, le=10)


@app.post("/orders", status_code=201)
async def create_order(body: NewOrder):
    try:
        r = await client.post(f"{INVENTORY_URL}/reserve", json=body.model_dump())
    except httpx.HTTPError as exc:
        slog(logging.ERROR, "inventory unreachable", error=type(exc).__name__)
        raise HTTPException(503, "inventory unavailable")
    if r.status_code >= 500:
        raise HTTPException(503, "inventory error")
    if r.status_code != 200:
        return JSONResponse(r.json(), status_code=r.status_code)
    with tracer.start_as_current_span("db.insert_order"):
        await asyncio.sleep(random.uniform(0.010, 0.030))  # simulated database write
        order_id = uuid.uuid4().hex[:12]
        ORDERS[order_id] = {"sku": body.sku, "qty": body.qty}
        if len(ORDERS) > 1000:
            ORDERS.pop(next(iter(ORDERS)))
    slog(logging.INFO, "order created", order_id=order_id, sku=body.sku)
    return {"order_id": order_id, **body.model_dump()}
