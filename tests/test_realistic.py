"""Optional workload checks use in-process clients and never attach."""
import asyncio
import os
from threading import get_ident

import pytest
from fastapi.testclient import TestClient


def test_catalog():
    pytest.importorskip("aiosqlite")
    from simulator.realistic.catalog.app import app
    with TestClient(app) as client:
        assert client.get("/health").json()["pid"] == os.getpid()
        products = client.get("/work").json()["inventory"]
        assert len(products) == 100000 and "stock" in products[0]


def test_pool_and_workers():
    from simulator.realistic.pool.app import work
    from simulator.realistic.workers.app import quote

    assert asyncio.run(work())["worker"] != get_ident()
    assert asyncio.run(quote())["pid"] == os.getpid()


def test_wsgi():
    pytest.importorskip("waitress")
    pytest.importorskip("flask")
    from simulator.realistic.wsgi.app import app
    with app.test_client() as client:
        assert client.get("/health").json["pid"] == os.getpid()
        assert client.get("/work").json["days"] == 3


def test_aio():
    pytest.importorskip("aiohttp")
    from simulator.realistic.aio.app import score
    assert score() > 0
