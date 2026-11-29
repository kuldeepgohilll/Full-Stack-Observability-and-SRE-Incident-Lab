"""inventory: owns stock levels. Leaf service (no downstream calls)."""
import asyncio
import logging
import random

from fastapi import HTTPException
from pydantic import BaseModel, Field
from opentelemetry import trace

from app.common import create_app, slog

app = create_app("inventory")
tracer = trace.get_tracer("inventory")
STOCK = {"sku-book": 1000, "sku-mug": 1000, "sku-shirt": 1000, "sku-poster": 1000}


class Reserve(BaseModel):
    sku: str
    qty: int = Field(1, ge=1, le=10)


@app.get("/stock")
async def stock():
    with tracer.start_as_current_span("db.read_stock"):
        await asyncio.sleep(random.uniform(0.003, 0.010))
    return STOCK


@app.post("/reserve")
async def reserve(body: Reserve):
    with tracer.start_as_current_span("db.reserve_stock") as span:
        span.set_attribute("shop.sku", body.sku)
        await asyncio.sleep(random.uniform(0.005, 0.020))
        if body.sku not in STOCK:
            raise HTTPException(404, "unknown sku")
        if STOCK[body.sku] < body.qty:
            slog(logging.WARNING, "insufficient stock", sku=body.sku)
            raise HTTPException(409, "insufficient stock")
        STOCK[body.sku] -= body.qty
        if STOCK[body.sku] < 50:  # auto-restock so long load tests never run dry
            STOCK[body.sku] = 1000
    return {"sku": body.sku, "reserved": body.qty}
