"""Behavior checks for the deliberately unhealthy profiling target."""

import time

from fastapi.testclient import TestClient

from simulator.target_app import app


def test_ok_returns_healthy_baseline() -> None:
    with TestClient(app) as client:
        response = client.get("/ok")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_healthy_status() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_leak_length_increases_between_requests() -> None:
    with TestClient(app) as client:
        first_length = client.get("/leak").json()["leaked_buffers"]
        second_length = client.get("/leak").json()["leaked_buffers"]

    assert second_length == first_length + 1


def test_block_sleeps_on_the_event_loop() -> None:
    with TestClient(app) as client:
        started = time.perf_counter()
        response = client.get("/block")
        elapsed = time.perf_counter() - started

    assert response.status_code == 200
    assert elapsed >= 0.05
