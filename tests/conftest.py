import os

os.environ["OTEL_ENABLED"] = "false"  # no exporters during tests

import httpx
import pytest
from httpx import ASGITransport

from app import common, gateway, inventory, orders


@pytest.fixture(autouse=True)
def reset_fault():
    common.FAULT.latency_ms, common.FAULT.error_rate = 0, 0.0
    yield
    common.FAULT.latency_ms, common.FAULT.error_rate = 0, 0.0


@pytest.fixture
def wired(monkeypatch):
    """Wire gateway -> orders -> inventory in-process (no network)."""
    monkeypatch.setattr(orders, "client", httpx.AsyncClient(transport=ASGITransport(app=inventory.app)))
    monkeypatch.setattr(gateway, "client", httpx.AsyncClient(transport=ASGITransport(app=orders.app)))
    monkeypatch.setattr(gateway, "ORDERS_URL", "http://orders")
    monkeypatch.setattr(orders, "INVENTORY_URL", "http://inventory")
    return httpx.AsyncClient(transport=ASGITransport(app=gateway.app), base_url="http://gateway")


@pytest.fixture
def inv():
    return httpx.AsyncClient(transport=ASGITransport(app=inventory.app), base_url="http://inventory")
